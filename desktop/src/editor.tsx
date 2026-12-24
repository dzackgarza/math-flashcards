import {
  useCallback,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
  useSyncExternalStore,
} from "react";
import { createPortal } from "react-dom";
import { Compartment } from "@codemirror/state";
import { EditorView } from "@codemirror/view";
import { Box, Button, Group, Text } from "@mantine/core";
import CodeMirror, { ExternalChange } from "@uiw/react-codemirror";
import {
  markdownEditor,
  markdownParser,
  previewConfig,
} from "@dzack/pandoc-editor";
import "@dzack/pandoc-editor/editor.css";
import { type MathJaxRuntime } from "./math";
import type { DiagramTarget } from "./diagrams";
import {
  diagramAt,
  DiagramHosts,
  diagramHosts,
  diagrams,
  diagramView,
  replacement,
} from "./diagram-view";
import { QuiverPreview } from "./quiver";
import { cardImages } from "./card-images";

export const cardLanguage = markdownParser();
export type Side = "front" | "back";

export function SideEditor({
  side,
  value,
  mathjax,
  editable,
  onChange,
  onCreate,
  onNewDiagram,
  onEditDiagram,
  workspace,
  path,
  replacements = 0,
  minHeight = "160px",
  media,
  references,
  mediaScope = "study",
  mediaRevision = "",
}: {
  side: Side;
  value: string;
  mathjax: MathJaxRuntime | null;
  editable: boolean;
  onChange: (value: string) => void;
  onCreate?: () => void;
  onNewDiagram?: () => void;
  onEditDiagram?: (target: DiagramTarget) => void;
  workspace: string;
  path: string;
  replacements?: number;
  minHeight?: string;
  media?: Record<string, string>;
  references?: Record<string, string>;
  mediaScope?: "study" | "workspace";
  mediaRevision?: string;
}) {
  const label = side === "front" ? "Front" : "Back";
  const [initial] = useState(value);
  const [view, setView] = useState<EditorView | null>(null);
  const [hosts] = useState(() => new DiagramHosts());
  const [presentation] = useState(() => new Compartment());
  const [sourceMode, setSourceMode] = useState(false);
  const [diagramCount, setDiagramCount] = useState(0);
  const placed = useSyncExternalStore(hosts.subscribe, hosts.current);
  const applied = useRef(replacements);
  const typed = useRef(false);
  const onChangeRef = useRef(onChange);
  onChangeRef.current = onChange;
  const change = useCallback((next: string) => {
    typed.current = true;
    onChangeRef.current(next);
  }, []);
  useLayoutEffect(() => {
    if (!view || (typed.current && applied.current === replacements)) return;
    applied.current = replacements;
    typed.current = false;
    const current = view.state.doc.toString();
    if (current !== value)
      view.dispatch({
        changes: replacement(current, value),
        annotations: ExternalChange.of(true),
      });
  }, [view, value, replacements]);
  const basicSetup = useMemo(
    () => ({
      lineNumbers: false,
      foldGutter: false,
      highlightActiveLine: false,
      syntaxHighlighting: false,
    }),
    [],
  );
  const extensions = useMemo(
    () => [
      diagramHosts.of(hosts),
      diagrams,
      presentation.of(diagramView),
      EditorView.updateListener.of((update) =>
        setDiagramCount(update.state.field(diagrams).targets.length),
      ),
      previewConfig.of({ previewModeShowSyntaxWhenCursorIsAdjacent: false }),
      ...(media && references
        ? [cardImages(media, references, mediaScope, mediaRevision)]
        : []),
      markdownEditor({
        math: mathjax
          ? {
              render(equation, element, mode) {
                element.replaceChildren(
                  mathjax.tex2chtml(equation, { display: mode === "display" }),
                );
                mathjax.startup.document.clear();
                mathjax.startup.document.updateDocument();
              },
            }
          : undefined,
      }),
    ],
    [
      hosts,
      presentation,
      mathjax,
      media,
      references,
      mediaScope,
      mediaRevision,
    ],
  );
  return (
    <Box className={"side-editor card-face " + side}>
      <Group
        justify="space-between"
        align="center"
        className="side-editor-heading"
      >
        <Text className="eyebrow" component="h3">
          {label}
        </Text>
        <Group gap="xs">
          {editable && diagramCount > 0 && (
            <Button
              variant="subtle"
              size="compact-xs"
              onClick={() => {
                view!.dispatch({
                  effects: presentation.reconfigure(
                    sourceMode ? diagramView : [],
                  ),
                });
                setSourceMode(!sourceMode);
              }}
            >
              {sourceMode ? "Visual view" : "Edit source"}
            </Button>
          )}
          {onNewDiagram && (
            <Button
              variant="subtle"
              size="compact-xs"
              onClick={onNewDiagram}
              disabled={!editable}
            >
              New diagram
            </Button>
          )}
        </Group>
      </Group>
      <CodeMirror
        value={initial}
        minHeight={minHeight}
        extensions={extensions}
        basicSetup={basicSetup}
        editable={editable}
        onChange={change}
        onCreateEditor={(created) => {
          setView(created);
          setDiagramCount(created.state.field(diagrams).targets.length);
          onCreate?.();
        }}
        aria-label={label}
      />
      {placed.map((host) =>
        createPortal(
          <>
            <Group justify="space-between" gap="xs" mb={6}>
              <Text size="xs" c="dimmed">
                Commutative diagram {host.number}
              </Text>
              {onEditDiagram && (
                <Button
                  variant="light"
                  size="compact-xs"
                  disabled={!editable}
                  onClick={() => {
                    const target = view && diagramAt(view, host.dom);
                    if (target) onEditDiagram(target);
                  }}
                >
                  Edit in Quiver
                </Button>
              )}
            </Group>
            <QuiverPreview
              target={host.target}
              workspace={workspace}
              path={path}
            />
          </>,
          host.dom,
          host.id,
        ),
      )}
    </Box>
  );
}
