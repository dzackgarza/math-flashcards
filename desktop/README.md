# Math Flashcards desktop editor

The editor opens the folder containing the deck Markdown files directly.
Subject subfolders contain decks; the workspace's `apkg/` subfolder holds
generated Anki packages and is excluded from deck discovery.
Markdown files remain the authored source.

## Run

From the repository root:

```bash
just desktop-install
```

Build dependencies: Bun, Rust, Cargo, `just`, and the [Tauri Linux prerequisites](https://v2.tauri.app/start/prerequisites/).
Dependency updates resolve current releases and retain package-manager lockfiles.
The editor uses `@dzack/pandoc-editor` from the sibling
`Zettlr-pandoc-mathjax/packages/pandoc-editor` workspace package. Zettlr and
the card fields share its source. Keep that checkout beside this repository.
`just desktop-dependencies` clones Zettlr-Pandoc's Pandoc parser
package (`vendor/lezer-markdown-pandoc` in
[Zettlr-pandoc-mathjax](https://github.com/dzackgarza/Zettlr-pandoc-mathjax)) from
its `develop` branch into `desktop/.parser`, and the npm override makes CodeMirror
use the same parser as card pairing.
Installation needs `uv`, Pandoc, `flock`, LuaLaTeX, `pdf2svg`, the TeX Live
TikZ dependencies, and network access to GitHub.
The local Quiver editor assets are reused from the sibling
`visual-tikz-editor/vendor/quiver` maintained fork. The installer also stages
the canonical Pandoc TikZ filter and macro templates from
`pandoc-config` main, plus the matching Quiver LaTeX package. All are part of
the installed release; ordinary editing and export do not fetch resources.
Install/update prepares an immutable release with its own Python environment
and installed bridge. It fetches the macro set and MathJax `stmaryrd` package
from pandoc-config main as one checked asset set. Opening, refreshing, loading,
and saving use these local resources. Package generation uses prepared local
renderer inputs through Ankdown. Missing runtime files produce an
installation error; run `just desktop-install` to prepare them.
Checks, review, and exports use the renderer assets loaded by the editor.
Install/update retains earlier asset sets for running sessions. Refresh or
return to the window after an update to see the restart notice. The next app
launch uses the updated set.
The native build includes the
bridge and local MathJax 4 assets, with the New Computer Modern font.
Installation adds **Math Flashcards** to the application menu and installs the
`math-flashcards` command. `just desktop-update` resolves dependencies, rebuilds,
validates the candidate release, and switches the active pointer. A failed
dependency update preserves the active installation. Earlier releases stay on
disk so running windows can keep their bridge, environment, and renderer files.

| Installed item | Location |
| --- | --- |
| Desktop entry | `$XDG_DATA_HOME/applications/dev.math.flashcards.desktop` |
| App and resources | `$XDG_DATA_HOME/math-flashcards/` |
| Active release | `$XDG_DATA_HOME/math-flashcards/active` |
| Prepared releases | `$XDG_DATA_HOME/math-flashcards/releases/` |
| Icon | `$XDG_DATA_HOME/icons/hicolor/128x128/apps/dev.math.flashcards.png` |
| Command | `~/.local/bin/math-flashcards` |
| Preferences | `$XDG_CONFIG_HOME/dev.math.flashcards/preferences.json` |

Unset XDG data and configuration directories use `~/.local/share` and `~/.config`.
The launcher supplies the installed `uv` and Pandoc directories to the app.
The installed app runs independently of the source checkout. `just desktop-deploy`
refreshes the installation from an existing build.

## Use

### Study and the learning record

Open the workspace menu and select **Study**. The app reads saved Markdown through
the editor's parser and renderer and schedules its native card identities with
Anki's library. Study saves a valid draft before starting. A structurally invalid
draft stays in the editor while Study uses the last valid saved content.

| Key | Where | Action |
| --- | --- | --- |
| Ctrl+K | Everywhere | Open the action list: **Study**, **Statistics**, **Compile diagrams** |
| Space, Enter | Study, before the reveal | Show the answer |
| Space, Enter | Study, after the reveal | Select the focused grade button; with no button in focus, grade **Good** |
| 1, 2, 3, 4 | Study, after the reveal | Again, Hard, Good, Easy |
| U, Ctrl+Z | Study | Undo the last grade while **Undo** is enabled |
| E | Study, with a card on screen | Edit the card; **Return to Study** saves it and shows it again |
| O | Study | Open **Study settings** |
| Escape | Study | Return to the editor |
| Escape | A dialog | Close the dialog |

The context menu of a deck or a folder has **Study**, which studies only that part of
the workspace. The grade buttons show Anki's proposed intervals.

The deck tree shows three counts for each deck and folder, in the order **New**,
**Learn**, **Due**, as Anki's deck list does. The legend above the total of the
workspace gives the three names in the colour of each count. The counts come from
Anki's due queue and daily limits. Before the reveal, the Study screen shows the
remaining counts of the session as `N + L + R`, in the same order and colours.

When the scope has no card to offer, the Study screen shows Anki's finished content:
the heading `Congratulations! You have finished this deck for now.`, the cards studied
today, the time to the next learning card, and a line for a review limit or a new-card
limit that was reached. The screen reads this content again every 60 seconds. When a
card becomes due, a new session shows it.

Study settings changes the new and review limits and the target recall. **Fit
scheduler** computes candidate parameters from recorded reviews; inspect the metrics,
then select **Apply fit** or **Close fit**. These metrics describe self-graded card
recall. They do not measure mathematical understanding.

The permanent learning store is under
`$XDG_DATA_HOME/math-flashcards/study/<store ID>/`. It contains the Anki collection,
the append-only `record.sqlite3`, retained source and media, and attachment metadata.
The record block at the bottom of the Study screen shows `Study store:` with the store
directory and `Learning record:` with the path of the record. Its button **Open study
store folder** shows the record file in the file manager. Cache rebuilding preserves
learning data. Detailed logs are under
`$XDG_STATE_HOME/math-flashcards/diagnostics/`; derived caches are under
`$XDG_CACHE_HOME/math-flashcards/`. The app runs as one copy for one person.

**Statistics**, in the workspace menu or Ctrl-K, reads the permanent record through
independent analyses. It shows recall by folder and month and scheduler calibration,
including missing predictions. Analyses use a read-only connection. See
[Adding an analysis](../docs/analyses.md) for the module contract and evidence limits.

**Save a copy** in Study settings writes the complete store to an existing folder.
The displayed path is the completed copy. To use it on another machine, place its
store-ID folder under that machine's Study data directory. Open the authored
workspace and select the existing store in the attachment dialog. The same dialog
reattaches a store after moving a workspace. **Start new** creates a separate history.

Opening and closing the store request automatic backups according to Anki's interval
and retention rules. Each `.colpkg` in the store's `backups/` folder has a matching
SQLite record snapshot. For recovery details and the record schema, see
[Reading the learning record](../docs/study-record.md).

The browser scenarios are `just desktop-test study`, `study-changes`, `study-timing`,
`study-scopes`, `study-corrections`, `study-draft`, `study-settings`, `study-fit`,
`study-statistics`, `study-copy`, or `study-preservation`. A browser opens six
connections to the development server, and a request that waits for its queue keeps
one. `src/queues.ts` limits the queued requests, so a foreground request always has a
free connection; the scenario `connections` checks it. Each scenario retains
logs, revision context, and timings [with Git metadata](../specs/000-feedback-loop/spec.md#run-records). `just desktop-analysis-test`
checks independent analyses. At a release milestone, `just test-release` builds the
native executable once and runs the native, update, and installation checks against it.

### Editing and workspace navigation

Ctrl-K searches deck names, card fronts, card backs, tags, and commands across
the workspace. Cards become searchable as background source reads finish.
The search field shows incomplete coverage until the reads finish, and shows
an error when a deck cannot be searched. Opening a card result reads the
current file and checks that the requested card still exists.
Search summaries and their exact source text are cached on disk by source digest
and parser version. Warm sessions reuse them after a current-file byte check.
The cache rebuild action also replaces these disposable records.
Package checks are cached as history. A gray tree marker means that current
inputs are being checked; its tooltip gives the previous result when available.
Only a completed current check supplies the package status. Review and update
can verify the complete workspace while other background work is incomplete.
File watches refresh the changed deck and packages that use the changed file.
Unrelated checked decks keep their results. Focus and manual refresh recheck
the workspace to cover missed notifications. A shared image change checks its
dependent packages without rereading unchanged deck sources.

The app opens the saved workspace on startup. On first launch it opens the
`decks/` folder in the repository used to build the app. Preferences use the standard Tauri store in
the XDG configuration directory.
Select the workspace name in the sidebar to open the workspace menu. Select
**Browse** or enter a workspace path to change it, then select a deck in the
tree. A dot after a deck name marks a deck whose Anki package is out of date.
Saved navigation can appear while the app reconciles directory membership.
The tree appears before workspace checks finish. A progress line shows the
checked coverage. Deck selection reads current file bytes independently of
package checks, and the package status shows **Checking Anki package…** until
verification finishes. Problems shows its own checked coverage while results
are incomplete. You can edit and save during these checks. Failed background
checks show an error and a retry action. Refresh uses local resources.
The shared CodeMirror card editors load from a local application chunk after
the navigation tree appears; opening a deck does not fetch dependencies from the
network. Source search, Problems checks, and card previews process the complete
workspace on cooperative idle turns and defer computational work briefly while
the user is typing. Nothing is silently omitted from the final results.
The card list shows its cards; select a card to edit its sides. **New** and
**Edited** mark the cards that the package does not contain yet.

Drag a card in the list to reorder it, or drop it on a deck in the tree to move it.
Ctrl-click toggles a card in the selection and Shift-click selects a range; dragging
a selected card moves the whole selection. A folder opens while a drag hovers over it.
Drag a deck onto another deck and confirm to merge them. **New deck** creates an
empty deck that can receive cards. **Undo** reverses the last organization
operation. Right-click a deck to update its package, review its changes, rename
it, or delete it; a folder offers a new deck in that folder. Renaming a deck
whose title comes from its path changes the title too. Deleting a deck sends the
deck file to the trash and removes the generated package. See [card organization](../docs/card-organization.md)
for the design sources and file operations. Relative media links follow their
original files across moves.
Ctrl-K opens a command menu that finds decks, cards, and actions. **Find a
card** filters the card list by front and back text. Edit **Front** and **Back** in
side-by-side CodeMirror fields. Both fields use Zettlr's shared Pandoc editor,
including list indentation, emphasis, headings, blockquotes, code, and TeX.
Set tags with **Tags**.
The app creates the card ID and stores the sides as paired fenced divs.
Each side can contain paragraphs, lists, math, and nested divs.

Each Front/Back field has **New diagram** and, for existing diagrams,
**Edit in Quiver**. Quiver opens locally in a full-screen diagram editor where
you can create vertices, connect arrows, edit labels and styles, and use its
keyboard and mouse tools. **Use diagram** commits the result to that card
through the ordinary save/conflict mechanism; **Cancel** preserves the current
authored source. The card editor shows the SVG that the shared Pandoc TikZ-cd
renderer compiles. Anki export uses the same renderer, so curved and double
arrows look the same in the editor and in Anki. The preview compiles on its own
backend queue, so saves and background checks continue while it runs. The
preview never changes the authored source. Each field is one document: a
diagram is a single unit in it, so the cursor moves past it, and selection,
copy, cut, paste, and undo include it. **View larger** opens a full-screen
vector view. **Edit source** shows the whole field as text for direct TikZ-cd
editing, and **Visual view** returns to the previews. The card stores each
diagram as `\begin{tikzcd}` ... `\end{tikzcd}` source. The editor recognizes
`q.uiver.app` links, Quiver imports them locally, and **Use diagram** replaces
the link with TikZ-cd. A literal code example stays text.

Anki package generation passes actual TikZ-cd blocks to pandoc-config's
canonical LuaLaTeX diagram renderer and embeds the generated SVG directly in
the exported card. It uses the Quiver LaTeX package from the same upstream
commit as the installed editor, including higher-cell arrow styles. An invalid
or unsupported diagram fails package generation and keeps the preceding
`.apkg`. The Markdown source stays the editable diagram source.

A deck contains `.front` and `.back` divs with a shared `card-id` attribute.
Pairs can appear in any order; fronts set the card order. Missing sides,
duplicate sides, and missing IDs are errors. See the [format](../README.md#card-format).

Math renders in place with MathJax and the exporter's macros, using the shared
editor's equation renderer. Click an equation, or move the cursor into it, to edit its
source. Saves and organization changes check each deck with the exporter's
Pandoc filter and media resolution.

An equation that MathJax cannot render shows the TeX error in red. An undefined
macro is an error, as in LaTeX. **Problems** at the bottom of the sidebar shows
the number of problems in all decks and opens a list of them, grouped by deck:

| Problem | Meaning |
| --- | --- |
| LaTeX | An equation does not render; the list shows the TeX error and the equation source |
| Card structure | The deck has an unpaired side, a duplicate side, or a missing ID |
| Empty answer | A card has no back; the exporter rejects it |

Select a problem to open its card. A red dot in the deck tree marks a deck with
problems, and **Problem** marks each card with problems in the card list. The
list follows the saved decks.

Use **Add card** or **Delete card** to change the deck. Edits save to the deck
file shortly after typing stops. Ctrl-S, switching decks, organization changes,
package updates, and closing the window save at once. A deck with invalid card
structure stays unsaved until it is corrected.

The app owns the deck files but does not lock them. When another program changes
the open deck, the editor shows the file. When the file changes while edits are
waiting to save, the save stops and a banner offers **Use the disk version** or
**Keep my version**.

The menu button at the right of the toolbar holds the deck actions:

| Action | Operation |
| --- | --- |
| Update Anki package | Builds the whole deck and replaces its package after the exporter succeeds; disabled when the package is up to date |
| Review changes | Lists the cards that the package lacks |
| Rename deck… | Renames the deck file and its path-derived title |
| Delete deck… | Sends the source to the trash and removes the generated package |
| Update all Anki packages | Updates every out-of-date package in the workspace |

**Generation output** shows the exporter result or error.

The toolbar shows one status:

| Status | Meaning |
| --- | --- |
| Saving… | Edits are waiting to be written to the deck file |
| Not saved: … | The edits cannot be saved; the text gives the cause |
| N changes not in the Anki package | Cards were added, edited, or removed after the package was generated |
| A reason, such as "The Anki package file changed after generation." | The package is out of date for a reason other than card changes: no package, missing or changed package file, card order, media, or exporter |
| Anki package up to date | Deck, referenced local media, exporter assets, and package bytes match the last successful build |
| No cards to export | The deck has no cards, so it has no package |
| Updating the Anki package… | The exporter is running |
| Generation failed | The last update failed; the previous package remains |

Select the status to review the changes. The review compares the deck with the
deck source that produced the package. It pairs cards by `card-id` and shows the
old and new text of each changed side. Select a card in the review to open it.
**Update Anki packages** at the bottom of the sidebar shows the number of
out-of-date decks and opens the same review for all of them.

Preferences use Tauri's app configuration directory. Build records, including
the deck source of each build, use the platform cache directory under
`math-flashcards/builds.sqlite3`. A deck without a build record is out of date
until the app generates its package. Filesystem watches refresh the status and
the open deck after workspace changes.

Saved navigation and reusable Problems results use `math-flashcards/derived.sqlite3` in the platform
cache directory. Reuse requires the same source bytes, checker, parser, and
renderer assets. A changed file is checked again even if its size and
modification time stay the same. Cache damage shows **Rebuild cached data**.
This action clears disposable results and checks them again. It preserves deck
files, Anki packages, preferences, and successful build records.

## Anki import

Import the generated `.apkg` with Anki's File → Import command.
The exporter derives note IDs from card content. Editing a card changes its ID.
Importing a regenerated package can add a replacement note while retaining the
old note. Removing a source card removes it from the generated package.
The package status describes the file, not the live Anki collection.
See [Anki's packaged deck documentation](https://docs.ankiweb.net/manual/importing/packaged-decks).

## Development and verification

| Command | Operation |
| --- | --- |
| `just desktop-dev` | Native Tauri development window |
| `just desktop-run` | The built native executable in `desktop/src-tauri/target/release` |
| `just desktop-web` | Browser editor with the real backend on localhost |
| `just desktop-types` | TypeScript check |
| `just desktop-frontend` | TypeScript check and frontend build |
| `just test-file tests/NAME.test.ts [CASE]` | One bun test file, or one exact case of it |
| `just test-host tests/NAME.py` | One host test script that needs no browser |
| `just desktop-editor-test` | Shared editor rendering, wrapping, and source edits in a browser |
| `just desktop-source-test` | Side preservation and pair validation |
| `just desktop-offline-test` | Package history and package generation in a container with no network, using the local image |
| `just desktop-corpus-test` | Each card range of `decks/` preserves its source and agrees with Pandoc |
| `just desktop-diagram-test` | Local Quiver import, diagram creation/reimport, autosave and offline SVG in an actual Anki package |
| `just desktop-installed-test --diagrams` | Real installed WebKit offline Quiver view/edit, asserting against clipped or illegibly small previews |
| `just desktop-test` | Managed browser scenario with real filesystem edits and real APKG generation |
| `just desktop-test startup` | Edit and save during incomplete workspace coverage |
| `just desktop-organization-test` | Tree drag, grouped moves, reorder, merge, new decks, rename, delete, Undo, and updating all packages |
| `just desktop-native-test` | Built native window and export on an isolated X11 display |
| `just desktop-native-test --timings` | Repeated release startup, selected-field, and native input paint measurements |
| `just desktop-native-test --timings --profile` | Short native selection profile with actual MathJax call durations |
| `just desktop-installed-test --timings` | The same timing case using the dispatcher from the installed desktop entry |
| `just desktop-install-test` | Installation and update in temporary XDG directories |
| `just install` | The delivery of a milestone: `desktop-dependencies`, `test-acceptance`, `test-release`, then `desktop-deploy`. The Spec Kit workflow runs it after its last push |
| `just test-release` | The native release build, then the native, native Study, update, installation, and installed Study checks |
| `just desktop-update-test` | Running temporary installation, update notice, and exports before and after restart with network access disabled |
| `just desktop-format` | Canonical Python, TypeScript, CSS, and Rust formatting |
| `just check-math` | The Problems list for every deck in the repository; fails when it is not empty |

`just test-commit` runs the deck check, math check, boundary checks, TypeScript check,
source check, the TLC model check, and the shared staged check of ai-review-ci. `just test-push`
runs the shared push check, then the deck and math checks. `just test-ci` runs the shared CI
checks. `just test-commit` uses the runtime that `just desktop-dependencies`
prepared, and builds and fetches nothing. `just test-tier1` adds the offline checks and one
browser scenario for each user story, `just test-acceptance` adds the frontend build, the other browser scenarios
and the corpus check, and `just test-release` runs the native and installation checks. The browser checks
install the Chromium build of the Playwright version they resolve.
The offline checks use the image installed for `sage-research`. Set
`OFFLINE_IMAGE` to select another local image. The runner uses rootless
Docker where installed and requires the image to be present before it starts.
It removes the container after the checks. A container whose caller dies
exits on its own after an hour.

Native capture requires Xvfb, xdotool, and Tesseract with its English data. The
update case also uses a session D-Bus, and a container with no network whose image adds
WebKitGTK, `gio` and `strace` to the local image (`desktop/tests/update.Dockerfile`). Tesseract waits
for the rendered package status before native input activates an export.
Timing cases also require WebKitWebDriver. They use the actual release WebView
through [Tauri's automation interface](https://v2.tauri.app/develop/tests/webdriver/example/selenium/).
The timing report is saved before the budget assertions run.
Screenshots, the browser trace, and
diagnostic logs are generated in `desktop/test-artifacts/`.

The browser scenario checks card typing, inline math, source preservation,
automatic saves, the change review, delete, package contents, package status,
disk changes to the open deck, save conflicts, failed export preservation, and
the Problems list. The native scenario runs the built executable with
disposable deck copies and isolated app data.
