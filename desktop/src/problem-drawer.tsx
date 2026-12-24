import { useMemo } from "react";
import {
  Badge,
  Code,
  Drawer,
  Group,
  Stack,
  Text,
  UnstyledButton,
} from "@mantine/core";
import { previewHtml, type MathJaxRuntime } from "./math";
import { deckName } from "./organize";
import {
  cardIdentities,
  duplicateProblems,
  problemBatches,
  type CardIdentity,
  type Problem,
} from "./problems";
import { request, problemCacheSchema, problemStoredSchema } from "./bridge";
import { useDerivedDecks, type DerivedCache, type SavedDeck } from "./derived";

const colors = {
  LaTeX: "red",
  "Card structure": "red",
  "Empty answer": "orange",
  "Duplicate card": "red",
} as const;

export function useProblems(
  mathjax: MathJaxRuntime | null,
  decks: SavedDeck[],
  assetIdentity: string,
  root: string,
  generation: number,
  epoch: number,
): {
  problems: Problem[];
  checked: number;
  error: string;
  cacheFailure: boolean;
} {
  const cache = useMemo(
    () =>
      mathjax && assetIdentity ? problemCache(mathjax, assetIdentity) : null,
    [mathjax, assetIdentity],
  );
  const { results, failure } = useDerivedDecks(
    cache,
    decks,
    root,
    generation,
    epoch,
  );
  const problems = useMemo(() => {
    const valid = [...results].flatMap(([path, result]) =>
      result.state === "ready" ? [{ path, ...result.value }] : [],
    );
    return [
      ...valid.flatMap((result) => result.problems),
      ...duplicateProblems(valid),
    ];
  }, [results]);
  return {
    problems,
    checked: results.size,
    error: failure
      ? (failure.path === null ? "" : failure.path + ": ") + failure.message
      : "",
    cacheFailure: failure?.kind === "CacheFailure",
  };
}

function problemCache(
  mathjax: MathJaxRuntime,
  assets: string,
): DerivedCache<
  { assets: string; problems: Problem[] },
  { problems: Problem[]; identities: CardIdentity[] }
> {
  return {
    name: "Problems",
    producer: __CHECKER_IDENTITY__,
    input: assets,
    cacheFailure: "suspend",
    deckFailure: "report",
    read: (input, decks) =>
      request(
        {
          ...input,
          assets,
          action: "problems",
          entries: decks.map(({ path, revision }) => ({ path, revision })),
        },
        problemCacheSchema,
      ),
    store: (input, entries) =>
      request(
        {
          ...input,
          assets,
          action: "store-problems",
          entries: entries.map(({ deck: { path, revision }, value }) => ({
            path,
            revision,
            problems: value.problems,
          })),
        },
        problemStoredSchema,
      ),
    accept: (ready, deck) =>
      ready.assets === assets
        ? {
            problems: ready.problems,
            identities: cardIdentities(deck.source, ready.problems),
          }
        : null,
    *compute(deck) {
      const problems: Problem[] = [];
      for (const batch of problemBatches(mathjax, deck.path, deck.source)) {
        problems.push(...batch);
        yield;
      }
      return { problems, identities: cardIdentities(deck.source, problems) };
    },
  };
}

function ProblemRow({
  problem,
  mathjax,
  open,
}: {
  problem: Problem;
  mathjax: MathJaxRuntime | null;
  open: () => void;
}) {
  return (
    <UnstyledButton className="problem-row" onClick={open}>
      <Group gap="xs" wrap="nowrap" align="start">
        <Badge
          size="sm"
          variant="light"
          color={colors[problem.kind]}
          className="change-kind"
        >
          {problem.kind}
        </Badge>
        {problem.label === null ? (
          <span className="change-front">The whole deck</span>
        ) : mathjax ? (
          <span
            className="change-front"
            dangerouslySetInnerHTML={{
              __html: previewHtml(mathjax, problem.label),
            }}
          />
        ) : (
          <span className="change-front">{problem.label}</span>
        )}
        {problem.side && (
          <Text size="sm" c="dimmed" className="problem-side">
            {problem.side === "front" ? "Front" : "Back"}
          </Text>
        )}
      </Group>
      <Text size="sm" className="problem-message">
        {problem.message}
      </Text>
      {problem.source && (
        <Code block className="problem-source">
          {problem.source}
        </Code>
      )}
    </UnstyledButton>
  );
}

export function ProblemDrawer({
  problems,
  decks,
  checked,
  manifestReady,
  mathjax,
  opened,
  close,
  open,
}: {
  problems: Problem[] | null;
  decks: number;
  checked: number;
  manifestReady: boolean;
  mathjax: MathJaxRuntime | null;
  opened: boolean;
  close: () => void;
  open: (problem: Problem) => void;
}) {
  const groups = new Map<string, Problem[]>();
  for (const problem of problems ?? [])
    groups.set(problem.path, [...(groups.get(problem.path) ?? []), problem]);
  return (
    <Drawer
      opened={opened}
      onClose={close}
      position="right"
      size="xl"
      title={
        problems?.length
          ? problems.length === 1
            ? "1 problem"
            : problems.length + " problems"
          : "Problems"
      }
    >
      {manifestReady && checked < decks && (
        <Text c="dimmed" mb="sm">
          Checking decks: {checked} of {decks}. Results are incomplete.
        </Text>
      )}
      {!manifestReady ? (
        <Text c="dimmed">Refreshing workspace membership…</Text>
      ) : problems === null || (checked < decks && problems.length === 0) ? (
        <Text c="dimmed">Checking the available decks…</Text>
      ) : problems.length === 0 ? (
        <Text c="dimmed">
          Every equation renders and every card has an answer in all {decks}{" "}
          decks.
        </Text>
      ) : (
        <Stack gap="lg">
          {[...groups].map(([path, deckProblems]) => (
            <section key={path} className="review-deck">
              <Group justify="space-between" align="baseline">
                <Text fw={600}>{deckName(path)}</Text>
                <Text size="sm" c="dimmed">
                  {path.split("/").slice(0, -1).join(" / ")}
                </Text>
              </Group>
              <Stack gap={4} mt={6}>
                {deckProblems.map((problem, index) => (
                  <ProblemRow
                    key={index}
                    problem={problem}
                    mathjax={mathjax}
                    open={() => open(problem)}
                  />
                ))}
              </Stack>
            </section>
          ))}
        </Stack>
      )}
    </Drawer>
  );
}
