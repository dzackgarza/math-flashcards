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
  type SourceResult,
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

function nativeDecks(sources: SourceResult[]) {
  const decks: StudyDeck[] = [];
  const failed: { path: string; message: string }[] = [];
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
    z.strictObject({}),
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
    z.strictObject({}),
  );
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
  const rejected = new Set<string>();
  const changed = new Set<string>();
  for (let offset = 0; offset < Math.max(paths.length, 1); offset += 8) {
    const batch = paths.length
      ? await request(
          {
            action: "saved-sources",
            workspace,
            generation,
            paths: paths.slice(offset, offset + 8),
          },
          sourcesSchema,
        )
      : { results: [] };
    const { decks, failed } = nativeDecks(batch.results);
    for (const failure of failed) rejected.add(failure.path);
    const synced = await request(
      { action: "study-sync", workspace, assets, paths, decks },
      syncResultSchema,
    );
    for (const failure of synced.failed) rejected.add(failure.path);
    for (const identity of synced.changed_cards) changed.add(identity);
    for (const duplicate of synced.duplicates)
      for (const path of duplicate.paths) rejected.add(path);
    if (offset + 8 >= paths.length && synced.pending > rejected.size)
      throw new Error(
        "The workspace changed while preparing Study. Start Study again to load the saved cards.",
      );
  }
  return [...changed];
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
      const { decks, failed } = nativeDecks(
        paths.flatMap((path) => {
          const source = sources.get(path);
          if (source === undefined) return [];
          return [source];
        }),
      );
      const issues = failed.map((item) => `${item.path}: ${item.message}`);
      const rejected = new Set(failed.map((item) => item.path));
      let pending = paths.length;
      for (let offset = 0; offset < Math.max(decks.length, 1); offset += 8) {
        if (cancelled) return;
        const result = await request(
          {
            action: "study-sync",
            workspace,
            assets,
            decks: decks.slice(offset, offset + 8),
            paths,
          },
          syncResultSchema,
        );
        issues.push(
          ...result.failed.map((item) => `${item.path}: ${item.message}`),
          ...result.duplicates.map(
            (item) =>
              `Duplicate card ${item.card_id}: ${item.paths.join(", ")}`,
          ),
        );
        for (const item of result.failed) rejected.add(item.path);
        for (const item of result.duplicates)
          for (const path of item.paths) rejected.add(path);
        await onChanged(result.changed_cards);
        pending = result.pending;
        if (!cancelled)
          setStatus(preparingText(paths.length - pending, paths.length));
      }
      if (cancelled) return;
      for (const path of paths) {
        const key = sourceKey(sources.get(path));
        if (key !== undefined && !rejected.has(path))
          applied.current.set(path, key);
      }
      if (reading) return;
      if (issues.length) {
        setStatus("Study needs attention");
        setError(issues.join("\n"));
        setPreparing(false);
      } else if (pending === 0) {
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
          z.strictObject({}),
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
