import { useCallback, useEffect, useRef, useState } from "react";
import { z } from "zod";
import { parseDocument } from "yaml";
import { decodeString } from "micromark-util-decode-string";
import { basename } from "pathe";
import { cards, deckParser } from "./cards";
import {
  request,
  studyOpenSchema,
  studyViewStartedSchema,
  syncResultSchema,
  manifestSchema,
  sourcesSchema,
  type StudyOpen,
  type StudyDeck,
  studyDoneSchema,
  type SourceResult,
  type SyncResult,
  type Entry,
} from "./bridge";

const metadataSchema = z.object({
  title: z.string().optional(),
  tags: z.union([z.string(), z.array(z.string())]).default([]),
});

export function nativeDeck(
  source: Pick<
    Extract<SourceResult, { state: "ready" }>,
    "source" | "path" | "revision"
  >,
): StudyDeck {
  const tree = deckParser.parse(source.source);
  let title = basename(source.path, ".md");
  const tags: string[] = [];
  const references = new Map<string, string>();
  const images: { from: number; url: string | null; label: string }[] = [];
  const label = (value: string) =>
    decodeString(value).trim().replace(/\s+/g, " ").toUpperCase();
  const url = (value: string) =>
    decodeString(value.startsWith("<") ? value.slice(1, -1) : value);
  tree.iterate({
    enter(ref) {
      const node = ref.node;
      if (node.name === "YAMLFrontmatter") {
        const body = node.getChild("CodeText");
        if (!body) return;
        const parsed = parseDocument(source.source.slice(body.from, body.to));
        if (parsed.errors.length) throw parsed.errors[0];
        const metadata = metadataSchema.parse(parsed.toJS());
        if (metadata.title !== undefined) title = metadata.title;
        tags.push(
          ...(typeof metadata.tags === "string"
            ? metadata.tags.split(/\s+/).filter(Boolean)
            : metadata.tags),
        );
      }
      if (node.name === "LinkReference") {
        const name = node.getChild("LinkLabel");
        const target = node.getChild("URL");
        if (name && target)
          references.set(
            label(source.source.slice(name.from + 1, name.to - 1)),
            url(source.source.slice(target.from, target.to)),
          );
      }
      if (node.name === "Image") {
        const target = node.getChild("URL");
        const reference = node.getChild("LinkLabel");
        const marks = node.getChildren("LinkMark");
        const name =
          reference && reference.to > reference.from + 2
            ? source.source.slice(reference.from + 1, reference.to - 1)
            : source.source.slice(marks[0].to, marks[1].from);
        images.push({
          from: node.from,
          url: target ? url(source.source.slice(target.from, target.to)) : null,
          label: label(name),
        });
      }
    },
  });
  return {
    path: source.path,
    source_hash: source.revision,
    title,
    tags,
    cards: cards(source.source).map((card) => {
      const cardImages = images.filter(
        (image) =>
          (image.from >= card.front.contentFrom &&
            image.from < card.front.contentTo) ||
          (image.from >= card.back.contentFrom &&
            image.from < card.back.contentTo),
      );
      const resolvedReferences: Record<string, string> = {};
      const media = cardImages.map((image) => {
        if (image.url !== null) return image.url;
        const resolved = references.get(image.label);
        if (resolved === undefined)
          throw new Error(`Unresolved image reference: ${image.label}`);
        resolvedReferences[image.label] = resolved;
        return resolved;
      });
      return {
        id: card.id,
        front: card.front.value,
        back: card.back.value,
        tags: card.tags.split(/\s+/).filter(Boolean),
        media: [...new Set(media)],
        references: resolvedReferences,
      };
    }),
  };
}

type FailedDeck = SyncResult["failed"][number];
type Rejection = FailedDeck | SyncResult["duplicates"][number];
type StudyBatch = { decks: StudyDeck[]; failed: FailedDeck[] };

function nativeDecks(sources: SourceResult[]): StudyBatch {
  const decks: StudyDeck[] = [];
  const failed: FailedDeck[] = [];
  for (const source of sources) {
    if (source.state === "failed") {
      failed.push({ path: source.path, message: source.message });
      continue;
    }
    try {
      decks.push(nativeDeck(source));
    } catch (failure) {
      failed.push({ path: source.path, message: String(failure) });
    }
  }
  return { decks, failed };
}

export async function recordReveal(
  workspace: string,
  presentation: number,
  reveal_ms: number,
) {
  await request(
    { action: "study-reveal", workspace, presentation, reveal_ms },
    studyDoneSchema,
  );
}

export async function endPresentation(
  workspace: string,
  presentation: number,
  reveal_ms: number | null,
  unfocused_ms: number,
) {
  await request(
    {
      action: "study-presentation-end",
      workspace,
      presentation,
      reveal_ms,
      unfocused_ms,
    },
    studyDoneSchema,
  );
}

function* groups<Item>(items: Item[]) {
  for (let offset = 0; offset < Math.max(items.length, 1); offset += 8)
    yield items.slice(offset, offset + 8);
}

async function synchronize(
  workspace: string,
  assets: string,
  paths: string[],
  batches: Iterable<StudyBatch> | AsyncIterable<StudyBatch>,
  committed: (result: SyncResult) => Promise<void> = async () => {},
  cancelled: () => boolean = () => false,
) {
  const rejections: Rejection[] = [];
  const changed = new Set<string>();
  let pending = paths;
  for await (const { decks, failed } of batches) {
    if (cancelled()) break;
    const result = await request(
      { action: "study-sync", workspace, assets, paths, decks },
      syncResultSchema,
    );
    rejections.push(...failed, ...result.failed, ...result.duplicates);
    for (const identity of result.changed_cards) changed.add(identity);
    pending = result.pending;
    await committed(result);
  }
  const blocked = new Set(rejections.map((rejection) => rejection.path));
  return {
    changed: [...changed],
    pending,
    unexpected: pending.filter((path) => !blocked.has(path)),
    involved: new Set(
      rejections.flatMap((rejection) =>
        "paths" in rejection ? rejection.paths : [rejection.path],
      ),
    ),
    issues: rejections.map((rejection) =>
      "paths" in rejection
        ? `Duplicate card ${rejection.card_id}: ${rejection.paths.join(", ")}`
        : `${rejection.path}: ${rejection.message}`,
    ),
  };
}

async function* savedBatches(
  workspace: string,
  generation: number,
  paths: string[],
) {
  for (const group of groups(paths))
    yield nativeDecks(
      group.length
        ? (
            await request(
              { action: "saved-sources", workspace, generation, paths: group },
              sourcesSchema,
            )
          ).results
        : [],
    );
}

function* sourceBatches(sources: SourceResult[]) {
  const { decks, failed } = nativeDecks(sources);
  let unreported = failed;
  for (const group of groups(decks)) {
    yield { decks: group, failed: unreported };
    unreported = [];
  }
}

export async function syncSavedStudy(
  workspace: string,
  assets: string,
  generation: number,
) {
  const manifest = await request(
    { action: "manifest", workspace, generation },
    manifestSchema,
  );
  const paths = manifest.entries.map((entry) => entry.path);
  const result = await synchronize(
    workspace,
    assets,
    paths,
    savedBatches(workspace, generation, paths),
  );
  if (result.unexpected.length)
    throw new Error(
      "The workspace changed while preparing Study. Start Study again to load the saved cards.",
    );
  return result.changed;
}

function sourceKey(result: SourceResult | undefined) {
  if (result === undefined) return undefined;
  return result.state === "ready" ? result.revision : result.message;
}

function preparingText(applied: number, total: number) {
  return `Preparing study cards (${applied} of ${total} decks)`;
}

export function useStudySync(
  workspace: string,
  entries: Entry[],
  sources: Map<string, SourceResult>,
  reading: boolean,
  assets: string,
  onUnattached: (opened: Extract<StudyOpen, { state: "Unattached" }>) => void,
  attachmentEpoch: number,
  onChanged: (cards: string[]) => Promise<void>,
) {
  const [status, setStatus] = useState("");
  const [preparing, setPreparing] = useState(true);
  const [error, setError] = useState("");
  const inputs = useRef({ entries, sources });
  inputs.current = { entries, sources };
  const applied = useRef(new Map<string, string>());
  const content = JSON.stringify([
    entries.map((entry) => entry.path),
    [...sources].map(([path, result]) => [path, sourceKey(result)]),
  ]);
  useEffect(() => {
    if (!workspace || !assets) return;
    let cancelled = false;
    const started = inputs.current;
    setPreparing(true);
    setStatus(
      preparingText(
        started.entries.filter(
          (entry) =>
            applied.current.get(entry.path) ===
            sourceKey(started.sources.get(entry.path)),
        ).length,
        started.entries.length,
      ),
    );
    setError("");
    async function prepare() {
      const opened = await request(
        { action: "study-open", workspace },
        studyOpenSchema,
      );
      if (cancelled) return;
      if (opened.state === "Unattached") {
        setStatus("Choose a study store");
        setPreparing(false);
        onUnattached(opened);
        return;
      }
      const { entries, sources } = inputs.current;
      const paths = entries.map((entry) => entry.path);
      const result = await synchronize(
        workspace,
        assets,
        paths,
        sourceBatches(
          paths.flatMap((path) => {
            const source = sources.get(path);
            if (source === undefined) return [];
            return [source];
          }),
        ),
        async ({ changed_cards, pending }) => {
          await onChanged(changed_cards);
          if (!cancelled)
            setStatus(
              preparingText(paths.length - pending.length, paths.length),
            );
        },
        () => cancelled,
      );
      if (cancelled) return;
      for (const path of paths) {
        const key = sourceKey(sources.get(path));
        if (key !== undefined && !result.involved.has(path))
          applied.current.set(path, key);
      }
      if (reading) return;
      if (result.issues.length) {
        setStatus("Study needs attention");
        setError(result.issues.join("\n"));
        setPreparing(false);
      } else if (result.pending.length === 0) {
        setStatus("Study cards ready");
        setPreparing(false);
      }
    }
    void prepare().catch((failure) => {
      if (cancelled) return;
      setStatus("Study preparation failed");
      setError(failure instanceof Error ? failure.message : String(failure));
      setPreparing(false);
    });
    return () => {
      cancelled = true;
    };
  }, [
    workspace,
    content,
    reading,
    assets,
    onUnattached,
    attachmentEpoch,
    onChanged,
  ]);
  return { status, preparing, error };
}

export function useEditorViews(
  workspace: string,
  deck: string | null,
  cardId: string | null,
  reportError: (message: string) => void,
  attachmentEpoch: number,
) {
  const opening = useRef<Promise<StudyOpen> | null>(null);
  const writing = useRef<Promise<void>>(Promise.resolve());
  const finish = useRef<(() => void) | null>(null);

  useEffect(() => {
    opening.current = workspace
      ? request({ action: "study-open", workspace }, studyOpenSchema)
      : null;
    void opening.current?.catch((failure) => reportError(String(failure)));
  }, [workspace, reportError, attachmentEpoch]);

  useEffect(() => {
    const ready = opening.current;
    if (!workspace || !deck || !cardId || !ready) return;
    const started = performance.now();
    let unfocused = 0;
    let away = document.hidden || !document.hasFocus() ? started : null;
    const focus = (event: Event) => {
      const now = Math.max(started, event.timeStamp);
      if (document.hidden || !document.hasFocus()) {
        away ??= now;
      } else if (away !== null) {
        unfocused += now - away;
        away = null;
      }
    };
    window.addEventListener("focus", focus);
    window.addEventListener("blur", focus);
    document.addEventListener("visibilitychange", focus);
    const view = Promise.allSettled([writing.current]).then(async () =>
      (await ready).state === "Unattached"
        ? null
        : (
            await request(
              {
                action: "study-view-start",
                workspace,
                deck,
                card_id: cardId,
              },
              studyViewStartedSchema,
            )
          ).view,
    );
    writing.current = view.then(() => undefined);
    void writing.current.catch((failure) => reportError(String(failure)));
    let ended = false;
    const end = () => {
      if (ended) return;
      ended = true;
      window.removeEventListener("focus", focus);
      window.removeEventListener("blur", focus);
      document.removeEventListener("visibilitychange", focus);
      const now = performance.now();
      if (away !== null) unfocused += now - away;
      const shown_ms = Math.round(now - started);
      const unfocused_ms = Math.round(unfocused);
      writing.current = view.then(async (id) => {
        if (id === null) return;
        await request(
          {
            action: "study-viewed",
            workspace,
            view: id,
            shown_ms,
            unfocused_ms,
          },
          studyDoneSchema,
        );
      });
      void writing.current.catch((failure) => reportError(String(failure)));
    };
    finish.current = end;
    return end;
  }, [workspace, deck, cardId, reportError, attachmentEpoch]);

  return useCallback(() => {
    finish.current?.();
    return writing.current;
  }, []);
}
