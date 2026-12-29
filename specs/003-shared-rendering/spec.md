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

Each card milestone uses the matching editor revision. The receiving tasks name the supplying repository and task IDs under the common issue #254. Record the exact commit and its evidence before updating the package. T121 is the single-document editor from issue 13. Its recorded installation at `02685a1f4` supplies Zettlr T065 before the first host change. The rest of v1.1 supplies the Zettlr settings and the shared behaviour.

`desktop/package.json` links the Zettlr checkout. `just install` refreshes the copy. The host requires every member, so each update changes the editor and its host together. T143 installs the citation formatter from T032 with the v1.4 editor. Pin that checkout until T146 supplies all v1.5 members. T156 takes the tested editor through T054 at a held commit for the installed comparison. T064 and T056 check delivery on `main` and `develop` after that comparison. See the [order of the two plans](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/plan.md#inputs-from-the-other-application).

In the task list PE means `packages/pandoc-editor/src` in Zettlr-Pandoc and MF means `desktop`. A scenario name in an acceptance criterion refers to `desktop/tests/`. “(new)” identifies a test to write. Contract numbers refer to the sections linked above.

### T121 installation evidence

The [original installation record](https://github.com/dzackgarza/math-flashcards/blob/88c67870046eeea7f77036540db488139e2b9653/specs/003-shared-rendering/tasks.md) includes the following checks for [02685a1f4](https://github.com/dzackgarza/math-flashcards/commit/02685a1f4).

| Check | Evidence |
| --- | --- |
| unit | diagram-view.test.ts passes in desktop-source-test |
| app | test-history 20261224T163349.938262Z-browser-editor, 20261224T163940.363434Z-browser-study-interface and 20261224T164227.607835Z-browser-quiver pass |
| installed | 20261224T165041.244298Z-native, 20261224T165144.770180Z-native-study, 20261224T165221.302246Z-native-update and 20261224T165501.508566Z-installed-study pass |
| install | one just install in a container at 02685a1f4 exits 0; its 51 records are 20261224T162940.896097Z-boundaries to 20261224T165501.508566Z-installed-study |

## Cases of the comparison set

The scenario `comparison` runs each case of the set, except the cases that `desktop/tests/comparison-waiting.json` names. T125 makes this list from the two tables below. A case waits for the last task that the table of the contract sections or the table of the gestures gives it. That task takes the case from the list when the case passes. The scenario ends with an error when the list names a case that the set does not have. T159 deletes the list, which is then empty.

| Contract section | Task |
| --- | --- |
| text-and-tables 3 to 11, 16 | T125 |
| links 9.1 to 9.4, 9.6 | T128 |
| blocks 3, 5 to 8; text-and-tables 13, 15, 19 to 23 | T129 |
| links 2 to 4; blocks 1; text-and-tables 12 | T135 |
| blocks 2.1 to 2.8, 2.10, for each form but a `tikzcd` figure in a field | T139 |
| blocks 2.1 to 2.8, 2.10, for a `tikzcd` figure in a field | T140 |
| blocks 2.9 | T141 |
| links 5 to 8 without 8.11, 10, 11; blocks 4; text-and-tables 14 | T147 |
| links 8.11 | T162 |
| links 9.5 | T154 |
| links 13; text-and-tables 24 | T157 |
| text-and-tables 2 | T158 |
| checks | T159 |

The sections with common rules or open points (text-and-tables 1 and 25, blocks 0 and 9, links 1, 12 and 14) have no row. Text-and-tables 17 and 18 have none because a card has no review session and no annotation (FR-070). A case of such a section belongs to the section of the construct in its text.

| Gesture or start of a case | Task | Zettlr task that moves its code |
| --- | --- | --- |
| Context menu on a rendered equation | T128 | T013 |
| Context menu on a rendered image | T135 | T020, T023 |
| Start with access `read` | T135 | T019 |
| Context menu on a rendered citation | T147 | T035 |
| Mod-click | T147 | T037 |
| Context menu in all other places | T157 | T050 |
| Key in the text of a field, except undo, redo and the keys of the completion list | T157 | T050 |
| Key of the completion list | T162 | T066 |

A caret, a click, a Shift-click, a hover, typed text, undo, redo, and a key inside a widget come with the construct.

## Tests

A task that adds a test adds it to the recipe of the `justfile` that runs it, in the same commit.

| Test | Recipe |
| --- | --- |
| Browser scenario | The table of `desktop-test`, and `test-acceptance` |
| Host script with no browser | `test-acceptance`, by the recipe of its subject |
| `.test.ts` file | `desktop-source-test` |
| Native case | `desktop-native-test` |

## Acceptance

[tasks.md](tasks.md) gives the acceptance of each task. A milestone is accepted by `just install`. Each milestone has a delivery run of its own, which ends with that recipe. The steps for a person are in [quickstart.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/quickstart.md), parts 3 to 6.
