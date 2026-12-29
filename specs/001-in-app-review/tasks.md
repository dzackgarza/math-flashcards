<!-- GENERATED FROM plan.json — DO NOT EDIT -->

# Tasks: In-App Review (dzackgarza/math-flashcards#2)

- **Feature:** `001-in-app-review`
- **Workflow:** `owner-sdd`

## Milestone v1.0: Tasks: In-App Review
- **Deliverable:** Tasks: In-App Review
- **Inspect:** `see plan.md`
- **Acceptance:** `just test`
- **Budget:** 117h

### U01 (T080) — 1h [standard]
- [x] T080 Open the owning GitHub issue of this feature, with the purpose of `specs/001-in-app-review/spec.md` in the repository's own words and a link to this directory. Each failing test commit that the commit hook rejects goes through the sanctioned route for red commits with this issue's number, and each issue that a later task opens refers to it. Owner: [issue #2](https://github.com/dzackgarza/math-flashcards/issues/2).
  - Acceptance: see spec.md and plan.md

### U02 (T001) — 1h [standard]
- [x] T001 Add `anki` with no version pin to the PEP 723 dependency block of `desktop/backend.py`, and confirm that `just desktop-dependencies` prepares an environment in which `import anki` succeeds
  - Acceptance: see spec.md and plan.md

### U03 (T003) — 1h [standard]
- [x] T003 In `justfile`, make the `desktop-test` recipe set `XDG_DATA_HOME` to a temporary directory beside its `XDG_CACHE_HOME` override, and add a `desktop-study-test` recipe that runs `desktop/tests/study.py` against `just desktop-web` with temporary `XDG_DATA_HOME` and `XDG_CACHE_HOME`
  - Acceptance: see spec.md and plan.md

### U04 (T060) — 1h [standard]
- [x] T060 Create `desktop/tests/boundaries.py` and a `desktop-boundaries` recipe in `justfile` that runs it and is part of `test-commit`: the test runs `uvx --from import-linter lint-imports` on `desktop/` and requires status 0; then, in a temporary copy of `desktop/study/` and `desktop/analysis/` with `desktop/.importlinter`, it adds one violating import at a time (an analysis imports `study`; an analysis imports `anki`; an analysis imports `backend`; the core imports `analysis`; one analysis imports another) and requires status 1 with the import named in the report for each. The test fails first because the packages and the contract file do not exist
  - Acceptance: see spec.md and plan.md

### U05 (T061) — 1h [standard]
- [x] T061 Create the packages `desktop/study/` and `desktop/analysis/` with `desktop/analysis/catalog/`, and `desktop/.importlinter` with `root_packages` `study` and `analysis`, `include_external_packages = True`, and three contracts (R17 of `specs/001-in-app-review/research.md`): forbidden `analysis` to `study`, `anki`, `backend`; forbidden `study` to `analysis`; independence of `analysis.catalog.*`. Make `desktop/backend.py` add its own directory to `sys.path` before it imports either package; T060 passes
  - Acceptance: see spec.md and plan.md

### U06 (T079) — 1h [standard]
- [x] T079 [P] Read the full text of each source that R19 of `specs/001-in-app-review/research.md` cites. Take each text from the Zotero library, or from an open-access copy found by its DOI; give the user the DOIs that have neither, to add to the library. A source whose full text is not obtained keeps the depth Abstract, and R19 gives each decision that depends on it alone the status Open. In `docs/learning-research.md`, set the depth of each to Full and correct its population, material, design, retention interval, and effect size from the paper, and remove an entry whose participants are school children; search for sources on the three decisions that R19 labels as defaults (target recall, learning steps, review order) and on spaced retrieval of advanced mathematics, and add what is found; correct the statuses of R19; open an issue for each learning decision whose status changes
  - Acceptance: see spec.md and plan.md

### U07 (T004) — 1h [standard]
- [x] T004 [P] Add study fixture decks in `desktop/tests/fixtures/study/`: two decks in one folder and one deck at the top level, with a macro equation, a TikZ-cd diagram, an image, deck tags, card tags, and at least twelve cards in total
  - Acceptance: see spec.md and plan.md

### U08 (T081) — 1h [standard]
- [x] T081 Apply constitution XII and FR-062 to the test runners and application operations: retain test context, logs, setup and nested timings in `test-history/`; write detailed application logs and operation timings under the XDG state directory; include child-process work and the source, runtime, and input context needed for comparisons. Use the existing Study evidence capture as the first caller. Classify the real user-story scenarios into tier 1 and milestone tiers, measure the complete tier 1 loop, and use a cost triage table at the owning design before optimizing any slow operation.
  - Acceptance: see spec.md and plan.md

### U09 (T062) — 1h [standard]
- [x] T062 Add a failing step to `desktop/tests/native.py`: with the built app running, a second launch of the same executable exits, one window exists afterward, and that window has the focus (FR-047, SC-015). Measure whether the test's display session has a D-Bus session bus; when it has none, start one for the test in the `desktop-native-test` recipe of `justfile`, and replace the matching entry of the Unmeasured section of `specs/001-in-app-review/research.md` with the result
  - Acceptance: see spec.md and plan.md

### U10 (T063) — 1h [standard]
- [x] T063 Add `tauri-plugin-single-instance` with version `*` to `desktop/src-tauri/Cargo.toml` and register it as the first plugin in `desktop/src-tauri/src/lib.rs`, with a callback that shows the main window and gives it the focus (R15); T062 passes
  - Acceptance: see spec.md and plan.md

### U11 (T007) — 1h [standard]
- [x] T007 Add `desktop-study-test` to `test-commit` in `justfile`, and create `desktop/tests/study.py` with the scenario harness (temporary workspace copied from `desktop/tests/fixtures/study/`, temporary data and cache directories, store inspection with the `anki` library, record inspection with Python's `sqlite3` alone) and failing steps for `study-open` through the bridge route: with no store on disk, a workspace gets a store directory named by a store ID with a `store.json` that lists the workspace path; the R9 settings hold (FSRS on, `applyAllParentLimits` on, `leechAction` 1, `reviewOrder` 7, `maxTaken` 9999); `record.sqlite3` uses the write-ahead log and has the tables and the `review` view of `specs/001-in-app-review/data-model.md`, a `schema` row, a `writer` row with the app release and the Anki version, a `store_event` row of kind `created`, and a `parameter_set` row with source `anki-default`; an unreadable `collection.anki2` gives `StoreUnreadable` with the path and stays unchanged; a store directory with `store.json` and no `collection.anki2` gives `StoreUnreadable` and gets no new collection; a store directory with `store.json` and no `record.sqlite3` gives `StoreUnreadable` and gets no new record (FR-019)
  - Acceptance: see spec.md and plan.md

### U12 (T008) — 1h [standard]
- [x] T008 Add failing steps to `desktop/tests/study.py` for store identity through the bridge route: with one store on disk, `study-open` for a workspace at another path returns `Unattached` with that store's paths, last use, and numbers of cards and grades, and creates nothing; `study-attach` with `existing` opens that store, adds the path to `store.json`, and writes a `store_event` row of kind `attached`; `study-attach` with `new` creates a second store and leaves the first unchanged; an unknown store ID gives `UnknownStore`
  - Acceptance: see spec.md and plan.md

### U13 (T009) — 1h [standard]
- [x] T009 [P] Declare the study values and the fourteen study requests of `specs/001-in-app-review/data-model.md` and `contracts/study-bridge.md` as Pydantic models in `desktop/study/values.py`, with `extra="forbid"`, native deck batches of at most eight, each `Timing` field 0 or more with no upper bound, `new_per_day` 0 to 9999, `reviews_per_day` 0 to 9999, and `desired_retention` 0.70 to 0.99
  - Acceptance: see spec.md and plan.md

### U14 (T010) — 1h [standard]
- [x] T010 [P] Declare the same values and requests as Zod schemas and inferred types in `desktop/src/bridge.ts`, with a typed `StudyError` and the two states of `StudyOpen`; `bunx tsc --noEmit` passes with no `any` or `unknown`
  - Acceptance: see spec.md and plan.md

### U15 (T011) — 1h [standard]
- [x] T011 Implement the store in `desktop/study/store.py`: directory `user_data_path("math-flashcards")/study/<store ID>`, `store.json` with the store ID and the attached paths, lookup of the store whose current path is the workspace path, creation only when no store exists or on `study-attach` with `new`, creation of `collection.anki2` and `record.sqlite3` only in the call that creates the store directory, the R9 settings before the first queue build, and the `StoreUnreadable` and `UnknownStore` errors
  - Acceptance: see spec.md and plan.md

### U16 (T012) — 1h [standard]
- [x] T012 Implement the learning record database in `desktop/study/record.py` with Python's `sqlite3`: creation of `record.sqlite3` with the tables and the `review` view of `specs/001-in-app-review/data-model.md`, the write-ahead log, the `schema` row, one `writer` row for each host start, the common columns (`at_ms`, `utc_offset_min`, `writer`), and one insert function for each table as the only write path; cite R12 of `specs/001-in-app-review/research.md` in the module comment as the reference
  - Acceptance: see spec.md and plan.md

### U17 (T013) — 1h [standard]
- [x] T013 Implement the host loop in `desktop/study/host.py` and the `study-host` command in `desktop/backend.py`: accept native study values; one JSON request per input line, one `{"ok": …}` response per output line, store held until input closes, and the `study-open` and `study-attach` actions with the count tree from `deck_due_tree()`; keep command-specific dependencies local to their commands
  - Acceptance: see spec.md and plan.md

### U18 (T014) — 1h [standard]
- [x] T014 Add the study route to `desktop/src-tauri/src/lib.rs`: every `study-*` action goes to one host process that starts on first use, serves one request at a time, restarts after an early exit, and stops at app exit; add the store's media folder to the asset scope from the `study-open` result and enable the asset protocol in `desktop/src-tauri/tauri.conf.json`
  - Acceptance: see spec.md and plan.md

### U19 (T015) — 1h [standard]
- [x] T015 [P] Add the same study route and a media route to the middleware in `desktop/vite.config.ts`; the T007 and T008 steps pass
  - Acceptance: see spec.md and plan.md

### U20 (T016) — 1h [standard]
- [x] T016 [US1] Add failing steps to `desktop/tests/study.py`: every fixture card is a new note whose GUID is its `card-id` after the window opens the workspace; the first card is reached from the open workspace in at most two actions (SC-001); **Study** shows a front with the back and grades hidden; Space reveals the back and four labelled grades; key 3 records one review log row and the stored interval agrees with the Good label; on later cards the keys 1, 2, and 4 each record their grade, and the stored interval agrees with the label of that grade (FR-007, SC-008); with an unsaved edit in the editor, **Study** saves the deck first and the session shows the saved text; the next card shows; counts decrease; a card graded Again returns after its learning delay; after the last card the screen states that study is complete and gives the number graded; a restart keeps every grade
  - Acceptance: see spec.md and plan.md

### U21 (T017) — 1h [standard]
- [x] T017 [US1] Add failing steps to `desktop/tests/study.py`: after a grade, `SIGKILL` of the host loses no review log row and no committed record row, and the next request starts a new host; a card with a macro equation, a TikZ-cd diagram, and an image renders all three through the shared editor renderer, with a screenshot in the run's directory under `test-history/`; each studied side uses the same native source as the editor (SC-007); the content record holds the exact saved front and back source, while the Anki note's GUID and sole `CardId` field equal the native card ID (FR-025); an equation with an undefined macro shows the TeX error
  - Acceptance: see spec.md and plan.md

### U22 (T018) — 1h [standard]
- [x] T018 [US6] Add failing steps to `desktop/tests/study.py` for the record of a presentation (FR-028, SC-009): after the first sync the record has a `card_change` row of kind `added` and a `content` row for each card; a session start writes a `session` row with its scope; after a wait of 2 s, a reveal, a wait of 1 s, and a grade, the `review` row has the time and offset, card ID, deck path, folder, deck title, deck tags and card tags, the front and back shown, session and position, kind, scheduler day, `reveal_ms` within 100 ms of 2000, `grade_ms` within 100 ms of 1000, the grade, four offered intervals of which the selected one agrees with the interval after, empty memory state before the first grade of a new card and a set memory state after it, target recall, parameter set, the daily limits, and the writer; its `revlog_*` values equal the store's review log row; with the focus away from the window for 2 s, `unfocused_ms` is within 100 ms of 2000; with the page clock advanced by 3 hours between reveal and grade, `grade_ms` is the full time and `revlog_time_ms` is Anki's limited value (SC-014); Escape with a card on screen leaves a `presentation` row with no `response` row and writes a `session_end` row with cause `left`
  - Acceptance: see spec.md and plan.md

### U23 (T019) — 1h [standard]
- [x] T019 [US6] Add failing steps to `desktop/tests/study.py` for the record as an independent source: a second read-only `sqlite3` connection reads every row while the app runs, and the next grade succeeds (FR-037); the four queries of `specs/001-in-app-review/contracts/learning-record.md` give the numbers that the scenario's grades imply (SC-011, SC-012); with the app stopped, grades and due-date changes made with the `anki` library appear after the next open as `response` rows with `recovered` set and empty times, and every review log row has a `response` row with the same nine values (FR-036); a session that a `SIGKILL` left open gets a `session_end` row with cause `recovered`; every table and column of the record's schema is named in `docs/study-record.md` (FR-038); the Study screen shows the path of the record, and it is the file that the scenario reads (FR-042)
  - Acceptance: see spec.md and plan.md

### U24 (T020) — 1h [standard]
- [x] T020 [US6] Add failing steps to `desktop/tests/study.py` for a moved workspace through the window (FR-041): after the workspace folder is renamed and opened, the window lists the existing store with its earlier path, last use, and numbers of cards and grades, no store directory is created, and the editor works; after the user attaches the store, the counts and every record row are as before the rename; in a second workspace the user selects a new store and the first store is unchanged
  - Acceptance: see spec.md and plan.md

### U25 (T064) — 1h [standard]
- [x] T064 [US6] Add failing steps to `desktop/tests/study.py` for editor views (FR-058): a card that is open in the editor for 2 s, until another card is selected, has one `editor_view` row with its card ID, its deck path, and `shown_ms` within 100 ms of 2000; with the focus away from the window for 1 s of that time, `unfocused_ms` is within 100 ms of 1000; the card that is open when a study session starts has a row; a workspace in the `Unattached` state writes no row
  - Acceptance: see spec.md and plan.md

### U26 (T021) — 1h [standard]
- [x] T021 [US1] Implement the add path of `study-sync` in `desktop/study/sync.py`: validate each native deck batch against its saved-source digest; create the Anki deck using the native path encoding in R5; add scheduling notes in one `add_notes` call with GUID and sole field `CardId` equal to the native ID; record source and media digests; write a `card_change` row of kind `added` and a `content` row holding native front and back source, retained `record-assets/` identity, media rows, and retained `record-media/` files; return `SyncResult` with `pending` against the full workspace inventory
  - Acceptance: see spec.md and plan.md

### U27 (T022) — 1h [standard]
- [x] T022 [US6] Implement in `desktop/study/session.py` the pure conversion of R13 from Anki's values (queued card, current and next states, card statistics, card after the answer, review log row) and the window's `Timing` to the `presentation` and `response` values of `specs/001-in-app-review/data-model.md`, with an empty value for each fact that was not observed
  - Acceptance: see spec.md and plan.md

### U28 (T023) — 1h [standard]
- [x] T023 [US1] Implement `study-begin`, `study-next`, `study-answer`, and `study-end` in `desktop/study/session.py` by the R10 call sequence: a `session` row at begin; the top card of the scope's queue with a `presentation` row written before the response; Anki's four labels; the three counts; `Finished` with `next_learning_seconds` from `congratulations_info()`; `StaleCard` when `presentation` is not the session's last presentation or its card is not the top card; `reveal_ms + grade_ms` as Anki's answer time; the `response` row after `answer_card()` returns; a `session_end` row at end and for each open session when the host's input closes
  - Acceptance: see spec.md and plan.md

### U29 (T024) — 1h [standard]
- [x] T024 [US6] Implement recovery at store open in `desktop/study/store.py`: one `response` row with `recovered` set for each review log row that has none, and one `session_end` row with cause `recovered` for each session that has none, by the pure comparison of review log IDs with `response` rows
  - Acceptance: see spec.md and plan.md

### U30 (T025) — 1h [standard]
- [x] T025 [P] [US1] Share the native card face from `desktop/src/editor.tsx` with Study: read-only presentation of authored source, the existing MathJax configuration and diagram renderer, and image resolution through each content version's media mapping
  - Acceptance: see spec.md and plan.md

### U31 (T026) — 1h [standard]
- [x] T026 [P] [US1] Create `desktop/src/study.ts`: the session state (unattached, front, revealed, finished, error); the timing of each card with `performance.now()` for the time to reveal and the time to grade, and with the window's visibility and focus events for the time without focus; native deck batches from saved source, `cards()`, source digests, and existing deck metadata; the sync loop that calls `study-sync` until each deck was tried (`pending` then counts only the decks that could not be applied) and reports progress; and the handling of `StaleCard` by fetching the current card
  - Acceptance: see spec.md and plan.md

### U32 (T027) — 1h [standard]
- [x] T027 [US1] Create `desktop/src/study-screen.tsx` and its styles in `desktop/src/App.css`: native front and back from the content record through the shared card face, four grade buttons with Anki's labels, session counts, the finished state, the store error states, the keys Space, 1 to 4, and Escape, and `study-end` when the user leaves and when the queue is finished
  - Acceptance: see spec.md and plan.md

### U33 (T028) — 1h [standard]
- [x] T028 [US1] Connect the screen in `desktop/src/App.tsx`: call `study-open` and run the sync loop at workspace open without blocking the editor, show sync progress, add **Study** to the workspace menu and the Ctrl-K commands, save pending edits before a session starts, and name the function **Study** everywhere (FR-027)
  - Acceptance: see spec.md and plan.md

### U34 (T029) — 1h [standard]
- [x] T029 [US6] Add to `desktop/src/study-screen.tsx` and `desktop/src/App.tsx` the attach list for the `Unattached` state (each store with its paths, whether its current path exists, last use, and numbers of cards and grades; **Attach** and **Start new**), and the paths of the learning record and the store with a command that opens the folder
  - Acceptance: see spec.md and plan.md

### U35 (T030) — 1h [standard]
- [x] T030 [P] [US6] Write `docs/study-record.md`: the location of the record and how to open it read-only; for each table and each column its meaning, unit, value coding, and the case in which it is empty; the `review` view; the guarantees of `specs/001-in-app-review/contracts/learning-record.md`; the mapping to the columns of the `anki-revlogs-10k` research data set; and the example queries
  - Acceptance: see spec.md and plan.md

### U36 (T065) — 1h [standard]
- [x] T065 [US6] Implement `study-viewed` in `desktop/study/session.py` with its insert function for `editor_view` in `desktop/study/record.py`
  - Acceptance: see spec.md and plan.md

### U37 (T066) — 1h [standard]
- [x] T066 [US6] Measure editor views in `desktop/src/study.ts` (the time a card is open and the time without focus, with `performance.now()` and the window's visibility and focus events) and send `study-viewed` from `desktop/src/App.tsx` when the card leaves the editor: another card is selected, the deck closes, a study session starts, the user returns to Study from an edit, or the window closes
  - Acceptance: see spec.md and plan.md

### U38 (T031) — 1h [standard]
- [x] T031 [US2] Add failing steps to `desktop/tests/study-changes.py`, each on a card that has a review log row and a due date set with `sched.set_due_date()`: an edit of the back in the editor reaches the store with the same due date; a move to another deck by a file edit on disk changes the Anki deck and keeps the review log; a deck rename, a deck merge, and a reorder of the cards in a deck keep each due date and review log (SC-004); a card deleted from its deck leaves the counts and is suspended in `Removed`; the same card pasted back has its due date; a new card appears as new; one `card-id` in two decks is named with both paths in the Problems list and its note stays with the first deck; a deck with invalid structure keeps its last synced cards; with a session open, a file edit on disk of the card on screen shows the new text of that card, and the removal on disk of the card on screen shows the next card
  - Acceptance: see spec.md and plan.md

### U39 (T032) — 1h [standard]
- [x] T032 [US2] Add failing steps to `desktop/tests/study-changes.py` for the record of deck changes: each content change, tag change, move, removal, and restore has one `card_change` row of its kind (FR-033); a card that is reviewed, edited, and reviewed again has two `review` rows with the earlier and the later back, and the earlier `content` row is unchanged (FR-030); an image replaced under the same file name leaves the earlier bytes in `record-media/`; `presentation` rows written before a move keep the earlier deck path; a note that has the tag `leech` keeps it when its card's tags change in the deck (FR-045)
  - Acceptance: see spec.md and plan.md

### U40 (T033) — 1h [standard]
- [x] T033 [US2] Add a failing step to `desktop/tests/study-changes.py`: `study-sync` on an unchanged workspace returns zero counts, changes no row of the collection, and writes no record row, and no sync step changes a schedule or a review log row (invariant 3)
  - Acceptance: see spec.md and plan.md

### U41 (T034) — 1h [standard]
- [x] T034 [US2] Implement the sync plan in `desktop/study/sync.py` as one function of native decks and a store snapshot (GUID to deck, content digest, deck and card tags, scheduler tags, suspended): adds, content and tag updates, moves, removals, restores, and duplicates, by the R6 rules for current and not-current decks
  - Acceptance: see spec.md and plan.md

### U42 (T035) — 1h [standard]
- [x] T035 [US2] Apply the plan in `study-sync` in `desktop/study/sync.py`: `update_notes(skip_undo_entry=True)` with the scheduler's tags kept, `set_deck`, suspend then move to `Removed`, move back then unsuspend, removal of an Anki deck under `Workspace` only after its cards have left it, removal of the deck record of a deleted file, one `card_change` row for each applied change, one `content` row with its media for each new front and back pair, and `failed` and `duplicates` in the result
  - Acceptance: see spec.md and plan.md

### U43 (T036) — 1h [standard]
- [x] T036 [US2] Trigger the sync loop in `desktop/src/App.tsx` after each successful save, after each file-watch refresh, and before a session starts; when the card on screen changed or left, show the current card
  - Acceptance: see spec.md and plan.md

### U44 (T037) — 1h [standard]
- [x] T037 [P] [US2] Show each duplicate `card-id` as a problem that names both decks in `desktop/src/problems.ts` and `desktop/src/problem-drawer.tsx`
  - Acceptance: see spec.md and plan.md

### U45 (T038) — 1h [standard]
- [x] T038 [US3] Add failing public-path steps in `desktop/tests/study-scopes.py`: workspace, folder, and deck counts preserve the native path hierarchy, including a file and folder with the same stem
  - Acceptance: see spec.md and plan.md

### U46 (T039) — 1h [standard]
- [x] T039 [US3] Add failing steps to `desktop/tests/study-scopes.py`: with cards made due through the `anki` library while the app is stopped, the tree shows the new, learning, and review counts on each deck and folder; a grade updates the deck and every folder above it; **Study** on a deck offers only its cards; **Study** on a folder offers the cards of every deck below it; the `session` row of each holds its scope
  - Acceptance: see spec.md and plan.md

### U47 (T040) — 1h [standard]
- [x] T040 [US3] Implement `study-counts` and the `UnknownScope` error in `desktop/study/store.py` and `desktop/study/session.py`, and the pure mapping from `Scope` and `DeckPath` to Anki deck names
  - Acceptance: see spec.md and plan.md

### U48 (T041) — 1h [standard]
- [x] T041 [US3] Show the three counts on each deck and folder of the tree in `desktop/src/App.tsx`, refresh them after each grade and each sync, and add **Study** to the deck and folder context menus with the matching scope
  - Acceptance: see spec.md and plan.md

### U49 (T042) — 1h [standard]
- [x] T042 [US4] Add failing steps to `desktop/tests/study-corrections.py`: Ctrl+Z after a grade removes the review log row and returns the card with its earlier state; the record still has the `response` row, has an `undo` row that refers to it, shows `undone_at_ms` in the `review` view, and has a new `presentation` row for the returned card (FR-031); key E opens that card in its deck in the editor; after an edit and a return the same card shows the new text; after that sync Undo is disabled and its tooltip gives the reason, and it is enabled again after the next grade; Undo also works after completion and on successive grades
  - Acceptance: see spec.md and plan.md

### U50 (T043) — 1h [standard]
- [x] T043 [US4] Implement `study-undo` and the `undoable` value in `desktop/study/session.py` from Anki's undo status: undo only when the last undo step is a grade, an `undo` row for the undone `response` row, `StaleCard` otherwise
  - Acceptance: see spec.md and plan.md

### U51 (T044) — 1h [standard]
- [x] T044 [US4] Add Undo (button and Ctrl+Z, with the disabled reason) and Edit (button and key E, with the return to the session) to `desktop/src/study-screen.tsx`, and the editor round trip to `desktop/src/App.tsx`
  - Acceptance: see spec.md and plan.md

### U52 (T045) — 1h [standard]
- [x] T045 [US5] Add failing steps to `desktop/tests/study-settings.py`: with new cards per day set to 3, a workspace session offers exactly 3 new cards and the root count shows 3; with reviews per day set to 2 and five cards made due through the `anki` library, a workspace session offers exactly 2 review cards; a higher target recall gives a shorter Good interval for a card in the same state; a target recall of 1.0 shows its bound and leaves the stored value; the settings remain after a restart; each change has a `setting_change` row with the earlier and the later value, and later `presentation` rows hold the later values (FR-034); three due review cards whose estimated recall differs are offered in ascending order of `before_retrievability` (FR-044); replace the `reviewOrder` entry of the Unmeasured section of `specs/001-in-app-review/research.md` with the result
  - Acceptance: see spec.md and plan.md

### U53 (T046) — 1h [standard]
- [x] T046 [US5] Implement `study-set-settings` in `desktop/study/settings.py`: `new_per_day` 0 to 9999, `reviews_per_day` 0 to 9999, `desired_retention` 0.70 to 0.99, `InvalidSettings` outside a bound, the one preset that all decks share, and one `setting_change` row for each value that changed
  - Acceptance: see spec.md and plan.md

### U54 (T047) — 1h [standard]
- [x] T047 [US5] Add the settings form to `desktop/src/study-screen.tsx` with the three fields, their bounds, and the count refresh after a change
  - Acceptance: see spec.md and plan.md

### U55 (T048) — 1h [standard]
- [x] T048 [US7] Call `compute_fsrs_params` and `evaluate_params_legacy` of the `anki` wheel on a collection in a temporary directory with dated review log rows written through the `anki` library's database handle, find the smallest history that Anki's fit accepts and the time the fit takes, and replace the two fit entries of the Unmeasured section of `specs/001-in-app-review/research.md` with the results
  - Acceptance: see spec.md and plan.md

### U56 (T049) — 1h [standard]
- [x] T049 [US7] Add failing steps to `desktop/tests/study-fit.py`: the fit on a store with no review states that the history is too small and changes nothing; with the history of T048 added while the app is stopped, the fit shows the fitted parameters, the number of reviews used, and Anki's two measures for the fitted and the current set; closing the fit without accepting changes nothing; accepting sets the preset's parameters, writes a `parameter_set` row with source `fit` and its measures and a `setting_change` row, and later `presentation` rows refer to the new set (FR-046)
  - Acceptance: see spec.md and plan.md

### U57 (T050) — 1h [standard]
- [x] T050 [US7] Implement `study-fit` and `study-apply-fit` in `desktop/study/settings.py` by R14: Anki's fit on the whole store, `evaluate_params_legacy` for both parameter sets, `NotEnoughHistory` for Anki's insufficient-data error and for a fit that used no review, the preset's `fsrsParams6` on apply, and the `parameter_set` and `setting_change` rows
  - Acceptance: see spec.md and plan.md

### U58 (T051) — 1h [standard]
- [x] T051 [US7] Add the fit command to the settings of `desktop/src/study-screen.tsx`: progress while the fit runs, both sets of measures, **Apply fit** and **Close fit**, and the `NotEnoughHistory` statement
  - Acceptance: see spec.md and plan.md

### U59 (T067) — 1h [standard]
- [x] T067 [US8] Add failing steps to `desktop/tests/study-statistics.py`: **Statistics** in the workspace menu lists the two analyses of `specs/001-in-app-review/contracts/analysis.md` with their titles and summaries, each summary and each column of a measure from grades has the words "self-graded" (FR-059), and the summary of `recall_by_folder` states that its result is about recall of the cards of the folder (FR-060); `recall_by_folder` shows, for each folder and month, the number of presentations, the share graded Again, and the mean time to reveal that the scenario's grades imply, equal to the first query of `contracts/learning-record.md`; `calibration` shows bands whose numbers of grades sum to the number of review grades that were not undone; with a session in progress, an analysis runs and the next grade is recorded; a dump of every record row is equal before and after each analysis runs (SC-019)
  - Acceptance: see spec.md and plan.md

### U60 (T068) — 1h [standard]
- [x] T068 [US8] Create `desktop/tests/analysis.py` and a `desktop-analysis-test` recipe in `justfile` that is part of `test-commit`. The test copies `desktop/backend.py`, `desktop/study/`, and `desktop/analysis/` to a temporary directory, calls the entry script there as the bridge does (one process and one JSON request for each action), and uses a record under a temporary `XDG_DATA_HOME`. Failing steps: `analysis-list` gives the catalog in the order of the titles; after one module is added to the temporary catalog, the list holds it, its result is the table that it returns, and the results of the earlier analyses are equal to those before (SC-018); a module that raises gives `AnalysisFailed` with its text, and the other analyses run; a module that executes an `INSERT` gives `AnalysisFailed` that names a read-only database, and every record row is equal afterward; a module that does not import is in the list with its `failure`; an unknown name gives `UnknownAnalysis`; a path outside the study data directory gives `RecordUnreadable`
  - Acceptance: see spec.md and plan.md

### U61 (T069) — 1h [standard]
- [x] T069 [US8] Implement `desktop/analysis/__init__.py`: the `Analysis`, `Column`, `AnalysisTable`, and `AnalysisError` values of `specs/001-in-app-review/data-model.md` as Pydantic models; the path rule and the read-only connection of `contracts/analysis.md`; the list of the catalog with `pkgutil.iter_modules`, with a `failure` for a module that does not import; and the run of one analysis. Cite the `sqlite3` URI documentation and R17 in the module comment
  - Acceptance: see spec.md and plan.md

### U62 (T070) — 1h [standard]
- [x] T070 [P] [US8] Implement `desktop/analysis/catalog/recall_by_folder.py`: title, summary, and one function from a read-only connection to the table of FR-056 for folders and months; the column label and the summary name the share as self-graded and the result as recall of the cards (FR-059, FR-060)
  - Acceptance: see spec.md and plan.md

### U63 (T071) — 1h [standard]
- [x] T071 [P] [US8] Implement `desktop/analysis/catalog/calibration.py`: title, summary, and one function from a read-only connection to the table of FR-056 for predicted against observed recall, in bands of `before_retrievability`; the column label and the summary name the observed recall as self-graded (FR-059)
  - Acceptance: see spec.md and plan.md

### U64 (T072) — 1h [standard]
- [x] T072 [US8] Add the `analysis-list` and `analysis-run` requests to the entry script `desktop/backend.py` and their Zod schemas to `desktop/src/bridge.ts`; both use the existing route of one process for each request, and neither reaches the study host; the T068 steps pass
  - Acceptance: see spec.md and plan.md

### U65 (T073) — 1h [standard]
- [x] T073 [US8] Create `desktop/src/statistics.tsx` and its styles in `desktop/src/App.css`: the list of analyses, the run of the selected one, one table renderer for every `AnalysisTable` with column names and units, and the failure of an analysis in place of its table; add **Statistics** to the workspace menu and the Ctrl-K commands in `desktop/src/App.tsx`; the T067 steps pass
  - Acceptance: see spec.md and plan.md

### U66 (T074) — 1h [standard]
- [x] T074 [P] [US8] Write `docs/analyses.md`: what an analysis is; the rules of `specs/001-in-app-review/contracts/analysis.md`; how to add one (one module and its test, and no other file); where the field reference of the record is (`docs/study-record.md`); and what to do when the record does not hold a needed fact (a core change that adds a table or a nullable column, never an analysis that writes)
  - Acceptance: see spec.md and plan.md

### U67 (T075) — 1h [standard]
- [x] T075 Add failing steps to `desktop/tests/study-copy.py`: with a session in progress, **Save a copy** in the Study settings, with a temporary directory, writes `math-flashcards-study-<time>/<store ID>/` with `store.json`, `collection.anki2`, `record.sqlite3`, `record-media/`, and `record-assets/`; `sqlite3` opens the copy's record and finds every row that was committed before the copy, and every retained media and rendering asset matches its recorded digest; the store's record has a `store_event` row of kind `copied` with that path; the next grade succeeds, and Undo is unavailable until it; a directory that does not exist gives `CopyFailed` with the cause, and the store is unchanged; after the app is stopped and started with an empty `XDG_DATA_HOME` in which the copy is placed under `math-flashcards/study/`, the window lists the copy, and after the user attaches it the counts and every record row equal those of the copy (SC-017)
  - Acceptance: see spec.md and plan.md

### U68 (T076) — 1h [standard]
- [x] T076 Implement `study-copy` in `desktop/study/store.py` by R18: close the collection and the record, copy the store directory with `shutil.copytree`, open both again, write the `store_event` row, and return `CopyFailed` with the store open and unchanged when the copy cannot be written
  - Acceptance: see spec.md and plan.md

### U69 (T077) — 1h [standard]
- [x] T077 Add **Save a copy** to the Study settings in `desktop/src/study-screen.tsx`, with the folder picker of the dialog plugin, progress while the copy runs, and the path of the finished copy
  - Acceptance: see spec.md and plan.md

### U70 (T078) — 1h [standard]
- [x] T078 Add a step to `desktop/tests/native.py`: the built app runs the study step with an empty directory as `HOME` and with `XDG_DATA_HOME`, `XDG_CONFIG_HOME`, `XDG_STATE_HOME`, and `XDG_CACHE_HOME` set to four directories inside it; afterward every file under that `HOME` is under one of the four directories; after the cache and state directories are removed and the app starts again, every record row is equal and the counts are as before (FR-048, SC-016). Add the same assertion for the bridge processes at the end of `desktop/tests/study.py`
  - Acceptance: see spec.md and plan.md

### U71 (T082) — 1h [standard]
- [x] T082 Create the main window in `desktop/src-tauri/src/lib.rs` with its webview data directory at `webview/` under the XDG cache directory, and set `"create": false` for the window in `desktop/src-tauri/tauri.conf.json`; `desktop/tests/native-study.py` finds no web cache file under the data directory (FR-048, R16 of `research.md`)
  - Acceptance: see spec.md and plan.md

### U72 (T052) — 1h [standard]
- [x] T052 Add failing steps to `desktop/tests/study-preservation.py`, then make them pass in `desktop/study/store.py`: the host writes an Anki backup to the store's `backups/` folder at open and at exit when Anki's backup interval allows, with a copy of the record made by `sqlite3.Connection.backup` under the same time, which `sqlite3` opens with the same rows in each table (FR-018); a record copy stays while the `.colpkg` of the same time stays and follows Anki's retention; **Rebuild cached data** leaves the store, its review log, and the record unchanged; a review card whose lapse count is one below Anki's leech threshold, graded Again, stays unsuspended, returns in the session, and has the tag `leech` (FR-024, FR-045); Anki's database check (`fix_integrity()`) reports no problem at the end of the scenario
  - Acceptance: see spec.md and plan.md

### U73 (T053) — 1h [standard]
- [x] T053 Extend `desktop/tests/study-changes.py`: every record row captured at the initial open and subsequent action boundaries is equal at the end, and no row is missing, across undo, edits, moves, removals, **Rebuild cached data**, and attachment after changing the workspace path (SC-010)
  - Acceptance: see spec.md and plan.md

### U74 (T054) — 1h [standard]
- [x] T054 Save the record that the scenario produces as `desktop/tests/fixtures/study/record-v1.sqlite3` with a dump of its rows beside it, and add a step to `desktop/tests/study.py`: the host opens a store that holds this record, every row equals the dump, and the `review` view reads it (FR-039, SC-013); add a step to `desktop/tests/analysis.py`: each analysis of the catalog runs on this record and returns a table; document in `docs/study-record.md` that this fixture is never regenerated
  - Acceptance: see spec.md and plan.md

### U75 (T055) — 1h [standard]
- [x] T055 [P] Exercise Study in `desktop/tests/native-study.py`: in the built window, start a session, grade cards, and confirm the review log rows and the `review` rows in the isolated store, with an image card visible through the asset protocol
  - Acceptance: see spec.md and plan.md

### U76 (T056) — 1h [standard]
- [x] T056 [P] Make `desktop/linux/install.py` copy `desktop/study/` and `desktop/analysis/` into the release beside the entry script, and make the release validation import `anki`, `study`, and `analysis` in the release environment and fail the candidate release when an import fails; extend `desktop/tests/installation.py` for it, and assert there that a store under the data directory, with its record, is unchanged by the installation of a new release (FR-017)
  - Acceptance: see spec.md and plan.md

### U77 (T057) — 1h [standard]
- [x] T057 [P] Document Study and Statistics in `desktop/README.md` (use, keys, settings, the fit, store and record location, saving a copy, attaching a store after a move or on a new machine, backups, the one running copy, where each kind of file is placed, test recipes) and record the `anki`, `tauri-plugin-single-instance`, and Import Linter dependencies and the three parts in `docs/desktop-dependency-survey.md`
  - Acceptance: see spec.md and plan.md

### U78 (T058) — 1h [standard]
- [x] T058 Run the manual table of `specs/001-in-app-review/quickstart.md` on the repository's `decks/` folder with a temporary `XDG_DATA_HOME`; replace the entries of the Unmeasured section of `specs/001-in-app-review/research.md` for the first-sync time, the save-to-review time, the copy time, and the record size with the measured values; the size of the record for each presentation and for a year at the initial limits replaces the estimate of plan.md and of the Assumptions of spec.md; the entry on a retained earlier release stays until an `anki` release changes the collection format; open an issue for each criterion that fails
  - Acceptance: see spec.md and plan.md

### U79 (T059) — 1h [standard]
- [x] T059 Run the tier 1 loop that T081 names, through `just test-tier1`, and confirm that it stays under five minutes with its setup (constitution V)
  - Acceptance: see spec.md and plan.md

### U80 (T083) — 1h [standard]
- [x] T083 The commit hook runs `just test-commit`, which runs `desktop-boundaries`. Add the interface check to `desktop/tests/boundaries.py`, with a violating case for each rule as the existing contracts have: the capability files under `desktop/src-tauri/capabilities/` grant the window no file-system permission other than `fs:allow-watch` and `fs:allow-unwatch`, and no SQL or shell permission; no file under `desktop/src/` imports a name from `@tauri-apps/plugin-fs` other than `watch`, or a SQL plugin module; and each `study-*` action that `desktop/src/` sends is an action of `contracts/study-bridge.md` per FR-057 (partial)
  - Acceptance: see spec.md and plan.md

### U81 (T084) — 1h [standard]
- [x] T084 After an answer that makes Anki add the `leech` tag, write a `card_change` row of kind `tags` whose `tags` include `leech` in `desktop/study/session.py`, keep `leech` in the `tags` of each later `card_change` and `presentation` row of the card in `desktop/study/sync.py`, add the failing step to `desktop/tests/study-preservation.py` first, and describe the value in `docs/study-record.md` per FR-045, `data-model.md` (partial)
  - Acceptance: see spec.md and plan.md

### U82 (T085) — 1h [standard]
- [x] T085 Add steps to `desktop/tests/study.py`: a card graded Again is shown again in the same session after its learning delay, per T016 (missing)
  - Acceptance: see spec.md and plan.md

### U83 (T086) — 1h [standard]
- [x] T086 Add steps to `desktop/tests/study.py`: the `review` row of a grade has the expected time zone offset, deck path, folder, deck title, tags, session, position, kind, scheduler day, target recall, parameter set, daily limits, and writer; Escape with a card on screen leaves its `presentation` row with no `response` row per T018, FR-028 (partial)
  - Acceptance: see spec.md and plan.md

### U84 (T087) — 1h [standard]
- [x] T087 Add steps to `desktop/tests/study.py` and, for the queries, `desktop/tests/study-timing.py`: every table and column of the record's schema is named in `docs/study-record.md`; the Study screen shows the path of the record and it is the file that the scenario reads; the calibration query and a query by deck of `contracts/learning-record.md` give the numbers that the grades imply per T019, FR-038, FR-042, SC-011 (missing)
  - Acceptance: see spec.md and plan.md

### U85 (T088) — 1h [standard]
- [x] T088 Add the file placement assertion of `desktop/tests/native-study.py` to the end of `desktop/tests/study.py` for the bridge processes per T078, SC-016 (missing)
  - Acceptance: see spec.md and plan.md

### U86 (T089) — 1h [standard]
- [x] T089 Add a scenario: a new store that is synchronized from the same decks has the same notes, deck placement, and content records as the first store per FR-012 (missing)
  - Acceptance: see spec.md and plan.md

### U87 (T090) — 1h [standard]
- [x] T090 Add a step to the offline native scenario: with Study open and a card graded, no process of the app opens a network connection per FR-043 (missing)
  - Acceptance: see spec.md and plan.md

### U88 (T091) — 1h [standard]
- [x] T091 Add a step to `desktop/tests/analysis.py`: a run of each analysis leaves the data, state, and cache directories with no new file other than logs, and a write to the record from an analysis fails per FR-053 (partial)
  - Acceptance: see spec.md and plan.md

### U89 (T092) — 1h [standard]
- [x] T092 Add a step to `desktop/tests/study-settings.py`: a session of one deck obeys the daily limits per FR-023 (partial)
  - Acceptance: see spec.md and plan.md

### U90 (T093) — 1h [standard]
- [x] T093 Make the finished screen show Anki's own statement of the cards studied today, from `Collection.studied_today()`, in place of the count that `desktop/study/session.py` computes with its own query; add the failing step to `desktop/tests/study.py` first per FR-006, Clarifications 2026-11-20 (partial)
  - Acceptance: see spec.md and plan.md

### U91 (T094) — 1h [standard]
- [x] T094 Find the cause of the intermittent failure of `just desktop-test study-timing` (the Study screen did not open; 1 failure in 6 runs at revision 720f869, evidence in `test-history/20261120T075735.992939Z-study-timing/`) and correct it with a failing test first per T018, SC-014 (partial). The intermittent failures of the commit gate (the `organization`, `workbench`, `study`, and `study-interface` scenarios) belong to this task.
  - Acceptance: see spec.md and plan.md

### U92 (T095) — 1h [standard]
- [x] T095 Compile each diagram of the saved decks before a card shows it: create one script job (`desktop/backend.py diagrams <workspace>`, FR-061), runnable from the `just compile-diagrams` recipe with the app closed, that finds the diagrams of a workspace with no current SVG in the cache and compiles them through the shared TikZ filter; make the app start that job at its start, on the user's request, and after the edit of a card ends (debounced), with no compile logic of its own; Study and the editor then show the cached SVG. Add the failing step to `desktop/tests/study.py` first: after the start pass ends, the diagram card is readable, and the 120 s wait for the diagram is gone per Clarifications 2026-11-20 (contradicts)
  - Acceptance: see spec.md and plan.md

### U93 (T096) — 1h [standard]
- [x] T096 Write the design in `research.md`, with alternatives and a recommendation for the user, for one owner of diagram files: the figures tree and TikZ filter of the Pandoc configuration hold and compile the diagrams, and a card refers to its diagram; state the effect on constitution I (Markdown decks are the only authored source) per Clarifications 2026-11-20 (missing)
  - Acceptance: see spec.md and plan.md

### U94 (T097) — 1h [standard]
- [x] T097 Create the scenario `desktop/tests/study-interface.py` and its entry in the `desktop-test` recipe of `justfile`. Add failing steps, in the real window, for the bottom bar of the Study screen (spec.md, Interface, Study screen): **Edit** is at the left of the bottom bar; before the reveal the remaining counts show as `N + L + R` above **Show Answer**, the count of the queue of the card on screen is underlined, and the three counts have the colours of the Deck tree counts table; after the reveal the counts do not show; the interval text is above each grade button; **Show Answer** has the focus each time a front appears (session start, after a grade, after Undo, after a return from an edit); **Good** has the focus after the reveal; four grade buttons of equal width with one style; keys 1 to 4 do nothing before the reveal; a long card scrolls between the fixed bars, and a reveal shows the rule at the top; the key caps of the grade buttons, **Show Answer**, **Undo**, **Edit**, and **Return to editor**, and no key cap on another button; Space with no button in focus reveals before the reveal and grades **Good** after it; a stopped core process during a session leaves the card with `Study could not continue`, and the record has the end with the cause `recovered` after the next start; Space and Enter on the revealed card grade Good; U undoes; O opens the Study settings (FR-003, FR-007, FR-008)
  - Acceptance: see spec.md and plan.md

### U95 (T098) — 1h [standard]
- [x] T098 Return the three facts that the interface needs, in `desktop/study/values.py` and `desktop/study/session.py`, and in the schema of `desktop/src/bridge.ts`: `queue` of the card on screen; `leech` in the result of a grade that made the card a leech; `learning_later`, `review_limit_reached`, and `new_limit_reached` of Anki's `congrats_info` in the finished result (`data-model.md`, `contracts/study-bridge.md`). No stored data changes. Add the failing assertions to `desktop/tests/study-preservation.py` (leech) and `desktop/tests/study-settings.py` (limits reached) first
  - Acceptance: see spec.md and plan.md

### U96 (T099) — 1h [standard]
- [x] T099 Make the bottom bar and the keys of `desktop/src/study-screen.tsx` and `desktop/src/App.css` pass T097
  - Acceptance: see spec.md and plan.md

### U97 (T100) — 1h [standard]
- [x] T100 Add failing steps to `desktop/tests/study-interface.py`, then make them pass in `desktop/src/study-screen.tsx`: the Finished state shows the five parts of the finished content in order, with the texts of spec.md for one and for many, for a scope with no card, for a learning card that returns, for a reached review limit, and for a reached new-card limit; the content is read again after 60 seconds, and a learning card that is ready then shows (FR-006)
  - Acceptance: see spec.md and plan.md

### U98 (T101) — 1h [standard]
- [x] T101 Add failing steps to `desktop/tests/study-interface.py`, then make them pass in the deck tree of `desktop/src/App.tsx` and `desktop/src/App.css`: the names **New**, **Learn**, and **Due**, the colours of the Deck tree counts table in the light and the dark scheme, and the count of a folder by the rule of that table (FR-008, FR-020)
  - Acceptance: see spec.md and plan.md

### U99 (T102) — 1h [standard]
- [x] T102 Add a failing step to `desktop/tests/study-interface.py`, then make it pass in `desktop/src/study.ts` and the sidebar of `desktop/src/App.tsx`: while the store is prepared, the sidebar shows `Preparing study cards (N of M decks)`, the order of the sidebar bottom, the alert with no close control that goes away with its last cause, and deck rows with no counts before the store gives them, with the number of deck files applied and their total; each other row of the Sidebar status table shows its text in its state, with the text for a store that the library cannot read (FR-063, SC-006)
  - Acceptance: see spec.md and plan.md

### U100 (T103) — 1h [standard]
- [x] T103 Add failing steps to `desktop/tests/study-interface.py`, then make them pass in `desktop/src/study-screen.tsx`: after Undo the message `Answer Card undone` shows; after a grade that makes the card a leech the message `Card was a leech.` shows; a disabled **Undo** gives the reason of spec.md for each of its four causes; the card that returns after Undo is readable; an enabled **Undo** has the tooltip `Undo the last grade`; with two causes the tooltip gives the most recent; a grade of an earlier session on the same scope can be undone, and the start of a session on another scope disables Undo; each notification closes after 3 seconds (FR-021, FR-045)
  - Acceptance: see spec.md and plan.md

### U101 (T104) — 1h [standard]
- [x] T104 Add failing steps to `desktop/tests/study-settings.py`, `desktop/tests/study-fit.py`, `desktop/tests/study-copy.py`, and `desktop/tests/study-statistics.py` for each row of the Study settings dialog, Choose a study store dialog, Statistics dialog, and Display formats of spec.md that the scenario does not assert (labels, bounds, messages, the two measures of the fit, the message for a history with no training item, the copy directory rules, the self-graded labels), then correct each difference in `desktop/src/`, with the number format of a whole number in a Statistics table, the order of the Study states of the sidebar, the message for a copy destination that is not absolute, the alert of a failed dialog action, the disabled list while an analysis runs, the order of the analysis list by the code points of the titles, the closed dialog and the unopened session after **Attach** and **Start new**, the fit result that shows again when the dialog opens again and that **Close fit** removes, the copy message with the path of the made directory, the labels **Apply fit** and **Close fit**, the absence of **Apply fit** for an unchanged parameter set, and the texts `Study store`, **Open study store folder**, and `Saving the study store…` (FR-023, FR-041, FR-046, FR-050, FR-059, FR-060)
  - Acceptance: see spec.md and plan.md

### U102 (T105) — 1h [standard]
- [x] T105 Add a failing step to `desktop/tests/study-corrections.py`, then make it pass: when the card on screen changed in the store, the Study screen shows the current front of that card in a new presentation, or the next card when the card is gone; the step produces the `StaleCard` answer through a deck change that the window has not read (spec.md, States of the Study screen)
  - Acceptance: see spec.md and plan.md

### U103 (T106) — 1h [standard]
- [x] T106 Add a step to `desktop/tests/study-copy.py`: after a session with grades, a settings change, and a backup, every file of learning data is under the one store directory, and a copy of that directory alone attaches with the same counts, responses, settings, and parameter sets (FR-049)
  - Acceptance: see spec.md and plan.md

### U104 (T107) — 1h [standard]
- [x] T107 Add a failing step to `desktop/tests/workbench.py`, then make it pass: with no `pandoc` on the `PATH` of the bridge, an action that needs it shows the app's failure banner with the cause that the program lookup reports, and the editor keeps the text (FR-063)
  - Acceptance: see spec.md and plan.md

### U105 (T108) — 1h [standard]
- [x] T108 Add a step to `desktop/tests/study-keys.py`: every action of the Keys table of spec.md works with the keyboard alone, in the Study screen, the Statistics dialog, and each dialog of Study, with no pointer action between the start of the session and its end (FR-007, SC-001)
  - Acceptance: see spec.md and plan.md

### U106 (T109) — 1h [standard]
- [x] T109 Bring `desktop/README.md` and `docs/study-record.md` in line with spec.md, Interface: the keys, the names of the counts, the place of the record block, and the finished content
  - Acceptance: see spec.md and plan.md

### U107 (T110) — 1h [standard]
- [x] T110 Add failing steps to `desktop/tests/study-interface.py`, then make them pass: the top bar has the title **Study** and, in order, **Study settings**, **Undo**, **Return to editor**; the card area shows the deck path, the rule between the faces, faces of the height of their content, `Loading diagram…` while a diagram request runs, and no timer; **Open study store folder** shows the record file in the file manager; the Opening state, the action-failed state, and the Editing from Study state show what spec.md states, with Escape, the selection of another card, the selection of another deck, a return after the card was removed or after its ID changed, and the `editor_view` row of an **Edit** and **Return to Study** round trip (FR-058); the selection of a deck or a card in the sidebar, and of a deck in the action list, during the Front, Revealed, and Finished states leaves Study (cause `left` with a card on screen) and opens the editor; **Undo**, **Edit**, **Study settings**, and **Return to editor** are disabled while a grade is sent; the context menu of a deck row in focus opens with Shift+F10; a core process that stops during an edit from Study leaves the editor in use; each entry control is in its place and is disabled while the store is prepared; a key of the Study screen does nothing while it repeats, with a modifier, while a grade is sent, and while a dialog is open; while a session is open, the **Study** item of a context menu is disabled, **Study** of the **Workspace** menu returns from an edit, the opening of another workspace ends the session with the cause of spec.md, and with a store that cannot be opened the selection of **Study** gives the Opening failed state; an image that cannot be shown gives each of the four texts of spec.md (spec.md, Interface)
  - Acceptance: see spec.md and plan.md

### U108 (T111) — 1h [standard]
- [x] T111 Add a failing step to `desktop/tests/quiver.py`, then make it pass in `desktop/src/quiver.tsx` and `desktop/src/App.tsx`: a card whose diagram has no cached SVG shows its text and does not start the diagram job; the job starts at the start of the app (on a first run, at the opening of the workspace that the user chooses), on **Compile diagrams**, and 2 seconds after the last save, and at no other time: not at the opening of another workspace during a run; **Compile diagrams** during a run gives exactly one more run after it, and no two jobs run at one time (FR-061, constitution II)
  - Acceptance: see spec.md and plan.md

### U109 (T112) — 1h [standard]
- [x] T112 Add a failing step to `desktop/tests/study-preservation.py`, then make it pass in `desktop/study/store.py`: when two stores have the path of the workspace as their current path, `study-open` opens the one whose attachment to that path is the latest (FR-041)
  - Acceptance: see spec.md and plan.md

### U110 (T113) — 1h [standard]
- [x] T113 Add steps: `desktop/tests/installation.py` installs a new release while the app of the earlier release runs, and the running copy keeps working until it closes; `desktop/tests/study-timing.py` sets the clock of the store past the next day start during a session, and the counts and the queue are those of the new day at the next card (Edge Cases)
  - Acceptance: see spec.md and plan.md

### U111 (T114) — 1h [standard]
- [x] T114 Add steps to `desktop/tests/diagram-runtime.py` and `desktop/tests/study.py`: after a bridge operation, `math-flashcards/diagnostics/` under the state directory holds a directory with `context.json` and an `events.jsonl` whose lines give the name, start, result, and elapsed time of the operation; the shell's `native/native.log` has a line for the operation (FR-062); with T081
  - Acceptance: see spec.md and plan.md

### U112 (T115) — 1h [standard]
- [x] T115 Run `just machine specs/001-in-app-review/machines/StudyLifecycle.cfg` in `just test-commit`, and add steps to `desktop/tests/study.py` that read the `session_end` row of a session for each cause of the model: left, finished, host-stopped, recovered (FR-032)
  - Acceptance: see spec.md and plan.md

### U113 (T116) — 1h [standard]
- [x] T116 Add steps: `desktop/tests/study-preservation.py` asserts that the record copy of a backup that Anki removed is in the system trash, and the names `backup-YYYY-MM-DD-HH.MM.SS.colpkg` and of the record copy beside it (FR-018); `desktop/tests/study-copy.py`, `desktop/tests/study-settings.py`, and `desktop/tests/study-fit.py` assert that an open session shows its card in a new presentation after a copy, a changed setting, and an applied fit (FR-050); `desktop/tests/native-study.py` asserts that `preferences.json` holds only the path of the last workspace (FR-048); the step of T114 asserts that `native.log` starts a new file at 40,000 bytes and that no log file is removed (FR-062); `desktop/tests/study-preservation.py` asserts a `store_event` row of kind `backed-up` for each backup (FR-018); `desktop/tests/study-timing.py` asserts that the time with the Study settings dialog open over a card is in the time to reveal and not in the time without focus (FR-028); `desktop/tests/study-statistics.py` adds an analysis module while the app runs and asserts that the next opening of the dialog lists it; `desktop/tests/study-preservation.py` asserts that Escape on **Choose a study store** does what **Keep editing** does
  - Acceptance: see spec.md and plan.md

### U114 (T117) — 1h [standard]
- [x] T117 Make the `desktop-dependencies` recipe of `justfile` print the installed release of `anki` beside the release of spec.md, External sources, and state when they differ, so that a failure of the Interface tests after a new release has its cause on screen (Edge Cases); add a step to `desktop/tests/study-core.py` that reads each value of the Scheduler settings table of spec.md from a new store and compares it with the table
  - Acceptance: see spec.md and plan.md

### U115 (T118) — 1h [standard]
- [x] T118 Add steps: `desktop/tests/study-changes.py` prepares two deck files that hold one card ID in one first preparation and asserts that the deck whose path comes first keeps the card, and that no other change of the second deck file reaches the store until the duplicate is corrected; it gives one deck file two cards with one ID and asserts the Problems entry and that the store keeps the earlier state of the deck (FR-015); `desktop/tests/native-study.py` runs the bridge with `XDG_DATA_HOME` unset, empty, and relative, and asserts the default directory each time (FR-048); `desktop/tests/workbench.py` removes the TikZ filter from the bridge and asserts the failure banner with its cause (FR-063); `desktop/tests/diagram-runtime.py` asserts the cache file name `dzgtikz-<SHA-1>.svg` and that a change of each input of the digest gives a new name (FR-061)
  - Acceptance: see spec.md and plan.md

### U116 (T119) — 1h [standard]
- [x] T119 Add a failing step to `desktop/tests/study-copy.py` for a copy that fails after it wrote files (a destination that becomes read-only during the copy): the destination holds no part of the copy, the part that was written is in the system trash, and the dialog shows the cause; make it pass in `desktop/study/store.py` if it fails (FR-050)
  - Acceptance: see spec.md and plan.md

### U117 (T120) — 1h [standard]
- [x] T120 Add a failing step to `desktop/tests/study.py`, then make it pass in `desktop/study/record.py`, `desktop/study/session.py`, `desktop/src/study.ts`, and `specs/001-in-app-review/data-model.md`: a presentation that ends with no grade (left, edited, replaced) has in the record whether the back was shown, its time to the reveal, and its time without focus; the columns are new and no existing row changes (FR-028, constitution VI)
  - Acceptance: see spec.md and plan.md
