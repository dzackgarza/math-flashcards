import type { SyntaxNode } from "@lezer/common";
import { decodeString } from "micromark-util-decode-string";

export const REMOTE_IMAGE = /^https?:\/\//i;

export type AuthoredImage = { alt: string } & (
  | { kind: "destination"; destination: string }
  | { kind: "reference"; label: string }
);

export const imageDestination = (raw: string) =>
  decodeString(raw.startsWith("<") ? raw.slice(1, -1) : raw);

export const referenceLabel = (raw: string) =>
  decodeString(raw).trim().replace(/\s+/g, " ").toUpperCase();

export function authoredImage(
  node: SyntaxNode,
  text: (from: number, to: number) => string,
): AuthoredImage {
  const marks = node.getChildren("LinkMark");
  const description = text(marks[0].to, marks[1].from);
  const alt = decodeString(description);
  const target = node.getChild("URL");
  if (target)
    return {
      kind: "destination",
      alt,
      destination: imageDestination(text(target.from, target.to)),
    };
  const label = node.getChild("LinkLabel");
  return {
    kind: "reference",
    alt,
    label: referenceLabel(
      label && label.to > label.from + 2
        ? text(label.from + 1, label.to - 1)
        : description,
    ),
  };
}
