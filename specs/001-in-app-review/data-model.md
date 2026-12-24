# Data Model: In-App Review

This model fixes the vocabulary, the states, and the typed values before any task is
ordered. The core declares the study types as Pydantic models in
`desktop/study/values.py`, and the analysis package declares the analysis types in
`desktop/analysis/__init__.py`. `just desktop-contract` generates the frontend's study types
and validators from the Pydantic models, through JSON Schema. The build, the type check and
the dependency preparation run it, and no file of its output is written by hand. The
frontend declares the analysis types as Zod schemas in `desktop/src/bridge.ts`.

## Vocabulary

| Term | Meaning | Not to be confused with |
| --- | --- | --- |
| Study | The spaced-repetition function of this feature, and its name in the interface and in code (`study-*` actions, `study.tsx`). | **Review changes**, the existing comparison of a deck with its package (`review` action, `review.tsx`). |
| Card | One front and back pair in a deck file, identified by `card-id`. | An Anki card row. This model has one Anki card for each note. |
| Deck | One Markdown file in the workspace. | An Anki deck in the store, which also exists for each folder. |
| Store | The Anki collection, its media folder, and the learning record for one workspace. | The cache databases `builds.sqlite3` and `derived.sqlite3`. |
| Learning record | The append-only database `record.sqlite3` of everything the app observes about the user's learning. | Anki's `revlog` table, which the scheduler owns and which holds less. |
| Presentation | One showing of one card to the user, graded or not. | A grade. A presentation with no grade is still recorded. |
| Host | The long-lived bridge process that holds the store open. | A request process, which serves one request and exits. |
| Scope | What a session studies: the workspace, a folder, or a deck. | |
| Grade | The user's rating of one recall: Again, Hard, Good, or Easy. | |

## Identifiers

| Type | Raw type | Rule |
| --- | --- | --- |
| `CardId` | string | Not empty. Unique in the workspace. Equal to the note GUID in the store. The app creates it with `crypto.randomUUID()`; earlier IDs keep their form. |
| `DeckPath` | string | The existing bridge type: a path relative to the workspace that ends in `.md`, with no `.` or `..` part. |
| `Scope` | `{kind: "workspace"}` \| `{kind: "folder", path}` \| `{kind: "deck", path: DeckPath}` | Maps to one Anki deck name by R5 in `research.md`. |
| `Grade` | `"again"` \| `"hard"` \| `"good"` \| `"easy"` | Maps to Anki's `CardAnswer` ratings in that order. |
| `StoreId` | string | A UUID made when the store is created. Names the store directory. Independent of the workspace path. |
| `SessionId` | integer | The row ID of a `session` row. Returned by `study-begin`. |
| `PresentationId` | integer | The row ID of a `presentation` row. Returned with each card and sent back with its reveal, its grade, or its end. |
| `ViewId` | integer | The row ID of an `editor_view_start` row. Returned by `study-view-start` and sent back with the end of the view. |
| `ContentDigest` | `Digest` | The existing digest type, applied to a card's native front and back source, asset identity, and media digests. |

## Entities

### Card in the store (Anki note and card)

| Field | Source | Rule |
| --- | --- | --- |
| GUID | `CardId` | Never changes for a note. |
| `CardId` | Native card identity | The note's sole field; the app's learning record owns card content. |
| Tags | Deck tags and card tags | Set on each sync. Tags that Anki's scheduler set (`leech`) are kept. The record holds them too: the answer that adds `leech` writes a `card_change` row of kind `tags`, and each later `tags` value of the card includes it (FR-045). |
| Deck | From `DeckPath` | `Workspace::…` while the card is in a deck; `Removed` after removal. |
| Schedule | Anki | Written only by Anki's scheduler and undo. Sync never writes it. |

### Deck record

One record for each synced deck, in the collection's config.

| Field | Rule |
| --- | --- |
| `path` | `DeckPath` |
| `inputs` | Map from absolute input path to digest: the saved deck source and each referenced media file. |
| `assets` | Identity of the shared editor rendering assets retained in `record-assets/`. |

A deck is current when every recorded input has its recorded digest and the shared
editor assets have the recorded identity. A deck with no record is not current.

### Scheduling settings

| Field | Type | Constraint |
| --- | --- | --- |
| `new_per_day` | integer | 0 to 9999 (Anki's bound) |
| `reviews_per_day` | integer | 0 to 9999 (Anki's bound) |
| `desired_retention` | number | 0.70 to 0.99 (Anki's bound) |

The settings are one Anki preset shared by every deck. A value outside its bound is
rejected at the bridge boundary with an error; Anki's silent reset to the default is
never reached.

### Store

| Part | Rule |
| --- | --- |
| Directory | `user_data_path("math-flashcards") / "study" / StoreId` |
| `store.json` | The `StoreId`, the creation time, and each workspace path the store was attached to, with the time. The last entry is the current path. |
| `record.sqlite3` | The learning record. Created with the store. Rows are only inserted. |
| `record-media/` | Files that content versions refer to, each named by its digest. |
| `record-assets/` | Shared editor rendering assets retained by identity for content versions. |
| `collection.anki2` | Created only when the directory does not exist. An existing directory without a readable collection is an error (FR-019). |
| `collection.media/` | Anki's media folder. |
| `backups/` | Anki `.colpkg` backups, each with a copy of `record.sqlite3` beside it. |

The directory is the whole of the learning data of one workspace (FR-049). A copy of it
is a store.

### Learning record (`record.sqlite3`)

Every table has `id` (integer row ID), `at_ms` (UTC time in milliseconds),
`utc_offset_min` (the local offset at that time), and `writer` (a `writer` row). Rows
are only inserted. `docs/study-record.md` is the field reference for the user.

| Table | Fields beyond the common ones |
| --- | --- |
| `writer` | `app_release`, `anki_version`, `schema_version` |
| `schema` | `version`, `added` (the tables and columns that the version added) |
| `store_event` | `kind` (created, attached, backed-up, copied), `path` |
| `editor_view_start` | `card_id`, `deck_path` (one row for each time a card opens in the editor, written when it opens); added by schema version 4 |
| `editor_view` | `card_id`, `deck_path`, `shown_ms`, `unfocused_ms`, `view_start` (the `editor_view_start` row; added by schema version 4, empty in an earlier row) (one row for each view that ended, written when the card leaves the editor) |
| `session` | `scope_kind`, `scope_path` |
| `session_end` | `session`, `cause` (left, finished, host-stopped, recovered) |
| `content` | `digest` (`ContentDigest`, unique), `front` and `back` (native Markdown source), `assets` (renderer asset identity) |
| `media` | `content` (the `content` row that refers to the file), `name` (the file name in the card), `digest` (the file is `record-media/<digest>`, stored once for all rows with that digest) |
| `image_reference` | `content`, `label` (normalized reference label), `name` (authored URL of the reference definition: a local file has a `media` row of that name for this content, and a remote image has none, FR-030); added by schema version 2 |
| `card_change` | `card_id`, `kind` (added, content, tags, moved, removed, restored), `from_deck`, `to_deck`, `content`, `tags` |
| `presentation` | `session`, `position`, `card_id`, `content`, `deck_path`, `folder`, `deck_title`, `tags`, `kind` (new, learning, review, relearning), `scheduler_day`, `before_interval_days`, `before_due`, `before_reps`, `before_lapses`, `before_stability`, `before_difficulty`, `before_retrievability`, `offer_again_s`, `offer_hard_s`, `offer_good_s`, `offer_easy_s`, `labels`, `desired_retention`, `parameter_set`, `new_per_day`, `reviews_per_day` |
| `reveal` | `presentation` (unique), `reveal_ms` (one row for each presentation whose back was shown, written at the reveal); added by schema version 4 |
| `grade_intent` | `presentation`, `grade`, `reveal_ms`, `grade_ms`, `unfocused_ms`, `answered_ms` (the time of the answer that the core gives Anki, which is the ID of Anki's review log row) (one row for each grade that the core sends to Anki, written before Anki gets it); added by schema version 4 |
| `response` | `presentation` (empty for a recovered row that no `grade_intent` row names), `card_id`, `grade`, `reveal_ms`, `grade_ms`, `unfocused_ms`, `after_interval_days`, `after_due`, `after_stability`, `after_difficulty`, `recovered`, and Anki's row: `revlog_id`, `revlog_cid`, `revlog_usn`, `revlog_ease`, `revlog_ivl`, `revlog_last_ivl`, `revlog_factor`, `revlog_time_ms`, `revlog_type` |
| `presentation_end` | `presentation`, `back_shown`, `reveal_ms` (empty when the back was not shown), `unfocused_ms` (one row for each presentation that ended with no grade, written at its end; none when the presentation has a `response` or a `presentation_end` row); added by schema version 3 |
| `undo` | `response` |
| `setting_change` | `key`, `before`, `after` |
| `parameter_set` | `parameters`, `source` (anki-default, fit), `reviews`, `log_loss`, `rmse_bins` |

| View | Content |
| --- | --- |
| `review` | One row for each `presentation`, with the fields of its `response` and the time of its `undo` (`undone_at_ms`), empty where there is none, and the `front` and `back` of its `content`. |

Rules for fields:

- A field that the app could not observe is empty (SQL `NULL`), never zero. A recovered
  `response` row has empty `after_interval_days`, `after_due`, `after_stability`, and
  `after_difficulty`. Its `presentation`, `reveal_ms`, `grade_ms`, and `unfocused_ms` are
  those of the `grade_intent` row whose `answered_ms` is its `revlog_id`, for the same card;
  they are empty when there is no such row.
- `before_stability`, `before_difficulty`, and `before_retrievability` are empty for a
  card that has no memory state yet (a new card).
- `tags`, `labels`, and `parameters` are JSON text. Times are integers in the unit that
  the field name gives.

## Card lifecycle

```text
            add to a deck                 first grade            graduate
(no note) ───────────────▶ New ───────────────────▶ Learning ───────────▶ Review
                            ▲                          ▲    ◀───────────    │
                            │                          └──── lapse (Again) ─┘
                            │ ID returns                    (Relearning)
                            │ (schedule restored)
   any state ── removed from the decks ──▶ Removed (suspended, deck `Removed`)
```

| Transition | Owner | Rule |
| --- | --- | --- |
| Add | Sync | A new `CardId` becomes a new note in its deck. |
| Grade | Anki scheduler | Only for the card at the top of the queue. |
| Undo | Anki undo | Only when the last undo step is a grade. The record keeps the grade and adds an `undo` row. |
| Edit, retag | Sync | Changed native content is recorded as a new version; tags change; the scheduling identity and schedule stay. |
| Move | Sync | The Anki deck changes; the schedule stays. |
| Remove | Sync | Suspend, then move to `Removed`. The schedule stays. |
| Restore | Sync | Move to the deck, then unsuspend. The schedule stays. |

## Invariants

1. For each `CardId` in a current deck, the store has exactly one note with that GUID,
   in that deck's Anki deck, not suspended. Its latest `card_change` refers to the
   native content of the saved card in the learning record.
2. A note whose `CardId` is in no deck is suspended and in `Removed`.
3. Sync never changes a schedule or a review log row.
4. No operation deletes a note that has a review log row.
5. The host is the only process that opens the collection, and the only process that
   writes the record. Every other reader of the record opens it read-only.
6. An Anki deck under `Workspace` exists for each deck file and each folder, and for
   nothing else.
7. Study reads native card source from the learning record and renders it with the
   shared editor renderer. Anki notes hold the native card identity as their sole field.
8. No row of the learning record is updated or deleted.
9. Each card that the window shows has one `presentation` row, written before the
   user can grade it.
10. Each `revlog` row in the collection has one `response` row with the same nine
    values. Each `response` row whose grade was not undone has its `revlog` row. At the
    open of a store, one `response` row that is the latest not undone and is the only one
    with no `revlog` row is a grade whose undo was interrupted: the host writes its `undo`
    row. A stop can also leave the `leech` tag of Anki's note without its `card_change` row;
    the next grade of that card writes that row.
11. Each `presentation` row refers to a `content` row that holds the front and back
    shown.
12. A store is created only when no store exists, or when the user chose a new one.
13. The schema of the learning record gains tables and nullable columns and loses
    nothing.
14. An analysis changes no data of a store. Every row of the record is equal before and
    after an analysis runs. The one file that a read-only connection can create is
    SQLite's shared-memory file for the write-ahead log, which holds no data
    (https://www.sqlite.org/wal.html, "Read-Only Databases").
15. The analysis package imports neither the core package, nor `anki`, nor the entry
    script. The core package does not import the analysis package. No analysis imports
    another analysis.
16. Every file that the app writes outside the workspace is under the XDG base directory
    for its kind (R16).
17. One copy of the app runs.

## Valid and invalid examples

| Case | Result |
| --- | --- |
| A card's back text changes | Valid. Same scheduling note, new content row, same due date. |
| A card moves from `A.md` to `B/C.md` and both decks are in one sync call | Valid. One move; no removal. |
| The same move, with the two decks in different sync calls | Valid. Removed and restored, or moved, by the order of the calls; the schedule is the same at the end. |
| `A.md` is renamed to `D.md` | Valid. Each card moves to the Anki deck of `D.md`; the Anki deck of `A.md` is removed when empty. |
| A card is deleted, then pasted back with the same ID | Valid. Removed, then restored with its schedule. |
| The same `card-id` is in `A.md` and `B.md` | Invalid. The sync result names both paths; the note stays with the deck that had it first. |
| A grade arrives for a card that is not at the top of the queue | Invalid. `StaleCard` error; the screen fetches the current card. |
| A deck fails to render | Its cards keep their last synced content; the sync result lists the deck. |
| The store directory exists but the collection does not open | Invalid. `StoreUnreadable` error with the path; nothing is created. |
| The store directory has `store.json` and lacks `collection.anki2` or `record.sqlite3` | Invalid. `StoreUnreadable` error with the path of the absent file; nothing is created. Both files are created only with the store directory. |
| The user starts the app while it runs | Valid. The running window gets the focus. No second copy and no second host start. |
| An analysis runs while a session is open | Valid. The analysis reads the rows committed so far. The next grade is recorded. |
| An analysis tries to write to the record | Invalid. Its connection is read-only; SQLite rejects the statement, and the analysis fails alone. |
| The user saves a copy of the store during a session | Valid. The copy holds every row committed before it. Undo is unavailable until the next grade. |
| A card is open in the editor for 40 s | Valid. One `editor_view_start` row, written when the card opens, and one `editor_view` row that refers to it, with `shown_ms` near 40000, written when the card leaves the editor. |
| The app stops while a card is open in the editor | Valid. The `editor_view_start` row has no `editor_view` row. The duration is unknown. |
| The host stops after the user showed the back and before a grade or an end | Valid. The presentation has its `reveal` row, and no `response` and no `presentation_end` row. |
| The host stops after it wrote a `grade_intent` row and before Anki stored the grade | Valid. The `grade_intent` row has no `response` row. The card is offered again. |
| The host stops after Anki undid a grade and before the `undo` row | Valid at the next open: the host writes the `undo` row. |
| The window reports the end of a presentation that has a grade or an end | Valid. Nothing is written. |
| A grade arrives for a presentation that has an end | Invalid. `StaleCard` error. |
| `desired_retention` of 1.0 | Invalid. Rejected at the boundary. |
| The user takes 200 s to grade | Valid. The record holds 200 s; Anki's `revlog` holds its own limited value. |
| The user undoes a grade | Valid. Anki deletes its `revlog` row. The `response` row stays, and an `undo` row refers to it. |
| The user leaves a session with a card on screen | Valid. The `presentation` row has no `response` row. |
| The host stops after Anki stored a grade and before the `response` row | Valid at the next open: the host writes the `response` row from `revlog` and the `grade_intent` row, marked recovered, with the state after the grade empty. |
| A card is reviewed, edited, and reviewed again | Valid. Two `presentation` rows refer to two `content` rows. |
| The workspace folder is renamed and opened | No store has the new path and one store exists: the host returns `Unattached`. Nothing is created. |
| A request tries to change or delete a record row | Invalid. The host has no such operation. |

## Values that cross the bridge

```text
Counts        = { new: int, learning: int, review: int }
GradeLabels   = { again: str, hard: str, good: str, easy: str }     # Anki's text, shown as given
StudyCard     = { presentation: PresentationId, card_id: CardId, deck: DeckPath,
                  front: str, back: str, assets: Digest,
                  media: { authored_url: retained_file_path }, references: { label: authored_url },
                  labels: GradeLabels, counts: Counts,
                  queue: "new" | "learning" | "review",          # the count that the card on screen belongs to
                  leech: bool,                                   # the answer immediately before this card was a leech event
                  undoable: bool }
Timing        = { reveal_ms: int, grade_ms: int, unfocused_ms: int }   # measured by the window
StudyFinished = { studied_today: str, next_learning_seconds: int | null,   # studied_today: Anki's Collection.studied_today()
                  learning_later: int,                           # learning cards due later today
                  review_limit_reached: bool, new_limit_reached: bool,   # Anki's congrats information
                  leech: bool,                                   # the answer immediately before this result was a leech event
                  counts: Counts, undoable: bool }
StudyNext     = { state: "Card", ...StudyCard } | { state: "Finished", ...StudyFinished }

DeckCounts    = { path: str, kind: "workspace" | "folder" | "deck",
                  counts: Counts, children: DeckCounts[] }

SyncResult    = { added: int, updated: int, moved: int, removed: int, restored: int,
                  changed_cards: CardId[],
                  failed: { path: DeckPath, message: str }[],
                  duplicates: { path: DeckPath, card_id: CardId,    # path is the deck that was not applied
                                paths: DeckPath[] }[],
                  pending: DeckPath[] }                             # decks not yet current, with each deck that could not be applied

Settings      = { new_per_day: int, reviews_per_day: int, desired_retention: float }

StoreSummary  = { store: StoreId, paths: str[], path_exists: bool,   # the current path is a folder
                  created: str, last_used: str, cards: int, responses: int }
StudyOpen     = { state: "Open", store: str, media: str, record: str,
                  settings: Settings, counts: DeckCounts }
              | { state: "Unattached", stores: StoreSummary[] }

Fit           = { parameters: float[], current: float[], reviews: int,
                  log_loss: float, rmse_bins: float,          # Anki's evaluation of the fitted set
                  current_log_loss: float, current_rmse_bins: float }

StoreCopy     = { path: str }                                 # the directory of the copy

StudyError    = { kind: "StoreUnreadable" | "StaleCard" | "InvalidSettings"
                        | "UnknownScope" | "UnknownStore" | "NotEnoughHistory"
                        | "CopyFailed",
                  message: str }

# Analysis (contracts/analysis.md). These values do not pass through the study host.
Analysis      = { name: str, title: str, summary: str,       # name is the module name
                  failure: str | null }                       # set when the module does not import
Column        = { name: str, unit: str | null }
Cell          = str | int | float | null
AnalysisTable = { analysis: Analysis, columns: Column[], rows: Cell[][] }
AnalysisError = { kind: "UnknownAnalysis" | "AnalysisFailed" | "RecordUnreadable",
                  message: str }
```

`Counts` come from Anki's queue (`new_count`, `learning_count`, `review_count`) and from
`deck_due_tree()`. `undoable` is true when the store holds a grade of this run that no later action ended (`spec.md`, FR-021: a setting change, a fit, a copy, a card change, a session on another scope) and Anki's undo status names the answer operation. The core owns this value. The window owns the text of the reason: it keeps the cause of the latest change of `undoable` to false.

## Pure and effectful parts

| Part | Kind | Input → output |
| --- | --- | --- |
| Scope to Anki deck name | Pure | `Scope` → deck name |
| Deck path to Anki deck name | Pure | `DeckPath` → deck name |
| Sync plan | Pure | native decks, store snapshot (GUID → deck, content digest, tags, suspended) → adds, updates, moves, removals, restores, duplicates |
| Read native cards | Pure | saved Markdown → `cards()` source slices and stable IDs |
| Apply a sync plan | Effect (store) | plan → `SyncResult` |
| Queue, answer, undo, counts, settings | Effect (store, clock) | Anki calls in R10 |
| Measure reveal, grade, and unfocused time | Effect (window clock and focus events) | card on screen → `Timing` |
| Find the store of a workspace | Effect (files) | workspace path → `StoreId`, or the list of stores, or none |
| Open the store, backup, copy | Effect (files) | `StoreId` → open collection and record, or `StudyError` |
| List the analyses | Effect (files, read-only) | the catalog directory → `Analysis[]` |
| Run an analysis | Effect (record, read-only) | read-only connection to the record → `AnalysisTable` |
| Measure the time a card is open in the editor | Effect (window clock and focus events) | card in the editor → `shown_ms`, `unfocused_ms` |
| Record row from Anki values | Pure | queued card, states, card after the answer, `revlog` row, `Timing` → `presentation` and `response` values |
| Rows missing from the record | Pure | `revlog` IDs, `response` IDs → the `revlog` rows to recover |
| Write a record row | Effect (record) | values → inserted row |
| Fit and evaluate parameters | Effect (store, CPU) | Anki calls in R14 |

The sync plan and the conversion of Anki values to record rows are the only new logic
that is not an Anki call or an existing bridge function. Each is a function of values
and is tested with saved native decks and a real store.

## Parts

| Part | Code | Holds | Must not hold |
| --- | --- | --- | --- |
| Core | `desktop/study/` | Store identity, the record's schema and its insert functions, the sync plan, sessions, settings, the fit, the host loop | Statistics over the record; text or layout for the window beyond error messages; an import of the analysis package |
| Analysis | `desktop/analysis/`, one module for each analysis in `desktop/analysis/catalog/` | Queries and computations over the record; the `AnalysisTable` value | A write to any file of a store; an import of the core, of `anki`, or of another analysis; permanent data |
| Interface | `desktop/src/` | The study screen, the Statistics screen, timing of what the user does | A scheduling rule; a query over the record |

An analysis is a module with a title, a summary, and one function from a read-only
record connection to an `AnalysisTable`. The catalog is the set of modules in the
directory; no list names them.

## Boundary rules

- Each study request is validated by its Pydantic model with `extra="forbid"`, as the
  current requests are. The frontend validates each study request before it sends it, and
  each study result and error, with the validators generated from those models.
- Each integer of the bridge is from -(2^53 - 1) to 2^53 - 1, because JavaScript cannot hold
  each larger integer exactly. This is a limit of the message, not of the stored record.
- A workspace path goes through the existing `workspace_path()` check. The deck path of a
  Study request must match the pattern of `DeckPath`.
- The host never returns Anki protobuf values. It converts them to the values above.
- The frontend types have no `any` and no `unknown`. The bridge has no `Any`.

## Policies

| Policy | Rule |
| --- | --- |
| Ordering | Anki's queue decides card order. Requests to the host run one at a time, in arrival order. |
| Idempotency | `study-sync` on an unchanged workspace changes nothing and returns zero counts. A repeated `study-answer` for an answered card returns `StaleCard`. |
| Clock | Anki reads the system clock and its own day rollover. The app adds no clock. |
| Time taken | The screen measures the time from showing the front to the grade and sends it with the grade. |
| Conflict | A duplicate ID is reported, never merged. |
| Concurrency | One copy of the app, one host, one request at a time. The record has one writer and any number of read-only readers. |
| Retry | No automatic retry. An error reaches the screen with its cause. |
