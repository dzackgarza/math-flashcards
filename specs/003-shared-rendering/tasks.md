# Tasks for [shared rendering with the card app](https://github.com/dzackgarza/zettlr-pandoc/issues/254)

The specification is [spec.md](spec.md). PE is `packages/pandoc-editor/src` in Zettlr-Pandoc and MF is `desktop`. A name in backticks in "acceptance" is a scenario of `desktop/tests/`, and "(new)" marks a test that the task writes. "blocks", "links" and "text-and-tables" with a number are sections of the [contracts](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/contracts/).

<!-- itree-task-document:v1:start -->

## Milestone v1.0: One editor for each field

Deliverable: A field of a card is one editor document, and its `tikzcd` diagrams show inside it. This closes issue 13.

Inspect: Open a card with text above and below a `tikzcd` diagram. Select across the diagram, copy and undo. Then study a card whose answer has images.

Acceptance: `just install`. Budget: 4 hours.

### Unit 1: T121

Paths: desktop/src/editor.tsx, desktop/src/App.tsx, desktop/src/study-screen.tsx, desktop/README.md, desktop/tests/**, justfile

Budget: 4h

- [X] T121 id = "T121"
    order = 0
    prerequisites = []
    requirements = ["FR-006","FR-102"]
    evidence = {"unit":"diagram-view.test.ts passes in desktop-source-test","app":"test-history 20261224T163349.938262Z-browser-editor, 20261224T163940.363434Z-browser-study-interface and 20261224T164227.607835Z-browser-quiver pass","installed":"20261224T165041.244298Z-native, 20261224T165144.770180Z-native-study, 20261224T165221.302246Z-native-update and 20261224T165501.508566Z-installed-study pass","install":"one just install in a container at 02685a1f4 exits 0; its 51 records are 20261224T162940.896097Z-boundaries to 20261224T165501.508566Z-installed-study"}
    goals = []
    description = "One editor document for each field: the work of [issue 13](https://github.com/dzackgarza/math-flashcards/issues/13), with its correction of the text on **View larger** (FR-102)."
    acceptance = "the acceptance criteria of issue 13; `editor`, `study-interface`, `quiver`; diagram-view.test.ts (new)"

## Milestone v1.1: Cards use the host and the settings of Zettlr

Deliverable: A card uses the owner's settings of Zettlr. Equations, headings, emphasis, code, quotes, lists, task boxes and rules show, take the cursor and edit as in Zettlr. Their menus and the command keys come in milestones 1.2 and 1.7.

Inspect: Read the evidence of the scenario `comparison` in `test-history/`. Then open a card with an equation and a list, and the same text in Zettlr.

Acceptance: `just install`. Budget: 11 hours.

### Unit 2: T122

Paths: specs/003-shared-rendering/spec.md

Budget: 1h

- [ ] T122 id = "T122"
    order = 1
    prerequisites = []
    requirements = ["FR-002"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Zettlr milestone 1.1 is delivered: [milestone 1.1](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/plan.md) of Zettlr-Pandoc."
    acceptance = "The commits of Zettlr milestone 1.1 are on `develop` of Zettlr-Pandoc, and the record of its `just test-e2e` shows that it passed."

### Unit 3: T123

Paths: desktop/backend.py, desktop/src/bridge.ts, desktop/src/App.tsx, desktop/src/study-screen.tsx, desktop/tests/**, justfile

Budget: 2h

- [ ] T123 id = "T123"
    order = 2
    prerequisites = []
    requirements = ["FR-040","FR-041","FR-042","FR-043"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Action `settings` of the backend."
    acceptance = "settings.py (new)"

### Unit 4: T124

Paths: desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/tests/**, desktop/backend.py, desktop/src/bridge.ts, desktop/src/App.tsx, desktop/src/study-screen.tsx, desktop/src/App.css, justfile, desktop/package.json, desktop/bun.lock

Focused preparation: just desktop-dependencies

Budget: 4h

- [ ] T124 id = "T124"
    order = 3
    prerequisites = ["T121","T122","T123"]
    requirements = ["FR-001","FR-002","FR-003","FR-040","FR-041","FR-042","FR-048"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "`MF/src/editor-host.ts` with `ui`, `math` and `menus.show`. The app reads the settings at the start, gives them to `markdownEditor`, and shows a refusal in place of the fields. The dependency on PE is updated."
    acceptance = "`editor`, `settings` (new)"

### Unit 5: T125

Paths: desktop/tests/**, justfile

Budget: 4h

- [ ] T125 id = "T125"
    order = 4
    prerequisites = ["T122","T124"]
    requirements = ["FR-001","FR-004","FR-040","FR-048","FR-090"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Interpreter MF/tests/comparison.py, parameters of the test page, scenario `comparison` with a selector for sections and cases, and the list of the cases that wait (`desktop/tests/comparison-waiting.json`)."
    acceptance = "`comparison` (new): the cases that \"Cases of the comparison set\" of the specification gives to this task"

## Milestone v1.2: Document structure, labels and view modes on cards

Deliverable: A card with a labelled theorem, a fold, a footnote and a Mermaid figure looks and edits as the same text in Zettlr, and an equation has its menu. Preview, Raw and readability are controls above the fields.

Inspect: Follow steps 1, 2 and 13 of part 3 of [quickstart.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/quickstart.md).

Acceptance: `just install`. Budget: 15 hours.

### Unit 6: T126

Paths: specs/003-shared-rendering/spec.md

Budget: 1h

- [ ] T126 id = "T126"
    order = 5
    prerequisites = []
    requirements = ["FR-002"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Zettlr milestone 1.2 is delivered: [milestone 1.2](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/plan.md) of Zettlr-Pandoc."
    acceptance = "The commits of Zettlr milestone 1.2 are on `develop` of Zettlr-Pandoc, and the record of its `just test-e2e` shows that it passed."

### Unit 7: T127

Paths: desktop/src/references.ts, desktop/src/reference-dialogs.tsx, desktop/src/App.tsx, desktop/tests/**, justfile

Budget: 4h

- [ ] T127 id = "T127"
    order = 6
    prerequisites = ["T122"]
    requirements = ["FR-020","FR-023","FR-027"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Index over all decks with the live text of the open deck. A target opens its card, side and position. List of the uses of a key."
    acceptance = "references.test.ts (new), `references` (new): target in another deck, invalid open deck"

### Unit 8: T128

Paths: desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/tests/**, desktop/src/reference-dialogs.tsx, desktop/package.json, desktop/bun.lock

Focused preparation: just desktop-dependencies

Budget: 4h

- [ ] T128 id = "T128"
    order = 7
    prerequisites = ["T125","T126","T127"]
    requirements = ["FR-001","FR-026","FR-027"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "`documents.references`, `references.showUses`, and `references.createLabel` with its dialog. The dependency on PE is updated."
    acceptance = "`references`: count and list; `comparison`: the cases that \"Cases of the comparison set\" of the specification gives to this task"

### Unit 9: T129

Paths: desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/src/App.css, desktop/src-tauri/tauri.conf.json, desktop/vite.config.ts, desktop/tests/**

Budget: 3h

- [ ] T129 id = "T129"
    order = 8
    prerequisites = ["T125","T128"]
    requirements = ["FR-001","FR-021","FR-044","FR-047","FR-048"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "The settings of the constructs of Zettlr milestone 1.2 reach the editor, with the dark value of the view for Mermaid. Their cases leave the list of waiting cases."
    acceptance = "`comparison`: the cases that \"Cases of the comparison set\" of the specification gives to this task"

### Unit 10: T130

Paths: desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/tests/**, desktop/backend.py, desktop/src/bridge.ts, desktop/src/App.tsx, desktop/src/study-screen.tsx, justfile

Budget: 3h

- [ ] T130 id = "T130"
    order = 9
    prerequisites = ["T124","T128"]
    requirements = ["FR-044","FR-045","FR-046","FR-047"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Controls of the view mode in the line above the fields, `view.json`, values for Study."
    acceptance = "`view-modes` (new): both fields, restart, keys of one field; `study`"

## Milestone v1.3: Images, link previews and Study

Deliverable: An image of a card shows, opens, copies, and takes a new caption as in Zettlr. A link shows its target and its preview. Study shows the same rendering, and no control changes the deck. A link opens by Mod-click from milestone 1.5.

Inspect: Follow step 8 of part 3 of [quickstart.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/quickstart.md). Then study that deck and compare its bytes before and after.

Acceptance: `just install`. Budget: 14 hours.

### Unit 11: T131

Paths: specs/003-shared-rendering/spec.md

Budget: 1h

- [ ] T131 id = "T131"
    order = 10
    prerequisites = []
    requirements = ["FR-002"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Zettlr milestone 1.3 is delivered: [milestone 1.3](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/plan.md) of Zettlr-Pandoc."
    acceptance = "The commits of Zettlr milestone 1.3 are on `develop` of Zettlr-Pandoc, and the record of its `just test-e2e` shows that it passed."

### Unit 12: T132

Paths: desktop/backend.py, desktop/src/bridge.ts, desktop/tests/diagram-runtime.py, justfile

Budget: 4h

- [ ] T132 id = "T132"
    order = 11
    prerequisites = []
    requirements = ["FR-050","FR-051"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "The diagram job compiles every TikZ form; `render-diagram` gives the forms of FR-050 and the compiler log; rebuild of one figure."
    acceptance = "diagram-runtime.py with cases for `tikzpicture`, fenced TikZ, `.tikz` files, `\\input`, a failed figure"

### Unit 13: T133

Paths: desktop/backend.py, desktop/src/bridge.ts, desktop/src-tauri/**, desktop/vite.config.ts, desktop/tests/**, justfile

Budget: 2h

- [ ] T133 id = "T133"
    order = 12
    prerequisites = []
    requirements = ["FR-056"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Action `fetch-page` with a queue of its own."
    acceptance = "pages.py (new) against a local page server"

### Unit 14: T134

Paths: desktop/src/study-screen.tsx, desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/tests/**, desktop/src-tauri/capabilities/**, desktop/backend.py, desktop/src/bridge.ts, desktop/src-tauri/**, desktop/vite.config.ts, desktop/src/card-images.ts, desktop/src/image-source.ts, desktop/package.json, desktop/bun.lock

Focused preparation: just desktop-dependencies

Budget: 4h

- [ ] T134 id = "T134"
    order = 13
    prerequisites = ["T124","T131","T132","T133"]
    requirements = ["FR-001","FR-008","FR-055","FR-056","FR-060","FR-061","FR-064"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Groups `links` and `images`, and `tikz.render` over `render-diagram`. The editor of a card passes `access` `edit` and Study passes `read`. MF/src/card-images.ts goes. The dependency on PE is updated."
    acceptance = "`editor` against a local page server, `study-interface`, `offline`"

### Unit 15: T135

Paths: desktop/tests/**

Budget: 3h

- [ ] T135 id = "T135"
    order = 14
    prerequisites = ["T125","T134"]
    requirements = ["FR-001","FR-008","FR-055","FR-056","FR-060","FR-061","FR-064"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "The cases of links, images and read-only fields leave the list of waiting cases."
    acceptance = "`comparison`: the cases that \"Cases of the comparison set\" of the specification gives to this task; `study`, `study-preservation`"

## Milestone v1.4: Figures inside the field, and the preview pane

Deliverable: A field is one editor with its figures inside. Quiver and the visual editor change a figure. The preview pane shows the figure at the cursor. The citation formatter of milestone 1.5 runs in the app.

Inspect: Follow part 4 of [quickstart.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/quickstart.md).

Acceptance: `just install`. Budget: 24 hours.

### Unit 16: T136

Paths: specs/003-shared-rendering/spec.md

Budget: 1h

- [ ] T136 id = "T136"
    order = 15
    prerequisites = []
    requirements = ["FR-002"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Zettlr milestone 1.4 is delivered: [milestone 1.4](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/plan.md) of Zettlr-Pandoc."
    acceptance = "The commits of Zettlr milestone 1.4 are on `develop` of Zettlr-Pandoc, and the record of its `just test-e2e` shows that it passed."

### Unit 17: T137

Paths: desktop/backend.py, desktop/tests/tikz-edit-host.py, justfile

Budget: 4h

- [ ] T137 id = "T137"
    order = 16
    prerequisites = []
    requirements = ["FR-052"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Process `tikz-edit-host`."
    acceptance = "tikz-edit-host.py (new): open, save, two saves, absent command, close, end of input"

### Unit 18: T138

Paths: desktop/src-tauri/src/lib.rs, desktop/vite.config.ts, desktop/src/tikz-editor.ts, desktop/tests/tikz-editor.test.ts, justfile

Budget: 3h

- [ ] T138 id = "T138"
    order = 17
    prerequisites = ["T122","T123","T137"]
    requirements = ["FR-052"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Event path in Rust and in the browser build, and MF/src/tikz-editor.ts."
    acceptance = "tikz-editor.test.ts (new): the browser build's server with a small program as the editor (open, save, close, end of the server)"

### Unit 19: T139

Paths: desktop/src/quiver.tsx, desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/tests/**, desktop/package.json, desktop/bun.lock

Focused preparation: just desktop-dependencies

Budget: 4h

- [ ] T139 id = "T139"
    order = 18
    prerequisites = ["T125","T132","T134","T136","T138"]
    requirements = ["FR-001","FR-050","FR-051","FR-052","FR-054"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "`tikz.openEditor`, `closeEditor`, `onEditEvent`, `editorName`, `extract`, `onRendersChanged`. `openEditor` opens Quiver for `tikzcd` and the visual editor for `tikz`. The dependency on PE is updated."
    acceptance = "`comparison`: the cases that \"Cases of the comparison set\" of the specification gives to this task; `quiver`"

### Unit 20: T143

Paths: desktop/backend.py, desktop/package.json, desktop/bun.lock, desktop/src/citation-worker.ts, desktop/src/bridge.ts, desktop/src-tauri/src/lib.rs, desktop/vite.config.ts, desktop/tests/**, justfile, desktop/src-tauri/tauri.conf.json

Focused preparation: just desktop-dependencies

Budget: 4h

- [ ] T143 id = "T143"
    order = 19
    prerequisites = ["T123","T136","T139"]
    requirements = ["FR-030","FR-032"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Formatter in a web worker, actions `citation-source` and `store-citation-parse`, watch of the library files."
    acceptance = "citations.py (new), citations.test.ts (new), a case of native-study.py: the worker gives a citation in the window of the built app"

### Unit 21: T140

Paths: desktop/src/editor.tsx, desktop/src/App.tsx, desktop/src/study-screen.tsx, desktop/README.md, desktop/tests/**, justfile

Budget: 4h

- [ ] T140 id = "T140"
    order = 20
    prerequisites = ["T121","T139"]
    requirements = ["FR-006","FR-008"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "The figure of the package shows every diagram of a field. The widget of T121, `QuiverPreview`, `ReadOnlyDiagram`, `diagramTargets`, **View larger** and the display of a `q.uiver.app` address go. **New diagram** stays."
    acceptance = "`comparison`: the cases that \"Cases of the comparison set\" of the specification gives to this task; `quiver` with a small program as the visual editor, `study`, `study-draft`, `source-roundtrip`, `paired-cards`; native case: no editor process stays after exit"

### Unit 22: T141

Paths: desktop/backend.py, desktop/package.json, desktop/bun.lock, desktop/vite.config.ts, desktop/src/tikz-pane.tsx, desktop/src/App.tsx, desktop/src/bridge.ts, desktop/src-tauri/src/lib.rs, desktop/tests/**, justfile

Budget: 4h

- [ ] T141 id = "T141"
    order = 21
    prerequisites = ["T132","T136","T140"]
    requirements = ["FR-053"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Preview pane at the right of the fields; action `preview-diagram`."
    acceptance = "`tikz-pane` (new); `comparison`: the cases that \"Cases of the comparison set\" of the specification gives to this task; diagram-runtime.py: no new file in the store"

## Milestone v1.5: Citations, references, wikilinks and frames on cards

Deliverable: A citation, a cross reference, a footnote, a wikilink, a tag and a frame on a card show and open their tooltips as in Zettlr. A Mod-click follows each of them, and each link.

Inspect: Follow steps 5, 6, 7, 9 and 14 of part 3 of [quickstart.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/quickstart.md), then part 5.

Acceptance: `just install`. Budget: 23 hours.

### Unit 23: T142

Paths: specs/003-shared-rendering/spec.md

Budget: 1h

- [ ] T142 id = "T142"
    order = 22
    prerequisites = []
    requirements = ["FR-002"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Zettlr milestone 1.5 is delivered: [milestone 1.5](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/plan.md) of Zettlr-Pandoc."
    acceptance = "The commits of Zettlr milestone 1.5 are on `develop` of Zettlr-Pandoc, and the record of its `just test-e2e` shows that it passed."

### Unit 24: T144

Paths: desktop/backend.py, desktop/src/bridge.ts, desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/tests/**

Budget: 3h

- [ ] T144 id = "T144"
    order = 23
    prerequisites = ["T136","T143"]
    requirements = ["FR-031","FR-033","FR-034"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Bibliographies of the front matter of a deck, one notice for each file with a problem, action `attachment-access`."
    acceptance = "citations.py, citations.test.ts"

### Unit 25: T145

Paths: desktop/src/wikilinks.ts, desktop/src/App.tsx, desktop/src/search.ts, desktop/backend.py, desktop/src/bridge.ts, desktop/tests/**, justfile

Budget: 3h

- [ ] T145 id = "T145"
    order = 24
    prerequisites = ["T122","T127","T130"]
    requirements = ["FR-001","FR-024","FR-025","FR-045","FR-056"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Data for the next task: a `WikilinkIndex` over the decks, the search for a tag, and the allowed frame hosts in `view.json`."
    acceptance = "wikilinks.test.ts (new), `view-modes`: a stored frame host after a restart"

### Unit 26: T146

Paths: desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/tests/**, desktop/src/App.tsx, desktop/src-tauri/tauri.conf.json, desktop/vite.config.ts, desktop/package.json, desktop/bun.lock

Focused preparation: just desktop-dependencies

Budget: 4h

- [ ] T146 id = "T146"
    order = 25
    prerequisites = ["T127","T128","T134","T142","T143","T144","T145"]
    requirements = ["FR-001","FR-021","FR-023","FR-024","FR-025","FR-030","FR-031","FR-033","FR-034","FR-045","FR-056"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Groups `citations`, `wikilinks`, `tags` and `frames`, with `references.open`, `documents.wikilinks`, `documents.labels` over the index of T127, and group `completion`; `frame-src`. The dependency on PE is updated."
    acceptance = "`editor`, `references`: a followed reference and a followed wikilink; `offline`"

### Unit 27: T147

Paths: desktop/tests/**

Budget: 3h

- [ ] T147 id = "T147"
    order = 26
    prerequisites = ["T125","T146"]
    requirements = ["FR-001","FR-021","FR-023","FR-024","FR-025","FR-030","FR-031","FR-033","FR-034","FR-045","FR-056"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "The cases of citations, references, footnotes, wikilinks, tags, frames and the Mod-click leave the list of waiting cases."
    acceptance = "`comparison`: the cases that \"Cases of the comparison set\" of the specification gives to this task"

### Unit 28: T162

Paths: desktop/src/editor.tsx, desktop/src/editor-host.ts, desktop/src/App.css, desktop/tests/**, justfile

Budget: 2h

- [ ] T162 id = "T162"
    order = 27
    prerequisites = ["T125","T146"]
    requirements = ["FR-022","FR-060"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Completion of the labels in a card editor: a label of another deck, its panel with the rendered definition, the keys of the settings, the place of the list in the window, and no list in Study. Its cases leave the list of waiting cases."
    acceptance = "`references`: a label of another deck completed with its rendered panel; `comparison`: the cases that \"Cases of the comparison set\" of the specification gives to this task"

### Unit 29: T148

Paths: desktop/src/study-screen.tsx, desktop/src/editor-host.ts, desktop/tests/study-keys.py, desktop/tests/study-interface.py

Budget: 3h

- [ ] T148 id = "T148"
    order = 28
    prerequisites = ["T134","T146"]
    requirements = ["FR-062","FR-063"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Study: keys, focus and what a link, a reference, a wikilink and a tag do there (FR-062, FR-063)."
    acceptance = "`study-keys`, `study-interface`"

### Unit 30: T149

Paths: desktop/src/math.ts, desktop/src/review.tsx, desktop/src/problem-drawer.tsx, desktop/src/organize.tsx, desktop/src/App.tsx, desktop/src/problems.ts, desktop/tests/**

Budget: 4h

- [ ] T149 id = "T149"
    order = 29
    prerequisites = ["T134","T142","T146"]
    requirements = ["FR-007","FR-008"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "HTML conversion of the package for card text outside an editor. `previewHtml` and the delimiter table go."
    acceptance = "`workspace`, `paired-cards`, `full`, organization.py"

## Milestone v1.6: Rename and checks on cards

Deliverable: A label rename changes all decks after a preview. A field shows the findings of Flowmark, the TikZ compiler, the spelling check and LanguageTool on its own text.

Inspect: Follow steps 10 and 11 of part 3 of [quickstart.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/quickstart.md).

Acceptance: `just install`. Budget: 19 hours.

### Unit 31: T150

Paths: specs/003-shared-rendering/spec.md

Budget: 1h

- [ ] T150 id = "T150"
    order = 30
    prerequisites = []
    requirements = ["FR-002"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Zettlr milestone 1.6 is delivered: [milestone 1.6](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/plan.md) of Zettlr-Pandoc."
    acceptance = "The commits of Zettlr milestone 1.6 are on `develop` of Zettlr-Pandoc, and the record of its `just test-e2e` shows that it passed."

### Unit 32: T151

Paths: desktop/src/references.ts, desktop/src/reference-dialogs.tsx, desktop/src/organize.tsx, desktop/tests/**

Budget: 4h

- [ ] T151 id = "T151"
    order = 31
    prerequisites = ["T122","T127"]
    requirements = ["FR-026"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Rename of a key over all decks with preview and undo, as a dialog that takes a key and its new form."
    acceptance = "references.test.ts: the changes of each deck; organization.py: Apply and undo"

### Unit 33: T152

Paths: desktop/backend.py, desktop/checks/**, desktop/src-tauri/tauri.conf.json, desktop/tests/checks-host.py, justfile

Budget: 3h

- [ ] T152 id = "T152"
    order = 32
    prerequisites = ["T137"]
    requirements = ["FR-083"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Process `check-host` with its host test; dictionaries and `language_tool.py` as resources."
    acceptance = "checks-host.py (new)"

### Unit 34: T153

Paths: desktop/src-tauri/**, desktop/vite.config.ts, desktop/src/bridge.ts, desktop/tests/installation.py, desktop/tests/boundaries.py

Budget: 3h

- [ ] T153 id = "T153"
    order = 33
    prerequisites = ["T138","T152"]
    requirements = ["FR-083"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Event path, end at exit, installer."
    acceptance = "installation.py, boundaries.py"

### Unit 35: T154

Paths: desktop/src/references.ts, desktop/src/reference-dialogs.tsx, desktop/src/organize.tsx, desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/tests/**, desktop/src/checks.ts, desktop/src/App.tsx, justfile, desktop/package.json, desktop/bun.lock

Focused preparation: just desktop-dependencies

Budget: 4h

- [ ] T154 id = "T154"
    order = 34
    prerequisites = ["T125","T132","T140","T144","T145","T150","T151","T153"]
    requirements = ["FR-026","FR-083","FR-084","FR-085","FR-087"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "`references.renameKey` over the dialog of T151. Group `checks`: text of the deck with both fields, findings of Flowmark and TikZ in each field, counts in the label line. The dependency on PE is updated."
    acceptance = "checks.test.ts (new), `checks` (new); `references`: rename, Cancel, Apply, undo; `comparison`: the cases that \"Cases of the comparison set\" of the specification gives to this task"

### Unit 36: T155

Paths: desktop/backend.py, desktop/checks/**, desktop/src/checks.ts, desktop/src/App.tsx, desktop/tests/**, justfile

Budget: 4h

- [ ] T155 id = "T155"
    order = 35
    prerequisites = ["T154"]
    requirements = ["FR-083","FR-085","FR-086"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Spelling with the packed dictionaries and `user.dic`; LanguageTool with its failure in the label line."
    acceptance = "`checks` with a local LanguageTool server; native case: spelling, no check process after exit"

## Milestone v1.7: Tables and menus on cards, installed

Deliverable: A table on a card has cell editing, keys and menus. The text menu and the command keys work, with the formats, insertions and transforms. The installed app shows each construct of the comparison set.

Inspect: Follow step 3 of part 3 and part 6 of [quickstart.md](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/quickstart.md).

Acceptance: `just install`. Budget: 17 hours.

### Unit 37: T156

Paths: specs/003-shared-rendering/spec.md

Budget: 1h

- [ ] T156 id = "T156"
    order = 36
    prerequisites = []
    requirements = ["FR-002"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Zettlr milestone 1.7 is delivered: [milestone 1.7](https://github.com/dzackgarza/zettlr-pandoc/blob/develop/specs/002-shared-rendering/plan.md) of Zettlr-Pandoc."
    acceptance = "The commits of Zettlr milestone 1.7 are on `develop` of Zettlr-Pandoc, and the record of its `just test-e2e` shows that it passed."

### Unit 38: T157

Paths: desktop/src/menu.tsx, desktop/src/editor-host.ts, desktop/src/editor.tsx, desktop/tests/**, desktop/package.json, desktop/bun.lock

Focused preparation: just desktop-dependencies

Budget: 4h

- [ ] T157 id = "T157"
    order = 37
    prerequisites = ["T125","T128","T146","T155","T156"]
    requirements = ["FR-040","FR-080","FR-081","FR-082"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "`menus.textItems`, `checks.suggest` and `tables.cellBindings`. The dependency on PE is updated."
    acceptance = "`comparison`: the cases that \"Cases of the comparison set\" of the specification gives to this task"

### Unit 39: T158

Paths: desktop/tests/**

Budget: 3h

- [ ] T158 id = "T158"
    order = 38
    prerequisites = ["T157"]
    requirements = ["FR-001","FR-060","FR-080"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "The cases of tables leave the list of waiting cases, in an editor and in a read-only field."
    acceptance = "`comparison`: the cases that \"Cases of the comparison set\" of the specification gives to this task; `study-preservation`"

### Unit 40: T159

Paths: desktop/vite.config.ts, desktop/tests/**

Budget: 3h

- [ ] T159 id = "T159"
    order = 39
    prerequisites = ["T149","T158"]
    requirements = ["FR-001","FR-002","FR-090","FR-091"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Unused entries of MF/vite.config.ts go. The cases of the checks run. The list of waiting cases is empty and goes."
    acceptance = "`comparison` with every case of the set"

### Unit 41: T161

Paths: desktop/tests/native.py, desktop/tests/installation.py

Budget: 4h

- [ ] T161 id = "T161"
    order = 40
    prerequisites = ["T159"]
    requirements = ["FR-092"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "`just install` and User Story 7 in the installed app."
    acceptance = "native.py with the comparison text; `just install`"

### Unit 42: T160

Paths: desktop/README.md, README.md, TODO.md, docs/**, specs/001-in-app-review/**

Budget: 2h

- [ ] T160 id = "T160"
    order = 41
    prerequisites = ["T159","T161"]
    requirements = ["FR-102"]
    evidence = {"pending":"The task is not started."}
    goals = []
    description = "Final state of the documents of the card app that FR-102 names. TODO.md goes when its conditions hold."
    acceptance = "reading of the diff"

<!-- itree-task-document:v1:end -->
