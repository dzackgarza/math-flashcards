<!-- GENERATED FROM plan.json — DO NOT EDIT -->

# Tasks for shared rendering with the card app (dzackgarza/zettlr-pandoc#254)

- **Feature:** `003-shared-rendering`
- **Workflow:** `owner-sdd`

## Milestone v1.0: One editor for each field
- **Deliverable:** A field of a card is one editor document, and its `tikzcd` diagrams show inside it. This closes issue 13.
- **Inspect:** `Open a card with text above and below a `tikzcd` diagram. Select across the diagram, copy and undo. Then study a card whose answer has images.`
- **Acceptance:** ``just install`. Budget: 4 hours.`
- **Budget:** 4h

### U01 (T121) — 4h [standard]
Paths: desktop/src/editor.tsx, desktop/src/App.tsx, desktop/src/study-screen.tsx, desktop/README.md, desktop/tests/**, justfile
- [x] T121 One editor document for each field: the work of [issue 13](https://github.com/dzackgarza/math-flashcards/issues/13), with its correction of the text on **View larger** (FR-102).
  - Acceptance: the acceptance criteria of issue 13; `editor`, `study-interface`, `quiver`; diagram-view.test.ts (new)

## Milestone v1.1: Cards use the host and the settings of Zettlr
- **Deliverable:** A card uses the owner's settings of Zettlr. Equations, headings, emphasis, code, quotes, lists, task boxes and rules show, take the cursor and edit as in Zettlr. Their menus and the command keys come in milestones 1.2 and 1.7.
- **Inspect:** `Read the evidence of the scenario `comparison` in `test-history/`. Then open a card with an equation and a list, and the same text in Zettlr.`
- **Acceptance:** ``just install`. Budget: 11 hours.`
- **Budget:** 11h

### U02 (T122) — 1h [standard]
Paths: specs/003-shared-rendering/spec.md
- [ ] T122 Zettlr milestone 1.1 is delivered: [milestone 1.1](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/plan.md) of Zettlr-Pandoc.
  - Acceptance: The commits of Zettlr milestone 1.1 are on `develop` of Zettlr-Pandoc, and the record of its `just test-e2e` shows that it passed.

### U03 (T123) — 2h [standard]
Paths: desktop/backend.py, desktop/src/bridge.ts, desktop/src/App.tsx, desktop/src/study-screen.tsx, desktop/tests/**, justfile
- [ ] T123 Action `settings` of the backend.
  - Acceptance: settings.py (new)

### U04 (T124) — 4h [standard]
Paths: desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/tests/**, desktop/backend.py, desktop/src/bridge.ts, desktop/src/App.tsx, desktop/src/study-screen.tsx, desktop/src/App.css, justfile, desktop/package.json, desktop/bun.lock
- [ ] T124 `MF/src/editor-host.ts` with `ui`, `math` and `menus.show`. The app reads the settings at the start, gives them to `markdownEditor`, and shows a refusal in place of the fields. The dependency on PE is updated. *(after: T121, T122, T123)*
  - Acceptance: `editor`, `settings` (new)

### U05 (T125) — 4h [standard]
Paths: desktop/tests/**, justfile
- [ ] T125 Interpreter MF/tests/comparison.py, parameters of the test page, scenario `comparison` with a selector for sections and cases, and the list of the cases that wait (`desktop/tests/comparison-waiting.json`). *(after: T122, T124)*
  - Acceptance: `comparison` (new): the cases that "Cases of the comparison set" of the specification gives to this task

## Milestone v1.2: Document structure, labels and view modes on cards
- **Deliverable:** A card with a labelled theorem, a fold, a footnote and a Mermaid figure looks and edits as the same text in Zettlr, and an equation has its menu. Preview, Raw and readability are controls above the fields.
- **Inspect:** `Follow steps 1, 2 and 13 of part 3 of [quickstart.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/quickstart.md).`
- **Acceptance:** ``just install`. Budget: 15 hours.`
- **Budget:** 15h

### U06 (T126) — 1h [standard]
Paths: specs/003-shared-rendering/spec.md
- [ ] T126 Zettlr milestone 1.2 is delivered: [milestone 1.2](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/plan.md) of Zettlr-Pandoc.
  - Acceptance: The commits of Zettlr milestone 1.2 are on `develop` of Zettlr-Pandoc, and the record of its `just test-e2e` shows that it passed.

### U07 (T127) — 4h [standard]
Paths: desktop/src/references.ts, desktop/src/reference-dialogs.tsx, desktop/src/App.tsx, desktop/tests/**, justfile
- [ ] T127 Index over all decks with the live text of the open deck. A target opens its card, side and position. List of the uses of a key. *(after: T122)*
  - Acceptance: references.test.ts (new), `references` (new): target in another deck, invalid open deck

### U08 (T128) — 4h [standard]
Paths: desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/tests/**, desktop/src/reference-dialogs.tsx, desktop/package.json, desktop/bun.lock
- [ ] T128 `documents.references`, `references.showUses`, and `references.createLabel` with its dialog. The dependency on PE is updated. *(after: T125, T126, T127)*
  - Acceptance: `references`: count and list; `comparison`: the cases that "Cases of the comparison set" of the specification gives to this task

### U09 (T129) — 3h [standard]
Paths: desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/src/App.css, desktop/src-tauri/tauri.conf.json, desktop/vite.config.ts, desktop/tests/**
- [ ] T129 The settings of the constructs of Zettlr milestone 1.2 reach the editor, with the dark value of the view for Mermaid. Their cases leave the list of waiting cases. *(after: T125, T128)*
  - Acceptance: `comparison`: the cases that "Cases of the comparison set" of the specification gives to this task

### U10 (T130) — 3h [standard]
Paths: desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/tests/**, desktop/backend.py, desktop/src/bridge.ts, desktop/src/App.tsx, desktop/src/study-screen.tsx, justfile
- [ ] T130 Controls of the view mode in the line above the fields, `view.json`, values for Study. *(after: T124, T128)*
  - Acceptance: `view-modes` (new): both fields, restart, keys of one field; `study`

## Milestone v1.3: Images, link previews and Study
- **Deliverable:** An image of a card shows, opens, copies, and takes a new caption as in Zettlr. A link shows its target and its preview. Study shows the same rendering, and no control changes the deck. A link opens by Mod-click from milestone 1.5.
- **Inspect:** `Follow step 8 of part 3 of [quickstart.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/quickstart.md). Then study that deck and compare its bytes before and after.`
- **Acceptance:** ``just install`. Budget: 14 hours.`
- **Budget:** 14h

### U11 (T131) — 1h [standard]
Paths: specs/003-shared-rendering/spec.md
- [ ] T131 Zettlr milestone 1.3 is delivered: [milestone 1.3](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/plan.md) of Zettlr-Pandoc.
  - Acceptance: The commits of Zettlr milestone 1.3 are on `develop` of Zettlr-Pandoc, and the record of its `just test-e2e` shows that it passed.

### U12 (T132) — 4h [standard]
Paths: desktop/backend.py, desktop/src/bridge.ts, desktop/tests/diagram-runtime.py, justfile
- [ ] T132 The diagram job compiles every TikZ form; `render-diagram` gives the forms of FR-050 and the compiler log; rebuild of one figure.
  - Acceptance: diagram-runtime.py with cases for `tikzpicture`, fenced TikZ, `.tikz` files, `\input`, a failed figure

### U13 (T133) — 2h [standard]
Paths: desktop/backend.py, desktop/src/bridge.ts, desktop/src-tauri/**, desktop/vite.config.ts, desktop/tests/**, justfile
- [ ] T133 Action `fetch-page` with a queue of its own.
  - Acceptance: pages.py (new) against a local page server

### U14 (T134) — 4h [standard]
Paths: desktop/src/study-screen.tsx, desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/tests/**, desktop/src-tauri/capabilities/**, desktop/backend.py, desktop/src/bridge.ts, desktop/src-tauri/**, desktop/vite.config.ts, desktop/src/card-images.ts, desktop/src/image-source.ts, desktop/package.json, desktop/bun.lock
- [ ] T134 Groups `links` and `images`, and `tikz.render` over `render-diagram`. The editor of a card passes `access` `edit` and Study passes `read`. MF/src/card-images.ts goes. The dependency on PE is updated. *(after: T124, T131, T132, T133)*
  - Acceptance: `editor` against a local page server, `study-interface`, `offline`

### U15 (T135) — 3h [standard]
Paths: desktop/tests/**
- [ ] T135 The cases of links, images and read-only fields leave the list of waiting cases. *(after: T125, T134)*
  - Acceptance: `comparison`: the cases that "Cases of the comparison set" of the specification gives to this task; `study`, `study-preservation`

## Milestone v1.4: Figures inside the field, and the preview pane
- **Deliverable:** A field is one editor with its figures inside. Quiver and the visual editor change a figure. The preview pane shows the figure at the cursor. The citation formatter of milestone 1.5 runs in the app.
- **Inspect:** `Follow part 4 of [quickstart.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/quickstart.md).`
- **Acceptance:** ``just install`. Budget: 24 hours.`
- **Budget:** 24h

### U16 (T136) — 1h [standard]
Paths: specs/003-shared-rendering/spec.md
- [ ] T136 Zettlr milestone 1.4 is delivered: [milestone 1.4](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/plan.md) of Zettlr-Pandoc.
  - Acceptance: The commits of Zettlr milestone 1.4 are on `develop` of Zettlr-Pandoc, and the record of its `just test-e2e` shows that it passed.

### U17 (T137) — 4h [standard]
Paths: desktop/backend.py, desktop/tests/tikz-edit-host.py, justfile
- [ ] T137 Process `tikz-edit-host`.
  - Acceptance: tikz-edit-host.py (new): open, save, two saves, absent command, close, end of input

### U18 (T138) — 3h [standard]
Paths: desktop/src-tauri/src/lib.rs, desktop/vite.config.ts, desktop/src/tikz-editor.ts, desktop/tests/tikz-editor.test.ts, justfile
- [ ] T138 Event path in Rust and in the browser build, and MF/src/tikz-editor.ts. *(after: T122, T123, T137)*
  - Acceptance: tikz-editor.test.ts (new): the browser build's server with a small program as the editor (open, save, close, end of the server)

### U19 (T139) — 4h [standard]
Paths: desktop/src/quiver.tsx, desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/tests/**, desktop/package.json, desktop/bun.lock
- [ ] T139 `tikz.openEditor`, `closeEditor`, `onEditEvent`, `editorName`, `extract`, `onRendersChanged`. `openEditor` opens Quiver for `tikzcd` and the visual editor for `tikz`. The dependency on PE is updated. *(after: T125, T132, T134, T136, T138)*
  - Acceptance: `comparison`: the cases that "Cases of the comparison set" of the specification gives to this task; `quiver`

### U20 (T143) — 4h [standard]
Paths: desktop/backend.py, desktop/package.json, desktop/bun.lock, desktop/src/citation-worker.ts, desktop/src/bridge.ts, desktop/src-tauri/src/lib.rs, desktop/vite.config.ts, desktop/tests/**, justfile, desktop/src-tauri/tauri.conf.json
- [ ] T143 Formatter in a web worker, actions `citation-source` and `store-citation-parse`, watch of the library files. *(after: T123, T136, T139)*
  - Acceptance: citations.py (new), citations.test.ts (new), a case of native-study.py: the worker gives a citation in the window of the built app

### U21 (T140) — 4h [standard]
Paths: desktop/src/editor.tsx, desktop/src/App.tsx, desktop/src/study-screen.tsx, desktop/README.md, desktop/tests/**, justfile
- [ ] T140 The figure of the package shows every diagram of a field. The widget of T121, `QuiverPreview`, `ReadOnlyDiagram`, `diagramTargets`, **View larger** and the display of a `q.uiver.app` address go. **New diagram** stays. *(after: T121, T139)*
  - Acceptance: `comparison`: the cases that "Cases of the comparison set" of the specification gives to this task; `quiver` with a small program as the visual editor, `study`, `study-draft`, `source-roundtrip`, `paired-cards`; native case: no editor process stays after exit

### U22 (T141) — 4h [standard]
Paths: desktop/backend.py, desktop/package.json, desktop/bun.lock, desktop/vite.config.ts, desktop/src/tikz-pane.tsx, desktop/src/App.tsx, desktop/src/bridge.ts, desktop/src-tauri/src/lib.rs, desktop/tests/**, justfile
- [ ] T141 Preview pane at the right of the fields; action `preview-diagram`. *(after: T132, T136, T140)*
  - Acceptance: `tikz-pane` (new); `comparison`: the cases that "Cases of the comparison set" of the specification gives to this task; diagram-runtime.py: no new file in the store

## Milestone v1.5: Citations, references, wikilinks and frames on cards
- **Deliverable:** A citation, a cross reference, a footnote, a wikilink, a tag and a frame on a card show and open their tooltips as in Zettlr. A Mod-click follows each of them, and each link.
- **Inspect:** `Follow steps 5, 6, 7, 9 and 14 of part 3 of [quickstart.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/quickstart.md), then part 5.`
- **Acceptance:** ``just install`. Budget: 23 hours.`
- **Budget:** 23h

### U23 (T142) — 1h [standard]
Paths: specs/003-shared-rendering/spec.md
- [ ] T142 Zettlr milestone 1.5 is delivered: [milestone 1.5](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/plan.md) of Zettlr-Pandoc.
  - Acceptance: The commits of Zettlr milestone 1.5 are on `develop` of Zettlr-Pandoc, and the record of its `just test-e2e` shows that it passed.

### U24 (T144) — 3h [standard]
Paths: desktop/backend.py, desktop/src/bridge.ts, desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/tests/**
- [ ] T144 Bibliographies of the front matter of a deck, one notice for each file with a problem, action `attachment-access`. *(after: T136, T143)*
  - Acceptance: citations.py, citations.test.ts

### U25 (T145) — 3h [standard]
Paths: desktop/src/wikilinks.ts, desktop/src/App.tsx, desktop/src/search.ts, desktop/backend.py, desktop/src/bridge.ts, desktop/tests/**, justfile
- [ ] T145 Data for the next task: a `WikilinkIndex` over the decks, the search for a tag, and the allowed frame hosts in `view.json`. *(after: T122, T127, T130)*
  - Acceptance: wikilinks.test.ts (new), `view-modes`: a stored frame host after a restart

### U26 (T146) — 4h [standard]
Paths: desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/tests/**, desktop/src/App.tsx, desktop/src-tauri/tauri.conf.json, desktop/vite.config.ts, desktop/package.json, desktop/bun.lock
- [ ] T146 Groups `citations`, `wikilinks`, `tags` and `frames`, with `references.open`, `documents.wikilinks`, `documents.labels` over the index of T127, and group `completion`; `frame-src`. The dependency on PE is updated. *(after: T127, T128, T134, T142, T143, T144, T145)*
  - Acceptance: `editor`, `references`: a followed reference and a followed wikilink; `offline`

### U27 (T147) — 3h [standard]
Paths: desktop/tests/**
- [ ] T147 The cases of citations, references, footnotes, wikilinks, tags, frames and the Mod-click leave the list of waiting cases. *(after: T125, T146)*
  - Acceptance: `comparison`: the cases that "Cases of the comparison set" of the specification gives to this task

### U28 (T162) — 2h [standard]
Paths: desktop/src/editor.tsx, desktop/src/editor-host.ts, desktop/src/App.css, desktop/tests/**, justfile
- [ ] T162 Completion of the labels in a card editor: a label of another deck, its panel with the rendered definition, the keys of the settings, the place of the list in the window, and no list in Study. Its cases leave the list of waiting cases. *(after: T125, T146)*
  - Acceptance: `references`: a label of another deck completed with its rendered panel; `comparison`: the cases that "Cases of the comparison set" of the specification gives to this task

### U29 (T148) — 3h [standard]
Paths: desktop/src/study-screen.tsx, desktop/src/editor-host.ts, desktop/tests/study-keys.py, desktop/tests/study-interface.py
- [ ] T148 Study: keys, focus and what a link, a reference, a wikilink and a tag do there (FR-062, FR-063). *(after: T134, T146)*
  - Acceptance: `study-keys`, `study-interface`

### U30 (T149) — 4h [standard]
Paths: desktop/src/math.ts, desktop/src/review.tsx, desktop/src/problem-drawer.tsx, desktop/src/organize.tsx, desktop/src/App.tsx, desktop/src/problems.ts, desktop/tests/**
- [ ] T149 HTML conversion of the package for card text outside an editor. `previewHtml` and the delimiter table go. *(after: T134, T142, T146)*
  - Acceptance: `workspace`, `paired-cards`, `full`, organization.py

## Milestone v1.6: Rename and checks on cards
- **Deliverable:** A label rename changes all decks after a preview. A field shows the findings of Flowmark, the TikZ compiler, the spelling check and LanguageTool on its own text.
- **Inspect:** `Follow steps 10 and 11 of part 3 of [quickstart.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/quickstart.md).`
- **Acceptance:** ``just install`. Budget: 19 hours.`
- **Budget:** 19h

### U31 (T150) — 1h [standard]
Paths: specs/003-shared-rendering/spec.md
- [ ] T150 Zettlr milestone 1.6 is delivered: [milestone 1.6](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/plan.md) of Zettlr-Pandoc.
  - Acceptance: The commits of Zettlr milestone 1.6 are on `develop` of Zettlr-Pandoc, and the record of its `just test-e2e` shows that it passed.

### U32 (T151) — 4h [standard]
Paths: desktop/src/references.ts, desktop/src/reference-dialogs.tsx, desktop/src/organize.tsx, desktop/tests/**
- [ ] T151 Rename of a key over all decks with preview and undo, as a dialog that takes a key and its new form. *(after: T122, T127)*
  - Acceptance: references.test.ts: the changes of each deck; organization.py: Apply and undo

### U33 (T152) — 3h [standard]
Paths: desktop/backend.py, desktop/checks/**, desktop/src-tauri/tauri.conf.json, desktop/tests/checks-host.py, justfile
- [ ] T152 Process `check-host` with its host test; dictionaries and `language_tool.py` as resources. *(after: T137)*
  - Acceptance: checks-host.py (new)

### U34 (T153) — 3h [standard]
Paths: desktop/src-tauri/**, desktop/vite.config.ts, desktop/src/bridge.ts, desktop/tests/installation.py, desktop/tests/boundaries.py
- [ ] T153 Event path, end at exit, installer. *(after: T138, T152)*
  - Acceptance: installation.py, boundaries.py

### U35 (T154) — 4h [standard]
Paths: desktop/src/references.ts, desktop/src/reference-dialogs.tsx, desktop/src/organize.tsx, desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/tests/**, desktop/src/checks.ts, desktop/src/App.tsx, justfile, desktop/package.json, desktop/bun.lock
- [ ] T154 `references.renameKey` over the dialog of T151. Group `checks`: text of the deck with both fields, findings of Flowmark and TikZ in each field, counts in the label line. The dependency on PE is updated. *(after: T125, T132, T140, T144, T145, T150, T151, T153)*
  - Acceptance: checks.test.ts (new), `checks` (new); `references`: rename, Cancel, Apply, undo; `comparison`: the cases that "Cases of the comparison set" of the specification gives to this task

### U36 (T155) — 4h [standard]
Paths: desktop/backend.py, desktop/checks/**, desktop/src/checks.ts, desktop/src/App.tsx, desktop/tests/**, justfile
- [ ] T155 Spelling with the packed dictionaries and `user.dic`; LanguageTool with its failure in the label line. *(after: T154)*
  - Acceptance: `checks` with a local LanguageTool server; native case: spelling, no check process after exit

## Milestone v1.7: Tables and menus on cards, installed
- **Deliverable:** A table on a card has cell editing, keys and menus. The text menu and the command keys work, with the formats, insertions and transforms. The installed app shows each construct of the comparison set.
- **Inspect:** `Follow step 3 of part 3 and part 6 of [quickstart.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/quickstart.md).`
- **Acceptance:** ``just install`. Budget: 17 hours.`
- **Budget:** 17h

### U37 (T156) — 1h [standard]
Paths: specs/003-shared-rendering/spec.md
- [ ] T156 Zettlr milestone 1.7 is delivered: [milestone 1.7](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/plan.md) of Zettlr-Pandoc.
  - Acceptance: The commits of Zettlr milestone 1.7 are on `develop` of Zettlr-Pandoc, and the record of its `just test-e2e` shows that it passed.

### U38 (T157) — 4h [standard]
Paths: desktop/src/menu.tsx, desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/tests/**, desktop/package.json, desktop/bun.lock
- [ ] T157 `menus.textItems`, `checks.suggest` and `tables.cellBindings`. The dependency on PE is updated. *(after: T125, T128, T146, T155, T156)*
  - Acceptance: `comparison`: the cases that "Cases of the comparison set" of the specification gives to this task

### U39 (T158) — 3h [standard]
Paths: desktop/tests/**
- [ ] T158 The cases of tables leave the list of waiting cases, in an editor and in a read-only field. *(after: T157)*
  - Acceptance: `comparison`: the cases that "Cases of the comparison set" of the specification gives to this task; `study-preservation`

### U40 (T159) — 3h [standard]
Paths: desktop/vite.config.ts, desktop/tests/**
- [ ] T159 Unused entries of MF/vite.config.ts go. The cases of the checks run. The list of waiting cases is empty and goes. *(after: T149, T158)*
  - Acceptance: `comparison` with every case of the set

### U41 (T161) — 4h [standard]
Paths: desktop/tests/native.py, desktop/tests/installation.py
- [ ] T161 `just install` and User Story 7 in the installed app. *(after: T159)*
  - Acceptance: native.py with the comparison text; `just install`

### U42 (T160) — 2h [standard]
Paths: desktop/README.md, README.md, TODO.md, docs/**, specs/001-in-app-review/**
- [ ] T160 Final state of the documents of the card app that FR-102 names. TODO.md goes when its conditions hold. *(after: T159, T161)*
  - Acceptance: reading of the diff
