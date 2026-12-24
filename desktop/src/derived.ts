import { useEffect, useMemo, useRef, useState } from "react";
import { backgroundTurn } from "./background";
import type { CheckErrorKind, Session } from "./bridge";

export interface SavedDeck {
  path: string;
  source: string;
  revision: string;
}

export interface CacheRequest {
  workspace: string;
  generation: number;
  producer: string;
}

export type CacheResult<Ready> =
  | (Ready & {
      state: "ready";
      path: string;
      revision: string;
      producer: string;
    })
  | { state: "pending" | "superseded" | "stored"; path: string }
  | { state: "failed"; path: string; kind: CheckErrorKind; message: string };

export interface CacheResponse<Ready> {
  session: Session;
  results: CacheResult<Ready>[];
}

export interface DerivedCache<Ready, Value> {
  name: string;
  producer: string;
  input: string;
  read(input: CacheRequest, decks: SavedDeck[]): Promise<CacheResponse<Ready>>;
  store(
    input: CacheRequest,
    entries: { deck: SavedDeck; value: Value }[],
  ): Promise<CacheResponse<Ready>>;
  accept(ready: Ready, deck: SavedDeck): Value | null;
  compute(deck: SavedDeck): Generator<void, Value>;
  cacheFailure: "retain" | "suspend";
  deckFailure: "record" | "report";
}

type Derived<Value> =
  { state: "ready"; value: Value } | { state: "failed"; message: string };

interface DerivedRecord<Value> {
  root: string;
  source: string;
  epoch: number;
  input: string;
  result: Derived<Value>;
}

export interface DerivedFailure {
  root: string;
  epoch: number;
  path: string | null;
  kind: CheckErrorKind;
  message: string;
}

export function useDerivedDecks<Ready, Value>(
  cache: DerivedCache<Ready, Value> | null,
  decks: SavedDeck[],
  root: string,
  generation: number,
  epoch: number,
): { results: Map<string, Derived<Value>>; failure: DerivedFailure | null } {
  const records = useRef(new Map<string, DerivedRecord<Value>>());
  const [version, publish] = useState(0);
  const [failure, setFailure] = useState<DerivedFailure | null>(null);
  const current = (deck: SavedDeck) => {
    const record = records.current.get(deck.path);
    return record?.root === root &&
      record.source === deck.source &&
      record.epoch === epoch &&
      record.input === cache?.input
      ? record.result
      : undefined;
  };
  useEffect(() => {
    if (!cache || !root) return;
    let cancelled = false;
    let cacheInUse = true;
    const input = { workspace: root, generation, producer: cache.producer };
    const paths = new Set(decks.map((deck) => deck.path));
    for (const [path, record] of records.current)
      if (record.root !== root || !paths.has(path))
        records.current.delete(path);
    setFailure((previous) =>
      cache.cacheFailure === "retain" &&
      previous?.root === root &&
      previous.epoch === epoch &&
      previous.kind === "CacheFailure"
        ? previous
        : null,
    );
    const record = (deck: SavedDeck, result: Derived<Value>) => {
      records.current.set(deck.path, {
        root,
        source: deck.source,
        epoch,
        input: cache.input,
        result,
      });
      publish((value) => value + 1);
    };
    const exchange = async (
      answer: Promise<CacheResponse<Ready>>,
      batch: SavedDeck[],
    ) => {
      const response = await answer;
      if (cancelled) return [];
      if (
        response.session.root !== root ||
        response.session.generation !== generation
      )
        throw new Error(
          `The ${cache.name} response belongs to another workspace session.`,
        );
      if (response.results.length !== batch.length)
        throw new Error(
          `The ${cache.name} response does not match its request.`,
        );
      return batch.map((deck) => {
        const result = response.results.find(({ path }) => path === deck.path);
        if (!result)
          throw new Error(
            `The ${cache.name} response is missing a requested deck.`,
          );
        if (result.state !== "ready") return { deck, result };
        const value =
          result.revision === deck.revision &&
          result.producer === cache.producer
            ? cache.accept(result, deck)
            : null;
        if (value === null)
          throw new Error(
            `The saved ${cache.name} data has a different input identity.`,
          );
        return { deck, result: { state: "ready" as const, value } };
      });
    };
    const computable = (
      deck: SavedDeck,
      failed: { kind: CheckErrorKind; message: string },
    ) => {
      const inCache = failed.kind === "CacheFailure";
      if (!inCache && cache.deckFailure === "record") {
        record(deck, { state: "failed", message: failed.message });
        return false;
      }
      setFailure({
        root,
        epoch,
        path: deck.path,
        kind: failed.kind,
        message: failed.message,
      });
      if (inCache && cache.cacheFailure === "suspend") cacheInUse = false;
      return inCache;
    };
    const compute = async (deck: SavedDeck): Promise<Derived<Value> | null> => {
      try {
        const steps = cache.compute(deck);
        while (true) {
          await backgroundTurn();
          if (cancelled) return null;
          const step = steps.next();
          if (step.done) return { state: "ready", value: step.value };
        }
      } catch (error) {
        if (cache.deckFailure === "report") throw error;
        return { state: "failed", message: String(error) };
      }
    };
    const run = async () => {
      const pending = decks.filter((deck) => !current(deck));
      for (let offset = 0; offset < pending.length; offset += 8) {
        const batch = pending.slice(offset, offset + 8);
        let missing = batch;
        if (cacheInUse) {
          missing = [];
          for (const { deck, result } of await exchange(
            cache.read(input, batch),
            batch,
          )) {
            if (result.state === "ready") record(deck, result);
            else if (
              result.state === "pending" ||
              (result.state === "failed" && computable(deck, result))
            )
              missing.push(deck);
          }
        }
        const entries: { deck: SavedDeck; value: Value }[] = [];
        for (const deck of missing) {
          const result = await compute(deck);
          if (cancelled || !result) return;
          if (result.state === "ready" && cacheInUse)
            entries.push({ deck, value: result.value });
          else record(deck, result);
        }
        if (entries.length) {
          const stored = await exchange(
            cache.store(input, entries),
            entries.map(({ deck }) => deck),
          );
          if (cancelled) return;
          stored.forEach(({ deck, result }, position) => {
            if (result.state === "superseded") return;
            if (result.state === "pending")
              throw new Error(
                `The ${cache.name} cache did not publish its result.`,
              );
            if (result.state === "failed" && !computable(deck, result)) return;
            record(deck, { state: "ready", value: entries[position].value });
          });
        }
        if (cancelled) return;
      }
    };
    run().catch((error) => {
      if (!cancelled)
        setFailure({
          root,
          epoch,
          path: null,
          kind: "BackendFailure",
          message: String(error),
        });
    });
    return () => {
      cancelled = true;
    };
  }, [cache, decks, root, generation, epoch]);
  const results = useMemo(
    () =>
      new Map(
        decks.flatMap((deck) => {
          const result = current(deck);
          return result ? [[deck.path, result] as const] : [];
        }),
      ),
    [version, cache, decks, root, epoch],
  );
  return { results, failure: failure?.root === root ? failure : null };
}
