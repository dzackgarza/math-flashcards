import {
  lazy,
  Suspense,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type MouseEvent,
} from "react";
import { z } from "zod";
import { notifications } from "@mantine/notifications";
import {
  ActionIcon,
  Alert,
  Badge,
  Box,
  Button,
  CloseButton,
  Group,
  Kbd,
  Loader,
  Menu,
  Popover,
  Stack,
  Text,
  TextInput,
  TagsInput,
  Title,
  Tooltip,
  Tree,
  UnstyledButton,
  VisuallyHidden,
  useTree,
  type TreeNodeData,
} from "@mantine/core";
import { useDebouncedCallback, useHotkeys } from "@mantine/hooks";
import {
  Spotlight,
  spotlight,
  type SpotlightActionGroupData,
} from "@mantine/spotlight";
import {
  IconAlertTriangle,
  IconArrowBackUp,
  IconCards,
  IconChevronDown,
  IconChevronRight,
  IconFolder,
  IconFolderOpen,
  IconListDetails,
  IconMenu2,
  IconPencil,
  IconPlus,
  IconRefresh,
  IconSearch,
  IconTrash,
} from "@tabler/icons-react";
import { basename, dirname } from "pathe";
import {
  monitorForElements,
  type ElementEventPayloadMap,
} from "@atlaskit/pragmatic-drag-and-drop/element/adapter";
import { combine } from "@atlaskit/pragmatic-drag-and-drop/combine";
import { extractClosestEdge } from "@atlaskit/pragmatic-drag-and-drop-hitbox/closest-edge/extract-closest-edge";
import {
  autoScrollForElements,
  autoScrollWindowForElements,
} from "@atlaskit/pragmatic-drag-and-drop-auto-scroll/element";
import { announce } from "@atlaskit/pragmatic-drag-and-drop-live-region";
import { modals } from "@mantine/modals";
import { useForm } from "@mantine/form";
import { isTauri } from "@tauri-apps/api/core";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { appConfigDir, join } from "@tauri-apps/api/path";
import { open } from "@tauri-apps/plugin-dialog";
import { load } from "@tauri-apps/plugin-store";
import {
  cardChanges,
  cards,
  replaceField,
  replaceTags,
  replaceCite,
  removeCard,
  newCard,
  reorderCards,
  transferCards,
  type CardChange,
  type CardRange,
} from "./cards";
import { REMOTE_IMAGE } from "./image-source";
import type { Side } from "./editor";
import { replaceDiagram, type DiagramTarget } from "./diagrams";
import {
  diagramsCompiled,
  diagramsPending,
  replaceCompiledDiagrams,
  type ShownDiagram,
} from "./quiver";
import { loadMathJax, previewHtml, type MathJaxRuntime } from "./math";
import {
  CardRow,
  type CardPreview,
  DeckNameForm,
  NewDeckForm,
  TreeRow,
  deckName,
  dragSchema,
  targetSchema,
} from "./organize";
import { ReviewChanges } from "./review";
import { ProblemDrawer, useProblems } from "./problem-drawer";
import { useSearch } from "./search";
import {
  nativeDeck,
  syncSavedStudy,
  useEditorViews,
  useStudySync,
} from "./study";
import { previousPackage, refreshTargets } from "./packages";
import { backgroundTurn, noteForegroundInput } from "./background";
import {
  request,
  watchWorkspace,
  manifestSchema,
  cachedManifestSchema,
  sourcesSchema,
  checksSchema,
  cachedChecksSchema,
  assetVersionSchema,
  cacheRebuiltSchema,
  diagramsCompiledSchema,
  documentSchema,
  generatedSchema,
  organizedSchema,
  reviewSchema,
  studyOpenSchema,
  studyBegunSchema,
  studyNextSchema,
  deckCountsSchema,
  type DeckCounts,
  type StudyScope,
  type StudyNext,
  type StudyOpen,
  type Problem,
  type Change,
  type Document,
  type Pending,
  type Entry,
  type Manifest,
  type SourceResult,
  type PackageCheck,
  StudyError,
  studyRereadSchema,
  studyDoneSchema,
} from "./bridge";

type Task = "Idle" | "Loading" | "Generating" | "Organizing";
type Notice = { label: string; undo: Change[] | null };

function StudyCounts({
  path,
  counts,
}: {
  path: string;
  counts: DeckCounts["counts"];
}) {
  return (
    <span
      className="study-counts"
      aria-label={`Study counts for ${path}`}
      title={`New: ${counts.new}, Learn: ${counts.learning}, Due: ${counts.review}`}
    >
      <span className={counts.new ? "count-new" : "count-zero"}>
        <VisuallyHidden>New: </VisuallyHidden>
        {counts.new}{" "}
      </span>
      <span className={counts.learning ? "count-learning" : "count-zero"}>
        <VisuallyHidden>Learn: </VisuallyHidden>
        {counts.learning}{" "}
      </span>
      <span className={counts.review ? "count-review" : "count-zero"}>
        <VisuallyHidden>Due: </VisuallyHidden>
        {counts.review}
      </span>
    </span>
  );
}
type Review = { scope: string | null; decks: Pending[] | null };

function studyNotification(message: string) {
  const id = notifications.show({ message, autoClose: false });
  window.setTimeout(() => notifications.hide(id), 3000);
}

const STALE = /changed on disk|changed during|changed before/;

const SideEditor = lazy(() =>
  import("./editor").then(({ SideEditor }) => ({ default: SideEditor })),
);
const StudyScreen = lazy(() =>
  import("./study-screen").then(({ StudyScreen }) => ({
    default: StudyScreen,
  })),
);
const Statistics = lazy(() =>
  import("./statistics").then(({ Statistics }) => ({ default: Statistics })),
);
const QuiverEditor = lazy(() =>
  import("./quiver").then(({ QuiverEditor }) => ({ default: QuiverEditor })),
);
const StudyStoreChoice = lazy(() =>
  import("./study-screen").then(({ StudyStoreChoice }) => ({
    default: StudyStoreChoice,
  })),
);

function preferences() {
  return appConfigDir()
    .then((directory) => join(directory, "preferences.json"))
    .then((path) =>
      load(path, {
        defaults: { workspace: __DEFAULT_WORKSPACE__ },
        autoSave: false,
      }),
    );
}

function treeData(paths: string[]): TreeNodeData[] {
  const roots: TreeNodeData[] = [];
  for (const path of paths) {
    let children = roots;
    let value = "";
    const parts = path.split("/");
    for (const [index, part] of parts.entries()) {
      value += "/" + part;
      let node = children.find((item) => item.value === value);
      if (!node) {
        node = { value, label: part.replace(/\.md$/, "") };
        if (index < parts.length - 1) node.children = [];
        children.push(node);
      }
      if (node.children) children = node.children;
    }
  }
  return roots;
}

const deckTitle = (path: string) =>
  JSON.stringify(path.replace(/\.md$/, "").replace(/\//g, "::"));

export default function App() {
  const workspaceForm = useForm({
    mode: "uncontrolled",
    initialValues: { workspace: "" },
    validate: {
      workspace: (value) =>
        value.trim() ? null : "Choose a workspace folder.",
    },
  });
  const [workspace, setWorkspace] = useState("");
  const [diagramStatus, setDiagramStatus] = useState("");
  const diagramJob = useRef<{ running: boolean; next: string | null }>({
    running: false,
    next: null,
  });
  const shownDiagrams = useRef(new Map<string, ShownDiagram>());
  const diagramsStarted = useRef(false);
  const [decks, setDecks] = useState<Entry[]>([]);
  const [sourceRecords, setSourceRecords] = useState(
    new Map<string, SourceResult>(),
  );
  const [searchCoverage, setSearchCoverage] = useState(new Set<string>());
  const [packageRecords, setPackageRecords] = useState(
    new Map<string, PackageCheck>(),
  );
  const [packageCacheIssue, setPackageCacheIssue] = useState<{
    root: string;
    message: string;
    kind: "CacheFailure" | "BackendFailure";
  } | null>(null);
  const [coverage, setCoverage] = useState({
    state: "idle",
    checked: 0,
    total: 0,
    error: "",
  });
  const [assetIdentity, setAssetIdentity] = useState("");
  const [cacheEpoch, setCacheEpoch] = useState(0);
  const [navigationCacheFailure, setNavigationCacheFailure] = useState<{
    root: string;
    message: string;
  } | null>(null);
  const [document, setDocument] = useState<Document | null>(null);
  const [mathjax, setMathjax] = useState<MathJaxRuntime | null>(null);
  const [index, setIndex] = useState(0);
  const [draft, setDraft] = useState<{
    source: string;
    card: CardRange;
    front: string;
    back: string;
    replacements: number;
  } | null>(null);
  const [diagramSession, setDiagramSession] = useState<{
    root: string;
    generation: number;
    navigationToken: number;
    path: string;
    cardId: string;
    side: Side;
    source: string;
    target: DiagramTarget | null;
  } | null>(null);
  const latestDraft = useRef<typeof draft>(null);
  const replacements = useRef(0);
  const [task, setTask] = useState<Task>("Idle");
  const [progress, setProgress] = useState("");
  const [buildResult, setBuildResult] = useState<"Ready" | "Failed">("Ready");
  const [error, setError] = useState("");
  const [restartRequired, setRestartRequired] = useState(false);
  const [conflict, setConflict] = useState(false);
  const [log, setLog] = useState("");
  const [workspaceMenu, setWorkspaceMenu] = useState(false);
  const [studyCounts, setStudyCounts] = useState<DeckCounts | null>(null);
  const countsByPath = useMemo(() => {
    const entries = new Map<string, DeckCounts>();
    function visit(node: DeckCounts) {
      entries.set(node.path, node);
      node.children.forEach(visit);
    }
    if (studyCounts) visit(studyCounts);
    return entries;
  }, [studyCounts]);
  const [study, setStudy] = useState<{
    session: number;
    scope: StudyScope;
    next: StudyNext;
    record: string;
    ended: boolean;
    undoReason: string;
    stopped: { message: string; card: boolean } | null;
  } | null>(null);
  const [studyEditing, setStudyEditing] = useState(false);
  const [studyOpening, setStudyOpening] = useState(false);
  useEffect(() => {
    function openRowMenu(event: KeyboardEvent) {
      if (
        !(event.key === "F10" && event.shiftKey) &&
        event.key !== "ContextMenu"
      )
        return;
      const item = window.document.activeElement;
      if (!(item instanceof Element) || !item.matches("[role=treeitem]"))
        return;
      const row = item.querySelector(".tree-row");
      if (!row) return;
      event.preventDefault();
      const box = row.getBoundingClientRect();
      row.dispatchEvent(
        new MouseEvent("contextmenu", {
          bubbles: true,
          cancelable: true,
          clientX: box.left + 16,
          clientY: box.bottom - 2,
        }),
      );
    }
    window.addEventListener("keydown", openRowMenu, true);
    return () => window.removeEventListener("keydown", openRowMenu, true);
  }, []);
  const [statisticsRecord, setStatisticsRecord] = useState<string | null>(null);
  const studyCurrent = useRef(study);
  studyCurrent.current = study;
  const studyEnding = useRef<Promise<z.infer<typeof studyDoneSchema>> | null>(
    null,
  );
  const [attachment, setAttachment] = useState<Extract<
    StudyOpen,
    { state: "Unattached" }
  > | null>(null);
  const [attachmentEpoch, setAttachmentEpoch] = useState(0);
  const dismissedAttachment = useRef<string | null>(null);
  const showAttachment = useCallback(
    (opened: Extract<StudyOpen, { state: "Unattached" }>) => {
      if (dismissedAttachment.current !== workspace) setAttachment(opened);
    },
    [workspace],
  );
  const [cardFilter, setCardFilter] = useState("");
  const [selection, setSelection] = useState<string[]>([]);
  const [notice, setNotice] = useState<Notice | null>(null);
  const [review, setReview] = useState<Review | null>(null);
  const [problemsOpen, setProblemsOpen] = useState(false);
  const current = useRef<Document | null>(null);
  const saving = useRef<Promise<void>>(Promise.resolve());
  const savingPreferences = useRef<Promise<void>>(Promise.resolve());
  const navigation = useRef(0);
  const workspaceNavigation = useRef(0);
  const reviewRequest = useRef(0);
  const generationRequest = useRef(0);
  const reconciliation = useRef(0);
  const workspaceRoot = useRef<string | null>(null);
  const changedPaths = useRef(new Set<string>());
  const pendingSources = useRef(new Set<string>());
  const anchor = useRef<string | null>(null);
  const deckViewport = useRef<HTMLDivElement>(null);
  const cardViewport = useRef<HTMLDivElement>(null);
  const tree = useTree();
  const parsed = useMemo(() => {
    try {
      return { cards: cards(document?.source ?? ""), error: "" };
    } catch (failure) {
      return { cards: [], error: String(failure) };
    }
  }, [document?.source]);
  const ranges = parsed.cards;
  const dirty = document !== null && document.source !== document.saved;
  const busy = task !== "Idle";
  const selected = ranges[index];
  const previewImages = useMemo(() => {
    if (!document || !draft || parsed.error) return null;
    try {
      const card = nativeDeck({
        path: document.path,
        source: document.source,
        revision: document.hash,
      }).cards.find((card) => card.id === draft.card.id);
      if (!card)
        throw new Error("The selected card is not in the current source.");
      const base = new URL("file:///");
      base.pathname =
        document.session.root + "/" + dirname(document.path) + "/";
      const media: Record<string, string> = {};
      const errors: string[] = [];
      for (const name of card.media) {
        if (REMOTE_IMAGE.test(name)) continue;
        try {
          const url = new URL(name, base);
          if (url.protocol !== "file:" || url.hostname)
            throw new Error(`Images must refer to local files: ${name}`);
          media[name] = decodeURIComponent(url.pathname);
        } catch (failure) {
          errors.push(`${name}: ${String(failure)}`);
        }
      }
      return { media, references: card.references, errors };
    } catch (failure) {
      return {
        media: undefined,
        references: undefined,
        errors: [String(failure)],
      };
    }
  }, [
    document?.source,
    document?.path,
    document?.hash,
    document?.session.root,
    draft?.card.id,
    parsed.error,
  ]);
  const refreshStudy = useCallback(
    async (changed: string[]) => {
      if (workspaceRoot.current !== workspace) return;
      const reason = "A card changed. Grade a card to enable Undo.";
      const previous = studyCurrent.current;
      if (previous && changed.length) {
        const updated = {
          ...previous,
          next: { ...previous.next, undoable: false },
          undoReason: reason,
        };
        studyCurrent.current = updated;
        setStudy(updated);
      }
      const counts = await request(
        { action: "study-counts", workspace },
        deckCountsSchema,
      );
      if (workspaceRoot.current !== workspace) return;
      setStudyCounts(counts);
      const active = studyCurrent.current;
      if (!active || !changed.length) return;
      if (
        active.ended ||
        active.next.state !== "Card" ||
        !changed.includes(active.next.card_id)
      )
        return;
      const next = await request(
        { action: "study-next", workspace, session: active.session },
        studyNextSchema,
      );
      if (studyCurrent.current === active) await updateStudy(next, reason);
    },
    [workspace],
  );
  const {
    status: studyStatus,
    preparing: studyPreparing,
    error: studyError,
  } = useStudySync(
    workspace,
    decks,
    sourceRecords,
    (coverage.state === "discovering" && !decks.length) ||
      ((coverage.state === "discovering" || coverage.state === "running") &&
        decks.some((deck) => !sourceRecords.has(deck.path))),
    assetIdentity,
    showAttachment,
    attachmentEpoch,
    refreshStudy,
  );
  const finishEditorView = useEditorViews(
    workspace,
    document?.path ?? null,
    study && !studyEditing ? null : (selected?.id ?? draft?.card.id ?? null),
    setError,
    attachmentEpoch,
  );
  const membership = decks.map((deck) => deck.path).join("\n");
  const data = useMemo(
    () => treeData(membership ? membership.split("\n") : []),
    [membership],
  );
  useEffect(() => {
    if (
      !workspace ||
      busy ||
      !decks.length ||
      performance.getEntriesByName("flashcards:tree-usable").length
    )
      return;
    let frame = requestAnimationFrame(() => {
      frame = requestAnimationFrame(() => {
        if (
          window.document.querySelector("[data-deck]") &&
          !window.document.querySelector('.sidebar-head [aria-label="Loading"]')
        ) {
          performance.mark("flashcards:tree-usable");
          void import("./editor");
        }
      });
    });
    return () => cancelAnimationFrame(frame);
  }, [workspace, busy, membership]);
  const mismatch = useMemo(
    () =>
      document !== null &&
      document.cards !== null &&
      document.cards !== cards(document.saved).length,
    [document?.cards, document?.saved],
  );
  const packageHistory = document
    ? previousPackage(packageRecords.get(document.path))
    : null;
  const changes = useMemo<CardChange[]>(() => {
    if (
      !document ||
      (document.status === null && !packageHistory) ||
      parsed.error
    )
      return [];
    try {
      return cardChanges(
        packageHistory ? packageHistory.built : document.built,
        document.source,
      );
    } catch {
      return [];
    }
  }, [
    document?.built,
    document?.source,
    document?.status,
    packageHistory?.built,
    packageHistory?.input_identity,
    parsed.error,
  ]);
  const changed = useMemo(
    () => new Map(changes.map((change) => [change.id, change.kind])),
    [changes],
  );
  const sources = useMemo(
    () =>
      decks.flatMap((deck) => {
        if (!searchCoverage.has(deck.path)) return [];
        if (deck.path === document?.path && !conflict)
          return [
            {
              path: deck.path,
              source: document.saved,
              revision: document.hash,
            },
          ];
        const result = sourceRecords.get(deck.path);
        return result?.state === "ready"
          ? [
              {
                path: deck.path,
                source: result.source,
                revision: result.revision,
              },
            ]
          : [];
      }),
    [
      decks,
      sourceRecords,
      searchCoverage,
      conflict,
      document?.path,
      document?.saved,
      document?.hash,
    ],
  );
  const {
    index: searchIndex,
    invalid: searchInvalid,
    error: searchCacheError,
    cacheFailure: searchCacheFailure,
  } = useSearch(sources, workspace, reconciliation.current, cacheEpoch);
  const searchPending =
    coverage.state === "discovering" ||
    searchCoverage.size < decks.length ||
    sources.some(
      (deck) => !searchIndex.has(deck.path) && !searchInvalid.has(deck.path),
    );
  const searchFailed =
    searchInvalid.size > 0 ||
    decks.some((deck) => sourceRecords.get(deck.path)?.state === "failed");
  const {
    problems: savedProblems,
    checked: problemCoverage,
    error: problemCacheError,
    cacheFailure: problemCacheFailure,
  } = useProblems(
    mathjax,
    sources,
    assetIdentity,
    workspace,
    reconciliation.current,
    cacheEpoch,
  );
  const problems = useMemo<Problem[]>(() => {
    if (!document || !dirty || !parsed.error) return savedProblems;
    return [
      ...savedProblems,
      {
        path: document.path,
        card: null,
        label: null,
        side: null,
        kind: "Card structure",
        message: `Unsaved draft: ${parsed.error}`,
        source: null,
      },
    ];
  }, [savedProblems, document?.path, dirty, parsed.error]);
  const derivedCacheError =
    navigationCacheFailure?.root === workspace
      ? navigationCacheFailure.message
      : problemCacheError ||
        searchCacheError ||
        (packageCacheIssue?.root === workspace
          ? packageCacheIssue.message
          : "");
  const derivedCacheFailure =
    navigationCacheFailure?.root === workspace ||
    problemCacheFailure ||
    searchCacheFailure ||
    (packageCacheIssue?.root === workspace &&
      packageCacheIssue.kind === "CacheFailure");
  const problemDecks = useMemo(
    () => new Set((problems ?? []).map((problem) => problem.path)),
    [problems],
  );
  const problemCards = useMemo(
    () =>
      new Set(
        (problems ?? [])
          .filter((problem) => problem.path === document?.path)
          .map((problem) => problem.card),
      ),
    [problems, document?.path],
  );

  function updateDocument(
    next: (document: Document | null) => Document | null,
  ) {
    current.current = next(current.current);
    setDocument(current.current);
  }

  function updateDraft(next: typeof draft) {
    latestDraft.current = next;
    setDraft(next);
  }

  async function refresh(root = workspace, changes: string[] | null = null) {
    if (!root || root !== workspaceRoot.current) return;
    const targets = refreshTargets(
      root,
      decks,
      sourceRecords,
      packageRecords,
      pendingSources.current,
      changes,
    );
    for (const path of targets.read) pendingSources.current.add(path);
    updateDocument((open) =>
      open && (changes === null || targets.verify.has(open.path))
        ? { ...open, status: null }
        : open,
    );
    setSearchCoverage((previous) =>
      changes === null
        ? new Set()
        : new Set([...previous].filter((path) => !targets.read.has(path))),
    );
    setPackageRecords((previous) => {
      const next = new Map(previous);
      for (const [path, check] of previous)
        if (changes === null || targets.verify.has(path))
          next.set(path, {
            state: "pending",
            path,
            previous: previousPackage(check),
          });
      return next;
    });
    const token = workspaceNavigation.current;
    const generation = ++reconciliation.current;
    if (changes === null) void checkAssetUpdate();
    const result = await request(
      { action: "manifest", workspace: root, generation },
      manifestSchema,
    );
    if (
      token !== workspaceNavigation.current ||
      generation !== reconciliation.current
    )
      return;
    setDecks(result.entries);
    const members = new Set(result.entries.map((entry) => entry.path));
    setSourceRecords(
      (previous) =>
        new Map([...previous].filter(([path]) => members.has(path))),
    );
    setPackageRecords(
      (previous) =>
        new Map([...previous].filter(([path]) => members.has(path))),
    );
    void cacheManifest(result.session.root, generation, token);
    void fillWorkspace(result, token, changes);
  }

  async function checkAssetUpdate() {
    try {
      const session = await loadMathJax();
      const active = await request(
        { action: "asset-version" },
        assetVersionSchema,
      );
      setRestartRequired(active.identity !== session.identity);
    } catch (failure) {
      setError(String(failure));
    }
  }

  async function cacheManifest(
    root: string,
    generation: number,
    token: number,
  ) {
    try {
      const result = await request(
        { action: "cache-manifest", workspace: root, generation },
        cachedManifestSchema,
      );
      if (
        token !== workspaceNavigation.current ||
        generation !== reconciliation.current
      )
        return;
      if (
        result.session.root !== root ||
        result.session.generation !== generation
      )
        throw new Error(
          "The navigation cache belongs to another workspace session.",
        );
      if (result.state === "failed")
        setNavigationCacheFailure({ root, message: result.message });
      else
        setNavigationCacheFailure((current) =>
          current?.root === root ? null : current,
        );
    } catch (failure) {
      if (
        token === workspaceNavigation.current &&
        generation === reconciliation.current
      )
        setNavigationCacheFailure({ root, message: String(failure) });
    }
  }

  async function checkPaths(
    root: string,
    generation: number,
    paths: string[],
    token: number,
  ) {
    const assets = (await loadMathJax()).identity;
    if (
      token !== workspaceNavigation.current ||
      generation !== reconciliation.current ||
      root !== workspaceRoot.current
    )
      return;
    setPackageRecords((previous) => {
      const next = new Map(previous);
      for (const path of paths)
        next.set(path, {
          state: "checking",
          path,
          previous: previousPackage(previous.get(path)),
        });
      return next;
    });
    const response = await request(
      { action: "checks", workspace: root, generation, paths, assets },
      checksSchema,
    ).catch((failure) => {
      if (
        token === workspaceNavigation.current &&
        generation === reconciliation.current
      )
        setPackageRecords((previous) => {
          const next = new Map(previous);
          for (const path of paths)
            next.set(path, {
              state: "failed",
              path,
              kind: "BackendFailure",
              message: String(failure),
              previous: previousPackage(previous.get(path)),
            });
          return next;
        });
      throw failure;
    });
    if (
      token !== workspaceNavigation.current ||
      generation !== reconciliation.current ||
      root !== workspaceRoot.current
    )
      return;
    if (
      response.session.root !== root ||
      response.session.generation !== generation
    )
      throw new Error(
        "The package response belongs to another workspace session.",
      );
    if (
      response.results.some(
        (result) => result.state === "ready" && result.assets !== assets,
      )
    )
      throw new Error("The package response uses another renderer asset set.");
    setPackageRecords((previous) => {
      const next = new Map(previous);
      for (const result of response.results)
        next.set(
          result.path,
          result.state === "ready"
            ? result
            : {
                ...result,
                previous: previousPackage(previous.get(result.path)),
              },
        );
      return next;
    });
    if (response.cache_errors.length)
      setPackageCacheIssue({
        root,
        kind: "CacheFailure",
        message: response.cache_errors
          .map((error) => error.path + ": " + error.message)
          .join("\n"),
      });
    for (const result of response.results) {
      if (result.state === "failed") continue;
      updateDocument((open) =>
        open?.path === result.path && open.hash === result.revision
          ? {
              ...open,
              status: result.status,
              reasons: result.reasons,
              built: result.built,
            }
          : open,
      );
    }
    return response.results
      .filter((result) => result.state === "failed")
      .map((result) => result.path + ": " + result.message);
  }

  async function fillWorkspace(
    manifest: Manifest,
    token: number,
    changes: string[] | null,
  ) {
    const { root, generation } = manifest.session;
    if (
      token !== workspaceNavigation.current ||
      generation !== reconciliation.current ||
      root !== workspaceRoot.current
    )
      return;
    const targets = refreshTargets(
      root,
      manifest.entries,
      sourceRecords,
      packageRecords,
      pendingSources.current,
      changes,
    );
    const work = new Set([...targets.read, ...targets.verify]);
    const workPaths = manifest.entries
      .map((entry) => entry.path)
      .filter((path) => work.has(path));
    const members = new Set(manifest.entries.map((entry) => entry.path));
    for (const path of pendingSources.current)
      if (!members.has(path)) pendingSources.current.delete(path);
    for (const path of targets.read) pendingSources.current.add(path);
    setSearchCoverage(
      (previous) =>
        new Set(
          [...previous].filter(
            (path) => members.has(path) && !targets.read.has(path),
          ),
        ),
    );
    const errors: string[] = manifest.entries.flatMap(({ path }) => {
      if (work.has(path)) return [];
      const source = sourceRecords.get(path);
      const check = packageRecords.get(path);
      return [
        ...(source?.state === "failed" ? [path + ": " + source.message] : []),
        ...(check?.state === "failed" ? [path + ": " + check.message] : []),
      ];
    });
    const skipped = manifest.entries.length - workPaths.length;
    setCoverage({
      state: "running",
      checked: skipped,
      total: manifest.entries.length,
      error: [...new Set(errors)].join("\n"),
    });
    try {
      const readPaths = workPaths.filter((path) => targets.read.has(path));
      for (let offset = 0; offset < readPaths.length; offset += 8) {
        if (
          token !== workspaceNavigation.current ||
          generation !== reconciliation.current
        )
          return;
        const response = await request(
          {
            action: "sources",
            workspace: root,
            generation,
            paths: readPaths.slice(offset, offset + 8),
          },
          sourcesSchema,
        );
        if (
          token !== workspaceNavigation.current ||
          generation !== reconciliation.current
        )
          return;
        if (
          response.session.root !== root ||
          response.session.generation !== generation
        )
          throw new Error(
            "The source response belongs to another workspace session.",
          );
        setSourceRecords((previous) => {
          const next = new Map(previous);
          for (const result of response.results) next.set(result.path, result);
          return next;
        });
        for (const result of response.results) {
          pendingSources.current.delete(result.path);
          const previous = packageRecords.get(result.path);
          if (
            result.state === "failed" ||
            (previous?.state === "ready" &&
              previous.revision !== result.revision)
          )
            targets.verify.add(result.path);
          if (result.state === "ready")
            updateDocument((open) =>
              open?.path === result.path && open.hash !== result.revision
                ? { ...open, status: null }
                : open,
            );
        }
        setSearchCoverage(
          (previous) =>
            new Set([
              ...previous,
              ...response.results.map((result) => result.path),
            ]),
        );
        for (const result of response.results)
          if (result.state === "failed")
            errors.push(result.path + ": " + result.message);
      }
      for (let offset = 0; offset < workPaths.length; offset += 8) {
        if (
          token !== workspaceNavigation.current ||
          generation !== reconciliation.current
        )
          return;
        const paths = workPaths.slice(offset, offset + 8);
        const verifyPaths = paths.filter((path) => targets.verify.has(path));
        if (verifyPaths.length) {
          const assets = (await loadMathJax()).identity;
          try {
            const history = await request(
              {
                action: "cached-checks",
                workspace: root,
                generation,
                paths: verifyPaths,
                assets,
              },
              cachedChecksSchema,
            );
            if (
              token !== workspaceNavigation.current ||
              generation !== reconciliation.current
            )
              return;
            if (
              history.session.root !== root ||
              history.session.generation !== generation
            )
              throw new Error(
                "The package history belongs to another workspace session.",
              );
            setPackageRecords((previous) => {
              const next = new Map(previous);
              for (const result of history.results) {
                const current = previous.get(result.path);
                if (current?.state === "ready") continue;
                next.set(
                  result.path,
                  result.state === "pending"
                    ? {
                        ...result,
                        state:
                          current?.state === "checking"
                            ? "checking"
                            : "pending",
                        previous: previousPackage(current) ?? result.previous,
                      }
                    : { ...result, previous: previousPackage(current) },
                );
              }
              return next;
            });
            for (const result of history.results) {
              if (result.state !== "failed") continue;
              if (result.kind === "CacheFailure")
                setPackageCacheIssue({
                  root,
                  kind: "CacheFailure",
                  message: result.message,
                });
              else errors.push(result.path + ": " + result.message);
            }
            setPackageCacheIssue((current) =>
              current?.root === root && current.kind === "BackendFailure"
                ? null
                : current,
            );
          } catch (failure) {
            if (
              token !== workspaceNavigation.current ||
              generation !== reconciliation.current
            )
              return;
            setPackageCacheIssue({
              root,
              kind: "BackendFailure",
              message: String(failure),
            });
          }
        }
        const failures = verifyPaths.length
          ? await checkPaths(root, generation, verifyPaths, token)
          : [];
        if (
          token !== workspaceNavigation.current ||
          generation !== reconciliation.current
        )
          return;
        errors.push(...(failures ?? []));
        setCoverage({
          state: "running",
          checked: skipped + offset + paths.length,
          total: manifest.entries.length,
          error: [...new Set(errors)].join("\n"),
        });
      }
      if (
        token === workspaceNavigation.current &&
        generation === reconciliation.current
      )
        setCoverage({
          state: errors.length ? "failed" : "complete",
          checked: manifest.entries.length,
          total: manifest.entries.length,
          error: [...new Set(errors)].join("\n"),
        });
    } catch (failure) {
      if (
        token === workspaceNavigation.current &&
        generation === reconciliation.current
      )
        setCoverage((current) => ({
          ...current,
          state: "failed",
          error: String(failure),
        }));
    }
  }

  const refreshOnChange = useDebouncedCallback(() => {
    const paths = [...changedPaths.current].filter(
      (path) => path === workspace || path.startsWith(workspace + "/"),
    );
    changedPaths.current.clear();
    if (paths.length)
      refresh(workspace, paths).catch((failure) => setError(String(failure)));
  }, 500);

  function persist(): Promise<void> {
    saving.current = saving.current.then(async () => {
      const open = current.current;
      if (!open || open.source === open.saved) return;
      const selectionToken = navigation.current;
      const stillOpen = (latest: Document | null): latest is Document =>
        selectionToken === navigation.current &&
        latest?.path === open.path &&
        latest.session.root === open.session.root &&
        latest.session.generation === open.session.generation &&
        latest.hash === open.hash &&
        latest.saved === open.saved;
      try {
        cards(open.source);
      } catch {
        return;
      }
      try {
        const result = await request(
          {
            action: "save",
            generation: reconciliation.current,
            workspace: open.session.root,
            path: open.path,
            source: open.source,
            expected: open.hash,
          },
          documentSchema,
        );
        if (stillOpen(current.current)) {
          updateDocument((document) =>
            stillOpen(document)
              ? {
                  ...document,
                  saved: open.source,
                  hash: result.hash,
                  cards: result.cards,
                  status: result.status,
                  reasons: result.reasons,
                  built: result.built,
                }
              : document,
          );
          setConflict(false);
        }
        scheduleDiagrams(open.session.root);
        void checkPaths(
          open.session.root,
          reconciliation.current,
          [open.path],
          workspaceNavigation.current,
        ).catch((failure) => setError(String(failure)));
      } catch (failure) {
        if (!stillOpen(current.current)) return;
        if (STALE.test(String(failure))) setConflict(true);
        else setError(String(failure));
      }
    });
    return saving.current;
  }

  const autosave = useDebouncedCallback(() => void persist(), 600);

  async function flush(allowInvalidDraft = false) {
    autosave.cancel();
    await persist();
    const open = current.current;
    if (open && open.source !== open.saved) {
      if (allowInvalidDraft) {
        try {
          cards(open.source);
        } catch {
          return;
        }
      }
      throw new Error(
        "The open deck has edits that are not saved. Resolve them first.",
      );
    }
  }

  function guard(
    action: () => void | Promise<void>,
    { allowInvalidDraft = false } = {},
  ) {
    const token = workspaceNavigation.current;
    flush(allowInvalidDraft)
      .then(() => {
        if (token === workspaceNavigation.current) return action();
      })
      .catch((failure) => {
        if (token === workspaceNavigation.current) setError(String(failure));
      });
  }

  function endStudy(session: number) {
    studyEnding.current ??= request(
      { action: "study-end", workspace, session },
      studyDoneSchema,
    ).finally(() => {
      studyEnding.current = null;
    });
    return studyEnding.current;
  }

  async function closeStudy() {
    const active = studyCurrent.current;
    if (!active) return;
    if (!active.ended) await endStudy(active.session);
    studyCurrent.current = null;
    setStudy(null);
    setStudyEditing(false);
  }

  async function updateStudy(
    next: StudyNext,
    undoReason = "Grade a card to enable Undo.",
  ) {
    const active = studyCurrent.current;
    if (!active) return;
    const ended = next.state === "Finished";
    if (ended && !active.ended) await endStudy(active.session);
    if (studyCurrent.current !== active) return;
    const updated = { ...active, next, ended, undoReason };
    studyCurrent.current = updated;
    setStudy(updated);
    if (next.leech) studyNotification("Card was a leech.");
    setStudyCounts(
      await request({ action: "study-counts", workspace }, deckCountsSchema),
    );
  }

  async function rereadStudy(scope: StudyScope) {
    const active = studyCurrent.current;
    if (!active || !active.ended || active.stopped) return;
    const read = await request(
      { action: "study-finished", workspace, scope },
      studyRereadSchema,
    );
    if (studyCurrent.current !== active) return;
    if (read.state === "Finished") {
      const updated = { ...active, next: read };
      studyCurrent.current = updated;
      setStudy(updated);
      return;
    }
    const begun = await request(
      { action: "study-begin", workspace, scope },
      studyBegunSchema,
    );
    const updated = { ...active, ...begun, ended: false };
    studyCurrent.current = updated;
    setStudy(updated);
    if (begun.next.state === "Finished") await updateStudy(begun.next);
  }

  useEffect(() => {
    if (
      !study ||
      !study.ended ||
      study.stopped ||
      study.next.state !== "Finished" ||
      studyEditing
    )
      return;
    const scope = study.scope;
    const timer = window.setInterval(
      () =>
        void rereadStudy(scope).catch((failure) => setError(String(failure))),
      60000,
    );
    return () => window.clearInterval(timer);
  }, [study, studyEditing]);

  async function startStudy(scope: StudyScope = { kind: "workspace" }) {
    setWorkspaceMenu(false);
    if (studyCurrent.current) {
      if (studyEditing) await resumeStudy();
      return;
    }
    const opened = await request(
      { action: "study-open", workspace },
      studyOpenSchema,
    );
    if (opened.state !== "Open") {
      setAttachment(opened);
      return;
    }
    setStudyOpening(true);
    let begun: z.infer<typeof studyBegunSchema>;
    try {
      await syncSavedStudy(workspace, assetIdentity, reconciliation.current);
      await finishEditorView();
      begun = await request(
        { action: "study-begin", workspace, scope },
        studyBegunSchema,
      );
    } finally {
      setStudyOpening(false);
    }
    const active = {
      ...begun,
      scope,
      record: opened.record,
      ended: false,
      undoReason: "Grade a card to enable Undo.",
      stopped: null,
    };
    studyCurrent.current = active;
    setStudy(active);
    if (begun.next.state === "Finished") await updateStudy(begun.next);
  }

  async function openStatistics() {
    setWorkspaceMenu(false);
    const opened = await request(
      { action: "study-open", workspace },
      studyOpenSchema,
    );
    if (opened.state === "Open") setStatisticsRecord(opened.record);
    else setAttachment(opened);
  }

  async function undoStudy() {
    let active = studyCurrent.current;
    if (!active || !active.next.undoable) return;
    if (active.ended) {
      const begun = await request(
        { action: "study-begin", workspace, scope: active.scope },
        studyBegunSchema,
      );
      active = { ...active, ...begun, ended: false };
      studyCurrent.current = active;
      setStudy(active);
    }
    const next = await request(
      { action: "study-undo", workspace, session: active.session },
      studyNextSchema,
    );
    if (studyCurrent.current !== active) return;
    await updateStudy(next);
    studyNotification("Answer Card undone");
  }

  async function editStudy() {
    const active = studyCurrent.current;
    if (!active || active.next.state !== "Card") return;
    await chooseDeck(active.next.deck, active.next.card_id, "required", true);
    setStudyEditing(true);
  }

  async function refreshStudyQueue(cause: "settings" | "copy" = "settings") {
    let active = studyCurrent.current;
    if (!active) return;
    let next: StudyNext;
    if (active.ended && cause === "copy") {
      next = { ...active.next, undoable: false };
    } else if (active.ended) {
      const begun = await request(
        { action: "study-begin", workspace, scope: active.scope },
        studyBegunSchema,
      );
      active = { ...active, ...begun, ended: false };
      studyCurrent.current = active;
      setStudy(active);
      next = begun.next;
    } else {
      next = await request(
        { action: "study-next", workspace, session: active.session },
        studyNextSchema,
      );
    }
    if (studyCurrent.current === active)
      await updateStudy(
        next,
        cause === "copy"
          ? "Store copied. Grade a card to enable Undo."
          : "Settings changed. Grade a card to enable Undo.",
      );
  }

  function stopStudy(message: string, card: boolean) {
    const active = studyCurrent.current;
    if (!active) return;
    const stopped = {
      ...active,
      ended: true,
      stopped: { message, card },
    };
    studyCurrent.current = stopped;
    setStudy(stopped);
  }

  async function resumeStudy() {
    const changed = await syncSavedStudy(
      workspace,
      assetIdentity,
      reconciliation.current,
    );
    await finishEditorView();
    const active = studyCurrent.current;
    if (!active) return;
    if (!active.ended) {
      let next: StudyNext;
      try {
        next = await request(
          { action: "study-next", workspace, session: active.session },
          studyNextSchema,
        );
      } catch (failure) {
        if (!(failure instanceof StudyError && failure.kind === "StaleCard"))
          throw failure;
        stopStudy(String(failure), false);
        setStudyEditing(false);
        return;
      }
      if (studyCurrent.current === active)
        await updateStudy(
          next,
          changed.length
            ? "A card changed. Grade a card to enable Undo."
            : active.undoReason,
        );
    }
    setStudyEditing(false);
  }

  const publishedField = useRef("");
  async function chooseWorkspace(root: string) {
    await closeStudy();
    setStatisticsRecord(null);
    setStudyCounts(null);
    setAttachment(null);
    dismissedAttachment.current = null;
    const token = ++workspaceNavigation.current;
    reviewRequest.current++;
    generationRequest.current++;
    setReview(null);
    setProgress("");
    const previousRoot = workspaceRoot.current ?? workspace;
    workspaceRoot.current = null;
    changedPaths.current.clear();
    pendingSources.current.clear();
    shownDiagrams.current.clear();
    const navigationToken = ++navigation.current;
    const generation = ++reconciliation.current;
    setTask("Loading");
    setError("");
    loadMathJax().then(
      (loaded) => {
        if (token !== workspaceNavigation.current) return;
        setAssetIdentity(loaded.identity);
        setMathjax(loaded.mathjax);
      },
      (failure) => {
        if (token === workspaceNavigation.current) setError(String(failure));
      },
    );
    let published = false;
    const publish = (result: Manifest) => {
      workspaceRoot.current = result.session.root;
      setWorkspace(result.session.root);
      setDecks(result.entries);
      if (published) return;
      published = true;
      if (!diagramsStarted.current) {
        diagramsStarted.current = true;
        void compileDiagrams(result.session.root);
      }
      if (!performance.getEntriesByName("flashcards:tree-published").length)
        performance.mark("flashcards:tree-published");
      if (isTauri())
        savingPreferences.current = savingPreferences.current
          .then(async () => {
            if (token !== workspaceNavigation.current) return;
            const store = await preferences();
            if (token !== workspaceNavigation.current) return;
            await store.set("workspace", result.session.root);
            await store.save();
          })
          .catch((failure) => {
            if (token === workspaceNavigation.current)
              setError(String(failure));
          });
      const typed = workspaceForm.getValues().workspace;
      if (!typed || typed === publishedField.current)
        workspaceForm.setFieldValue("workspace", result.session.root);
      publishedField.current = result.session.root;
      setSourceRecords(new Map());
      setSearchCoverage(new Set());
      setPackageRecords(new Map());
      setPackageCacheIssue(null);
      updateDocument(() => null);
      setSelection([]);
      setNotice(null);
      updateDraft(null);
      setLog("");
      setConflict(false);
      setBuildResult("Ready");
    };
    try {
      const cached = await request(
        { action: "cached-manifest", workspace: root, generation },
        cachedManifestSchema,
      );
      if (token !== workspaceNavigation.current) return;
      if (cached.session.generation !== generation)
        throw new Error(
          "The cached navigation belongs to another workspace session.",
        );
      if (cached.state === "cached") {
        await flush();
        if (token !== workspaceNavigation.current) return;
        publish(cached);
        setCoverage({ state: "discovering", checked: 0, total: 0, error: "" });
        if (navigationToken === navigation.current) setTask("Idle");
      }
      if (cached.state === "failed")
        setNavigationCacheFailure({
          root: cached.session.root,
          message: cached.message,
        });
      const result = await request(
        { action: "manifest", workspace: root, generation },
        manifestSchema,
      );
      if (token !== workspaceNavigation.current) return;
      if (
        result.session.root !== cached.session.root ||
        result.session.generation !== generation
      )
        throw new Error(
          "The discovered navigation belongs to another workspace session.",
        );
      if (!published) await flush();
      if (
        token !== workspaceNavigation.current ||
        generation !== reconciliation.current
      )
        return;
      publish(result);
      if (cached.state !== "failed")
        void cacheManifest(result.session.root, generation, token);
      void fillWorkspace(result, token, null);
    } catch (failure) {
      if (token === workspaceNavigation.current) {
        if (!published) workspaceRoot.current = previousRoot;
        setError(String(failure));
      }
    } finally {
      if (
        token === workspaceNavigation.current &&
        navigationToken === navigation.current
      )
        setTask("Idle");
    }
  }

  function showDocument(
    path: string,
    result: Omit<Document, "path" | "saved">,
    cardId?: string,
  ) {
    const parsed = cards(result.source);
    const target =
      cardId === undefined ? 0 : parsed.findIndex((card) => card.id === cardId);
    updateDocument(() => ({ ...result, path, saved: result.source }));
    const folders = path.split("/").slice(0, -1);
    folders.forEach((_, depth) =>
      tree.expand("/" + folders.slice(0, depth + 1).join("/")),
    );
    selectCard(Math.max(0, target), result.source);
    setConflict(false);
  }

  async function chooseDeck(
    path: string,
    cardId?: string,
    selection: "required" | "preferred" = "required",
    keepStudy = false,
  ) {
    if (!keepStudy) await closeStudy();
    const token = ++navigation.current;
    const workspaceToken = workspaceNavigation.current;
    setTask("Loading");
    setError("");
    try {
      const result = await request(
        { action: "load", workspace, path, generation: reconciliation.current },
        documentSchema,
      );
      if (
        token !== navigation.current ||
        workspaceToken !== workspaceNavigation.current
      )
        return;
      if (result.session.root !== workspace)
        throw new Error("The document belongs to another workspace session.");
      if (
        selection === "required" &&
        cardId !== undefined &&
        !cards(result.source).some((card) => card.id === cardId)
      )
        throw new Error(
          "This card changed on disk. Search again for its current version.",
        );
      showDocument(path, result, cardId);
      void checkPaths(
        workspace,
        reconciliation.current,
        [path],
        workspaceNavigation.current,
      ).catch((failure) => setError(String(failure)));
      setSelection([]);
      setLog("");
      setBuildResult("Ready");
      setCardFilter("");
    } catch (failure) {
      if (
        token === navigation.current &&
        workspaceToken === workspaceNavigation.current
      )
        setError(String(failure));
    } finally {
      if (token === navigation.current) setTask("Idle");
    }
  }

  async function followDisk() {
    await saving.current;
    const open = current.current;
    if (!open || open.source !== open.saved) return;
    const token = navigation.current;
    const result = await request(
      {
        action: "load",
        workspace: open.session.root,
        path: open.path,
        generation: reconciliation.current,
      },
      documentSchema,
    );
    const latest = current.current;
    if (
      token !== navigation.current ||
      latest?.path !== open.path ||
      latest.session.root !== open.session.root ||
      latest.source !== latest.saved
    )
      return;
    if (result.session.root !== open.session.root)
      throw new Error("The document belongs to another workspace session.");
    if (result.hash === latest.hash) return;
    showDocument(open.path, result, ranges[index]?.id);
  }

  const followOnChange = useDebouncedCallback(() => {
    const open = current.current;
    const token = navigation.current;
    followDisk().catch((failure) => {
      const latest = current.current;
      if (
        token !== navigation.current ||
        latest?.path !== open?.path ||
        latest?.session.root !== open?.session.root
      )
        return;
      if (/No such file|does not exist/.test(String(failure))) {
        updateDocument(() => null);
        updateDraft(null);
        return;
      }
      setError(String(failure));
    });
  }, 300);

  useEffect(() => {
    window.addEventListener("keydown", noteForegroundInput, true);
    window.addEventListener("input", noteForegroundInput, true);
    window.addEventListener("pointerdown", noteForegroundInput, true);
    return () => {
      window.removeEventListener("keydown", noteForegroundInput, true);
      window.removeEventListener("input", noteForegroundInput, true);
      window.removeEventListener("pointerdown", noteForegroundInput, true);
    };
  }, []);

  useEffect(() => {
    if (!isTauri()) {
      if (__DEFAULT_WORKSPACE__) void chooseWorkspace(__DEFAULT_WORKSPACE__);
      return;
    }
    preferences()
      .then(async (store) => {
        const saved = await store.get<string>("workspace");
        if (typeof saved !== "string" || !saved)
          throw new Error("The saved workspace must be a folder path.");
        await chooseWorkspace(saved);
      })
      .catch((failure) => setError(String(failure)));
  }, []);

  useEffect(() => {
    const handler = (event: BeforeUnloadEvent) => {
      if (dirty) {
        void persist();
        event.preventDefault();
      }
    };
    window.addEventListener("beforeunload", handler);
    return () => window.removeEventListener("beforeunload", handler);
  }, [dirty]);

  useEffect(() => {
    if (!isTauri()) return;
    const window = getCurrentWindow();
    let disposed = false;
    let stop: (() => void) | undefined;
    window
      .onCloseRequested((event) => {
        event.preventDefault();
        guard(async () => {
          await closeStudy();
          await finishEditorView();
          await window.destroy();
        });
      })
      .then((unlisten) => {
        if (disposed) unlisten();
        else stop = unlisten;
      })
      .catch((failure) => setError(String(failure)));
    return () => {
      disposed = true;
      stop?.();
    };
  }, [dirty, finishEditorView, workspace]);

  useEffect(() => {
    if (!workspace) return;
    let disposed = false;
    const token = workspaceNavigation.current;
    const reconcileOnFocus = () => {
      if (disposed || token !== workspaceNavigation.current) return;
      refresh().catch((failure) => setError(String(failure)));
      followOnChange();
    };
    window.addEventListener("focus", reconcileOnFocus);
    let stop: (() => void) | undefined;
    watchWorkspace(workspace, (paths) => {
      if (disposed || token !== workspaceNavigation.current) return;
      const relevant = paths
        .map((path) => path.replace(/\\/g, "/"))
        .filter(
          (path) =>
            !/(?:^|\/)(?:\.git|node_modules|src-tauri|test-artifacts)(?:\/|$)/.test(
              path,
            ) && !path.includes(".flashcards-"),
        );
      if (!relevant.length) return;
      for (const path of relevant) changedPaths.current.add(path);
      refreshOnChange();
      const open = current.current;
      if (open && relevant.includes(workspace + "/" + open.path))
        followOnChange();
    })
      .then((unwatch) => {
        if (disposed) unwatch();
        else stop = unwatch;
      })
      .catch((failure) => setError(String(failure)));
    return () => {
      disposed = true;
      window.removeEventListener("focus", reconcileOnFocus);
      stop?.();
    };
  }, [workspace, refreshOnChange, followOnChange]);

  function edit(source: string) {
    noteForegroundInput();
    const open = current.current;
    if (!open || open.source === source) return;
    updateDocument((open) => (open ? { ...open, source } : open));
    autosave();
  }

  function selectCard(cardIndex: number, source: string) {
    setIndex(cardIndex);
    const card = cards(source)[cardIndex];
    updateDraft(
      card
        ? {
            source,
            card,
            front: card.front.value,
            back: card.back.value,
            replacements: ++replacements.current,
          }
        : null,
    );
  }

  function replaceFace(field: Side, value: string) {
    const previous = latestDraft.current;
    if (!previous) return;
    updateDraft({ ...previous, replacements: ++replacements.current });
    editCard(field, value);
  }

  function editCard(field: Side, value: string) {
    const previous = latestDraft.current;
    if (!current.current || !previous) return;
    const next = { ...previous, [field]: value };
    let source = previous.source;
    const sides: Side[] = ["front", "back"];
    for (const side of sides.sort(
      (a, b) => previous.card[b].from - previous.card[a].from,
    )) {
      source = replaceField(source, previous.card[side], next[side]);
    }
    updateDraft(next);
    edit(source);
  }

  function useDiskVersion() {
    const open = current.current;
    if (!open) return;
    updateDocument(
      (document) => document && { ...document, source: document.saved },
    );
    setConflict(false);
    void chooseDeck(open.path, selected?.id, "preferred");
  }

  async function keepMyVersion() {
    const open = current.current;
    if (!open) return;
    const token = navigation.current;
    const disk = await request(
      {
        action: "load",
        workspace: open.session.root,
        path: open.path,
        generation: reconciliation.current,
      },
      documentSchema,
    );
    if (
      token !== navigation.current ||
      current.current?.path !== open.path ||
      current.current.session.root !== open.session.root ||
      current.current.session.generation !== open.session.generation ||
      current.current.hash !== open.hash
    )
      return;
    updateDocument((document) =>
      document && document.path === open.path
        ? { ...document, hash: disk.hash }
        : document,
    );
    await persist();
  }

  async function generate(paths: string[]) {
    const root = workspace;
    const workspaceToken = workspaceNavigation.current;
    const token = ++generationRequest.current;
    const active = () =>
      token === generationRequest.current &&
      workspaceToken === workspaceNavigation.current &&
      root === workspaceRoot.current;
    await flush();
    if (!active()) return;
    const assets = (await loadMathJax()).identity;
    if (!active()) return;
    setTask("Generating");
    setBuildResult("Ready");
    setError("");
    const logs: string[] = [];
    const failures: string[] = [];
    for (const [position, path] of paths.entries()) {
      if (!active()) return;
      setProgress(
        paths.length === 1
          ? "Updating the Anki package…"
          : `Updating Anki package ${position + 1} of ${paths.length}…`,
      );
      try {
        const result = await request(
          { action: "generate", workspace: root, path, assets },
          generatedSchema,
        );
        if (!active()) return;
        logs.push(deckName(path) + "\n" + result.log);
      } catch (failure) {
        if (!active()) return;
        failures.push(deckName(path) + ": " + String(failure));
        if (path === current.current?.path) setBuildResult("Failed");
      }
    }
    if (!active()) return;
    setLog([...logs, ...failures].join("\n\n"));
    if (failures.length) setError(failures.join("\n\n"));
    setProgress("");
    setTask("Idle");
    await refresh();
    if (!active()) return;
    await followDisk();
  }

  async function generateAll() {
    const root = workspace;
    const workspaceToken = workspaceNavigation.current;
    const token = ++generationRequest.current;
    const active = () =>
      token === generationRequest.current &&
      workspaceToken === workspaceNavigation.current &&
      root === workspaceRoot.current;
    await flush();
    if (!active()) return;
    const assets = (await loadMathJax()).identity;
    if (!active()) return;
    try {
      const result = await request(
        { action: "review", workspace: root, assets },
        reviewSchema,
      );
      if (active()) await generate(result.decks.map((deck) => deck.path));
    } catch (failure) {
      if (active()) setError(String(failure));
    }
  }

  async function openReview(scope: string | null) {
    const root = workspace;
    const workspaceToken = workspaceNavigation.current;
    const token = ++reviewRequest.current;
    const active = () =>
      token === reviewRequest.current &&
      workspaceToken === workspaceNavigation.current &&
      root === workspaceRoot.current;
    setReview({ scope, decks: null });
    try {
      await flush();
      if (!active()) return;
      const assets = (await loadMathJax()).identity;
      if (!active()) return;
      const result = await request(
        { action: "review", workspace: root, assets },
        reviewSchema,
      );
      if (!active()) return;
      setReview((open) =>
        open && open.scope === scope
          ? {
              scope,
              decks: result.decks.filter(
                (deck) => scope === null || deck.path === scope,
              ),
            }
          : open,
      );
    } catch (failure) {
      if (!active()) return;
      setReview(null);
      setError(String(failure));
    }
  }

  function addCard() {
    if (!document) return;
    const source = document.source + "\n\n" + newCard(crypto.randomUUID());
    selectCard(ranges.length, source);
    edit(source);
  }

  function deleteCard() {
    if (!document || !selected) return;
    modals.openConfirmModal({
      title: "Delete card",
      children: <Text>Delete this card from the deck?</Text>,
      labels: { confirm: "Delete", cancel: "Cancel" },
      confirmProps: { color: "red" },
      onConfirm: () => {
        const source = removeCard(document.source, selected);
        selectCard(Math.max(0, index - 1), source);
        edit(source);
      },
    });
  }

  async function loadDeck(path: string) {
    const open = current.current;
    if (open?.path === path) return open;
    return request(
      { action: "load", workspace, path, generation: reconciliation.current },
      documentSchema,
    );
  }

  async function organize(
    changes: Change[],
    originals: Record<string, string | null> | null,
    label: string,
    focus?: string,
  ) {
    const root = workspace;
    const workspaceToken = workspaceNavigation.current;
    const navigationToken = navigation.current;
    const active = () =>
      workspaceToken === workspaceNavigation.current &&
      root === workspaceRoot.current;
    const ownsSelection = () =>
      active() && navigationToken === navigation.current;
    if (!active()) return;
    const open = current.current?.path;
    const touched = changes.some((change) => change.path === open);
    setTask("Organizing");
    setError("");
    try {
      const result = await request(
        { action: "organize", workspace: root, changes },
        organizedSchema,
      );
      if (!active()) return;
      await refresh(root);
      if (!active()) return;
      const removed = changes
        .filter((change) => change.source === null)
        .map((change) => change.path);
      const next = focus ?? (touched ? open : undefined);
      if (ownsSelection()) {
        if (next && !removed.includes(next))
          await chooseDeck(next, selected?.id, "preferred");
        else if (touched) {
          navigation.current++;
          updateDocument(() => null);
          updateDraft(null);
          setSelection([]);
          setTask("Idle");
        }
      }
      if (!active()) return;
      setNotice({
        label,
        undo:
          originals &&
          result.changed.map((deck) => ({
            path: deck.path,
            source: originals[deck.path],
            expected: deck.hash,
          })),
      });
      announce(label);
    } catch (failure) {
      if (active()) throw failure;
    } finally {
      if (ownsSelection()) setTask("Idle");
    }
  }

  async function moveCards(
    path: string,
    ids: string[],
    target: string,
    before?: string,
  ) {
    await flush();
    const origin = await loadDeck(path);
    if (path === target) {
      const order = cards(origin.source).map((card) => card.id);
      const remaining = order.filter((id) => !ids.includes(id));
      remaining.splice(
        before ? remaining.indexOf(before) : remaining.length,
        0,
        ...order.filter((id) => ids.includes(id)),
      );
      await organize(
        [
          {
            path,
            source: reorderCards(origin.source, remaining),
            expected: origin.hash,
          },
        ],
        { [path]: origin.source },
        "Card order saved.",
      );
      return;
    }
    const receiver = await loadDeck(target);
    const result = transferCards(origin.source, receiver.source, ids, before, {
      source: path,
      destination: target,
    });
    await organize(
      [
        { path: target, source: result.destination, expected: receiver.hash },
        { path, source: result.source, expected: origin.hash },
      ],
      { [path]: origin.source, [target]: receiver.source },
      (ids.length === 1 ? "Card" : ids.length + " cards") +
        " moved to " +
        deckName(target) +
        ".",
    );
  }

  async function mergeDecks(path: string, target: string) {
    await flush();
    const origin = await loadDeck(path);
    const receiver = await loadDeck(target);
    const ids = cards(origin.source).map((card) => card.id);
    await organize(
      [
        {
          path: target,
          source: ids.length
            ? transferCards(origin.source, receiver.source, ids, undefined, {
                source: path,
                destination: target,
              }).destination
            : receiver.source,
          expected: receiver.hash,
        },
        { path, source: null, expected: origin.hash },
      ],
      { [path]: origin.source, [target]: receiver.source },
      deckName(path) + " merged into " + deckName(target) + ".",
      current.current?.path === path ? target : undefined,
    );
  }

  function createDeck(folder?: string) {
    const id = modals.open({
      title: "New deck",
      children: (
        <NewDeckForm
          folder={
            folder ?? document?.path.split("/").slice(0, -1).join("/") ?? ""
          }
          submit={(path) => {
            modals.close(id);
            guard(() =>
              organize(
                [
                  {
                    path,
                    source: "---\ntitle: " + deckTitle(path) + "\n---\n\n",
                    expected: null,
                  },
                ],
                { [path]: null },
                deckName(path) + " created.",
                path,
              ),
            );
          }}
        />
      ),
    });
  }

  function renameDeck(path: string) {
    const id = modals.open({
      title: "Rename deck",
      children: (
        <DeckNameForm
          name={deckName(path)}
          taken={(name) =>
            decks.some(
              (deck) =>
                deck.path ===
                [...path.split("/").slice(0, -1), name + ".md"].join("/"),
            )
          }
          submit={(name) => {
            modals.close(id);
            const next = [...path.split("/").slice(0, -1), name + ".md"].join(
              "/",
            );
            if (next === path) return;
            guard(async () => {
              const origin = await loadDeck(path);
              const header =
                /^---\n[\s\S]*?\n---\n/.exec(origin.source)?.[0] ?? "";
              const source =
                header.replace(
                  "title: " + deckTitle(path) + "\n",
                  "title: " + deckTitle(next) + "\n",
                ) + origin.source.slice(header.length);
              await organize(
                [
                  { path: next, source, expected: null },
                  { path, source: null, expected: origin.hash },
                ],
                { [path]: origin.source, [next]: null },
                deckName(path) + " renamed to " + name + ".",
                current.current?.path === path ? next : undefined,
              );
            });
          }}
        />
      ),
    });
  }

  function deleteDeck(path: string) {
    modals.openConfirmModal({
      title: "Delete deck",
      children: (
        <Text>
          Send {deckName(path)} to the trash and remove its generated Anki
          package?
        </Text>
      ),
      labels: { confirm: "Delete deck", cancel: "Cancel" },
      confirmProps: { color: "red" },
      onConfirm: () =>
        guard(async () => {
          const origin = await loadDeck(path);
          await organize(
            [{ path, source: null, expected: origin.hash }],
            { [path]: origin.source },
            deckName(path) + " sent to the trash.",
          );
        }),
    });
  }

  const chooseRowRef = useRef(chooseRow);
  chooseRowRef.current = chooseRow;
  const chooseCard = useCallback(
    (id: string, event: MouseEvent) => chooseRowRef.current(id, event),
    [],
  );
  const selectedGroup = useMemo(
    () => ranges.map((card) => card.id).filter((id) => selection.includes(id)),
    [ranges, selection],
  );
  function chooseRow(id: string, event: MouseEvent) {
    if (!document) return;
    if (event.shiftKey && anchor.current) {
      const order = ranges.map((card) => card.id);
      const [a, b] = [order.indexOf(anchor.current), order.indexOf(id)].sort(
        (x, y) => x - y,
      );
      setSelection([...new Set([...selection, ...order.slice(a, b + 1)])]);
      return;
    }
    anchor.current = id;
    if (event.ctrlKey || event.metaKey) {
      setSelection(
        selection.includes(id)
          ? selection.filter((value) => value !== id)
          : [...selection, id],
      );
      return;
    }
    setSelection([id]);
    selectCard(
      ranges.findIndex((card) => card.id === id),
      document.source,
    );
  }

  async function drop(event: ElementEventPayloadMap["onDrop"]) {
    const location = event.location.current.dropTargets[0];
    if (!location) return;
    const data = dragSchema.parse(event.source.data);
    const target = targetSchema.parse(location.data);
    if (target.kind === "folder") return;
    if (data.kind === "deck") {
      if (target.kind !== "deck") return;
      modals.openConfirmModal({
        title: "Merge decks",
        children: (
          <Text>
            Move every card from {deckName(data.path)} into{" "}
            {deckName(target.path)}, then send {deckName(data.path)} to the
            trash?
          </Text>
        ),
        labels: { confirm: "Merge decks", cancel: "Cancel" },
        onConfirm: () => {
          mergeDecks(data.path, target.path).catch((failure) =>
            setError(String(failure)),
          );
        },
      });
      return;
    }
    if (target.kind === "deck") {
      await moveCards(data.path, data.ids, target.path);
      return;
    }
    const order = ranges
      .map((card) => card.id)
      .filter((id) => !data.ids.includes(id));
    const before =
      extractClosestEdge(location.data) === "bottom"
        ? order[order.indexOf(target.card) + 1]
        : target.card;
    await moveCards(data.path, data.ids, target.path, before);
  }

  const dropHandler = useRef(drop);
  useEffect(() => {
    dropHandler.current = drop;
  });
  useEffect(
    () =>
      combine(
        monitorForElements({
          onDrop: (event) => {
            dropHandler
              .current(event)
              .catch((failure) => setError(String(failure)));
          },
        }),
        autoScrollWindowForElements(),
        ...[deckViewport.current, cardViewport.current]
          .filter((element) => element !== null)
          .map((element) => autoScrollForElements({ element })),
      ),
    [document !== null],
  );

  const pendingDecks = decks.filter((deck) => {
    const result = packageRecords.get(deck.path);
    return result?.state === "ready" && result.status === "Unsynced";
  });
  const status =
    task === "Generating"
      ? progress
      : buildResult === "Failed"
        ? "Generation failed"
        : parsed.error
          ? "Not saved: the card structure is invalid"
          : conflict
            ? "Not saved: the deck changed on disk"
            : dirty
              ? "Saving…"
              : document?.status === null
                ? "Checking Anki package…"
                : document?.status === "Up to date"
                  ? "Anki package up to date"
                  : document?.status === "Empty"
                    ? "No cards to export"
                    : changes.length
                      ? changes.length +
                        (changes.length === 1 ? " change" : " changes") +
                        " not in the Anki package"
                      : (document?.reasons[0] ?? "");
  const tone =
    buildResult === "Failed" || parsed.error || conflict
      ? "failed"
      : task === "Generating" || dirty
        ? "working"
        : document?.status === "Up to date"
          ? "synced"
          : document?.status === "Empty"
            ? "empty"
            : "pending";
  const blocked = busy || mismatch || !!parsed.error;
  const canGenerate =
    document !== null &&
    document.status === "Unsynced" &&
    !dirty &&
    !blocked &&
    !conflict;
  const previewCache = useRef<{
    renderer: MathJaxRuntime | null;
    html: Map<string, string>;
  }>({ renderer: null, html: new Map() });
  const [previewVersion, setPreviewVersion] = useState(0);
  useEffect(() => {
    if (!mathjax) return;
    const cache = previewCache.current;
    if (cache.renderer !== mathjax) {
      cache.renderer = mathjax;
      cache.html = new Map();
    }
    const missing = [
      ...new Set(
        ranges.flatMap((range) => [
          range.front.value,
          range.back.value.split(/\n\s*\n/)[0],
        ]),
      ),
    ].filter((source) => !cache.html.has(source));
    if (!missing.length) return;
    let cancelled = false;
    async function renderPreviews(renderer: MathJaxRuntime) {
      let published = performance.now();
      for (const source of missing) {
        await backgroundTurn();
        if (cancelled) return;
        cache.html.set(source, previewHtml(renderer, source));
        if (performance.now() - published > 50) {
          setPreviewVersion((version) => version + 1);
          published = performance.now();
        }
      }
      if (!cancelled) setPreviewVersion((version) => version + 1);
    }
    void renderPreviews(mathjax).catch((failure) => {
      if (!cancelled) setError(String(failure));
    });
    return () => {
      cancelled = true;
    };
  }, [mathjax, ranges]);
  const previews = useMemo((): (CardPreview | null)[] => {
    const html = previewCache.current.html;
    return ranges.map((range) => {
      const front = html.get(range.front.value);
      const back = html.get(range.back.value.split(/\n\s*\n/)[0]);
      return front !== undefined && back !== undefined ? { front, back } : null;
    });
  }, [ranges, previewVersion, mathjax]);
  const statuses = useMemo(
    () =>
      new Map(
        [...packageRecords].flatMap(([path, result]) =>
          result.state === "ready" ? [[path, result.status] as const] : [],
        ),
      ),
    [packageRecords],
  );

  useHotkeys([["mod+S", () => guard(() => {})]], [], true);

  function openWorkspace() {
    if (workspaceForm.validate().hasErrors) return;
    const root = workspaceForm.getValues().workspace;
    setWorkspaceMenu(false);
    guard(() => chooseWorkspace(root));
  }

  function refreshWorkspace() {
    refresh().catch((failure) => setError(String(failure)));
  }

  async function compileDiagrams(root: string) {
    const job = diagramJob.current;
    job.next = root;
    if (job.running) return;
    job.running = true;
    try {
      while (job.next !== null) {
        const target = job.next;
        job.next = null;
        setDiagramStatus("Compiling diagrams");
        try {
          const result = await request(
            {
              action: "compile-diagrams",
              workspace: target,
              shown: [...shownDiagrams.current.values()],
            },
            diagramsCompiledSchema,
          );
          if (target === workspaceRoot.current)
            replaceCompiledDiagrams(result.diagrams);
          setDiagramStatus(
            result.failures.length
              ? `Diagrams that did not compile: ${[...new Set(result.failures.map((failure) => failure.path))].join(", ")}`
              : "Diagrams compiled",
          );
        } catch (failure) {
          setDiagramStatus("Diagram job failed");
          setError(String(failure));
        }
        diagramsCompiled.dispatchEvent(new Event("compiled"));
      }
    } finally {
      job.running = false;
    }
  }

  const scheduleDiagrams = useDebouncedCallback(
    (root: string) => void compileDiagrams(root),
    2000,
  );

  useEffect(() => {
    const add = (event: Event) => {
      const shown = (event as CustomEvent<ShownDiagram>).detail;
      shownDiagrams.current.set(
        JSON.stringify([shown.path, shown.source]),
        shown,
      );
    };
    diagramsPending.addEventListener("pending", add);
    return () => diagramsPending.removeEventListener("pending", add);
  }, []);

  async function rebuildCache() {
    try {
      await request(
        {
          action: "rebuild-cache",
          workspace,
          generation: reconciliation.current,
        },
        cacheRebuiltSchema,
      );
      setCacheEpoch((epoch) => epoch + 1);
      setNavigationCacheFailure(null);
      setPackageCacheIssue(null);
      await refresh();
    } catch (failure) {
      setError(String(failure));
    }
  }

  const commands: SpotlightActionGroupData[] = [
    {
      group: "Actions",
      actions: [
        ...(workspace
          ? [
              {
                id: "compile-diagrams",
                label: "Compile diagrams",
                onClick: () => void compileDiagrams(workspace),
              },
            ]
          : []),
        ...(document
          ? [
              {
                id: "add-card",
                label: "Add card",
                disabled: blocked,
                onClick: addCard,
              },
              {
                id: "generate",
                label: "Update this Anki package",
                disabled: !canGenerate,
                onClick: () => guard(() => generate([document.path])),
              },
            ]
          : []),
        ...(workspace
          ? [
              {
                id: "study",
                label: "Study",
                disabled: busy || studyPreparing,
                onClick: () => guard(startStudy, { allowInvalidDraft: true }),
              },
              {
                id: "statistics",
                label: "Statistics",
                onClick: () =>
                  void openStatistics().catch((failure) =>
                    setError(String(failure)),
                  ),
              },
              {
                id: "review",
                label: "Review changes not in Anki packages",
                onClick: () => void openReview(null),
              },
              {
                id: "problems",
                label: "Show problems",
                onClick: () => setProblemsOpen(true),
              },
              {
                id: "generate-all",
                label: "Update all Anki packages",
                disabled: busy,
                onClick: () => guard(generateAll),
              },
              {
                id: "new-deck",
                label: "New deck",
                disabled: busy,
                onClick: () => createDeck(),
              },
              {
                id: "refresh",
                label: "Refresh workspace",
                disabled: busy,
                onClick: refreshWorkspace,
              },
            ]
          : []),
      ],
    },
    {
      group: "Decks",
      actions: decks.map((deck) => ({
        id: "deck:" + deck.path,
        label: deckName(deck.path),
        description: deck.path.split("/").slice(0, -1).join(" / "),
        onClick: () => guard(() => chooseDeck(deck.path)),
      })),
    },
    {
      group: "Cards",
      actions: decks.flatMap((deck) => {
        const entries =
          deck.path === document?.path
            ? ranges.map((card) => ({
                id: card.id,
                label: card.label,
                front: card.front.value,
                back: card.back.value,
                tags: card.tags,
              }))
            : (searchIndex.get(deck.path) ?? []);
        return entries.map((range, cardIndex) => ({
          id: "card:" + deck.path + ":" + range.id,
          label: range.label,
          description: deckName(deck.path),
          keywords: [range.front, range.back, range.tags],
          onClick: () => {
            if (document?.path === deck.path) {
              setSelection([range.id]);
              selectCard(cardIndex, document.source);
            } else guard(() => chooseDeck(deck.path, range.id));
          },
        }));
      }),
    },
  ];

  function deckMenuItems(path: string) {
    const unsynced = statuses.get(path) === "Unsynced";
    return (
      <>
        <Menu.Item
          leftSection={<IconRefresh size={16} />}
          disabled={!unsynced || busy}
          onClick={() => guard(() => generate([path]))}
        >
          Update Anki package
        </Menu.Item>
        <Menu.Item
          leftSection={<IconListDetails size={16} />}
          disabled={!unsynced}
          onClick={() => void openReview(path)}
        >
          Review changes
        </Menu.Item>
        <Menu.Divider />
        <Menu.Item
          leftSection={<IconPencil size={16} />}
          disabled={busy}
          onClick={() => renameDeck(path)}
        >
          Rename deck…
        </Menu.Item>
        <Menu.Item
          color="red"
          leftSection={<IconTrash size={16} />}
          disabled={busy}
          onClick={() => deleteDeck(path)}
        >
          Delete deck…
        </Menu.Item>
      </>
    );
  }

  return (
    <div className={study && !studyEditing ? "app studying" : "app"}>
      {statisticsRecord && (
        <Suspense fallback={<Loader aria-label="Opening Statistics" />}>
          <Statistics
            record={statisticsRecord}
            onClose={() => setStatisticsRecord(null)}
          />
        </Suspense>
      )}
      {attachment && (
        <Suspense fallback={<Loader aria-label="Opening study stores" />}>
          <StudyStoreChoice
            workspace={workspace}
            stores={attachment.stores}
            onClose={() => {
              dismissedAttachment.current = workspace;
              setAttachment(null);
            }}
            onAttached={() => {
              dismissedAttachment.current = workspace;
              setAttachment(null);
              setAttachmentEpoch((epoch) => epoch + 1);
            }}
          />
        </Suspense>
      )}
      <aside className="sidebar">
        <Group justify="space-between" wrap="nowrap" className="sidebar-head">
          <Title order={1} className="app-title">
            Math Flashcards
          </Title>
          {busy && <Loader size={14} aria-label={task} />}
        </Group>
        <Popover
          opened={workspaceMenu}
          onChange={setWorkspaceMenu}
          trapFocus
          width={440}
          position="bottom-start"
          shadow="lg"
        >
          <Popover.Target>
            <UnstyledButton
              className="workspace-button"
              aria-label="Workspace"
              onClick={() => setWorkspaceMenu((value) => !value)}
            >
              <IconFolder size={16} stroke={1.75} />
              <span className="workspace-name">
                {workspace ? basename(workspace) : "Choose a workspace"}
              </span>
              <IconChevronDown size={14} />
            </UnstyledButton>
          </Popover.Target>
          <Popover.Dropdown>
            <Stack gap="sm">
              <Button
                disabled={!workspace || busy || studyPreparing}
                onClick={() => guard(startStudy, { allowInvalidDraft: true })}
              >
                Study
              </Button>
              <Button
                disabled={!workspace || busy}
                onClick={() =>
                  void openStatistics().catch((failure) =>
                    setError(String(failure)),
                  )
                }
              >
                Statistics
              </Button>
              <TextInput
                label="Workspace folder"
                placeholder="Folder containing your Markdown decks"
                key={workspaceForm.key("workspace")}
                {...workspaceForm.getInputProps("workspace")}
                onKeyDown={(event) => {
                  if (event.key === "Enter") openWorkspace();
                }}
              />
              <Group gap="xs" justify="flex-end">
                {isTauri() && (
                  <Button
                    variant="default"
                    leftSection={<IconFolderOpen size={16} />}
                    onClick={async () => {
                      const selectedFolder = await open({
                        directory: true,
                        multiple: false,
                        title: "Choose the deck workspace",
                      });
                      if (!selectedFolder) return;
                      setWorkspaceMenu(false);
                      guard(() => chooseWorkspace(selectedFolder));
                    }}
                  >
                    Browse
                  </Button>
                )}
                <Button
                  variant="default"
                  disabled={!workspace || busy}
                  onClick={refreshWorkspace}
                >
                  Refresh workspace
                </Button>
                <Button
                  disabled={busy && task !== "Loading"}
                  onClick={openWorkspace}
                >
                  Open workspace
                </Button>
              </Group>
            </Stack>
          </Popover.Dropdown>
        </Popover>
        <UnstyledButton
          className="command-button"
          onClick={() => spotlight.open()}
        >
          <IconSearch size={15} stroke={1.75} />
          <span>Search</span>
          <Kbd size="xs">Ctrl K</Kbd>
        </UnstyledButton>
        <div ref={deckViewport} className="deck-scroll">
          <Tree
            data={data}
            tree={tree}
            levelOffset={16}
            renderNode={({ node, expanded, hasChildren, elementProps }) => {
              const path = node.value.slice(1);
              const count = countsByPath.get(path);
              const check = packageRecords.get(path);
              const previous = previousPackage(check);
              const checkTitle =
                check?.state === "failed"
                  ? check.message +
                    (previous
                      ? " Previous package status: " + previous.status + "."
                      : "")
                  : previous
                    ? "Previous package status: " +
                      previous.status +
                      ". Checking current inputs."
                    : "Checking Anki package inputs.";
              return (
                <Menu position="bottom-start" shadow="md" width={220}>
                  <Menu.ContextMenu>
                    <TreeRow
                      {...elementProps}
                      path={path}
                      folder={hasChildren}
                      disabled={busy}
                      expand={() => tree.expand(node.value)}
                      data-active={document?.path === path || undefined}
                      data-package-state={
                        hasChildren ? undefined : (check?.state ?? "pending")
                      }
                      data-previous-package-status={
                        hasChildren || check?.state === "ready"
                          ? undefined
                          : previous?.status
                      }
                      onClick={(event) => {
                        elementProps.onClick?.(event);
                        if (!hasChildren && !busy)
                          guard(() => chooseDeck(path));
                      }}
                    >
                      {hasChildren ? (
                        <IconChevronRight
                          size={14}
                          className={"tree-chevron" + (expanded ? " open" : "")}
                        />
                      ) : (
                        <IconCards
                          size={15}
                          stroke={1.75}
                          className="tree-icon"
                        />
                      )}
                      <span className="tree-label">{node.label}</span>
                      {count && (
                        <StudyCounts path={path} counts={count.counts} />
                      )}
                      {!hasChildren && problemDecks.has(path) && (
                        <span
                          className="tree-dot problem"
                          title="The deck has problems"
                        />
                      )}
                      {!hasChildren && statuses.get(path) === "Unsynced" && (
                        <span
                          className="tree-dot"
                          title="The Anki package is out of date"
                        />
                      )}
                      {!hasChildren && check?.state !== "ready" && (
                        <span
                          className={
                            "tree-dot " +
                            (check?.state === "failed" ? "failed" : "pending")
                          }
                          title={checkTitle}
                          role="img"
                          aria-label={checkTitle}
                        />
                      )}
                    </TreeRow>
                  </Menu.ContextMenu>
                  <Menu.Dropdown>
                    <Menu.Item
                      leftSection={<IconCards size={16} />}
                      disabled={busy || !!study || studyPreparing}
                      onClick={() =>
                        guard(
                          () =>
                            startStudy({
                              kind: hasChildren ? "folder" : "deck",
                              path,
                            }),
                          { allowInvalidDraft: true },
                        )
                      }
                    >
                      Study
                    </Menu.Item>
                    {hasChildren ? (
                      <Menu.Item
                        leftSection={<IconPlus size={16} />}
                        disabled={busy}
                        onClick={() => createDeck(path)}
                      >
                        New deck in this folder…
                      </Menu.Item>
                    ) : (
                      deckMenuItems(path)
                    )}
                  </Menu.Dropdown>
                </Menu>
              );
            }}
          />
          {workspace &&
            decks.length === 0 &&
            coverage.state !== "discovering" && (
              <Text c="dimmed" size="sm" px="xs">
                This workspace has no Markdown decks.
              </Text>
            )}
        </div>
        <Stack gap={4}>
          {studyCounts && (
            <Stack gap={0} align="flex-end" px="xs">
              <Text size="xs" c="dimmed">
                <span className="count-new">New</span> ·{" "}
                <span className="count-learning">Learn</span> ·{" "}
                <span className="count-review">Due</span>
              </Text>
              <StudyCounts path="workspace" counts={studyCounts.counts} />
            </Stack>
          )}
          {workspace && (
            <Text size="xs" c="dimmed" px="xs" role="status" aria-label="Study">
              {studyStatus}
            </Text>
          )}
          {workspace && diagramStatus && (
            <Text
              size="xs"
              c="dimmed"
              px="xs"
              role="status"
              aria-label="Diagrams"
            >
              {diagramStatus}
            </Text>
          )}
          {workspace && (
            <Text
              size="xs"
              c="dimmed"
              px="xs"
              className="workspace-progress"
              role="status"
            >
              {coverage.state === "complete" &&
              !derivedCacheError &&
              !searchPending &&
              !searchFailed &&
              problemCoverage === decks.length
                ? "Workspace checks complete"
                : coverage.state === "failed" ||
                    derivedCacheError ||
                    searchFailed
                  ? "Workspace checks need attention"
                  : coverage.state === "discovering"
                    ? "Refreshing workspace membership…"
                    : `Checking ${coverage.checked} of ${coverage.total} decks…`}
            </Text>
          )}
          {coverage.error && (
            <Text size="xs" c="red" px="xs">
              {coverage.error}
              <Button variant="subtle" size="xs" onClick={refreshWorkspace}>
                Retry checks
              </Button>
            </Text>
          )}
          {derivedCacheError && (
            <Text size="xs" c="red" px="xs">
              {derivedCacheError}
              <Button
                variant="subtle"
                size="xs"
                onClick={() =>
                  derivedCacheFailure ? void rebuildCache() : refreshWorkspace()
                }
              >
                {derivedCacheFailure ? "Rebuild cached data" : "Retry checks"}
              </Button>
            </Text>
          )}
          {workspace && (
            <Button
              variant="subtle"
              color={problems?.length ? "red" : "gray"}
              justify="space-between"
              aria-label="Show problems"
              styles={{ label: { flex: 1 } }}
              leftSection={<IconAlertTriangle size={16} />}
              rightSection={
                problems?.length ? (
                  <Badge size="sm" variant="filled" color="red">
                    {problems.length}
                  </Badge>
                ) : null
              }
              onClick={() => setProblemsOpen(true)}
            >
              Problems
              {coverage.state === "discovering"
                ? " (refreshing)"
                : problemCoverage < decks.length &&
                  ` (${problemCoverage}/${decks.length} checked)`}
            </Button>
          )}
          {workspace && decks.length > 0 && (
            <Button
              variant="light"
              justify="space-between"
              aria-label="Review and update Anki packages"
              rightSection={
                pendingDecks.length > 0 &&
                decks.every(
                  (deck) => packageRecords.get(deck.path)?.state === "ready",
                ) ? (
                  <Badge size="sm" variant="filled" color="orange">
                    {pendingDecks.length}
                  </Badge>
                ) : null
              }
              onClick={() => void openReview(null)}
            >
              Update Anki packages
            </Button>
          )}
          <Button
            variant="subtle"
            color="gray"
            justify="flex-start"
            leftSection={<IconPlus size={16} />}
            disabled={!workspace || busy}
            onClick={() => createDeck()}
          >
            New deck
          </Button>
        </Stack>
      </aside>
      <div className="content">
        {restartRequired && (
          <Alert className="banner" color="blue" title="Renderer update ready">
            Restart the app to use the updated renderer assets.
          </Alert>
        )}
        {error && (
          <Alert
            className="banner"
            color="red"
            title="Action failed"
            withCloseButton
            closeButtonLabel="Dismiss error"
            onClose={() => setError("")}
          >
            <Text
              size="sm"
              style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}
            >
              {error}
            </Text>
          </Alert>
        )}
        {conflict && (
          <Alert
            className="banner"
            color="orange"
            title="The deck changed on disk while you edited it"
          >
            <Text size="sm">
              Another program changed this deck file, so your latest edits are
              not saved yet.
            </Text>
            <Group gap="xs" mt="sm">
              <Button size="xs" variant="default" onClick={useDiskVersion}>
                Use the disk version
              </Button>
              <Button
                size="xs"
                color="orange"
                onClick={() =>
                  keepMyVersion().catch((failure) => setError(String(failure)))
                }
              >
                Keep my version
              </Button>
            </Group>
          </Alert>
        )}
        {studyError && (
          <Alert color="red" title={studyStatus}>
            {studyError.split("\n").map((line) => (
              <Text key={line} size="sm">
                {line}
              </Text>
            ))}
          </Alert>
        )}
        {study && studyEditing && (
          <Group justify="flex-end">
            <Button
              onClick={() => guard(resumeStudy, { allowInvalidDraft: true })}
            >
              Return to Study
            </Button>
          </Group>
        )}
        {studyOpening ? (
          <Stack className="empty-state" align="center" justify="center">
            <Loader />
            <Text>Opening Study</Text>
          </Stack>
        ) : study && !studyEditing ? (
          <Suspense
            fallback={
              <Stack className="empty-state" align="center" justify="center">
                <Loader />
                <Text>Opening Study</Text>
              </Stack>
            }
          >
            <StudyScreen
              workspace={workspace}
              session={study.session}
              next={study.next}
              record={study.record}
              mathjax={mathjax}
              undoReason={study.undoReason}
              stopped={study.stopped}
              onStopped={(message) => stopStudy(message, true)}
              onRecordFailed={setError}
              onUndo={undoStudy}
              onEdit={editStudy}
              onSettings={refreshStudyQueue}
              onCopied={() => refreshStudyQueue("copy")}
              shortcuts={statisticsRecord === null}
              onNext={(next) =>
                void updateStudy(next).catch((failure) =>
                  setError(String(failure)),
                )
              }
              onClose={() =>
                void closeStudy().catch((failure) => setError(String(failure)))
              }
            />
          </Suspense>
        ) : !document ? (
          <Stack className="empty-state" align="center" justify="center">
            <IconCards size={40} stroke={1.25} className="empty-icon" />
            <Title order={2} fz={20}>
              Your decks, in one place
            </Title>
            <Text c="dimmed" ta="center" maw={360}>
              {workspace
                ? "Select a deck in the sidebar to edit its cards."
                : "Choose the folder containing your Markdown decks."}
            </Text>
            {!workspace && (
              <Button onClick={() => setWorkspaceMenu(true)}>
                Choose workspace
              </Button>
            )}
          </Stack>
        ) : (
          <div className="panes">
            <section className="card-column">
              <header className="column-head">
                <Group justify="space-between" wrap="nowrap" align="start">
                  <Box miw={0}>
                    <Title order={2} fz={20} className="deck-title">
                      {deckName(document.path)}
                    </Title>
                    <Text size="sm" c="dimmed" truncate>
                      {[
                        ...document.path.split("/").slice(0, -1),
                        ranges.length === 1
                          ? "1 card"
                          : ranges.length + " cards",
                      ].join(" · ")}
                    </Text>
                  </Box>
                  <Tooltip label="Add card" openDelay={400}>
                    <ActionIcon
                      variant="subtle"
                      size="lg"
                      aria-label="Add card"
                      onClick={addCard}
                      disabled={blocked}
                    >
                      <IconPlus size={18} />
                    </ActionIcon>
                  </Tooltip>
                </Group>
                <TextInput
                  mt="sm"
                  variant="filled"
                  aria-label="Find a card"
                  placeholder="Find a card"
                  leftSection={<IconSearch size={15} />}
                  value={cardFilter}
                  onChange={(event) => setCardFilter(event.currentTarget.value)}
                />
              </header>
              <div ref={cardViewport} className="card-scroll">
                {ranges.map(
                  (range, cardIndex) =>
                    (range.label + "\n" + range.back.value)
                      .toLowerCase()
                      .includes(cardFilter.toLowerCase()) && (
                      <CardRow
                        key={range.id}
                        id={range.id}
                        path={document.path}
                        label={range.label}
                        preview={previews?.[cardIndex] ?? null}
                        change={changed.get(range.id) ?? null}
                        problem={problemCards.has(range.id)}
                        active={index === cardIndex}
                        selected={selection.includes(range.id)}
                        group={selectedGroup}
                        disabled={busy || !!parsed.error || conflict}
                        choose={chooseCard}
                      />
                    ),
                )}
              </div>
              <Text className="column-foot" size="sm" c="dimmed">
                Drag cards to reorder them, or onto a deck to move them.
                Ctrl-click or Shift-click selects several.
              </Text>
            </section>
            <main className="editor-column">
              <header className="toolbar">
                <UnstyledButton
                  className="status"
                  title={document.reasons.join("\n") || document.package}
                  disabled={document.status !== "Unsynced" || busy}
                  onClick={() => void openReview(document.path)}
                >
                  <span className={"status-dot " + tone} aria-hidden />
                  <Text size="sm" fw={500} component="span">
                    {status}
                  </Text>
                </UnstyledButton>
                <Menu position="bottom-end" shadow="md" width={240}>
                  <Menu.Target>
                    <ActionIcon
                      variant="subtle"
                      color="gray"
                      size="lg"
                      aria-label="Deck actions"
                    >
                      <IconMenu2 size={18} />
                    </ActionIcon>
                  </Menu.Target>
                  <Menu.Dropdown>
                    {deckMenuItems(document.path)}
                    <Menu.Divider />
                    <Menu.Item
                      leftSection={<IconRefresh size={16} />}
                      disabled={busy}
                      onClick={() => guard(() => generateAll())}
                    >
                      Update all Anki packages
                    </Menu.Item>
                  </Menu.Dropdown>
                </Menu>
              </header>
              <div className="editor-scroll">
                <div className="card-stage">
                  {parsed.error && (
                    <Alert color="red" title="Invalid card">
                      {parsed.error}
                    </Alert>
                  )}
                  {mismatch && (
                    <Alert color="red" title="Card structure differs">
                      The editor and exporter found different card pairs.
                      Correct the deck file outside the app.
                    </Alert>
                  )}
                  {draft ? (
                    <>
                      <Group justify="space-between">
                        <Text size="sm" c="dimmed">
                          {parsed.error
                            ? "Unsaved card"
                            : `Card ${index + 1} of ${ranges.length}`}
                        </Text>
                        <Button
                          color="red"
                          variant="subtle"
                          size="compact-sm"
                          leftSection={<IconTrash size={14} />}
                          onClick={deleteCard}
                          disabled={!selected || blocked}
                        >
                          Delete card
                        </Button>
                      </Group>
                      <Suspense fallback={<Text>Loading card editors…</Text>}>
                        {!!previewImages?.errors.length && (
                          <Alert color="red" title="Image preview unavailable">
                            {previewImages.errors.map((message) => (
                              <Text key={message} size="sm">
                                {message}
                              </Text>
                            ))}
                          </Alert>
                        )}
                        <div className="side-editors">
                          {(["front", "back"] as const).map((side) => (
                            <SideEditor
                              key={
                                document.path + ":" + draft.card.id + ":" + side
                              }
                              side={side}
                              workspace={document.session.root}
                              path={document.path}
                              value={draft[side]}
                              replacements={draft.replacements}
                              mathjax={mathjax}
                              editable={!busy}
                              media={previewImages?.media}
                              references={previewImages?.references}
                              mediaScope="workspace"
                              mediaRevision={
                                document.hash + ":" + reconciliation.current
                              }
                              onChange={(value) => editCard(side, value)}
                              onNewDiagram={() => {
                                const active = latestDraft.current;
                                if (!active || !current.current) return;
                                setDiagramSession({
                                  root: current.current.session.root,
                                  generation:
                                    current.current.session.generation,
                                  navigationToken: navigation.current,
                                  path: current.current.path,
                                  cardId: active.card.id,
                                  side,
                                  source: active[side],
                                  target: null,
                                });
                              }}
                              onEditDiagram={(target) => {
                                const active = latestDraft.current;
                                if (!active || !current.current) return;
                                setDiagramSession({
                                  root: current.current.session.root,
                                  generation:
                                    current.current.session.generation,
                                  navigationToken: navigation.current,
                                  path: current.current.path,
                                  cardId: active.card.id,
                                  side,
                                  source: active[side],
                                  target,
                                });
                              }}
                            />
                          ))}
                        </div>
                      </Suspense>
                      <TagsInput
                        label="Tags"
                        placeholder="Add a tag"
                        value={(selected?.tags ?? draft.card.tags)
                          .split(",")
                          .map((tag) => tag.trim())
                          .filter(Boolean)}
                        onChange={(tags) => {
                          if (!selected) return;
                          const source = replaceTags(
                            document.source,
                            selected,
                            tags,
                          );
                          updateDraft({
                            ...draft,
                            source,
                            card: cards(source)[index],
                          });
                          edit(source);
                        }}
                        disabled={busy || !!parsed.error}
                      />
                      <TextInput
                        label="Sources"
                        description="Pandoc citations with Zotero citation keys"
                        placeholder="[@AEGS25, §3.7; @Nik80]"
                        value={selected?.cite ?? draft.card.cite}
                        onChange={(event) => {
                          if (!selected) return;
                          const source = replaceCite(
                            document.source,
                            selected,
                            event.currentTarget.value,
                          );
                          updateDraft({
                            ...draft,
                            source,
                            card: cards(source)[index],
                          });
                          edit(source);
                        }}
                        disabled={busy || !!parsed.error}
                      />
                    </>
                  ) : (
                    <Text c="dimmed" ta="center" py="xl">
                      Add a card to begin.
                    </Text>
                  )}
                  {log && (
                    <details className="generation-log">
                      <summary>Generation output</summary>
                      <pre>{log}</pre>
                    </details>
                  )}
                </div>
              </div>
            </main>
          </div>
        )}
      </div>
      {notice && (
        <div className="snackbar">
          <Text size="sm" role="status">
            {notice.label}
          </Text>
          {notice.undo && (
            <Button
              variant="subtle"
              color="indigo.2"
              size="compact-sm"
              leftSection={<IconArrowBackUp size={16} />}
              disabled={busy}
              onClick={() =>
                guard(() => organize(notice.undo!, null, "Undo complete."))
              }
            >
              Undo
            </Button>
          )}
          <CloseButton
            size="sm"
            variant="transparent"
            aria-label="Dismiss"
            className="snackbar-close"
            onClick={() => setNotice(null)}
          />
        </div>
      )}
      <ReviewChanges
        decks={review?.decks ?? null}
        mathjax={mathjax}
        opened={review !== null}
        busy={busy}
        close={() => {
          reviewRequest.current++;
          setReview(null);
        }}
        openCard={(path, id) => {
          setReview(null);
          guard(() => chooseDeck(path, id));
        }}
        update={(paths) => {
          setReview(null);
          guard(() => generate(paths));
        }}
      />
      <ProblemDrawer
        problems={problems}
        decks={decks.length}
        checked={problemCoverage}
        manifestReady={coverage.state !== "discovering"}
        mathjax={mathjax}
        opened={problemsOpen}
        close={() => setProblemsOpen(false)}
        open={(problem) => {
          setProblemsOpen(false);
          if (problem.path === current.current?.path && parsed.error) {
            void closeStudy().catch((failure) => setError(String(failure)));
            return;
          }
          guard(() => chooseDeck(problem.path, problem.card ?? undefined));
        }}
      />
      {diagramSession && (
        <Suspense fallback={<Text>Loading Quiver…</Text>}>
          <QuiverEditor
            initial={diagramSession.target}
            onClose={() => setDiagramSession(null)}
            onApply={(source) => {
              const active = latestDraft.current;
              const doc = current.current;
              if (
                !active ||
                !doc ||
                doc.session.root !== diagramSession.root ||
                doc.session.generation !== diagramSession.generation ||
                navigation.current !== diagramSession.navigationToken ||
                doc.path !== diagramSession.path ||
                active.card.id !== diagramSession.cardId ||
                active[diagramSession.side] !== diagramSession.source
              ) {
                setError(
                  "The card changed while Quiver was open. Reopen its current diagram.",
                );
                setDiagramSession(null);
                return;
              }
              try {
                replaceFace(
                  diagramSession.side,
                  replaceDiagram(
                    diagramSession.source,
                    diagramSession.target,
                    source,
                  ),
                );
                setDiagramSession(null);
              } catch (failure) {
                setError(String(failure));
              }
            }}
          />
        </Suspense>
      )}
      <Spotlight
        actions={commands}
        limit={40}
        highlightQuery
        nothingFound={
          searchFailed
            ? "Some decks could not be searched. See Problems."
            : searchPending
              ? "Search is incomplete while workspace cards load."
              : "Nothing found"
        }
        shortcut="mod + K"
        tagsToIgnore={[]}
        triggerOnContentEditable
        searchProps={{
          leftSection: <IconSearch size={18} />,
          placeholder: "Search decks, cards, and commands",
          rightSectionWidth: searchPending || searchFailed ? 170 : undefined,
          rightSection:
            searchPending || searchFailed ? (
              <Text size="xs" c="dimmed" role="status">
                {searchFailed
                  ? "Some decks unavailable"
                  : "Loading workspace cards…"}
              </Text>
            ) : undefined,
        }}
      />
    </div>
  );
}
