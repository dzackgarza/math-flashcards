import { expect, test } from "bun:test";
import { history, redo, undo } from "@codemirror/commands";
import {
  Compartment,
  EditorState,
  StateEffect,
  type TransactionSpec,
} from "@codemirror/state";
import { EditorView } from "@codemirror/view";
import { diagrams, diagramView, replacement } from "../src/diagram-view";
import { deckParser } from "../src/cards";
import { authoredImage } from "../src/image-source";
import { nativeDeck } from "../src/study";

const diagram = (name: string) =>
  `\\begin{tikzcd}\n${name} \\arrow[r] & B\n\\end{tikzcd}`;
const encoded = btoa('[0,1,[0,0,"A"]]');
const link = `<https://q.uiver.app/?q=${encoded}>`;

const FACES = {
  "no diagram": "Only text.",
  "one diagram": `Before.\n\n${diagram("A")}\n\nAfter.`,
  "a diagram alone": diagram("A"),
  "adjacent diagrams": `${diagram("A")}\n\n${diagram("C")}`,
  "equal diagrams": `${diagram("A")}\n\nBetween.\n\n${diagram("A")}`,
  "a link inside a line": `Remember: ${link} and more.`,
  "a link beside a diagram": `See ${link}.\n\n${diagram("A")}\n\nEnd.`,
};

function opened(source: string) {
  const presentation = new Compartment();
  const extensions = [history(), diagrams, presentation.of(diagramView)];
  let state = EditorState.create({ doc: source, extensions });
  const dispatch = (spec: TransactionSpec) => {
    state = state.update(spec).state;
  };
  return {
    presentation,
    extensions,
    dispatch,
    text: () => state.doc.toString(),
    run: (command: typeof undo) =>
      command({ state, dispatch: (next) => (state = next.state) }),
    replaced() {
      const ranges: string[] = [];
      for (const set of state.facet(EditorView.decorations)) {
        if (typeof set === "function") continue;
        set.between(0, state.doc.length, (from, to) => {
          ranges.push(state.sliceDoc(from, to));
        });
      }
      return ranges;
    },
  };
}

test("each diagram of a face is drawn in place of exactly its source", () => {
  const drawn = Object.fromEntries(
    Object.entries(FACES).map(([name, source]) => [
      name,
      opened(source).replaced(),
    ]),
  );
  expect(drawn).toEqual({
    "no diagram": [],
    "one diagram": [diagram("A")],
    "a diagram alone": [diagram("A")],
    "adjacent diagrams": [diagram("A"), diagram("C")],
    "equal diagrams": [diagram("A"), diagram("A")],
    "a link inside a line": [link],
    "a link beside a diagram": [link, diagram("A")],
  });
});

test("the source view shows every character and lasts through a reconfiguration", () => {
  for (const source of Object.values(FACES)) {
    const editor = opened(source);
    const drawn = editor.replaced();
    editor.dispatch({ effects: editor.presentation.reconfigure([]) });
    expect(editor.replaced()).toEqual([]);
    editor.dispatch({ effects: StateEffect.reconfigure.of(editor.extensions) });
    expect(editor.replaced()).toEqual([]);
    editor.dispatch({ effects: editor.presentation.reconfigure(diagramView) });
    expect(editor.replaced()).toEqual(drawn);
    expect(editor.text()).toBe(source);
  }
});

test("edits around diagrams keep each diagram and undo to the authored source", () => {
  for (const source of Object.values(FACES)) {
    const editor = opened(source);
    const drawn = editor.replaced();
    editor.dispatch({ changes: { from: 0, insert: "First line.\n\n" } });
    editor.dispatch({
      changes: { from: editor.text().length, insert: "\n\nLast line." },
    });
    const edited = `First line.\n\n${source}\n\nLast line.`;
    expect(editor.text()).toBe(edited);
    expect(editor.replaced()).toEqual(drawn);
    while (editor.run(undo));
    expect(editor.text()).toBe(source);
    expect(editor.replaced()).toEqual(drawn);
    while (editor.run(redo));
    expect(editor.text()).toBe(edited);
    expect(editor.replaced()).toEqual(drawn);
  }
});

test("a replacement gives the new face and changes no text that both faces share", () => {
  const faces = Object.values(FACES).concat("", "aa", "aaa", "aba");
  for (const current of faces)
    for (const next of faces) {
      const editor = opened(current);
      const change = replacement(current, next);
      editor.dispatch({ changes: change });
      expect(editor.text()).toBe(next);
      if (current === next) expect(change.from).toBe(change.to);
    }
});

test("a deck and the face of its card read each image form the same way", () => {
  const face = [
    "![inline](pictures/one.png)",
    "![angle](<two words.png>)",
    "![full][Full  Label]",
    "![Collapsed][]",
    "![Shorthand]",
    "![A \\* B]",
    "![C &amp;amp; D]",
    "![remote][Web]",
  ].join("\n\n");
  const definitions = [
    "[full label]: three.png",
    "[collapsed]: four.png",
    "[shorthand]: five.png",
    "[A \\* B]: six.png",
    "[C &amp;amp; D]: seven.png",
    "[web]: https://images.example/eight.png",
  ].join("\n");
  const [card] = nativeDeck({
    path: "Images.md",
    revision: "1",
    source: `::: {.front card-id="images"}\n${face}\n:::\n\n::: {.back card-id="images"}\n${definitions}\n:::\n`,
  }).cards;
  const destinations: (string | undefined)[] = [];
  deckParser.parse(`${card.front}\n\n${definitions}`).iterate({
    enter(ref) {
      if (ref.name !== "Image") return;
      const image = authoredImage(ref.node, (from, to) =>
        card.front.slice(from, to),
      );
      destinations.push(
        image.kind === "destination"
          ? image.destination
          : card.references[image.label],
      );
    },
  });
  expect(destinations).toEqual([
    "pictures/one.png",
    "two words.png",
    "three.png",
    "four.png",
    "five.png",
    "six.png",
    "seven.png",
    "https://images.example/eight.png",
  ]);
  expect(card.media).toEqual(destinations as string[]);
});
