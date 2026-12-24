import pLimit from "p-limit";

export const backgroundActions = [
  "assets",
  "asset-version",
  "problems",
  "store-problems",
  "search",
  "store-search",
  "cache-manifest",
  "checks",
  "cached-checks",
  "review",
  "generate",
  "list",
];

const background = pLimit(2);
const studyAndDiagrams = pLimit(3);

export function connected<Result>(
  action: string,
  send: () => Promise<Result>,
): Promise<Result> {
  if (backgroundActions.includes(action)) return background(send);
  if (
    action.startsWith("study-") ||
    action === "render-diagram" ||
    action === "compile-diagrams"
  )
    return studyAndDiagrams(send);
  return send();
}
