# Feature Specification: In-App Review

**Feature Directory**: `specs/001-in-app-review`

**Created**: 2026-11-16

**Status**: In implementation

**Input**: Review the cards with spaced repetition inside the desktop app, reusing Anki's
own scheduling code, so that studying needs no package export and no import into Anki.
The app's native card model and renderer own card content. Anki's library supplies
scheduling and review history, keyed by the native `card-id`.
The app adapts and reuses Anki as the base of a personal mathematics learning system for
one person over a career. It records as much as it can observe about that person's
learning, keeps the record permanently, and makes it available for statistical analysis.

## Purpose

This feature is the first part of a learning system for one person, not a general
flashcard program. Four aims decide its requirements:

1. **Durable knowledge.** The person wants to recall this material for a whole career.
   The time scale is decades, not the weeks before an examination.
2. **A lifelong repository.** The decks are where the person puts everything they want to
   remember for life. The system must stay usable as the collection and its history grow
   for decades.
3. **A complete record.** The system collects and keeps as much data about the person's
   performance as it can observe. Data that is not recorded at the moment of a presentation
   cannot be recovered later.
4. **Analysis of that record.** The person organizes their own learning from the data,
   with statistical methods and with results from learning research. The record must show
   which subjects are weak, so that the person studies them further or looks for books
   and papers on them, and which are fluent, so that they get little study and little
   emphasis.

Anki supplies the scheduler and its data model. Where Anki's behaviour serves a general
audience against these aims (a cap on recorded answer time, a review log with no card
content or subject, removal of an undone grade), the app adds what the aims need and
does not copy the limit.

## Glossary

One term names one thing in this specification. The Clarifications below are a record
of earlier sessions and keep their earlier words.

| Term | Meaning |
| --- | --- |
| Study | The function of this feature: the person recalls cards on a schedule. The interface names it **Study** (FR-027). |
| Session | One use of Study on one scope, from its start to its end. |
| Scope | The workspace, one folder, or one deck that a session studies. |
| Presentation | One showing of one card in a session. |
| Grade | The person's choice of Again, Hard, Good, or Easy for a presentation. |
| Store | The directory that holds all learning data of one workspace. Earlier text: review store. |
| Scheduler history | The schedule of each card and Anki's review log, in Anki's collection in the store. |
| Learning record | The app's own permanent database of what the person did, in the store. |
| Learning data | The scheduler history and the learning record together. Earlier text: review history. |
| Review | Anki's state of a card that has left learning, the count of such cards that are due, and Anki's review log. This specification uses the word for nothing else, with four stated exceptions that keep earlier names: the editor's control **Review changes** of FR-027, which is not part of Study; the title and the directory of this feature (`001-in-app-review`); the view `review` of the learning record, which joins each presentation with its response (the record's format only grows); and the texts of the fit section, where a review observation is one training item of Anki's fit. |
| Self-graded | Computed from grades, which are the person's own judgement of a recall in thought. |

## External sources

A rule that takes its content from outside this repository states that content in this
specification and cites the source at a fixed revision. The statement here is the
requirement. A later release of the source does not change it.

| Source | Revision | Cited as |
| --- | --- | --- |
| Anki | Release 26.09.5, commit `c2d0ab093763cc00321732deca7725adb645b832` of `https://github.com/ankitects/anki` | **Anki:** and a path with line numbers at that commit |
| `fsrs` crate | 6.6.2, the version in `Cargo.lock` of that Anki commit | By name |
| XDG Base Directory Specification | Version 0.8, 8 May 2021 | By name |
| tauri-plugin-log | Release 2.10.2, the log library of the shell: the line format and the rotation of `native.log` | By name |
| Mantine | `@mantine/core` 9.8.1, the app's component library. The sizes and colours that this specification names (`sm`, `dimmed`) are its tokens | By name |
| FreeDesktop.org Trash | The system trash, through the `send2trash` library | By name |
| Pandoc TikZ filter | `filters/tikzcd.lua` of `https://github.com/dzackgarza/pandoc-config`, commit `b04a2d179f112a57c7e806ab55dc9088cda800f8` | By name |

## Clarifications

### Session 2026-11-16, requirement stated by the user

- The purpose above is a stated requirement, not a default. It adds User Stories 6 and 7,
  FR-028 to FR-046, and SC-009 to SC-014, and it changes FR-018, FR-021, and the handling
  of a workspace that moves to a new path.

### Session 2026-11-16, four further requirements stated by the user

- One copy of the app runs for one user. The requirements carry no case for a second
  running copy and no concurrency case between copies (FR-047, SC-015).
- Historical data about the user is the most valuable thing the app holds. It is easy to
  keep durably, and every action in the app that bears on learning is recoverable from
  the git history of the workspace or from the app's persistent data (FR-049 to FR-051,
  FR-058, SC-017).
- The app follows the XDG Base Directory Specification (FR-048, SC-016).
- The analyses are not fixed. They change for the whole life of the project, and the
  underlying data stays. The interface, the core logic (scheduling and the Anki-based
  logic), and the analysis after the fact are separate parts, so that a change to a view
  or an analysis has a small blast radius, data migrations are rare, and a later version
  is unlikely to change the core by accident (User Story 8, FR-052 to FR-057, SC-018,
  SC-019).

### Session 2026-11-16, research basis stated by the user

- The app is the person's own learning management system, and published research on
  learning decides its learning features. The research must apply to an adult who learns
  advanced mathematics: research on school children is not a basis. Later forms of study
  (for example quizzes, and oral examinations that an AI component generates) need the
  same basis in real papers. For this feature, `research.md` R19 gives the sources of
  each learning decision and labels each decision that has none as a default (FR-059,
  FR-060).

### Session 2026-11-20, requirements stated by the user

- No card waits for a diagram to compile when it is shown. The
  compilation of all diagrams that the cards refer to is a script job, separate from
  the app, that the user can run with the app closed; it finds changed diagrams and
  compiles them again. The app only starts that job: at its start, on request, and
  after the edit of a card ends, with debounce. Study and the editor show the
  cached SVG.
- One place owns diagram compilation, the cache, recompilation, and macros: the TikZ
  filter of the user's Pandoc configuration, through which all other diagram work
  goes. The preferred design keeps the diagram files themselves in the figures tree of
  that configuration.
- A question of the interface that this specification does not settle takes the
  behaviour of Anki's own interface. Anki is open source; read its source and use its
  answer. FR-006 is one such question.

### Session 2026-11-16, defaults

These answers are defaults taken from repository evidence. The user has not confirmed
them. A different answer changes only the requirement named in each line.

- Q: What happens to the review history of a card that is removed from the decks? → A:
  The history is kept and the card is not offered. A card that returns with the same ID
  gets its schedule back (FR-016). Reason: deck files change under external editors, and
  a deleted history cannot be recovered.
- Q: Where does the review history live? → A: In the app's data directory for the user,
  one store for each workspace (FR-018). Reason: this machine's convention keeps
  application data in XDG directories and out of repositories. A store belongs to a
  workspace, not to a path: when the path changes, the user attaches the store to the new
  path (FR-041).
- Q: Is existing review history from Anki imported? → A: No. Every card starts as new
  (FR-026). Reason: no Anki profile exists at `~/.local/share/Anki2` or
  `~/.var/app/net.ankiweb.Anki`, the two locations inspected.

### Session 2026-12-04, completeness revision

A completeness analysis found decisions that this specification did not state. The
revision states them. The user has not confirmed the choices below; each is a default
with its source, and a different answer changes only the part named.

- The Study screen takes the arrangement, names, counts, colours, keys, and messages of
  Anki's reviewer, deck list, and finished page wherever Anki has the element, except
  for each difference that the Interface section states as **App** (Interface). Source: the rule of 2026-11-20 above and constitution principle II.
- The parts of the interface that Anki does not have keep their built form: the entry
  controls, the top bar, the record block, and the dialogs (Interface). Source: the
  feature's contracts and the built app.
- A duplicate card ID keeps the card of the deck that held it first (FR-015). Source:
  `research.md` R6.
- An edit that starts from Study is an editor view in the record (FR-058). Source:
  `contracts/study-bridge.md`.
- The record block is on the Study screen, not in the settings dialog (FR-042). Source:
  `docs/study-record.md` and the built app.
- Diagram source stays in the card Markdown in this feature (FR-061). The preferred
  design, diagram files in the figures tree of the Pandoc configuration, changes a card
  outside the Markdown decks, so it needs an amendment of constitution principle I
  first. `research.md` R20 holds that design, with alternatives, for the user's decision.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Study due cards in the app (Priority: P1)

The user opens the app, starts a session, and studies. The app shows the front of a card.
The user recalls the answer and reveals the back. The user grades the recall as Again,
Hard, Good, or Easy; each grade shows the interval it leads to. The app schedules the card
and shows the next one. When no card remains for today, the app says so. Every card in the
saved decks is available for study with no export, import, or other preparation by the
user.

**Why this priority**: This is the feature. Without it, study still needs a package
export and a second program.

**Independent Test**: Start the app on a workspace that was never studied, start a
session, grade several cards, close the app, and open it again. The graded cards keep
their schedule and the remaining cards are still offered.

**Acceptance Scenarios**:

1. **Given** a workspace with saved decks and no learning data, **When** the user starts
   a session on the workspace, **Then** the app shows the front of a new card and hides its
   back.
2. **Given** a card front on screen, **When** the user reveals the answer, **Then** the
   app shows the back and four grades, each with the interval that grade produces.
3. **Given** a revealed card, **When** the user selects a grade, **Then** the app records
   the grade, schedules the card, and shows the next card.
4. **Given** a card that contains equations with the collection's macros and a TikZ-cd
   diagram, **When** the card appears in Study, **Then** it renders as it does in the
   editor.
5. **Given** a session in progress, **When** the app closes for any reason, **Then** every
   grade already selected is kept. The session ends (FR-032). The next launch shows the
   editor, and a new session offers the cards that are then due, with each kept grade in
   effect.
6. **Given** no card is due and the daily limit of new cards is reached, **When** the
   user starts a session, **Then** the app states that Study for today is complete.
7. **Given** a card that the user graded Again, **When** its delay passes during the same session (1 minute for a new or learning
   card, 10 minutes for a review card), or earlier when no other card is due and the
   delay ends within the learn-ahead limit of 20 minutes, **Then** the app offers the card again.

---

### User Story 2 - Deck changes reach Study and keep history (Priority: P1)

The user keeps editing the Markdown decks. A saved change reaches Study with no action by
the user. A card keeps its scheduler history when its text changes, when it moves to another
deck, when its deck is renamed or merged, and when its position changes. A new card
appears as new.

**Why this priority**: The cards change continuously. If an edit reset or duplicated a
card's history, the schedule would be wrong after the first editing session and the
feature could not be trusted.

**Independent Test**: Grade a card until it has an interval of several days. Edit its
text, move it to another deck, and rename that deck. The card keeps its interval and due
date, shows the new text, and belongs to the renamed deck.

**Acceptance Scenarios**:

1. **Given** a card with scheduler history, **When** the user edits its front or back and the
   deck is saved, **Then** the next presentation of the card shows the new text and its schedule
   and history are unchanged.
2. **Given** a card with scheduler history, **When** the card moves to another deck, by the
   app or by an external edit of the files, **Then** it is studied as part of the new
   deck with its history unchanged.
3. **Given** a deck with studied cards, **When** the deck is renamed or merged into
   another deck, **Then** every card keeps its history.
4. **Given** a saved deck, **When** the user adds a card, **Then** the card becomes
   available as a new card without an export.
5. **Given** a card with scheduler history, **When** the card is removed from its deck,
   **Then** the app stops offering the card and keeps its history; **When** a card with
   the same ID returns to any deck, **Then** it has its earlier schedule.
6. **Given** another program changes a deck file, **When** the app detects the change,
   **Then** Study reflects the changed deck.

---

### User Story 3 - See what is due and choose what to study (Priority: P2)

The deck tree shows, for each deck and each folder, how many cards are new, in learning,
and due today. The user starts a session on one deck, one folder, or the whole workspace.

**Why this priority**: The user decides what to study from the counts. Study of the
whole workspace alone already gives value, so this follows the first two stories.

**Independent Test**: Grade cards in two decks under one folder. The counts of each deck
and of the folder change to match, and a session started on one deck offers only cards of
that deck.

**Acceptance Scenarios**:

1. **Given** a workspace with learning data, **When** the deck tree appears, **Then**
   each deck and folder shows its new, learning, and due counts for today.
2. **Given** the counts on screen, **When** the user grades a card, **Then** the counts of
   its deck and of every folder above it update.
3. **Given** a deck with due cards, **When** the user starts a session from that deck,
   **Then** only cards of that deck appear.
4. **Given** a folder, **When** the user starts a session from it, **Then** cards of every
   deck below it appear.

---

### User Story 4 - Correct a grade or a card during a session (Priority: P2)

The user selects the wrong grade and undoes it. The user sees an error in a card during
a session, opens that card in the editor, corrects it, and returns to the session.

**Why this priority**: Wrong grades and card errors occur in every session. Without
correction the user must leave the session or accept a wrong schedule.

**Independent Test**: Grade a card, undo, and confirm that the card returns with its
earlier schedule. Open the card in the editor from the session, change its text, return,
and confirm the session shows the new text.

**Acceptance Scenarios**:

1. **Given** the user graded a card, **When** the user selects Undo, **Then** the grade is
   removed from the history and the card returns with its earlier schedule.
2. **Given** a card in Study, **When** the user selects Edit, **Then** the editor opens
   that card in its deck.
3. **Given** the user edited the card from the session, **When** the user returns to the
   session, **Then** the same card appears with the corrected text.
4. **Given** a deck change reached Study after the last grade, **When** the user looks
   for Undo, **Then** Undo is unavailable until the next grade, and the app shows why.

---

### User Story 5 - Control the daily load (Priority: P3)

The user sets how many new cards the app introduces each day, the maximum number of
reviews each day, and the target recall probability that the scheduler aims for.

**Why this priority**: The defaults give a usable Study. The collection has several
thousand unstudied cards, so the user needs control of the load soon after first use.

**Independent Test**: Set the new-card limit to a small number, start a session, and
confirm that the app introduces exactly that many new cards today.

**Acceptance Scenarios**:

1. **Given** a new-card limit of N, **When** the user studies, **Then** the app introduces
   at most N new cards on that day.
2. **Given** the user raises the target recall probability, **When** cards are graded
   afterward, **Then** their intervals are shorter than under the earlier target.
3. **Given** changed settings, **When** the app restarts, **Then** the settings remain.

---

### User Story 6 - Keep a complete record of my learning for analysis (Priority: P1)

Every time the app shows a card, it records what happened: when, which card, what content
the card had at that moment, its deck and tags, how long the user took to reveal the
answer and how long to grade, the grade, and the scheduler's estimate of the user's
memory before and after. The app also records what changes around the presentations: sessions,
undone grades, cards added, edited, moved, removed, and restored, and each change of a
scheduling setting. Nothing in this record is deleted or overwritten. The user opens the
record with their own data tools and analyses it by subject, by time, and by card.

**Why this priority**: A presentation that is not recorded in full is lost for every later
analysis. The record must be complete from the first grade, so it is part of the first
usable version, with User Stories 1 and 2.

**Independent Test**: Study several cards, undo one grade, edit one card, and move one
card. Open the record with a standard database tool while the app runs. Each event is
present with its fields, the undone grade is present and marked, and the record gives the
text of each card as the user saw it.

**Acceptance Scenarios**:

1. **Given** a card on screen, **When** the user reveals and grades it, **Then** the
   record has one entry with the time, the card ID, the deck and tags at that moment, the
   content shown, the time to reveal, the time to grade, the grade, the interval each
   grade offered, and the memory estimate before and after.
2. **Given** the user took longer than Anki's limit for recorded answer time, **When** the
   grade is recorded, **Then** the record has the full time.
3. **Given** the user undoes a grade, **When** the record is read, **Then** the grade is
   still present, with the time of the undo.
4. **Given** a card was studied, then edited, then studied again, **When** the record is
   read, **Then** each presentation gives the content the user saw at that presentation.
5. **Given** a card is shown and the user leaves the session without a grade, **When** the
   record is read, **Then** that presentation is present, with no grade.
6. **Given** the app is running, **When** the user opens the record with a standard
   database tool, **Then** the tool reads every entry, and the app keeps working.
7. **Given** a record that an earlier release wrote, **When** a later release opens it,
   **Then** every earlier entry is readable and unchanged.
8. **Given** a workspace folder that moved to a new path, **When** the user opens it,
   **Then** the app offers the existing record for that folder and does not start an
   empty one without the user's choice.

---

### User Story 7 - Fit the scheduler to my own history (Priority: P3)

The user asks the app to fit the scheduler's memory model to their own scheduler history.
The app uses Anki's own fitting and evaluation code, shows how well the fitted model
predicts the history, and applies the fitted parameters when the user accepts them. The
record keeps each set of parameters and the time it applied from.

**Why this priority**: Anki's default parameters give a usable schedule, and a fit needs
history that only exists after months of use. The fit is the first use of the record to
organize the user's learning.

**Independent Test**: With a prepared history that gives Anki's fit at least one training item
(a card with a learning grade and a grade on a later day), run the fit, accept it,
and confirm that the intervals offered for a card change and that the record holds the
earlier and the later parameters with their times.

**Acceptance Scenarios**:

1. **Given** scheduler history with at least one training item, **When** the user runs
   the fit, **Then** the app shows the fitted parameters and the two measures of FR-046.
2. **Given** a fit on screen, **When** the user accepts it, **Then** later intervals use
   the fitted parameters, and the record holds the earlier and later parameter sets.
3. **Given** scheduler history with no training item, **When** the user runs the fit,
   **Then** the app states that and changes nothing.

---

### User Story 8 - See statistics from my record and add new ones safely (Priority: P2)

The user opens **Statistics**, selects an analysis from a list, and sees its result,
computed from the learning record. The list is not fixed: over the years the user and
their agents add, change, and remove analyses as the user's questions change. An
analysis only reads the record. Adding or changing one changes nothing in study, in the
scheduler, in the record, or in another analysis.

**Why this priority**: The record exists to be analysed, and the analyses will change
far more often than anything else in the app. The place for them, and the boundary that
keeps them away from the learning data and the scheduling logic, must exist before the
first analysis is added, or each new analysis puts the history at risk.

**Independent Test**: Study several cards. Open Statistics and run each analysis; the
numbers agree with the grades given. Add a new analysis; no part of study or of the
record changes, and the earlier analyses give the same results.

**Acceptance Scenarios**:

1. **Given** learning data, **When** the user opens Statistics, **Then** the app lists
   the analyses, and the selected analysis shows a result computed from the record.
2. **Given** a study session in progress, **When** an analysis runs, **Then** the
   session continues, and the next grade is recorded.
3. **Given** the record before an analysis runs, **When** the analysis completes or
   fails, **Then** every entry of the record is unchanged.
4. **Given** an analysis that fails, **When** the user selects it, **Then** the app
   shows the failure for that analysis, and study and the other analyses work.
5. **Given** the app with its analyses, **When** a new analysis is added, **Then** it
   appears in the list, and no part of study, no entry of the record, and no result of
   another analysis changes.

---

### Edge Cases

- A deck has unsaved edits when a session starts: the app saves first, as it does before
  other deck operations, then studies the saved content.
- A deck has invalid card structure and cannot be saved: Study continues with the last
  saved content, and the existing Problems list shows the deck.
- An equation in a card does not render: the session shows the same TeX error the editor
  shows.
- A card's ID changes in the source: the app treats this as the removal of one card and
  the addition of a new card.
- Two cards of one deck file have the same ID: the Problems list names the card with
  the kind `Duplicate card`, the deck is a deck that could not be applied (Sidebar
  status), and the store keeps the earlier state of that deck until the file is
  corrected.
- Two cards in different decks have the same ID: FR-015 gives the result.
- The card on screen is removed or edited by another program during the session: the app
  shows the current state of the card, or the next card when it no longer exists.
- The user starts the app while it runs: the running window comes to the front, and no
  second copy starts.
- A workspace moves to a new path, or the data moves to a new machine: the app finds no
  store for the path, lists the stores that exist, and asks the user to attach one or to
  start a new one. It never starts an empty history without that choice when a store
  exists.
- A grade is recorded by the scheduler and the app stops before it writes its own entry:
  at the next start the app writes the missing entry from the scheduler's log and marks
  it as recovered. The entry has the presentation and the measured times of the grade
  (FR-036).
- The app stops while a card is open in the editor, after a reveal, or after the
  scheduler undid a grade: the record holds the start of the view (FR-058) and the reveal
  (FR-028), and at the next start the app writes the entry of the undo (FR-031).
- The user's attention leaves the app while a card is on screen: the record gives the time without focus (FR-028), apart from the total time.
- The date changes during a session: cards due on the new day become available by the scheduler's day boundary: the queue and the counts are those of the new day at
  the next request to the scheduler (the next card, the next reading of the finished
  content, or the next reading of the counts).
- The first use on a workspace: the app shows how many of the deck files it has
  prepared (Interface, Sidebar status), and the editor remains usable. The full
  collection has 3,537 cards in 79 decks (2026-12-05).
- The store is damaged or missing: the app reports the error and does not create
  an empty history over an existing one.
- A new release is installed while the app runs (the installer writes each release to
  its own directory and changes no earlier one): the running copy keeps its release
  until it closes,
  and the next launch uses the new release. The two releases never run together.
- The cache directory or the state directory is removed: the app prepares its derived
  data again, and no learning data is lost.
- An analysis needs a fact that the record does not hold: the analysis cannot be
  computed for the past. The core starts to record the fact, and the analysis covers the
  time from then on.
- The scope of a session has no card, or no card to offer now: the Study screen shows
  its Finished state (Interface).
- A diagram of a card has no compiled SVG, or did not compile: the card shows
  `Diagram not compiled yet. The diagram job compiles it.`, and the sidebar names the
  deck files whose diagrams did not compile (Interface).
- The installed release of Anki's library is not the release of External sources: the
  app shows the interval texts, the counts, and the statement of the cards studied today
  as the installed library returns them, and each record entry names the installed
  release. The requirements of this specification do not change. The tests of the
  Interface section then fail where the library's behaviour differs, and the difference
  is decided as a change of this specification.
- A newer release of Anki's library cannot read the store, or an earlier release of the
  app meets a store that a newer library changed: Study is unavailable, the sidebar
  shows `Study preparation failed`, the alert of the causes shows
  `Cannot open <path>: <cause>`, and the editor keeps working. The learning record is a separate file in the app's own format.
- The Pandoc program or the TikZ filter is missing: the action that needs it fails, and
  the app's failure banner shows the cause that the program reports.

## Interface

This section states what each screen shows and does. A row marked **Anki** does what
Anki's own interface does, and cites the place in Anki's source (External sources). A row
marked **App** is an element that Anki's reviewer does not have, or a stated difference
from Anki. The Study screen, the Statistics dialog, and the dialogs of Study have no
element that this section does not name. The other parts of the app are not in this
section.

### Entry controls (App)

| Control | Place | Result |
| --- | --- | --- |
| **Study** | First item of the menu that the **Workspace** button of the sidebar opens | A session on the workspace |
| **Study** | The action list that Ctrl+K opens | A session on the workspace |
| **Study** | First item of the context menu of a deck or a folder in the deck tree | A session on that deck or folder |
| **Statistics** | Second item of the **Workspace** menu, and the Ctrl+K action list | The Statistics dialog |
| **Compile diagrams** | The Ctrl+K action list | The diagram job (FR-061) |

Each **Study** control is disabled while the store is being prepared and while the app
saves. While a session is open, the **Study** item of a context menu is disabled, and
**Study** of the **Workspace** menu and of the action list does what **Return to Study**
does during an edit, and does nothing on the Study screen. The opening of another workspace ends a session that has a
card on screen (cause `left`). When the store cannot be
opened, the controls are enabled, and the selection of one gives the Opening failed
state. Study starts with no intermediate screen: Anki's deck overview and its **Study
Now** button are not part of this app. Before a session starts, the app saves unsaved edits and applies the saved decks to the
store. When a deck cannot be saved or applied, the session starts with the last applied
content of that deck, and the Problems list and the sidebar name the cause.

### Sidebar status (App)

At the bottom of the sidebar, from top to bottom: the legend and the total counts of
the workspace, the status line for Study, the status line for diagrams (only when it has
a text), and the line of the workspace checks. A deck row and the total show no counts
until the store has given them. The Study line shows the first state of this table that
holds, in this order: the store cannot be opened; no store is attached; the store is
being prepared; a deck could not be applied or two cards have one ID; ready. The store
is being prepared until it has tried each deck file one time after the last change. A
deck that it could not apply does not keep the store in preparation, and **Study** is
enabled with the last applied content of that deck. The causes show in an alert, with
the status text as its title, one cause on each line. The alert has no control to close
it; it goes away when no cause is left. A text of the diagram line stays until the next job starts. The alert of the causes is a row above the content area, with the editor or the Study
screen below it. Each start of the diagram job while the job runs (**Compile diagrams**
or a save) makes one more run after the current one, and at most one run waits.
**Compile diagrams** is always enabled: a start while the job runs makes one more
run after the current one, for the latest saved state, and no two jobs run at one time.

| State | Text |
| --- | --- |
| The store is being prepared | `Preparing study cards (N of M decks)`, where M is the number of deck files and N is the number already applied |
| The workspace has stores and none is attached | `Choose a study store` |
| A deck could not be applied, or two cards have one ID | `Study needs attention`. The alert lists each cause: `<deck path>: <cause>` and `Duplicate card <id>: <deck paths>`. Each list of paths in a text of the interface has `, ` between the paths, in the order of the deck paths; `Earlier paths` are in the order of attachment, oldest first |
| The store cannot be opened | `Study preparation failed`. The content area shows `Cannot open <path>: <cause>` |
| Ready | `Study cards ready` |
| The diagram job runs | `Compiling diagrams` |
| The diagram job ended | `Diagrams compiled`, or `Diagrams that did not compile: <deck paths>` |
| The diagram job could not run | `Diagram job failed`, and the cause in the app's failure banner |

### Deck tree counts (Anki)

Each deck row and each folder row of the deck tree shows three numbers after its name,
in the order new, learning, review (named **New**, **Learn**, **Due**), as Anki's deck
list does (Anki:
`qt/aqt/deckbrowser.py:212-301`). App: the three numbers are at the right end of the row,
with one space between, and are not in columns. The legend is the three names in this
order with ` · ` between, each name in the colour of its count.

| Property | Value | Source |
| --- | --- | --- |
| Names of the three counts | **New**, **Learn**, **Due**. The sidebar shows them once, as a legend above the total of the workspace | Anki: `ftl/core/actions.ftl:34`, `ftl/core/decks.ftl:17-18` |
| Colour of **New** | `#3b82f6` (light), `#93c5fd` (dark) | Anki: `ts/lib/sass/card-counts.scss:1-11`, `ts/lib/sass/_vars.scss:383-404` |
| Colour of **Learn** | `#dc2626` (light), `#f87171` (dark) | The same files |
| Colour of **Due** | `#16a34a` (light), `#22c55e` (dark) | The same files |
| A count of zero | The dimmed text colour of the app's component library (Mantine `dimmed`) | Anki: `ts/lib/sass/card-counts.scss:13-15` |
| What learning counts | Cards, not steps: the learning cards that are due within 20 minutes, and the learning cards that are due on this or an earlier day | Anki: `rslib/src/scheduler/queue/builder/mod.rs:189-218` |
| When the counts change | After each applied deck change, grade, undo, and change of a setting | App |

The count of a deck is Anki's own count for the scheduler's deck of the same path. The
count of a folder, and of the workspace, is Anki's count for the parent deck, which is
not a plain sum (Anki: `rslib/src/decks/tree.rs:113-180`, with **Limits start from top**
on):

1. The limits of a deck are the daily limits that remain today, and are at most the
   limits that remain for its parent.
2. A parent's counts are its own cards plus the counts of its children after their
   limits.
3. That sum is then limited by the parent's limits: learning cards due on an earlier day
   and reviews by the review limit, and new cards by the new-card limit and by what is
   left of the review limit. Learning cards that are due today within minutes are not
   limited.

### Study screen

The Study screen takes the place of the editor in the content area. The sidebar stays.
From top to bottom the screen has a top bar, the card area, the bottom bar, and the
record block.

**Top bar (App).** Anki's top bar holds the navigation of Anki. This app's top bar holds
the actions of a session that are not on a card.

| Position | Element | Key | Behaviour |
| --- | --- | --- | --- |
| Left | Title **Study** | | |
| Right, first | **Study settings** | O (Anki: `qt/aqt/reviewer.py:594-641`, Options) | Opens the Study settings dialog |
| Right, second | **Undo** | U, and Ctrl+Z (Anki: the same lines, and `qt/aqt/forms/main.ui:146-156`) | Undoes the last grade (FR-021). Disabled when Undo is unavailable; its tooltip then gives the reason below |
| Right, third | **Return to editor** | Escape | Ends the session and shows the editor |

Reasons that Undo is unavailable:

| Condition | Tooltip |
| --- | --- |
| No grade remains in the scheduler's undo steps: no grade in this run of the app, every grade already undone, or a session on another scope started after the last grade | `Grade a card to enable Undo.` |
| A deck change reached the store after the last grade | `A card changed. Grade a card to enable Undo.` |
| A setting changed or a fit was applied after the last grade | `Settings changed. Grade a card to enable Undo.` |
| The store was copied after the last grade | `Store copied. Grade a card to enable Undo.` |

When more than one condition holds, the tooltip gives the most recent cause. When Undo
is available, its tooltip is `Undo the last grade`. A grade of an earlier session of the
same run and the same scope can be undone; the screen then shows that card.

After an undo, the screen shows the undone card on its front, and the message
`Answer Card undone` in a notification at the bottom of the screen, which closes itself
after 3 seconds (Anki: `qt/aqt/utils.py:1061-1063`). App: the notification has the form
and the place of the notifications of the app's component library, and not the colour
and the place of Anki's tooltip. This holds for each notification of the Study screen. The text is the text of Anki (Anki: `qt/aqt/operations/collection.py:14-27`,
`ftl/core/actions.ftl:55`).

**Card area.** The card area scrolls, and the top bar and the bottom bar stay in place.
A new front shows from its top, and a reveal scrolls the rule to the top of the card
area after the images of the card have loaded (Anki: `ts/reviewer/index.ts:205-207`,
`227-244`). **Return to editor** and Escape show the editor as it was before Study, on
the card that was open then.

| Element | Behaviour | Source |
| --- | --- | --- |
| Deck path | The path of the card's deck file relative to the workspace, with `/` between the components and with its `.md` ending (the form of each deck path that the interface shows), above the card, in the size `sm` and the colour `dimmed` of the app's component library | App |
| Front | The native front source, read-only, through the shared editor renderer | App (FR-009) |
| Back | Hidden until the reveal. After the reveal, a horizontal rule and the native back source below the front. The front stays on screen | Anki: the default card type keeps the question above a rule and the answer (`rslib/src/notetype/stock.rs:101-121`) |
| Height | Each face has the height of its content, so the bottom bar stays on screen for a short card | App |
| Diagram | The cached SVG. While the request runs: `Loading diagram…`. With no cached SVG: `Diagram not compiled yet. The diagram job compiles it.` The card does not start the job | App (FR-061) |
| Equation that does not render | The TeX error that the editor shows for it | App |
| Image that cannot be shown | In place of the image: `Cannot load image: <cause>`, `Cannot decode image: <alternative text>`, `Unknown image type: <name>`, or `Image preview unavailable: <cause>` | App |
| Timer | None | Anki: off by default (`rslib/src/deckconfig/mod.rs:66`) |

**Bottom bar (Anki).** The bottom bar has a left, a centre, and a right part, as Anki's
has (Anki: `qt/aqt/reviewer.py:810-839`).

| Position | Before the reveal | After the reveal | Source |
| --- | --- | --- | --- |
| Left | **Edit** (key E): opens the card in the editor | The same | Anki: `qt/aqt/reviewer.py:816,833-834` |
| Centre | The remaining counts, above the button **Show Answer** (keys Space and Enter) | The four grade buttons | Anki: `qt/aqt/reviewer.py:841-867` |
| Right | Empty | Empty | App: the actions of Anki's **More** menu are out of scope (Assumptions) |

Remaining counts (Anki: `qt/aqt/reviewer.py:869-882`):

- The text is `N + L + R`: the new, learning, and review counts of the scope, in that
  order, in the colours of the deck tree counts.
- The count of the queue that the card on screen came from is underlined.
- The counts show before the reveal only. Anki does not show them beside the grades.

Grade buttons (Anki: `qt/aqt/reviewer.py:884-951`):

- Four buttons of equal width (App: Anki's buttons have the width of their text), in
  the order **Again**, **Hard**, **Good**, **Easy**
  (Anki: `ftl/core/studying.ftl:1,27,26,21`). All four have the default button style of the app, with no colour of their own, as
  Anki's four buttons have one style (Anki: `qt/aqt/reviewer.py:917-951`).
- **Show Answer** has the keyboard focus each time a front appears: at the start of a
  session, after a grade, after Undo, and after a return from an edit.
- **Good** has the keyboard focus when the buttons appear.
- Keys 1, 2, 3, and 4 select Again, Hard, Good, and Easy. They do nothing before the
  reveal. Space and Enter select the button that has the focus; this holds for every button of
  the screen, so with the focus on **Edit**, **Undo**, **Study settings**, or **Return
  to editor**, Space and Enter select that button and neither reveal nor grade (App: in
  Anki, Enter reveals or grades whatever has the focus, `qt/aqt/reviewer.py:657-671`).
- These buttons show the name and then, at the right of the name, the key in a key
  cap: the four grade buttons (`Again` `1`), **Show Answer** (`Space`), **Undo**
  (`Ctrl Z`), **Edit** (`E`), and **Return to editor** (`Esc`). No other button has a
  key cap. App: Anki gives the key in a tooltip.
- While a grade is sent, **Undo**, **Edit**, **Study settings**, and **Return to
  editor** are disabled.
- Above each button is the interval that the grade leads to. The text is the text that
  Anki's `describe_next_states` returns, shown as given, with its Unicode isolation
  marks.

The interval text has this form (Anki: `rslib/src/scheduler/timespan.rs:23-32,134-171`,
`ftl/core/scheduling.ftl:6-11,116`):

| Rule | Value |
| --- | --- |
| Unit | Under 60 seconds `s`; under 1 hour `m`; under 1 day `h`; under 365/12 days `d`; under 365 days `mo`; otherwise `y` |
| Rounding | Seconds, minutes, and days to a whole number. Hours, months, and years to one decimal place; a final `.0` is not shown |
| Prefix | `<` when the interval is under 20 minutes (the learn-ahead limit) |
| Zero | `(end)` |
| Examples | `<1m`, `<10m`, `4d`, `1.2mo` |

A grade that is a leech event of Anki (at 8, 12, 16 lapses and so on, also for a card
that already has the tag `leech`) shows the message `Card was a leech.`, in the same
kind of notification, for 3 seconds (Anki:
`qt/aqt/reviewer.py:956-961`, `ftl/core/studying.ftl:10`).

**Record block (App).** At the bottom of the Study screen, in the states Front,
Revealed, and Finished, also with the message of a failed action:
`Study store: <directory of the store>`, `Learning record: <path of the record file>`,
and the button **Open study store folder**, which shows the record file in the file manager of the desktop (the shell's function to reveal a file)
(FR-042).

The selection of a deck or a card in the sidebar, or of a deck in the action list,
during the Front, Revealed, or Finished state leaves Study (cause `left` with a card on
screen; no further end from the Finished state) and opens the editor as that selection
does outside Study: on the selected card, or on the first card of the selected deck.

**States of the Study screen.**

| State | Shows |
| --- | --- |
| Opening | No top bar and no bottom bar; the keys of Study do nothing, and the state ends by itself. A progress indicator with the visible text `Opening Study`, from the selection of **Study** until the first card or the Finished state |
| Front | Top bar, deck path, front, bottom bar before the reveal, record block |
| Revealed | Top bar, deck path, front, rule, back, bottom bar after the reveal, record block. The grade buttons are disabled while a grade is sent |
| Finished | Top bar, the finished content below, record block. The scope has no card to offer now, or has no card at all. The session has ended (cause `finished`) |
| The card on screen changed in the store, a setting changed, a fit was applied, or the store was copied | The current front of that card in a new presentation, or the next card when the card is gone |
| The core process failed during an edit from Study | The editor keeps the card and saves as before. **Return to Study** shows the Study screen with the top bar, the message `Study could not continue`, no card, and no record block; only **Return to editor** is enabled |
| An action failed | The message `Study could not continue` with the cause, above the card. The screen keeps the card and every control of the state before the failure, and the message goes away at the next action that succeeds. A failure of the core process ends the session: the next start of the core records the end with the cause `recovered`. The screen keeps the card and shows the same message. Each control but **Return to editor** is disabled, and the user leaves the screen and selects **Study** for a new session |
| Opening failed | The editor stays, and the app's failure banner shows the cause. No session starts |
| Editing from Study | The editor on that card, and the button **Return to Study** at the top right of the content area. The session stays open. Escape does nothing. The selection of another card of the same deck keeps this state. The selection of another deck ends the session (cause `left`) and removes **Return to Study**. **Return to Study** saves the card, applies it to the store, and shows the same card in a new presentation; when the edit removed the card or changed its ID, it shows the next card of the scope, or the Finished state |
| No attached store | The dialog **Choose a study store** |

**Finished content (Anki).** In this order (Anki:
`ts/routes/congrats/CongratsPage.svelte:20-82`, `ts/routes/congrats/lib.ts:8-26`,
`ftl/core/scheduling.ftl:52-84`, `rslib/src/scheduler/congrats.rs:17-41`):

1. The heading `Congratulations! You have finished this deck for now.`
2. Anki's statement of the cards studied today (FR-006). App: Anki shows this line on
   its deck list. Its form is `Studied N cards in T seconds today (Xs/card)` or
   `Studied N cards in T minutes today (Xs/card)`, with `card`, `second`, and `minute`
   for one. N counts the grades of the scheduler's day in the whole store, not the
   manual changes of a schedule. T is their total answer time, in minutes from 60
   seconds up (Anki: `rslib/src/stats/today.rs:10-28`,
   `rslib/src/storage/revlog/studied_today.sql`, `ftl/core/statistics.ftl:16-68`).
3. When a learning card comes back within a day: `The next learning card will be ready
   in N seconds.`, `… in N minutes.`, or `… in N hours.` (singular for one), then `There
   is one remaining learning card due later today.` or `There are N learning cards due
   later today.`
4. When reviews are still due and the review limit is reached: `Today's review limit
   has been reached, but there are still cards waiting to be reviewed. For optimum
   memory, consider increasing the daily limit in the options.`
5. When new cards remain and the new-card limit is reached: `There are more new cards
   available, but the daily limit has been reached. You can increase the limit in the
   options, but please bear in mind that the more new cards you introduce, the higher
   your short-term review workload will become.`

The finished content is read again from the scheduler every 60 seconds, and its texts
change (Anki: `CongratsPage.svelte:33-43`). App: when the scheduler then has a card to offer, the screen shows that card on its
front, in a new session on the same scope. Anki goes to its deck overview at that
point (`qt/aqt/overview.py:182-193`), which this app does not have. Anki's lines on buried cards, on custom study, and on a
deck description do not apply (Assumptions).

### Study settings dialog (App)

A dialog with the title **Study settings**, opened by **Study settings** on the Study
screen. The dialog has no other entry, so its use is in a session, and each
presentation of that session is in the record and in the analyses like each other
presentation (a default with no research; its source is the built form). Anki's deck options have many more settings; this dialog has the three of
FR-023, the fit, and the copy. From top to bottom:

1. The text `These settings apply to the whole workspace. Initial values are Anki
   defaults.`
2. The fields of the table below.
3. The button **Save settings**. It saves and closes the dialog. When a value changed,
   it ends the availability of Undo; when no value changed, it writes nothing.
4. The button **Fit scheduler**, and the fit section when a fit has run.
5. The heading **Save a copy** and its controls.

| Field | Bound | Text below the field | Message for a value outside the bound |
| --- | --- | --- | --- |
| **New cards per day** | Whole number, 0 to 9999 | `Whole number from 0 to 9999` | `Enter a whole number from 0 to 9999.` |
| **Reviews per day** | Whole number, 0 to 9999 | `Whole number from 0 to 9999` | `Enter a whole number from 0 to 9999.` |
| **Target recall** | 0.70 to 0.99 (Anki: `ts/routes/deck-options/FsrsOptions.svelte:371-387`) | `0.70 to 0.99. A higher target schedules reviews sooner.` | `Enter a target from 0.70 to 0.99.` |

A failure of **Save settings**, of **Fit scheduler**, or of **Apply fit** shows its
cause in a red alert below the button, and the dialog stays open. Each field is a text
field with no step. **Target recall** takes any decimal number
inside its bound, for example 0.905. With a value outside its bound in any field, **Save settings** saves no
field, shows the message of each such field, and leaves the dialog open. Escape closes the dialog, except while an action
of the dialog runs. The dialog has no Cancel button; when it closes without **Save
settings**, the changed field values are discarded.

**Fit section.** The result of a fit shows each time the dialog opens, until **Apply
fit**, **Close fit**, a saved setting that changed a value, or a start of the core
process removes it.
**Fit scheduler** is disabled while one of the three settings has an unsaved change
(the text of **Copy destination** is not a setting; it stays while the dialog is open), with
the text `Save changed settings before fitting.` While the fit runs: `Fitting scheduler
to stored reviews…`. When the fit ends, the section **Scheduler fit** shows:

1. `Review observations used: N`. N is the number of training items that Anki's fit
   reports for the history (`fsrs_items`).
2. `Lower log loss and RMSE mean closer predictions of the stored self-graded recall.
   These measures describe the history used for fitting.`
3. A table with the columns **Measure**, **Current**, **Fitted** and the rows **Log
   loss** and **RMSE**, each value with exactly 6 significant digits.
4. `Anki retained the current parameters.` when the fitted set equals the current set.
   **Apply fit** does not show then.
5. Two sections that are closed until the user opens them, **Current parameters** and
   **Fitted parameters**. Each holds the parameters of the set, separated by commas.
6. The buttons **Apply fit** and **Close fit**. **Apply fit** accepts the fit and closes
   the dialog. **Close fit** rejects it, writes nothing, and closes the fit section only.

When the history has no training item, or Anki reports it as insufficient, the dialog
shows Anki's message `Insufficient review history to perform this operation.` (Anki:
`ftl/core/deck-config.ftl:390`) in that alert, and no fit section. The numbers of the fit
section are not in the format of the locale: the decimal mark is a point, and the
parameters of a list are separated by a comma and a space.

**Save a copy.** The text `Copy the complete study store to a chosen folder. This
includes scheduling, recorded history, and retained images.`; the field **Copy destination**, which takes typed text. The path MUST be absolute: for
a relative path, or a path that starts with `~`, the message is `Enter an absolute
folder path.`, and no copy starts. Then the button **Choose copy folder**, which opens the folder picker and puts the chosen folder in the field; and the
button **Save a copy**, disabled while the destination is empty. While the copy runs:
`Saving the study store…`. When it ends: `Copy saved: <path>`, with the absolute path of the
directory `math-flashcards-study-<time>` that the copy made. A failure shows its
cause in the dialog.

### Choose a study store dialog (App)

The dialog opens when the workspace has no attached store and at least one store exists
(FR-041): once when the workspace opens, and again when the user selects **Study** or
**Statistics**.

After **Attach** or **Start new**, the dialog closes and the store is prepared. The
session or the Statistics dialog does not open; the user selects the control again.

1. The text `Attach the learning history for this workspace, or start a new store.`
2. One entry for each store, in the text order of the store identifiers (each is a random UUID in its 36-character form): its current path;
   `Folder exists` or `Folder moved or unavailable`; `Last used: <local date and time>`, the last time that the core opened that store;
   `Cards: N` (the cards of the scheduler, with the removed ones); `Grades: N` (the
   responses of the learning record, with the undone ones); `Earlier paths: <paths>` when it has more than one path; and
   the button **Attach**.
3. The buttons **Keep editing** (closes the dialog; Study stays unavailable; Escape does
   the same) and **Start
   new** (makes an empty store for the workspace).

### Statistics dialog (App)

A dialog with the title **Statistics**. It reads the list of analyses each time it
opens. It opens during a session, and the session
continues. Escape closes it.

| Element | Behaviour |
| --- | --- |
| Arrangement | One column: the list, then the progress indicator, the failure, or the result |
| List | One button for each analysis, with its title, in the order of the Unicode code points of the titles, and the summary of the analysis below the button. A click on the button runs the analysis. While an analysis runs, every button of the list is disabled. An analysis that could not be loaded shows its failure in place of the summary |
| Result | The table of the selected analysis: the title as the caption; each column heading with its unit in the size `sm` and the colour `dimmed`; a missing value as `—` with the tooltip `Not recorded`, also for a share with no graded presentation; a number in the format of Display formats |
| Before a selection | The list only. While the list loads, the progress indicator |
| The list cannot be read | The message `Analysis could not run` with the cause, and no button. For a record that cannot be read, the cause is `<path of the record>: <cause>` |
| No rows | The table headings and the text `No observations yet.` |
| Running | A progress indicator with the visible text `Running analysis` |
| Failure | The message `Analysis could not run` with the cause, in place of the table. The list and the other analyses stay usable |
| Rows of **Calibration** | The band for a missing prediction first, with the label `Not recorded`; then the bands in ascending order, with labels of the form `0.0–0.1`. A band with no grade has no row |
| Bands of **Calibration** | Band k, for k from 0 to 9, holds a prediction p with k/10 ≤ p < (k+1)/10; the last band also holds 1.0 |
| Rows of **Recall by folder** | In the order of the folder, by the bytes of its UTF-8 text, then the month. The top level shows as an empty **Folder** cell. A row with no graded presentation shows `—` as its share |

The two first analyses (FR-056) have these texts. A unit shows below its column name.

| Analysis | Summary | Columns |
| --- | --- | --- |
| **Calibration** | `Predicted recall and self-graded recall from review grades, grouped in probability bands.` | `Predicted recall band`; `Self-graded reviews`; `Mean predicted recall` (unit `probability`); `Self-graded recall` (unit `proportion`) |
| **Recall by folder** | `Presentations, self-graded Again share, and reveal time for recall of the cards in each folder and month.` | `Folder`; `Month` (unit `UTC`); `Presentations`; `Self-graded Again share` (unit `proportion`); `Mean time to reveal` (unit `ms`) |

### Keys

Every action has a key or is a button that takes the keyboard focus (Tab moves the
focus; Enter and Space select the focused button).

| Key | Where | Action |
| --- | --- | --- |
| Ctrl+K | Everywhere | Opens the action list, which has **Study**, **Statistics**, and **Compile diagrams** |
| Space, Enter | Study, before the reveal | Reveals the back, also with no button in focus |
| Space, Enter | Study, after the reveal | Selects the focused grade button. With no button in focus: grades **Good** (Anki: `qt/aqt/reviewer.py:665-671`, `884-885`) |
| 1, 2, 3, 4 | Study, after the reveal | Again, Hard, Good, Easy |
| U, Ctrl+Z | Study | Undo |
| E | Study, with a card on screen | Edit |
| O | Study | Study settings |
| Escape | Study | Return to editor |
| Escape | A dialog | Closes the dialog |

A key of the Study screen does nothing while it repeats, with Alt, Ctrl, or Meta (except
Ctrl+Z), while a grade is sent, and while a dialog is open.

### Display formats (App)

| Value | Format |
| --- | --- |
| Language | Every text of the interface is in English. No text follows the language of the system |
| A number in a field of the Study settings, and each scheduler parameter | The shortest decimal text that gives the stored 32-bit value again, with a point (`0.9`, `36500`) |
| Counts and interval texts of the bottom bar | The size `sm` of the app's component library. The bottom bar has a top border of 1 px in the border colour of the app (Anki: `qt/aqt/data/web/css/reviewer-bottom.scss:55-64`, `74-84`) |
| Date and time | The date and time format of the system locale, in local time |
| A number in a table of Statistics | A whole number in full. Another number rounded to at most 6 significant digits, with no zeros added. Both in the number format of the system locale, with its digit grouping |
| Month of an analysis | `YYYY-MM`, in UTC |
| Interval of a grade, and the statement of cards studied today | Anki's text, as given |

## Scheduler settings

A store that this app makes has these values. **Anki default** names a value that the
app does not set. Each source is in Anki at the revision of External sources. No research source supports a value that the **Set by** column marks `R19: default`
(`research.md` R19).

| Setting | Value | Set by | Source |
| --- | --- | --- | --- |
| Algorithm | FSRS on | App (Anki default: off) | `rslib/src/config/bool.rs:73-74` |
| FSRS parameters | The 21 default FSRS-6 values: 0.212, 1.2931, 2.3065, 8.2956, 6.4133, 0.8334, 3.0194, 0.001, 1.8722, 0.1666, 0.796, 1.4835, 0.0614, 0.2629, 1.6483, 0.6014, 1.8729, 0.5425, 0.0912, 0.0658, 0.1542 | Anki default, until an accepted fit | `fsrs` crate 6.6.2, read from the library; `rslib/src/deckconfig/update.rs:15,55-56` |
| New cards per day | 20 | Anki default, then the user | `rslib/src/deckconfig/mod.rs:44` |
| Reviews per day | 200 | Anki default, then the user | `rslib/src/deckconfig/mod.rs:45` |
| Target recall | 0.9 | Anki default (R19: default), then the user | `rslib/src/deckconfig/mod.rs:80` |
| Learning steps | 1 minute, 10 minutes | Anki default (R19: default) | `rslib/src/deckconfig/mod.rs:96` |
| Relearning steps | 10 minutes | Anki default (R19: default) | `rslib/src/deckconfig/mod.rs:97` |
| Learn-ahead limit | 20 minutes | Anki default | `rslib/src/config/schema11.rs:15` |
| Maximum interval | 36500 days | Anki default | `rslib/src/deckconfig/mod.rs:52` |
| Review order | Ascending retrievability | App (R19: default; Anki default: due date, then random) | `proto/anki/deck_config.proto:97-111` |
| New cards among reviews | Mixed with reviews | Anki default | `rslib/src/deckconfig/mod.rs:60` |
| Learning cards of an earlier day among reviews | Mixed with reviews | Anki default | `rslib/src/deckconfig/mod.rs:61` |
| Order in which new cards are gathered | By deck, in Anki's order of its deck names. The app names each deck by its path: each component of the path as the hexadecimal digits of its UTF-8 bytes, with `::` between the components. This order can differ from the order of the deck paths | Anki default | `rslib/src/deckconfig/mod.rs:58` |
| Order of the gathered new cards | The order gathered (the app has one card type) | Anki default | `rslib/src/deckconfig/mod.rs:59` |
| Position of a new card in its deck | The order in which the store received the card: decks by path, and the cards of a deck file from top to bottom | Anki default | `rslib/src/deckconfig/mod.rs:57` |
| Reschedule cards on a change of target recall or parameters | Off. A change applies from the next grade of each card and changes no existing due date | Anki default | `ts/routes/deck-options/FsrsOptions.svelte:416` |
| Limits start from top | On | App (Anki default: off) | `rslib/src/decks/tree.rs:147-154` |
| New cards ignore review limit | Off | Anki default | `rslib/src/config/bool.rs:73-74` (the rule that each other option is off) |
| Burying of related cards | Off | Anki default | `rslib/src/deckconfig/mod.rs:74-76` |
| Next day starts at | 4:00, local time | Anki default | `rslib/src/scheduler/mod.rs:61-75` |
| Leech threshold | 8 lapses, then each 4 more lapses | Anki default | `rslib/src/deckconfig/mod.rs:63`, `rslib/src/scheduler/states/review.rs:292-302` |
| Leech action | Add the tag `leech`; do not suspend | Anki default, set again by the app | `rslib/src/deckconfig/mod.rs:62`, `rslib/src/scheduler/answering/mod.rs:572-575` |
| Limit of the answer time in Anki's review log | 9999 seconds | App (Anki default: 60) | `rslib/src/deckconfig/mod.rs:65` |
| Backups | At least 30 minutes apart; 12 daily, 10 weekly, 9 monthly kept | Anki default | `rslib/src/config/mod.rs:286-296` |
| Undo steps kept | 30 | Anki default | `rslib/src/undo/mod.rs:15` |

Anki's review log has one row for each grade, with these values (Anki:
`rslib/src/storage/schema11.sql:51-61`, `rslib/src/revlog/mod.rs:35-76`):

| Value | Meaning |
| --- | --- |
| `id` | Time of the grade, milliseconds since 1970 |
| `cid` | Anki's card number |
| `usn` | Anki's synchronization number |
| `ease` | 1 Again, 2 Hard, 3 Good, 4 Easy; 0 for a manual change |
| `ivl` | New interval: days when positive, seconds when negative |
| `lastIvl` | Earlier interval, in the same form |
| `factor` | With FSRS, the difficulty on a scale of 100 to 1100 |
| `time` | Answer time in milliseconds, at most the limit above |
| `type` | 0 learning, 1 review, 2 relearning, 3 filtered, 4 manual, 5 rescheduled |

## Requirements *(mandatory)*

### Functional Requirements

**Study session**

- **FR-001**: Users MUST be able to start a session on a deck, a folder, or the whole
  workspace from inside the app, with the entry controls of the Interface section.
- **FR-002**: The system MUST show the front of a card with the back hidden, and reveal
  the back on the user's command.
- **FR-003**: The system MUST offer the grades Again, Hard, Good, and Easy for a revealed card, and MUST show for each grade the interval it produces, in the form
  that the Interface section gives.
- **FR-004**: The system MUST record each grade at the moment the user selects it.
  FR-028 and FR-029 give the content of the record.
- **FR-005**: The system MUST decide card order, intervals, learning steps, daily limits,
  and the day boundary with Anki's own scheduling code. The system MUST NOT contain a
  second implementation of these rules.
- **FR-006**: The system MUST state when Study for today is complete and MUST show
  how many cards the user graded, with the finished content of the Interface section.
- **FR-007**: Users MUST be able to do every action of Study, of Statistics, and of
  their dialogs with the keyboard alone. The Interface section gives the key of each
  action. The start of a session on one deck or one folder is in the context menu of
  the deck tree, which opens for the row in focus with the Menu key or Shift+F10.
- **FR-008**: The system MUST show the remaining counts of new, learning, and due cards
  during a session.

**Card content**

- **FR-009**: The system MUST render the native card source in Study through the
  editor's shared renderer, including macros, diagrams, and images.
- **FR-010**: The system MUST make every card of every saved deck available for study
  with no export or import step.
- **FR-011**: The system MUST apply a saved change of a deck to Study with no action by
  the user.
- **FR-012**: The Markdown decks MUST remain the only authored source of card content. The
  store MUST be reproducible from the decks, except for the learning data (Glossary).

**Identity and history**

- **FR-013**: The system MUST identify a card in Study by its card ID. Text, tags, deck,
  and position MUST NOT take part in the identity.
- **FR-014**: The system MUST keep a card's schedule and history when its text, tags,
  deck, or position changes and when its deck is renamed or merged.
- **FR-015**: The system MUST require card IDs to be unique in the workspace and MUST
  report each duplicate as a problem that names the cards. The deck that held the ID
  first keeps the card and its learning data, and only that card is offered. When no
  deck held the ID before (both arrive in one preparation), the deck whose path comes
  first keeps it. The order of the deck paths, here and in each other place of this
  specification, is the order of the paths relative to the workspace, as text. The system MUST NOT apply any change
  of the other deck file to the store, for any of its cards, until the duplicate is
  corrected.
- **FR-016**: When a card is removed from the decks, the system MUST stop offering it and
  MUST keep its schedule and history. When a card with the same ID returns, the system
  MUST restore that schedule.
- **FR-017**: The system MUST keep the learning data across restarts, crashes, and
  updates of the app.
- **FR-018**: The system MUST keep the learning data in the app's data directory for the
  user, with one store for each workspace, and MUST make dated backups of it, each with a
  copy of the learning record. The learning record holds each backup that was made, as
  a store event. Anki's library removes a backup file of its own by its rule; a backup is a
  copy, and its removal removes no learning data from the store. When Anki's rule
  removes a backup, the app moves the copy of the record of the same time to the system
  trash. The user has not confirmed that the library's direct removal of its backup
  files meets the constitution's rule on the deletion of user files. The system makes a backup when the store opens and when
  the app stops in order, if Anki's backup rule permits one (Scheduler settings). A
  backup is in the folder `backups/` of the store, with the name
  `backup-YYYY-MM-DD-HH.MM.SS.colpkg` in local time; the copy of the record has the same
  name with `.sqlite3` added. Anki's rule decides which backups stay (Anki:
  `rslib/src/collection/backup.rs:186-250`): from the newest backup to the oldest, it
  keeps every backup of today; then the newest backup of each earlier day, for 12 days;
  then the newest of each earlier week, for 10 weeks; then the newest of each earlier
  month, for 9 months; and it removes each other backup. The app has no
  function that restores a backup: the person restores learning data by attaching a
  complete copy (FR-041, FR-050). The store MUST NOT be a cache: the action that rebuilds cached data MUST NOT touch it.
- **FR-019**: The system MUST NOT replace an existing learning data with an empty one. Learning data that cannot be read MUST produce an error that names the file.

**Overview and control**

- **FR-020**: The system MUST show the new, learning, and due counts for each deck and
  folder, and MUST update them after each grade.
- **FR-021**: Users MUST be able to undo the last grade while that grade is the most
  recent step of the scheduler's undo history in the running app. A deck change that
  reached the store, a change of a scheduling setting, an accepted fit, a copy of the
  store, and the start of a session on another scope each end that condition. A new entry of the learning record alone does not.
  After an undo, the user can undo the grade before it in the same way, as far as the
  scheduler keeps steps (Scheduler settings). The undone card returns on its front.
  When Undo is unavailable, the system MUST show that it is, with the reason that the
  Interface section gives. Undo restores the schedule.
- **FR-022**: Users MUST be able to open the card on screen in the editor and return to
  the session.
- **FR-023**: Users MUST be able to set the daily new-card limit, the daily review limit,
  and the target recall probability. The three settings are one set of values for the
  whole workspace; no deck has values of its own. Each limit applies to the workspace,
  and to each folder and deck by the count rule of the Interface section. The bounds
  and the initial values are in the Interface section and in Scheduler settings. The
  settings MUST persist.
- **FR-024**: The system MUST NOT stop offering a card because the user failed it repeatedly.
- **FR-027**: The interface MUST name this function **Study**. The app already uses
  **Review changes** for the comparison of a deck with its package.

**Existing behaviour**

- **FR-025**: Study MUST consume the native card model and call Anki's library directly
  for scheduling. The app owns card parsing, content, and presentation.
- **FR-026**: Every card MUST start as a new card. The system imports no scheduler history
  from an Anki collection.

**Learning record**

- **FR-028**: For each presentation of a card, the system MUST record: the time, with the
  local time zone offset; the card ID; the deck, folder, deck title, and tags of the card
  at that moment; an identifier of the content shown; the session and the position (the number of the presentation in the session, from 1; an undo, a return from an edit, a change of the card in the store, a changed setting,
  an applied fit, and a copy of the store each make a new presentation) in
  it; the kind of presentation (new, learning, review, relearning); the time from showing
  the front to the reveal; the time from the reveal to the grade; the time the window was
  not in focus; the grade, or the fact that the user left without one; the interval each
  of the four grades offered; the scheduler's state and memory estimate for the card
  before and after; and the scheduling settings and parameter set in effect. The time without focus is the
  time, inside the presentation, in which the page was hidden or the window did not have
  the input focus; it is one total for the time before and after the reveal. The system MUST write each of
  these facts when it occurs: the reveal, with the time to it, before the grade or the end
  of the presentation; the grade, with its times, before the scheduler gets it. A
  presentation has at most one outcome, a grade or one end with no grade; a later report of
  an outcome adds nothing. A presentation that ends with no grade records, at its end, whether the back
  was shown, the time to the reveal when it was, and its time without focus. The time in which a dialog
  of the app is open over the card counts in the time to reveal or to grade, and not in
  the time without focus. The folder dialog of the desktop (**Choose copy folder**)
  takes the focus from the window, so its time is time without focus. FR-058 uses the same definition of the time without focus. The
  scheduler's state before the grade is the interval in days, the due value, the number
  of grades, the number of lapses, and the FSRS stability, difficulty, and
  retrievability; the last three are empty for a card that has no memory state. The
  state after the grade is the interval in days, the due value, and the FSRS stability
  and difficulty.
- **FR-029**: The system MUST record times as measured. A limit that the scheduler applies
  to its own recorded answer time MUST NOT limit the learning record.
- **FR-030**: The system MUST keep the content of each card as the user saw it at each
  presentation, so that an analysis can read what was shown after the card is edited or removed. One
  content version is the native front and back source, the identity of the rendering
  assets (the macro set and the renderer), the bytes of each image that the card refers
  to, and the mapping from the card's image references to those bytes. A diagram is in
  it as its source, which is part of the card source; its compiled SVG is not kept. An
  image whose target matches `^https?://` (case-insensitive) is remote, as in Anki: its
  URL is part of the card source, its bytes are not kept, Study and the editor show it
  from that URL, and it does not stop the synchronization of its deck (Anki c5e7d84d,
  `rslib/src/text.rs` `REMOTE_FILENAME` and `transform_html_paths`,
  `rslib/src/media/check.rs` `normalize_and_maybe_rename_files`).
- **FR-031**: The system MUST NOT delete or overwrite an entry of the learning record. An
  undo, a correction, and a removal are new entries that refer to earlier ones.
- **FR-032**: The system MUST record each session with its start, its scope, its end, and the cause of its end: `left` (the user left, or closed the window, with a card on
  screen), `finished` (the scope had no card left to offer; the session ends when the
  Finished state shows),
  `host-stopped` (the core stopped in order before the window ended the session, for
  example on a termination signal), or `recovered`
  (written at the next start for a session that has no end). A card that
  returns to the Finished state, and Undo from it, start a new session on the same
  scope. The model `machines/StudyLifecycle.tla` gives the states of the Study screen,
  of a session, and of a store, and the transitions between them.
- **FR-033**: The system MUST record each change to a card that the store applies:
  added, content changed, tags changed, moved, removed, restored, with its time.
- **FR-034**: The system MUST record each change of a scheduling setting and each change
  of the scheduler's parameters, with the earlier value, the later value, and the time.
- **FR-035**: The system MUST record, with each entry, the release of the app and the
  version of the scheduler that wrote it.
- **FR-036**: The learning record MUST be complete without the scheduler's own database:
  every row of Anki's review log is also in the learning record, with its nine values
  (Scheduler settings). The app has no function that makes a manual row (`ease` 0); a
  manual row that the log holds is in the record with an empty grade. An entry that the app writes
  at a later start, for a grade that it did not record when the grade was made, is
  marked as recovered. In it, the scheduler's state after the grade is empty, and the
  time of the grade is Anki's. When the app sent the grade, the entry has the
  presentation, the time to reveal, the time to grade, and the time without focus that the
  app wrote before it sent the grade (FR-028). The app finds that grade by the identity of
  the row in Anki's review log. For a row that the app did not send (a grade made outside
  the app, or by a release that did not write the sent grade), these fields are empty.
- **FR-037**: The learning record MUST be readable with standard data tools, without
  this app and without Anki, while the app runs and when it does not. It is one SQLite 3
  database file in write-ahead-log mode, with no extension module, no encryption, and no
  compression. A reader opens it read-only.
- **FR-038**: The project MUST document every field of the learning record: its meaning,
  its unit, and when it is empty.
- **FR-039**: The format of the learning record MUST only grow. Every entry written by an
  earlier release MUST stay readable and unchanged under every later release.
- **FR-040**: Merged into FR-018.
- **FR-041**: A store MUST belong to a workspace and not to its path. A store has an
  identifier and the list of the workspace paths that it was attached to, in order; the
  last is its current path. A workspace holds no identifier. The store of a workspace is the store whose current path is the path of the workspace.
  The making of a store for a workspace is its first attachment, and each attachment
  has its time. When more than one store has that current path, the store of the
  workspace is the one whose attachment to that path is the latest. A store that the
  user placed in the data directory, and whose current path is the path of the
  workspace, is the store of the workspace with no question. When the system
  finds no store for the path of a workspace and at least one store exists, it MUST ask
  the user to attach an existing store or to start a new one.
- **FR-042**: Users MUST be able to find the location of the learning record from inside
  the app, in the record block of the Study screen (Interface).
- **FR-043**: The learning record MUST stay on the user's machine. The system MUST NOT
  send any part of it elsewhere.

**Scheduling for long-term retention**

- **FR-044**: The system MUST offer due reviews in the order of ascending
  retrievability, at all times: the cards that the scheduler estimates the user is most
  likely to have forgotten come first. The order changes which cards wait only when the
  reviews due exceed what the user studies in a day; then the cards that the user knows
  best wait longest.
- **FR-045**: The scheduler tag `leech`, which Anki adds at the leech threshold
  (Scheduler settings), MUST survive every deck change, so that the record and the store both show which cards are weak.
- **FR-046**: Users MUST be able to fit the scheduler's parameters to the scheduler
  history of the whole store with Anki's own fitting code, see two measures of the fit
  for the current and for the fitted parameters, and accept or reject it. The measures
  are the two numbers that Anki's evaluation of a given parameter set returns, the log
  loss and the root-mean-square error over bins. The app shows them as given and
  computes neither (Anki: `rslib/src/scheduler/fsrs/params.rs:311-337`). When
  the history gives no training item, or Anki reports that the history is insufficient,
  the system MUST say so with Anki's message and MUST change nothing.

**One running copy and file placement**

- **FR-047**: The app MUST run as one copy. A second launch MUST bring the running
  window to the front and MUST NOT start a second copy.
- **FR-048**: The system MUST follow the XDG Base Directory Specification, version 0.8.
  A base directory whose variable is unset, empty, or not an absolute path takes the
  default of that specification: `~/.local/share` (data), `~/.config` (configuration),
  `~/.local/state` (state), `~/.cache` (cache). The core, the analyses, and the logs use
  the directory `math-flashcards` under each base directory. The shell library places
  its own two files by the identifier of the app, `dev.math.flashcards`, and offers no
  other name: the web view's data in `dev.math.flashcards/webview/` under the cache
  directory, and `dev.math.flashcards/preferences.json` under the configuration
  directory, which holds one value, the path of the last workspace. Each file it
  writes outside the workspace MUST be under the base directory for its kind: learning
  data under the data directory, preferences under the configuration directory, other
  persistent state under the state directory, and data that the app can regenerate under
  the cache directory. Removal of the cache and state directories MUST NOT lose learning
  data.

**Keeping the data**

- **FR-049**: All learning data of a workspace MUST be in one directory. A copy of that
  directory MUST be a complete store that the app attaches on any machine (FR-041).
- **FR-050**: Users MUST be able to write a complete copy of a store to a directory they
  choose, in one action, from inside the running app. The learning record MUST hold each copy that was made, with its time and place. The
  copy is the directory `math-flashcards-study-<UTC time>/<store identifier>/` inside the
  chosen directory, with the UTC time in the form `YYYYMMDDTHHMMSS.ffffffZ`. The chosen directory MUST exist and MUST be outside the directory that holds the
  stores (`math-flashcards/study/` under the XDG data directory). For a directory inside
  it the message is `Choose a copy destination outside the live Study data directory.`
  For a directory that does not exist, and when the copy fails, the system MUST show the
  cause that the operating system reports. A failed copy MUST leave no partial copy at the destination: the app moves what it
  wrote to the system trash. A session that is open stays open and shows its card in a
  new presentation; the control is in the Study settings dialog (Interface).
- **FR-051**: Every action in the app that bears on the user's learning MUST be
  recoverable from the git history of the workspace or from the learning record. The
  table below names the source for each action. An action in neither needs a stated
  reason.

| Action in the app | Git history of the workspace | Learning record |
| --- | --- | --- |
| Write, edit, tag, move, remove, or restore a card; rename, merge, or reorder decks | Each committed state of the deck files | Each saved state that reaches the store, with its time and the content (FR-030, FR-033) |
| Start, leave, or finish a study session | | FR-032 |
| See a card in study, reveal it, grade it, or leave it ungraded | | FR-028 |
| Undo a grade | | FR-031 |
| Change a scheduling setting; accept a fit | | FR-034 |
| Create, attach, copy, or back up a store | | FR-018, FR-041, FR-050 |
| Open a card in the editor, also from Study with **Edit** | | FR-058 |
| Search for cards | | Not recorded. A search gives a list; the card that the user opens from it is recorded as a view (FR-058). |
| Run an analysis or generate a package | | Not recorded. Neither is an act of learning or recall. |
| What a diagram or an image of a card showed at a presentation: the picture, the text of a missing diagram, or a failure text | | Not recorded. The record keeps the source, the identity of the rendering assets, and the image bytes. The display state of a diagram is a state of the cache, which the diagram job changes outside a presentation. |
| Run a fit and reject it | | Not recorded. A rejected fit changes no schedule and no setting, and the same fit can be computed again from the scheduler history. |

- **FR-058**: The system MUST record each time a card is open in the editor: the card, the time, how long it was open, and how long the window was without focus.
  The start of the view is written when the card opens, and its end, with the two times,
  when the card leaves the editor. A view that a stop of the app interrupted has its start
  and no end: its duration is unknown.
  A card is open in the editor while it is the selected card of the card list of the
  open deck file; the place of the text cursor does not count. This includes a card that
  the user opens from Study with **Edit**. The Study screen itself is not an editor
  view. The user
  sees the answer of a card there outside the schedule, and an analysis of recall needs
  that fact.

**Analysis and the three parts**

- **FR-052**: The core (scheduling, the store, and every write of the learning
  record) MUST be the only part of the app that changes learning data.
- **FR-053**: An analysis MUST read the learning record without the ability to change
  it, MUST compute its result from recorded history, and MUST keep no permanent data of
  its own.
- **FR-054**: Adding, changing, or removing an analysis or a view MUST NOT require a
  change to the core, to the format of the learning record, or to stored data.
- **FR-055**: Users MUST be able to list the analyses in the app, run one, and see its
  result, under the name **Statistics**. A failure of one analysis MUST NOT affect study
  or another analysis.
- **FR-056**: The first analyses MUST be these two. A recovered entry that has its
  presentation counts once, as each other grade. A recovered entry with no presentation is
  not counted (FR-036).
  1. **Recall by folder.** One row for each folder and month that has presentations
     whose grade was not undone. The folder is the path, relative to the workspace, of
     the folder that directly holds the deck; it is empty for a deck at the top level,
     and a folder does not include its subfolders. The month is the calendar month of
     the presentation in UTC. The row gives the number of those presentations, graded
     or not; the number graded Again divided by the number graded; and the mean time to
     reveal of those that have one.
  2. **Calibration.** For the presentations of kind review whose grade exists and was
     not undone: ten bands of the scheduler's predicted recall before the grade (the
     FSRS retrievability), each 0.1 wide, the last with 1.0 in it, and one band for a
     missing prediction. Each band gives the number of grades, the mean predicted
     recall, and the share graded Hard, Good, or Easy.
- **FR-057**: The project MUST check the boundaries between the interface, the core, and
  the analyses at each commit: no analysis imports the core, Anki, or the entry script;
  the core does not import the analyses; no analysis imports another; and the interface
  can change learning data only through the study requests of the bridge, so the shell
  grants it no permission to write a file or to open a database: its file-system
  permissions are to watch a path and to end a watch.

**Basis in research**

- **FR-059**: An analysis MUST name each measure that it computes from grades as
  self-graded, in the label of the measure's column and in the summary of the analysis. A grade is the person's own judgement of a recall in thought, and
  research finds that adults grade their own recalled definitions too high.
- **FR-060**: An analysis that reports a subject as weak or fluent MUST state, in its
  summary, that the result is about recall of the cards of that subject. Research finds weak transfer from
  recall of tested material to other use of it.

**Diagrams, logs, and dependencies**

- **FR-061**: One job MUST compile the diagrams of the saved decks. It runs without the
  app, from `just compile-diagrams`. The app MUST start the job when the app starts,
  on the user's request (**Compile diagrams**), and after the edit of a card ends. The
  app's start is the first opening of a workspace in a run of its process: the last
  workspace, or on a first run the workspace that the user chooses. The opening of another workspace during a run does not start the job, so the diagrams
  of that workspace that have no SVG in the cache show the text of a missing diagram
  until the user selects **Compile diagrams** or saves a card. A diagram that the job
  could not compile shows the same text, and the sidebar names its deck file. The
  edit of a card ends 2 seconds after the last save. The app starts the job at no other
  time. A card MUST show the cached SVG of a diagram and MUST NOT wait for a compile. The
  Pandoc TikZ filter owns the compile and the cache: it compiles a diagram only when the cache has no SVG for the diagram. The cache file
  of a diagram is `dzgtikz-<SHA-1>.svg` in `math-flashcards/tikz-images/` under the XDG
  cache directory. The SHA-1 is over these four texts in this order, with one zero byte between
  each two: the diagram source after the filter resolves its inputs, the LaTeX template
  of the filter, the TikZ assets digest, and the absolute path of the directory of the
  deck file (`filters/tikzcd.lua:241-254` of the Pandoc TikZ filter). A workspace that
  moves compiles its diagrams again. The TikZ assets digest is the SHA-256, in hexadecimal digits, of this
  text for each file of the app's copy of the TikZ assets, in the order of the paths:
  the relative path in UTF-8, one zero byte, the SHA-256 of the content in hexadecimal
  digits, one zero byte. The source of a
  diagram is in the card Markdown.
- **FR-062**: The app MUST write a log of its operations under the XDG state directory,
  in `math-flashcards/diagnostics/`: for each operation of the shell and of the bridge,
  its name, its start, its result, and its elapsed time, and for each failure its cause.
  Each process of the bridge writes a directory named by a new UUID, with
  `context.json` (the revision, the runtime, and the inputs), `events.jsonl` (one JSON
  object on each line, for the start and for the end of an operation), and one profile
  file for each operation. The shell writes `native/native.log`, one line for each event
  in the form `[date][time][target][level] event=… key=value`, in UTC, and at 40,000 bytes keeps the file as `native_<date>.log` and starts a new one
  (the `tauri-plugin-log` library of the shell). The app deletes no log. A move to the system trash that fails (FR-018, FR-050) leaves
  the file in its place, and the operation fails with the cause; the app does not
  delete the file.
  Each test run MUST keep its log, its timings, its revision, and its inputs in
  `test-history/`.
- **FR-063**: A failure of a dependency MUST reach the user with its cause, in the form
  that Edge Cases and the Interface section give: a store that Anki's library cannot
  read, a diagram that did not compile, and a missing Pandoc program or filter.

### Key Entities

- **Card**: One front and back pair of native Markdown source in a deck, identified by
  its card ID. It has tags and one deck; the shared editor renderer presents its source.
- **Deck**: One Markdown file. Its path in the workspace places it in the hierarchy of
  folders and decks. Its title is the name that the interface shows.
- **Schedule**: The scheduling state of one card: new, learning, review, or relearning;
  its due time;
  its interval; and the scheduler's memory estimate for it.
- **Response**: The entry of the learning record for the grade of one presentation: the
  time, the grade, the times the user took, and the schedule after.
- **Session**: One use of Study on one scope, from its start to its end (Glossary): a
  sequence of presentations.
- **Scheduling settings**: The daily new-card limit, the daily review limit, and the
  target recall probability.
- **Store**: The directory of all learning data of one workspace: schedules, responses,
  settings, and the learning record.
- **Learning record**: The permanent, append-only record of everything the app observes
  about the user's learning in one workspace. It is a file in the store and is readable without the app and without Anki.
- **Presentation**: One showing of one card to the user, with its times, its grade or
  the absence of one, the content shown, the card's subject at that moment, and the
  scheduler's state before and after.
- **Content version**: What a presentation showed: the front and back source, the
  identity of the rendering assets, the image bytes, and the mapping from the card's
  image references to those bytes (FR-030).
- **Card change**: One change that the store applied to a card: added, content
  changed, tags changed, moved, removed, or restored.
- **Settings change**: One change of a scheduling setting or of the scheduler's
  parameters, with the earlier and later values.
- **Core**: The part of the app that schedules, holds the store, and writes the
  learning record.
- **Analysis**: One computation over the learning record that gives the user a result
  about their learning. It has a name and a description, and it stands alone.
- **Store copy**: A complete copy of a store in a directory that the user chose.
- **Editor view**: One time that a card was open in the editor, with its
  duration and the time without focus (FR-058).
- **Undo entry**: One undo of one response, with its time (FR-031).
- **Store event**: One event of a store: created, attached to a path, copied to a
  directory, or backed up (FR-018, FR-041, FR-050).
- **Writer**: One start of the core on a store, with the release of the app and of
  Anki's library that each later entry of that start refers to (FR-035).
- **Parameter set**: One set of the scheduler's parameters, with its source (Anki's
  default or a fit) and the time it applied from.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: From a running app, the user reaches the first card of a session in at most
  two actions, with no export and no second program. An action is one click, or one key
  or key combination. The two actions are the **Workspace** button and **Study**, or the
  context menu of a deck and **Study**.
- **SC-003**: After a deck is saved, its changed cards show the new content in Study
  with no action by the user.
- **SC-004**: Across edits of text, moves between decks, deck renames, deck merges, and
  reorders, 100% of cards keep their due date and history.
- **SC-005**: When the app is terminated during a session, zero selected grades are lost.
- **SC-006**: On the full collection (3,537 cards in 79 decks on 2026-12-05), every card of
  every saved deck is available for study, and each row of the deck tree shows its
  counts.
- **SC-007**: A card in Study and the same card in the editor use the same native
  source and shared renderer for text, equations, diagrams, and images.
- **SC-008**: For 100% of grades, the interval that the app shows on the selected grade
  equals the interval that Anki's scheduler stores for the card (the label text equals
  the text that Anki's formatting gives for the stored interval), and Anki's own database
  check reports no problem in the store.
- **SC-009**: 100% of presentations, graded or not, are in the learning record with every
  field of FR-028 that occurred and that the app could observe before a stop. Every grade
  in the scheduler's log has its entry in the learning record.
- **SC-010**: Across undo, card edits, moves, removals, deck reorganization, the installation of a
  new release,
  **Rebuild cached data**, and a change of the workspace path, zero entries of the
  learning record are lost or changed.
- **SC-011**: With a standard database tool and the field documentation alone, the user
  computes, for any folder, deck, or tag and any period: the number of presentations, the
  share graded Again, and the mean time to reveal. No access to the app or to Anki's
  database is needed. A folder here is the folder of
  FR-056: the decks that it holds directly, without its subfolders.
- **SC-012**: For any past presentation, the record gives the exact front and back that
  the user saw.
- **SC-013**: A record written by the first release of this feature is readable, with
  every entry unchanged, by each later release.
- **SC-014**: A recorded time above Anki's limit for answer time equals the measured
  time within 0.1 seconds.
- **SC-015**: When the user starts the app while it runs, one copy runs afterward and
  its window is in front, in 100% of attempts.
- **SC-016**: After the whole test scenario in an empty home directory, every file that
  the app wrote outside the workspace is under one of the four XDG base directories,
  except a copy of the store in the directory that the user chose (FR-050).
  After the cache and state directories are removed, zero entries of the learning record
  are lost.
- **SC-017**: A copy made from inside the running app, placed in an empty data
  directory, attaches to the workspace and gives the same counts and the same entries of
  the learning record.
- **SC-018**: Adding an analysis changes zero files of the core, zero entries and zero
  format elements of the learning record, and zero results of the other analyses.
- **SC-019**: After every analysis in the app has run, 100% of the entries of the
  learning record are unchanged.

### Progress of long operations

Each of these operations shows that it runs:

| Operation | What shows |
| --- | --- |
| The first preparation of a workspace | The number of deck files prepared, of the total (Sidebar status) |
| The store catches up with a file that another program changed. The app watches the workspace folder and reads a changed file as it reads its own save | `Preparing study cards (N of M decks)` |
| An analysis | `Running analysis` |
| A fit | `Fitting scheduler to stored reviews…` |
| A copy of the store | `Saving the study store…` |
| The opening of Study, from the selection of **Study** to the first card or the Finished state | `Opening Study` |

## Assumptions

- A request of the bridge that reads or writes the disposable cache waits until another
  request of the same app releases it; a busy cache is not a failure. Default with no
  research: the cache is derived data, and the only writer of it is the app itself.
- One person uses one running copy of the app on one desktop machine. Synchronization
  with AnkiWeb, study on a phone, shared decks, and add-ons are out of scope.
- The workspace is a git repository, and the user or the user's agents commit it. The
  app makes no commit.
- The app is the only program that schedules these cards after this feature exists.
- Scheduling uses Anki's current algorithm, FSRS, with Anki's default parameters until
  the user accepts a fit to their own history (User Story 7). Scheduler settings gives
  each value.
- Each workspace has its own learning data.
- The subject of a card, for analysis, is its folder, its deck, and its tags. The system
  adds no separate subject classification.
- This feature makes the place for analyses and ships the two of FR-056. Further
  analyses, charts, and recommendations of study material are later additions to the
  analysis part. Each is added without a change to the core.
- The app has no command that deletes any part of the learning record.
- The grades, their keys, and the reveal key follow Anki's conventions: Space reveals,
  and 1 to 4 select Again, Hard, Good, and Easy.
- The person recalls the answer in thought and grades the recall. The app does not check
  an answer. Research on definitions favours a produced and checked answer (`research.md`
  R19); a form of study with one is a later feature.
- The target probability of recall, the learning steps, and the review order are
  defaults of Anki or choices from its manual, with the values of Scheduler settings. No
  research source supports their values (`research.md` R19).
- Cards have one front and one back. Cloze deletions, typed answers, audio, and card
  templates are out of scope.
- Filtered decks, custom study, burying, suspending by the user, flags, marks, card
  information, audio, and manual rescheduling are out of scope for this feature. These
  are the actions of the **More** menu of Anki's reviewer.
- Anki's licence is AGPL-3.0-or-later. One person uses the app on one machine, and the
  app is not given to another person, so the licence puts no duty on this feature. A
  distribution of the app would bring the combined work under that licence.
- The learning record grows by one entry for each presentation. With the initial limits
  that is about 300 presentations a day at most. A graded presentation adds 330 bytes
  of row content (measured by T058, research.md), about 36 MB a year at that rate,
  before page and index overhead.
- The card editor, package export, Problems list, and deck organization keep their
  current behaviour.
