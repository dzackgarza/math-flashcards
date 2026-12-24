import { useMemo } from "react";
import { cards } from "./cards";
import { request, searchCacheSchema, type SearchCard } from "./bridge";
import { useDerivedDecks, type DerivedCache, type SavedDeck } from "./derived";

const searchCache: DerivedCache<
  { source: string; cards: SearchCard[] },
  SearchCard[]
> = {
  name: "search",
  producer: __PARSER_IDENTITY__,
  input: "",
  cacheFailure: "retain",
  deckFailure: "record",
  read: (input, decks) =>
    request(
      {
        ...input,
        action: "search",
        entries: decks.map(({ path, revision }) => ({ path, revision })),
      },
      searchCacheSchema,
    ),
  store: (input, entries) =>
    request(
      {
        ...input,
        action: "store-search",
        entries: entries.map(({ deck: { path, revision }, value }) => ({
          path,
          revision,
          cards: value,
        })),
      },
      searchCacheSchema,
    ),
  accept: (ready, deck) => (ready.source === deck.source ? ready.cards : null),
  *compute(deck) {
    return cards(deck.source).map((card) => ({
      id: card.id,
      label: card.label,
      front: card.front.value,
      back: card.back.value,
      tags: card.tags,
    }));
  },
};

export function useSearch(
  decks: SavedDeck[],
  root: string,
  generation: number,
  epoch: number,
) {
  const { results, failure } = useDerivedDecks(
    searchCache,
    decks,
    root,
    generation,
    epoch,
  );
  const { index, invalid } = useMemo(() => {
    const index = new Map<string, SearchCard[]>();
    const invalid = new Set<string>();
    for (const [path, result] of results)
      if (result.state === "ready") index.set(path, result.value);
      else invalid.add(path);
    return { index, invalid };
  }, [results]);
  return {
    index,
    invalid,
    error: failure?.message ?? "",
    cacheFailure: failure?.kind === "CacheFailure",
  };
}
