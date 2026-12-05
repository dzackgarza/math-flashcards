import { cards, deckParser, type CardRange } from "./cards";
import { equation, texError, type MathJaxRuntime } from "./math";
import type { Problem } from "./bridge";
export type { Problem } from "./bridge";

type Checker = Pick<MathJaxRuntime, "tex2mml">;

export type CardIdentity = Pick<CardRange, "id" | "label">;

export function cardIdentities(
  source: string,
  problems: Problem[],
): CardIdentity[] {
  if (problems.some((problem) => problem.kind === "Card structure")) return [];
  return cards(source).map(({ id, label }) => ({ id, label }));
}

export function duplicateProblems(
  decks: { path: string; identities: CardIdentity[] }[],
): Problem[] {
  const identities = new Map<string, { path: string; card: CardIdentity }[]>();
  for (const deck of decks)
    for (const card of deck.identities)
      identities.set(card.id, [
        ...(identities.get(card.id) ?? []),
        { path: deck.path, card },
      ]);
  return [...identities].flatMap(([identity, occurrences]) => {
    if (occurrences.length < 2) return [];
    const paths = occurrences.map(({ path }) => path).sort();
    return occurrences.map(({ path, card }) => ({
      path,
      card: identity,
      label: card.label,
      side: null,
      kind: "Duplicate card" as const,
      message: `Card ${identity} occurs in ${paths.join(", ")}. Each card needs its own ID.`,
      source: null,
    }));
  });
}

function sideProblems(
  mathjax: Checker,
  path: string,
  card: CardRange,
  side: "front" | "back",
): Problem[] {
  const text = card[side].value;
  const problems: Problem[] = [];
  deckParser.parse(text).iterate({
    enter(node) {
      if (!["InlineCode", "FencedCode", "RawInline"].includes(node.name))
        return;
      const source = text.slice(node.from, node.to);
      const math = equation(source, node);
      if (!math) return false;
      const message = texError(mathjax, math.equation, math.display);
      if (message)
        problems.push({
          path,
          card: card.id,
          label: card.label,
          side,
          kind: "LaTeX",
          message,
          source: source.trim(),
        });
      return false;
    },
  });
  return problems;
}

export function* problemBatches(
  mathjax: Checker,
  path: string,
  source: string,
): Generator<Problem[]> {
  let ranges: CardRange[];
  try {
    ranges = cards(source);
  } catch (failure) {
    yield [
      {
        path,
        card: null,
        label: null,
        side: null,
        kind: "Card structure",
        message: failure instanceof Error ? failure.message : String(failure),
        source: null,
      },
    ];
    return;
  }
  for (const card of ranges)
    yield [
      ...sideProblems(mathjax, path, card, "front"),
      ...sideProblems(mathjax, path, card, "back"),
      ...(card.back.value.trim()
        ? []
        : [
            {
              path,
              card: card.id,
              label: card.label,
              side: "back" as const,
              kind: "Empty answer" as const,
              message: "The exporter rejects a card without an answer.",
              source: null,
            },
          ]),
    ];
}

export function deckProblems(
  mathjax: Checker,
  path: string,
  source: string,
): Problem[] {
  return [...problemBatches(mathjax, path, source)].flat();
}
