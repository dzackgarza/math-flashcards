import { Facet, Prec, StateField, type Text } from "@codemirror/state";
import {
  Decoration,
  type DecorationSet,
  EditorView,
  WidgetType,
} from "@codemirror/view";
import { diagramTargets, type DiagramTarget } from "./diagrams";

export interface DiagramHost {
  id: string;
  dom: HTMLElement;
  target: DiagramTarget;
  number: number;
}

export class DiagramHosts {
  private hosts: readonly DiagramHost[] = [];
  private readonly listeners = new Set<() => void>();

  readonly subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };

  readonly current = () => this.hosts;

  place(dom: HTMLElement, target: DiagramTarget, number: number) {
    const known = this.hosts.find((host) => host.dom === dom);
    const host = { id: known?.id ?? crypto.randomUUID(), dom, target, number };
    this.publish(
      known
        ? this.hosts.map((other) => (other === known ? host : other))
        : [...this.hosts, host],
    );
  }

  remove(dom: HTMLElement) {
    this.publish(this.hosts.filter((host) => host.dom !== dom));
  }

  private publish(hosts: readonly DiagramHost[]) {
    this.hosts = hosts;
    for (const listener of this.listeners) listener();
  }
}

export const diagramHosts = Facet.define<DiagramHosts, DiagramHosts>({
  combine: (hosts) => hosts[0],
});

const teardown = new WeakMap<HTMLElement, () => void>();

class DiagramWidget extends WidgetType {
  constructor(
    readonly target: DiagramTarget,
    readonly number: number,
  ) {
    super();
  }
  eq(other: DiagramWidget) {
    return (
      other.number === this.number &&
      other.target.kind === this.target.kind &&
      other.target.source === this.target.source
    );
  }
  toDOM(view: EditorView) {
    const dom = document.createElement("div");
    dom.className = "diagram-field-entry";
    const hosts = view.state.facet(diagramHosts);
    hosts.place(dom, this.target, this.number);
    const size = new ResizeObserver(() => view.requestMeasure());
    size.observe(dom);
    teardown.set(dom, () => {
      size.disconnect();
      hosts.remove(dom);
    });
    return dom;
  }
  updateDOM(dom: HTMLElement, view: EditorView) {
    view.state.facet(diagramHosts).place(dom, this.target, this.number);
    return true;
  }
  destroy(dom: HTMLElement) {
    teardown.get(dom)?.();
    teardown.delete(dom);
  }
}

interface Diagrams {
  targets: DiagramTarget[];
  decorations: DecorationSet;
}

function read(document: Text): Diagrams {
  const targets = diagramTargets(document.toString());
  return {
    targets,
    decorations: Decoration.set(
      targets.map((target, index) =>
        Decoration.replace({
          widget: new DiagramWidget(target, index + 1),
          block:
            document.lineAt(target.from).from === target.from &&
            document.lineAt(target.to).to === target.to,
        }).range(target.from, target.to),
      ),
    ),
  };
}

export const diagrams = StateField.define<Diagrams>({
  create: (state) => read(state.doc),
  update: (value, transaction) =>
    transaction.docChanged ? read(transaction.newDoc) : value,
});

export const diagramView = [
  Prec.highest(
    EditorView.decorations.compute(
      [diagrams],
      (state) => state.field(diagrams).decorations,
    ),
  ),
  EditorView.atomicRanges.of((view) => view.state.field(diagrams).decorations),
];

export function diagramAt(view: EditorView, dom: HTMLElement) {
  const from = view.posAtDOM(dom);
  const target = view.state
    .field(diagrams)
    .targets.find((target) => target.from === from);
  if (!target) throw new Error(`No diagram starts at position ${from}.`);
  return target;
}

export function replacement(current: string, next: string) {
  const shorter = Math.min(current.length, next.length);
  let from = 0;
  while (from < shorter && current[from] === next[from]) from += 1;
  let kept = 0;
  while (
    kept < shorter - from &&
    current[current.length - 1 - kept] === next[next.length - 1 - kept]
  )
    kept += 1;
  return {
    from,
    to: current.length - kept,
    insert: next.slice(from, next.length - kept),
  };
}
