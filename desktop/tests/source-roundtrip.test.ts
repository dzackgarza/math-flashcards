import { expect, test } from "bun:test";
import { Glob } from "bun";
import { resolve } from "node:path";
import { cards, replaceField } from "../src/cards";
import { documentSchema } from "../src/bridge";

test("repository card ranges preserve source and agree with Pandoc export", async () => {
  const workspace = resolve(import.meta.dir, "../../decks");
  const python = (await Bun.file(resolve(import.meta.dir, "../runtime.txt")).text()).trim();
  const decks: { path: string; count: number }[] = [];
  for await (const path of new Glob("**/*.md").scan(workspace)) {
    if (path.startsWith("apkg/")) continue;
    const source = await Bun.file(resolve(workspace, path)).text();
    const ranges = cards(source);
    for (const range of ranges) {
      for (const field of [range.front, range.back])
        expect(replaceField(source, field, field.value)).toBe(source);
    }
    decks.push({ path, count: ranges.length });
  }
  const process = Bun.spawn([python, resolve(import.meta.dir, "validate-corpus.py")], {
    stdin: new Blob([JSON.stringify({ workspace, paths: decks.map(({ path }) => path) })]),
    stdout: "pipe",
    stderr: "pipe",
  });
  const [output, diagnostics] = await Promise.all([
    new Response(process.stdout).text(),
    new Response(process.stderr).text(),
  ]);
  expect(await process.exited, diagnostics).toBe(0);
  const documents = output.trim().split("\n");
  expect(documents.length).toBe(decks.length);
  for (const [index, { path, count }] of decks.entries()) {
    const deck = documentSchema.parse(JSON.parse(documents[index]));
    expect(deck.path).toBe(path);
    expect(count, path).toBe(deck.cards);
  }
}, 120000);
