# Feature Specification: Shared rendering in the card app

**Feature Branch**: `main`
**Created**: 2026-12-24
**Status**: Planned
**Input**: The card app shows and edits each Markdown construct as Zettlr-Pandoc does, through the same code. The owning issue is [zettlr-pandoc#254](https://github.com/dzackgarza/zettlr-pandoc/issues/254).

## Where the requirements are

The feature is one change in two repositories, and it has one specification: [002-shared-rendering](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/spec.md) of Zettlr-Pandoc. Its requirements FR-001 to FR-102, its user stories and its success criteria hold here with the same numbers. This document says which of them the card app delivers, and how. It repeats no requirement.

| Document | What it gives for the card app |
| --- | --- |
| [contracts/host.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/contracts/host.md) | Each member of the host that `desktop/src/editor-host.ts` implements |
| [contracts/card-backend.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/contracts/card-backend.md) | Each new action, process and event of `desktop/backend.py` and of the window |
| [contracts/text-and-tables.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/contracts/text-and-tables.md), [blocks.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/contracts/blocks.md), [links.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/contracts/links.md), [checks.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/contracts/checks.md) | The behaviour of each construct |
| [data-model.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/data-model.md) | The entities, with those that only the card app has |
| [research.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/research.md) | The decisions with their sources |
| [plan.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/plan.md) | The structure, the order of both task lists and the evidence for the order |

## What the card app delivers

| Requirements | Part of the card app |
| --- | --- |
| FR-001 to FR-004 | `editor-host.ts` gives every member of the host. The package holds the constructs. |
| FR-006 to FR-008 | One editor for each field, the places outside an editor, and the removal of the older parts |
| FR-020 to FR-027 | The deck as the document of a field, the index over all decks, targets, wikilinks, tags, labels, rename |
| FR-030 to FR-034 | The worker of the citation formatter, the library of a deck, attachments |
| FR-040 to FR-048 | The settings of Zettlr, the two controls above the fields, the theme |
| FR-050 to FR-056 | The diagram job for each form of TikZ, the editors, the preview pane, images, links and frames |
| FR-060 to FR-064 | Study |
| FR-080 to FR-087 | Notices, the text menu, and the processes behind the checks |
| FR-090 to FR-092 | The scenario `comparison` and the installed app |
| FR-102 | The documents of this repository |

FR-005 and FR-070 have no part here. The constitution already has the change that FR-101 names (Technical Constraints and the principles, in `c1221ae88`).

## Constraints that this repository adds

- The app is one copy for one person (principle VII). A new process of the backend has no lock and no state for a second copy.
- The core stays the only writer of learning data (principle IX). No task changes the learning record, and Study writes no deck (FR-060).
- `view.json` is configuration and is below the XDG configuration directory (principle VIII).
- The diagram job is the only compiler of a stored figure. The preview pane compiles the text at the cursor and stores nothing (principle II).

## The package in this repository

`desktop/package.json` links the package from the checkout of Zettlr-Pandoc, and `just install` updates that link. The type of the host has no optional member. So a member that a later Zettlr milestone adds stops the type check here until `editor-host.ts` gives it. For this reason each milestone uses the package as the Zettlr milestone of the same number leaves it, and Zettlr adds the next members after this milestone is delivered. One task of each milestone updates the package and gives all its new members.

## Acceptance

[tasks.md](tasks.md) gives the acceptance of each task. A milestone is accepted by `just install`. The steps for a person are in [quickstart.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/quickstart.md), parts 3 to 6.
