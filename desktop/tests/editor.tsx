import { useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { Button, MantineProvider } from "@mantine/core";
import "@mantine/core/styles.css";
import "../src/App.css";
import { SideEditor } from "../src/editor";
import { replaceCompiledDiagrams } from "../src/quiver";

const source =
  "# Groups\n\n- A **group** has an identity and inverses, and this long item wraps onto another line in a narrow card editor.\n    - Nested *item*\n\n1. First axiom\n2. Second axiom\n\n> A quoted statement\n\n`identity`\n\nEnd.";
const arrow = (from: string, to: string) =>
  `\\begin{tikzcd}\n${from} \\arrow[r] & ${to}\n\\end{tikzcd}`;
const drawn = [arrow("A", "B"), arrow("C", "D")];
const faces = `Before.\n\n${drawn.join("\n\n")}\n\nAfter.`;
const path = "Editor.md";

replaceCompiledDiagrams(
  drawn.map((source, index) => ({
    path,
    source,
    svg: `<svg xmlns="http://www.w3.org/2000/svg" width="${120 + index}" height="40"><path d="M0 20H100" stroke="black"/></svg>`,
  })),
);

function PlainFace() {
  const [value, setValue] = useState(source);
  return (
    <section aria-label="Plain face">
      <SideEditor
        side="front"
        value={value}
        mathjax={null}
        editable
        onChange={setValue}
        workspace=""
        path={path}
      />
      <Button>Outside the editor</Button>
      <output style={{ display: "none" }}>{value}</output>
    </section>
  );
}

function DiagramFace() {
  const [value, setValue] = useState(faces);
  const [chosen, setChosen] = useState("");
  return (
    <section aria-label="Diagram face">
      <SideEditor
        side="back"
        value={value}
        mathjax={null}
        editable
        onChange={setValue}
        onEditDiagram={(target) => setChosen(target.source)}
        workspace=""
        path={path}
      />
      <output aria-label="Source" style={{ whiteSpace: "pre" }}>
        {value}
      </output>
      <output aria-label="Chosen diagram" style={{ whiteSpace: "pre" }}>
        {chosen}
      </output>
    </section>
  );
}

function LateFace() {
  const [face, setFace] = useState({ value: "A", replacements: 0 });
  const [, setRenders] = useState(0);
  const waiting = useRef<string[]>([]);
  const [received, setReceived] = useState<string[]>([]);
  return (
    <section aria-label="Late face">
      <SideEditor
        side="front"
        value={face.value}
        replacements={face.replacements}
        mathjax={null}
        editable
        onChange={(value) => {
          waiting.current.push(value);
          setReceived((values) => [...values, value]);
        }}
        workspace=""
        path={path}
      />
      <Button onClick={() => setRenders((count) => count + 1)}>Render</Button>
      <Button
        onClick={() => {
          const value = waiting.current.shift();
          if (value !== undefined) setFace({ ...face, value });
        }}
      >
        Deliver
      </Button>
      <Button
        onClick={() => {
          waiting.current = [];
          setFace({ value: "AB", replacements: face.replacements + 1 });
        }}
      >
        Replace
      </Button>
      <output aria-label="Received">{received.join(" ")}</output>
    </section>
  );
}

createRoot(document.getElementById("root")!).render(
  <MantineProvider>
    <main style={{ width: 440, padding: 20 }}>
      <PlainFace />
      <DiagramFace />
      <LateFace />
    </main>
  </MantineProvider>,
);
