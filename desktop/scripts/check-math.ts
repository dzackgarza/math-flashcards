import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import MathJax from "mathjax";
import { workspaceSchema } from "../src/bridge";
import { defineStmaryrd, texOptions } from "../src/math";
import { deckProblems } from "../src/problems";

const root = process.argv[2];
if (!root) throw new Error("Usage: bun scripts/check-math.ts <workspace>");
const desktop = join(import.meta.dir, "..");
const python = (await Bun.file(join(desktop, "runtime.txt")).text()).trim();
function readWorkspace() {
  const state = mkdtempSync(join(tmpdir(), "flashcards-check-"));
  try {
    return Bun.spawnSync([python, join(desktop, "backend.py")], {
      env: { ...Bun.env, XDG_STATE_HOME: state },
      stdin: new TextEncoder().encode(
        JSON.stringify({ action: "list", workspace: root }) + "\n",
      ),
    });
  } finally {
    rmSync(state, { recursive: true, force: true });
  }
}

const backend = readWorkspace();
if (backend.exitCode !== 0) throw new Error(backend.stderr.toString());
const workspace = workspaceSchema.parse(JSON.parse(backend.stdout.toString()));
defineStmaryrd(workspace.stmaryrd);
const mathjax = await MathJax.init({
  loader: { load: ["input/tex", "[tex]/mathtools"] },
  startup: {
    ready() {
      registerStmaryrd(globalThis.MathJax);
      globalThis.MathJax.startup.defaultReady();
    },
  },
  tex: texOptions(workspace.macros),
});
const problems = workspace.decks.flatMap((deck) =>
  deckProblems(mathjax, deck.path, deck.source),
);
for (const problem of problems)
  console.log(
    [
      problem.path,
      problem.label && `"${problem.label}"`,
      problem.side,
      problem.kind + ": " + problem.message,
      problem.source,
    ]
      .filter(Boolean)
      .join(" | "),
  );
console.log(`${problems.length} problems in ${workspace.decks.length} decks.`);
process.exit(problems.length ? 1 : 0);
