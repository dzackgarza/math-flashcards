# Implementation Plan: In-App Review

**Branch**: `main` (no feature branch; feature directory `specs/001-in-app-review`) | **Date**: 2026-11-16 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-in-app-review/spec.md`

**Owning issue**: [dzackgarza/math-flashcards#2](https://github.com/dzackgarza/math-flashcards/issues/2). The issue owns the plan, the tasks, the progress, and the evidence. This directory holds the design artifacts that the issue refers to.

## Installed Study

The [task list](tasks.md) groups the completed work by the actions a learner can perform. The [original checklist](https://github.com/dzackgarza/math-flashcards/blob/88c67870046eeea7f77036540db488139e2b9653/specs/001-in-app-review/tasks.md) retains the original order, requirement map, test conditions and implementation evidence. The [delivery record for issue 2](https://github.com/dzackgarza/math-flashcards/issues/2#issuecomment-8032659895) covers all 117 tasks and the installation of `02685a1f4`. Each inspection refers to that implemented behaviour.

## Summary

The desktop app gains a **Study** function: spaced-repetition study of the cards in the
saved Markdown decks, scheduled by Anki's own code, with a complete and permanent record
of the user's learning. The purpose is a personal learning system for one person over a
career (constitution, Purpose); Anki is adapted and reused for it, not copied.

The bridge adds the PyPI `anki` wheel and one long-lived host process that holds an Anki
collection for the workspace. A state-based sync keeps one scheduling note for each
native `card-id`, so edits, moves, and renames keep the scheduler history. The app's existing
card parser supplies native front and back source. The shared editor renderer displays
it. A new React screen shows the Study interface that the specification states
(spec.md, Interface): Anki's arrangement of the bottom bar, counts, grades, and finished
content, and the app's own top bar, record block, and dialogs.

Beside the collection, the host writes the learning record: an append-only SQLite
database that the app owns. It holds each presentation of a card with its content, subject,
measured times, grade, and scheduler state, and each session, card change, undo, and
settings change. The user reads it with standard data tools while the app runs. A store
belongs to a workspace and attaches to a new path on the user's choice. The user fits
the scheduler's parameters to this history with Anki's own fitting code.

The app has three parts (constitution, principle IX). The core is the Python package
`desktop/study/`: the host, the store, and the only writer of the record. The analyses
are the Python package `desktop/analysis/`: each is one module that receives a read-only
connection to the record and returns a table, and the **Statistics** dialog lists and
shows them. The interface is the window. A new analysis is one new module; it changes no
core file and no stored data. Import contracts in the commit gate check the boundaries.

The app runs as one copy, enforced by the Tauri single-instance plugin, so one host is
the only writer of the store. Every file is placed by the XDG Base Directory
Specification. The user saves a complete copy of a store to a chosen directory from
inside the app.

## Technical Context

**Language/Version**: Python ≥ 3.12 (bridge; the prepared runtime is 3.14), TypeScript with React (window), Rust (Tauri 2 shell), Lua (Pandoc filters)

**Primary Dependencies**: `anki` (PyPI wheel, new), Python's `sqlite3` (standard library, for the learning record and for the read-only connection of the analyses), `tauri-plugin-single-instance` (new), Import Linter (new, commit gate only, through `uvx`), Pydantic, filelock (guards the derived data and the caches of the bridge, not the store), platformdirs, `@dzack/pandoc-editor`, the existing Lezer Pandoc parser, MathJax 4, Mantine, Zod, Tauri 2; for the generated study contract, json-schema-to-typescript and Ajv (build only)

**Storage**: One store for each workspace under `user_data_path("math-flashcards")/study/<store ID>/`: an Anki collection (SQLite) with its media folder, the learning record `record.sqlite3` (SQLite, schema owned by the app, rows only inserted) with `record-media/` and `record-assets/`, `store.json`, and `backups/` with Anki `.colpkg` files and record copies

**Testing**: Tier 1 covers real user stories and meaningful branches through Playwright and the prepared bridge, plus type and boundary checks; `just test-tier1` runs it. The commit hook runs only the commit checks (`test-commit`), because a commit hook is bounded to its changed-file checks and test suites belong to explicit recipes. Tier 2 covers the built Linux app under Xvfb and broader combinations at milestones; `just test-acceptance` runs it with tier 1, and the native recipes run with the release build. The table Test tiers assigns each scenario. Tests follow `test-guidelines`; internal assertions do not replace real-path evidence.

**Target Platform**: Linux desktop (Tauri/WebKitGTK), one user, one machine, one running copy

**Project Type**: Desktop app

**Constraints**: No network at run time, except a remote image that a card names (FR-030); the learning record never leaves the machine; no row of the record is updated or deleted; the record's schema only grows; installed releases are immutable; dependency changes retain package-manager lockfiles; the complete tier 1 loop under five minutes; Anki is AGPL-3.0-or-later; an analysis has a read-only connection and imports no core code; every file outside the workspace is under its XDG base directory

**Scale/Scope**: 3,537 cards in 79 decks (2026-12-05); a record that grows for decades (330 bytes of row content for each graded presentation, about 36 MB a year at the initial limits; research.md, Measured on the full workspace); a catalog of analyses that grows for decades; one new screen (Study) and three new dialogs (Study settings, Choose a study store, Statistics); fourteen study actions and two analysis actions; one new process type

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Check | Result |
| --- | --- | --- |
| Purpose | The feature is built for one person's learning over a career. It records more than Anki records, changes Anki's review order and answer-time limit for that purpose (R9), and omits Anki's sync, editor, add-ons, and sharing. | Pass |
| I. Markdown decks are the only authored source | `study-sync` derives scheduling identities from native card IDs in the decks. The scheduler history and the learning record are user data: they live in the user data directory (R4), have backups, and are outside **Rebuild cached data**. The record keeps the content of each card as shown; it is a history of what the user saw, not an authored source of cards. | Pass |
| II. Native cards, shared rendering, direct Anki integration | Study uses the native card source returned by `cards()` and the shared editor renderer, with the app's MathJax, active macros, diagrams, and recorded media. The core calls Anki's library directly for scheduling; its notes contain the stable card ID as their sole field. | Holds: one diagram job (`compile-diagrams`, `just compile-diagrams`) compiles through the shared TikZ filter; the app starts it at the start of the app, on request, and 2 s after the last save; Study and the editor show its SVGs or read the cache only (`TIKZ_CACHE_ONLY`) |
| III. Dependencies before hand-written code | Scheduling, queues, undo, counts, backups, the database check, and parameter fitting are Anki calls. The sync plan compares native card IDs and source versions with the store. SQLite owns record storage, concurrent reads, and backup; the reference for permanence is the xAPI statement model, and the reference for scheduling fields is Anki's review log and the public research data set (R12). The editor's existing parser and renderer own card content. `anki` has no version pin. | Pass, with the record schema for the user's approval |
| IV. Fail loudly | Unreadable store, failed copy, failed analysis, unknown store, stale card, invalid settings, too little history, and render failures each reach the window with their cause. No empty store replaces an unreadable one or an unattached one. No import path for earlier history. The record has no migration: its schema only grows, as principle VI requires. | Pass |
| V. Proof through the real application path | `desktop/tests/study.py` drives the real window and bridge, reads the real store, and reads the real record with `sqlite3` alone. The native scenario proves the host route. Each story's test is committed before its implementation. The tier 1 loop took 265.8 s, under the limit of 300 s (Timing triage). | Closed: T081, T059 |
| VI. The learning record is complete, permanent, and open to analysis | Complete: each presentation, response, undo, session, card change, and settings change is a row (FR-028 to FR-035); each fact is written when it occurs, before the step that depends on it (schema version 4); rows that Anki has and the record lacks are recovered at open with the presentation and times of the sent grade (FR-036). Permanent: the host has no update or delete statement; a store attaches to a new path (FR-041); backups include the record. Independent: a second database in a documented format, readable without the app and without Anki. Additive: a `schema` table and a committed first-version fixture that every later release must read. Open: SQLite, a `review` view, `docs/study-record.md`, and the mapping to the research data set. Private: no study action calls Anki's sync or opens a connection; this is tested by T090. Scheduling: ascending retrievability and tag-only leeches (R9). | Pass |
| VI, easy to keep and covers every act of learning | The store directory is the whole of a workspace's learning data. `study-copy` writes a complete copy to a chosen directory, and a copy attaches on any machine (R18). The specification's table names, for each action that bears on learning, the git history or the record row that holds it; a card that opens in the editor is a new `editor_view_start` row, and its end is an `editor_view` row (FR-058). | Pass |
| VII. One person, one running copy | The single-instance plugin gives the focus to the running window (R15). One host is the only writer of the store for the life of the running copy, and an update takes effect at the next launch. | Pass |
| VIII. XDG Base Directory placement | R16 gives the directory of each file. The feature writes learning data under the data directory and writes no result of an analysis to a file; a result that a later analysis stores is a cache file (R16). The shell creates the web view with its data directory under the cache directory (R16, T082). | Pass |
| IX. Three parts with a small blast radius | Core in `desktop/study/`, analyses in `desktop/analysis/`, interface in `desktop/src/` (R17). An analysis has a read-only connection, runs outside the host, and returns a generic table that the Statistics dialog renders, so a new analysis is one module. Import Linter contracts in the commit gate forbid imports across the boundary. The record holds facts, not results, so an analysis change needs no migration. | Closed: T083. The commit hook runs `just test-commit`, which runs the contracts and the interface check of `desktop/tests/boundaries.py`. |
| X. Learning decisions rest on published research | R19 gives, for each learning decision of the feature, its sources in `docs/learning-research.md` and a status. Supported: recall before reveal, spaced reviews up to 1 year, relearning, the recorded time to reveal. Inference: increasing intervals, the adaptive schedule, and no setting aside. Default that no source establishes: target recall 0.9, the learning steps, the review order, and the subjects that a session mixes. Contrary evidence: recall in thought with a self-assigned grade, for definition cards; FR-059 and FR-060 state the limit in each analysis. Reading depth is recorded per source in the register. T079 requires full texts and qualifications before dependent learning decisions are accepted. | Closed: T079 |
| XI. Research becomes durable repository knowledge | Technical choices and alternatives belong in `research.md`; learning evidence belongs in `docs/learning-research.md`; dependency choices belong in `docs/desktop-dependency-survey.md`. Update the owner before accepting dependent work. | Pass at each decision |
| XII. Durable logs, timing history, and measured optimization | Study scenarios retain revision, source and fixture digests, elapsed time, nested Python profiles, and diagnostics under `test-history/`. Application operations need XDG state logs and timings; broader test runners need the same durable evidence. | Closed: T081 |
| Technical constraints | `uv` and `bun` only; no run-time network except a remote image that a card names (FR-030); releases stay immutable, and the running copy keeps its host on its own release. | Pass |

**Post-design check**: The design in `research.md`, `data-model.md`, and `contracts/`
adds no violation. One risk stays open and is not a violation: a retained earlier release
may fail to open a store that a newer `anki` upgraded (R1). The failure is visible
(`StoreUnreadable`), and the learning record does not depend on Anki's format.

One conflict between principles has the user's decision: dependencies have no version pin. Principle III says that
dependencies track their latest versions. Principle IX says that the core changes
rarely and only on purpose. A newer `anki` changes scheduling behaviour without a change
in this repository. The design records the Anki version on every row and keeps dated
backups; it does not pin `anki`.

**Facts the feature observes and does not record** (principle VI requires a reason for
each):

| Fact | Reason |
| --- | --- |
| Pointer movement, scrolling, and each key | No analysis in the purpose uses them, and they are not a measure of recall. The record holds the reveal and the grade, not the key or the click that made them. |
| That a dialog of the app was open over a card, and for how long | The time is in the time to reveal or to grade (FR-028). A setting change, a fit, and a copy that the dialog made are in the record with their times. |
| Keys and text in the editor between two saves | Each saved state of a card is recorded, and each time a card is open in the editor is recorded with its duration (FR-058). The text between saves is not a state that the user kept. |
| Search text | A search gives a list. The card that the user opens from it is recorded as an editor view. |
| Which analysis the user ran, and when | Reading a statistic is not an act of learning or recall. The analysis part cannot write the record, by design. |
| The rendered pixels of a card | Native front and back source, the asset identity, and retained media describe the presentation. |

## Project Structure

### Documentation (this feature)

```text
specs/001-in-app-review/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── study-bridge.md
│   ├── learning-record.md
│   └── analysis.md
├── checklists/
│   └── requirements.md
├── machines/
│   ├── StudyLifecycle.tla   # the lifecycle of a session and of a store
│   └── StudyLifecycle.cfg   # the checked model
└── tasks.md
```

### Source Code (repository root)

```text
desktop/
├── backend.py               # entry script: anki dependency, the study-host command, the analysis-list and analysis-run commands
├── diagnostics.py           # operation events and profiles under the XDG state directory
├── study/                   # new: THE CORE. The only writer of learning data
│   ├── values.py            #   typed study values and requests
│   ├── store.py             #   store identity, open, attach, counts, recovery, backups, copy
│   ├── record.py            #   the record's schema and its insert functions
│   ├── sync.py              #   the sync plan and its application
│   ├── session.py           #   sessions, next card, answer, undo, the conversion to record values
│   ├── settings.py          #   scheduling settings and the fit
│   └── host.py              #   the request loop of the host process
├── analysis/                # new: THE ANALYSES. Read-only
│   ├── __init__.py          #   the table value, the read-only connection, the list, the run
│   └── catalog/             #   one module for each analysis
│       ├── recall_by_folder.py
│       └── calibration.py
├── .importlinter            # new: the import contracts between the parts
├── src/                     # THE INTERFACE
│   ├── bridge.ts            # requests to the backend; Zod schemas of the other actions
│   ├── generated/           # study types and validators, generated from study/values.py
│   ├── study-screen.tsx     # new: study screen, attach list, settings, record location, copy, fit, finished state
│   ├── study.ts             # new: session state, timing of reveal, grade, focus, and editor views, sync loop, count tree mapping
│   ├── statistics.tsx       # new: list of analyses and one renderer for every result table
│   ├── editor.tsx           # shared native card face for editing and study
│   ├── quiver.tsx           # diagram display from the cache
│   ├── cards.ts             # native card input from the saved-source bridge
│   ├── problems.ts          # the Problems list, with duplicate card IDs
│   ├── problem-drawer.tsx   # the Problems drawer
│   ├── App.tsx              # entry points, tree counts, sync triggers, editor round trip, editor views
│   └── App.css
├── src-tauri/
│   ├── Cargo.toml           # tauri-plugin-single-instance
│   ├── capabilities/default.json  # the permissions of the window (FR-057)
│   ├── src/lib.rs           # single-instance plugin first; study route: one host process, one request at a time, media scope
│   └── tauri.conf.json      # asset protocol for the store's media folder
├── vite.config.ts           # the same study route and a media route for the browser build
├── tests/
│   ├── study.py             # new: browser scenario with a real store; reads the record with sqlite3
│   ├── study-*.py           # new: one browser scenario for each story (changes, scopes, corrections, draft, settings, fit, statistics, copy, preservation, keys, timing, interface, core)
│   ├── native-study.py      # new: the study scenario in the built window
│   ├── workbench.py         # the editor scenario; the failure banner of a missing program
│   ├── quiver.py            # the diagram scenario; the starts of the diagram job
│   ├── diagram-runtime.py   # the diagram job and its logs
│   ├── installation.py      # the installed release
│   ├── evidence.py          # keeps the log, timings, revision, and inputs of a test run in test-history/
│   ├── analysis.py          # new: the catalog through the entry script; an added, a failing, and a broken analysis
│   ├── boundaries.py        # new: each import contract rejects its violation
│   ├── native.py            # one study step and the second-launch step in the built window
│   └── fixtures/            # study fixture decks; the first-version record and its row dump
├── linux/install.py         # the release holds both packages; validation imports them and anki
└── README.md                # Study and Statistics sections; store and record location, attach, copy, backups

justfile                     # desktop-study-test, desktop-analysis-test, desktop-boundaries, machine; test-commit includes them; desktop-test isolates XDG_DATA_HOME
docs/desktop-dependency-survey.md   # anki, single-instance, and Import Linter entries; the three parts
docs/study-record.md                # new: every table and field of the learning record; research-format mapping; schema version 4 lands with the corrected meaning of a recovered response
docs/analyses.md                    # new: how to add an analysis, and the rules that it obeys
docs/learning-research.md           # the register of research sources; T079 raises its depth to Full

```

**Structure Decision**: The feature extends the existing desktop app in place, in three
parts (R17). The core is the package `desktop/study/`. The analyses are the package
`desktop/analysis/`. The interface is `desktop/src/`. `desktop/backend.py` stays the
entry script of every bridge process: it adds its own directory to `sys.path`, because
the shell runs it in isolated mode (R17), and it starts the host or runs one analysis.
A later analysis is one new file in `desktop/analysis/catalog/` and its test.
Native card input comes from `desktop/src/cards.ts`, through the saved-source bridge.

## Phases

| Phase | Content | Proof |
| --- | --- | --- |
| Foundation | The two packages and their import contracts; one running copy; native card IDs and source batches; `anki` dependency; typed study values on both sides; store identity, open, attach, and settings; the record database and its schema; host process and its two routes; test isolation | The boundary check rejects each violation; a second launch gives the focus to the first; `study-open` on a temporary data directory returns counts from a real collection through the real bridge route, and the record exists |
| US1 and US6 Study with a complete record | Sessions, `study-next`, `study-answer`, study screen, typesetting, media, first sync of all decks; every record field of a presentation and a response; measured times; editor views; recovery at open; attach list; record location; field reference | Quickstart steps for a session, durability, rendering, record fields, times, editor views, external read, queries, and the moved workspace |
| US2 Deck changes | Sync plan for update, move, rename, remove, restore, duplicate; triggers; card-change and content rows; scheduler tags kept | Quickstart steps for edits and file changes |
| US3 Counts and scope | Count tree in the deck tree; Study entry points on folder and deck | Quickstart steps for counts and scope |
| US4 Correction | `study-undo` with its `undo` row; editor round trip | Quickstart steps for Undo and Edit |
| US5 Load | Settings screen and bounds; setting-change rows; review order | Quickstart steps for limits, target recall, and order |
| US7 Fit | `study-fit`, `study-apply-fit`, fit screen, parameter-set rows | Quickstart steps for the fit |
| US8 Statistics | The analysis package, its two actions, the two first analyses, the Statistics dialog, the authoring guide | Quickstart steps for the list, the results, the unchanged record, a failing analysis, and an added analysis |
| Interface conformance | The built Study screen, deck tree counts, sidebar status, and finished content take the form of spec.md, Interface (tasks T097 to T119). The core returns three more facts to the interface: the queue of the card on screen, Anki's finished information, and whether a grade made the card a leech. No stored data changes | The `study-interface` scenario asserts each row of the Interface section in the real window |
| Convergence | The gate checks of the boundaries and of the lifecycle model, the tier classification and the logs, the full texts of the R19 sources, the intermittent failures (tasks T083 to T096) | The cause of each intermittent failure is recorded and corrected (T083 to T096) |
| Keeping the data | `study-copy`, **Save a copy**, a copy attached on an empty data directory | Quickstart steps for the copy |
| Finish | Backups with record copies, the first-version record fixture read by the host and by every analysis, file placement in an empty home directory, native step, installer validation, documentation, full-workspace measurements | `just test-commit`; the manual table in `quickstart.md` |

US1 and US6 are one phase: the bridge contract identifies a grade by its presentation
row, and a review that is not recorded in full is lost for all later analysis. The app
is not used on the real data directory before that phase is complete. US2 to US5, US7,
US8, and the copy each depend on that phase and not on each other. Each core story
writes its own record rows. US8 writes none.

## Local feedback and milestone checks

Routine edits use the affected scenario, type check, or incremental compile with prepared
dependencies. Each loop must finish in seconds or a few minutes. Dependency refreshes,
full release builds, installation, and full-workspace measurements run at these milestones:

| Milestone | Checks |
| --- | --- |
| Foundation complete | Build the native app and verify one running copy, the host route, store identity, and isolated data placement. |
| First complete Study session with permanent record | Verify the complete native save, study, grade, undo, and recovery path. |
| Feature release | The person runs `just test-release` (the native build and the native, update, and installation checks), `desktop-update`, and the full-workspace checks in T058. |

Study test runs retain evidence with the [test runner](../000-feedback-loop/spec.md#run-records): `run.json`
records the revision, working source hashes, fixture hashes, environment, result, preparation
time, and elapsed time; `python.pstats` records nested calls in the test process; `test.log`
records failures; native runs also retain WebKit diagnostics and the executable hash. The
Python profile includes waits for child processes but not their call stacks. The Study
host separately records operation events and nested Python profiles in XDG state; the
browser runner keeps the server log and releases the temporary application state. Each other test
recipe runs through `desktop/tests/evidence.py LABEL FIXTURES -- COMMAND`, which keeps the
same `run.json` with the command's output and wall time. Inside a browser scenario, a
Playwright trace gives the time of each action; `just trace-costs TRACE` sums it by kind
of action. Only `workbench.py` records a trace. A timing
optimization starts with the cost table required by constitution XII, in the design that
owns the operation.

### Test tiers

Tier 1 holds one browser scenario for each user story of `spec.md`, with the commit
checks. Each other scenario is in tier 2. Times are the `elapsed_seconds` of the named
run (2026-12-04, master between dbdcabbb and 4e781477b).

| Scenario | Recipe | Story | Tier | Seconds | Run |
| --- | --- | --- | --- | --- | --- |
| `study` and `study-core` | `desktop-study-test` | 1, 6 | 1 | 57.5 + 0.7 | `20261204T173717.223144Z-browser-study`, `20261204T164304.824865Z-study-core` |
| `study-changes` | `desktop-test` | 2 | 1 | 49.9 | `20261204T180114.845615Z-browser-study-changes` |
| `study-scopes` | `desktop-test` | 3 | 1 | 23.5 | `20261204T145031.422799Z-browser-study-scopes` |
| `study-corrections` | `desktop-test` | 4 | 1 | 19.3 | `20261204T153806.993124Z-browser-study-corrections` |
| `study-settings` | `desktop-test` | 5 | 1 | 33.1 | `20261204T163241.454131Z-browser-study-settings` |
| `study-fit` | `desktop-test` | 7 | 1 | 26.8 | `20261204T163315.329729Z-browser-study-fit` |
| `study-statistics` | `desktop-test` | 8 | 1 | 19.5 | `20261204T163539.233150Z-browser-study-statistics` |
| `analysis` | `desktop-analysis-test` | 8 | 1 | 3.4 | `20261204T105329.542118Z-analysis` |
| `study-duplicates` (duplicate card IDs, FR-015) | `desktop-test` | 2 | 2 | 27.1 | `20261204T180042.844456Z-browser-study-duplicates` |
| `study-timing` | `desktop-test` | 1 | 2 | 16.3 | `20261204T163733.007768Z-browser-study-timing` |
| `study-draft` | `desktop-test` | 1 | 2 | Not measured | |
| `study-copy` | `desktop-test` | 6 | 2 | 21.3 | `20261204T170727.255409Z-browser-study-copy` |
| `study-preservation` | `desktop-test` | 6 | 2 | 22.6 | `20261204T162842.521892Z-browser-study-preservation` |
| `study-keys` | `desktop-test` | 1 | 2 | 22.8 | `20261204T134901.171321Z-browser-study-keys` |
| `study-interface` | `desktop-test` | 1, 3, 4 | 2 | 133.9 | `20261204T153412.361529Z-browser-study-interface` |
| `full` | `desktop-test` | Editor | 2 | 158.8 | `20261204T173318.540535Z-browser-full` |
| `startup` | `desktop-test` | Editor | 2 | Not measured | |
| `editor` | `desktop-editor-test` | Editor | 2 | 5.6 | `20261204T113759.357908Z-browser-editor` |
| `source-roundtrip.test.ts`, a scan of every deck in `decks/` | `desktop-corpus-test` | Editor | 2 | 19.8 | `20261204T175203.230794Z-source` |
| `missing-pandoc` | `desktop-test` | Editor | 2 | 16.6 | `20261204T173014.883413Z-browser-missing-pandoc` |
| `quiver` and `diagram-runtime` | `desktop-diagram-test` | Editor | 2 | 72.5 + 16.0 | `20261204T160056.679489Z-browser-quiver`, `20261204T164557.376186Z-diagram-runtime` |
| `organization` | `desktop-organization-test` | Editor | 2 | 70.4 | `20261204T105415.508203Z-organization` |
| `native-study` | `desktop-native-study-test` | 1, 6 | 2, release build | Not measured | |
| `installation` | `desktop-install-study-test` | 1 | 2, release build | Not measured | |

`just test-tier1` took 265.8 s at a load average of 7.2 to 9.1 (T059; Timing triage).

### Timing triage

Read the named run's `run.json`, source hashes, and profiles before reusing a
measurement. Refresh this table when the owning operation changes. A card shows the
SVG that the diagram job returned (T095). A test-driver timeout is not a product performance requirement.

| Operation | Cost per call | Multipliers | Aggregate cost | Priority | Remedy or boundary | Remaining measured cost |
| --- | --- | --- | --- | --- | --- | --- |
| Empty-home diagram request, including initial LuaTeX font discovery | 33.42 s in `20261117T042647.108160Z-diagram-runtime` | One cold font cache per isolated environment; later requests reuse that cache | 33.42 s for the cold request | Milestone setup; within the local minutes limit | Keep generated TeX state in XDG cache; the diagram job compiles, never a shown card (T095) | 33.42 s |
| Cache-only diagram request (`render-diagram`, `TIKZ_CACHE_ONLY=1`) | 0.80 to 0.87 s, of which 0.66 s is the backend's Python start (measured 2026-11-20) | Each diagram a card or editor shows | One request per shown diagram | High: a shown card | The diagram job returns each SVG; the viewer shows it from memory and requests only a source that the last job did not compile | 0 s for a diagram of the last job; 0.80 to 0.87 s for a diagram that the last job did not return (the measurement of this row) |
| Native release build | 121.19 s in `20261117T042842.781308Z-native-study-backups-build` | One build per integration milestone | 121.19 s per milestone | Deferred from ordinary edit loops | Browser checks use the prepared backend; native checks share the milestone executable | 121.19 s |
| Tier 1 loop, `just test-tier1` | 315.0 s wall at a load average of 6.6 to 7.0 after 0011b3a35 (2026-12-05, runs `20261204T175157*` to `T175637*`); 265.8 s at 7.2 to 9.1 after the rows below (runs `20261204T180442*` to `T180841*`) | Once at each tier 1 check | 265.8 s; the limit is 300 s (constitution V) | Low: under the limit | The rows below price its parts | 265.8 s |
| In tier 1: start of each browser scenario (the evidence run outside the scenario's own run) | 4.3 to 5.1 s; 6.2 to 7.6 s before `WAIT_ON_INTERVAL=100` | 7 scenarios | 33 s | Medium: a test cost | start-server-and-test polled every 2 s (`twoSeconds` in its `src/index.js`) for a server ready in 0.3 s; the recipe now polls every 100 ms | 33 s |
| In tier 1: `study-changes` body | 58.3 s, of which `duplicate_ids` 15.4 s (its Python profile) | Once | 58.3 s | High: the largest scenario | The duplicate-ID error branch moved to the tier 2 scenario `study-duplicates`; the body then took 45.1 s (`20261204T180119.197015Z-study-changes`) | 45.1 s |
| In tier 1: `study` body | 50.7 s | Once | 50.7 s | High | 5.5 s of it are fixed waits that the timing steps measure; no trace yet | 50.7 s |
| In tier 1: `source` (`bun test`, two runs) | 19.8 and 21.4 s | Once | 41.2 s | Medium | The 19.8 s run is one test that scans all 79 decks of `decks/` through Pandoc; a corpus scan is a milestone check, so it moved to `desktop-corpus-test` in tier 2 | 21.4 s |
| `browser-full` (`workbench.py`) | 110 s | Once per loop | 110 s | High: largest part | Rows below, from its trace | 110 s |
| In `browser-full`: waits for an Anki package build (`.toolbar .status`) | 1.9 s | 11 waits | 20.9 s | Medium: an app cost, not a test cost | Measure the backend's `generate` in the bridge diagnostics before any change | 20.9 s |
| In `browser-full`: fixed sleeps (`wait_for_timeout`) | 0.2 s | 48 calls | 9.7 s | High: a pure test cost | Wait for the observable condition that each sleep stands for | 9.7 s |
| In `browser-full`: workspace checks (`.workspace-progress`) | 1.0 s | 11 waits | 11.4 s | Medium | Measure the `checks` request per deck | 11.4 s |
| `browser-study` (`study.py`) | 58 s | Once per loop | 58 s | High | No trace yet; record one, then price its parts | 58 s |
| `browser-quiver` (`quiver.py`) | 57 s | Once per loop | 57 s | High | No trace yet | 57 s |
| `organization` | 51 s | Once per loop | 51 s | High | No trace yet | 51 s |
| `source` (`bun test`, 4 files, 16 tests) | 48 s | Once per loop | 48 s | High | Bun's per-test times, from `bun test --reporter=junit` | 48 s |
| Other recipes (`test`, `desktop-frontend`, `boundaries`, `analysis`, `editor`, browser install) | 28 s in total | Once per loop | 28 s | Low | None | 28 s |
| Workspace checks of the full workspace (`.workspace-progress` to **Workspace checks complete**; `desktop-test startup` waits 120 s) | 228.1 s at 7ef9b86ef, load average 4.7 to 6.1; the page was idle 164.5 s of it (CDP CPU profile). 223.0 s with the Study preparation off; 213.4 s with duplicate detection off | One `backgroundTurn` per card in the search and Problems passes (3,537 cards each), and one parse of every checked deck by `duplicateProblems` at each per-deck update (18.4 to 20.0 s of CPU) | 228.1 s; the `startup` scenario failed (`test-history/20261204T201847.962250Z-browser-startup/`) | High: an acceptance failure | `backgroundTurn` keeps working while the idle deadline has time left (the Background Tasks API pattern, MDN "Using the Background Tasks API"): 115.4 s. The problem list is computed once per change of checked results, and each checked deck keeps its card identities: 78.3 s at a load average of 6.7 to 8.4. `startup` passed: `test-history/20261204T204542.618180Z-browser-startup/`, background checks 84.0 s | 78.3 s |

The feature's research synthesis belongs in `research.md`, with learning evidence in
`docs/learning-research.md` and dependency choices in `docs/desktop-dependency-survey.md`.
Each implementation decision cites its owning synthesis. New evidence updates that owner
before dependent work is accepted (constitution XI).

## Risks

| Risk | Evidence | Handling |
| --- | --- | --- |
| First sync time of the full workspace | 69.8 s for 79 decks (research.md, Measured on the full workspace) | Batched sync with progress |
| A long-lived process is new to the shell | `lib.rs` starts one process for each request | The route owns start, restart after exit, and stop at app exit; the native scenario proves it |
| A newer `anki` changes the collection format | Inferred | `StoreUnreadable` names the cause; Anki backups allow recovery; the learning record is a separate database in the app's format |
| The record and the collection have no common transaction | Two SQLite files | The `grade_intent` row, with the presentation and the times, is written before Anki gets the grade, and the `response` row after Anki stores it. At each open, a review log row that the record lacks gives a marked `response` row, matched to its `grade_intent` row by the ID of the review log row; an interrupted undo gives its `undo` row |
| A later change breaks earlier record rows | Principle VI forbids it | A committed first-version record and its row dump; each later host must read it with every row equal |
| The record's size over decades | Estimated, not measured | Measure in the Finish phase; content and media are stored once for each version, not for each presentation |
| Anki's fit does not run in the wheel, or needs more history than a test can prepare | Measured (R14): the fit runs in the wheel, and one training item is enough | Closed by T048 |
| The record leaves the machine | A negative property | The host calls no sync function and opens no connection. The offline scenario of T090 asserts that no process of the app opens a network connection |
| Tests write to the real history | `desktop-test` gives each run its own data, state, cache, and configuration directories (T003) | The Foundation changes the recipe before the window opens any store |
| Tier 1 feedback time | The complete tier 1 loop must stay under five minutes | Measure setup and nested work, fix repeated costs from a triage table, and run broader evidence at milestones |
| A later agent puts an analysis into the core, or a core call into an analysis | Analyses are added all the time, by agents | The import contracts fail the commit; the analysis connection is read-only; `docs/analyses.md` and the repository `AGENTS.md` state the rule |
| An analysis needs a dependency that conflicts with the core's | One environment for both packages (R17, alternative C) | Not handled now. A separate environment for the analyses is the next step when the first conflict occurs |
| A newer `anki` changes the core's behaviour with no change in this repository | Principle III against principle IX | Decided: no version pin (the user's rule that dependencies track their latest versions). The record names the Anki version on each row, and the store has dated backups. The specification states the interface and the scheduler values at a fixed Anki revision, so a newer Anki does not change the requirement |
| The second-launch step needs a D-Bus session in the native test | Measured (R15) | Closed by T062 |
| The time of a copy for a large store, during which the host answers no request | Not measured | Measure in the Finish phase; the window shows progress |

## Complexity Tracking

| Principle | State | Reason | Closed by |
| --- | --- | --- | --- |
| X | Closed. The research register records reading depth and limits for each cited source, and R19 rests on the full texts. | A learning decision needs its relevant full texts and a supported conclusion or explicit default. | T079 before implementing the learning decision that consumes it |
| V | Kept. `just test-tier1` took 265.8 s at a load average of 7.2 to 9.1, under the limit of 300 s. | | T081, T059 |
| IX | Closed. `desktop/tests/boundaries.py` checks the boundary of the interface. | | T083 |
| XII | Kept. `study.py` and `diagram-runtime.py` assert the operation logs (T114); Test tiers classifies the scenarios. | | T081, T114 |
| VIII | Kept. The app writes under two directory names. A copy of the store goes to the directory that the user chose (FR-050), and a removed file goes to the system trash (FR-018, FR-050); both are outside the four directories by their purpose. | The shell library places the web view's data and the preferences file by the identifier of the app, `dev.math.flashcards`, and offers no other name (spec.md, FR-048). | Not closed |
| Technical constraint: deletion through the system trash | Kept. Anki's library removes its own backup files directly, and the app does what Anki does (constitution II). | A backup is a copy that the library makes and removes by its retention rule; the app moves the matching record copy to the trash (spec.md, FR-018). | Anki's backup retention |
| III and IX | Kept. `anki` has no version pin, and a newer `anki` changes the core's behaviour with no change in this repository. | The two principles disagree for this dependency. The user's rule that dependencies track their latest versions decides it. | Not closed |
