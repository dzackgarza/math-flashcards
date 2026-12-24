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
const diagram = pLimit(1);

export function connected<Result>(
  action: string,
  send: () => Promise<Result>,
): Promise<Result> {
  if (action === "render-diagram") return diagram(send);
  if (backgroundActions.includes(action)) return background(send);
  return send();
}
