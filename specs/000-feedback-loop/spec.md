# Feature Specification: Feedback loop of work on math-flashcards

**Feature Branch**: `000-feedback-loop`
**Created**: 2026-12-12
**Status**: Draft
**Input**: The shared constitution defaults require one specification per Spec Kit setup for the feedback loop of work on the repository: what the focused loop runs, its process bound, how each run records its timing, and the triage of a loop that gets slow. Constitution V (tiers, five-minute tier 1), XII (timing history) and "Development Workflow" (commit and push gates hold only checks that take seconds) state the rules; this specification records the recipes that carry them.

## Current state (measured at 1ea72c48b)

| Recipe | What it runs | Bound |
|---|---|---|
| `just test-file FILE [CASE]` (public) | `ai-test-focus --runner bun` on one `desktop/tests/*.test.ts` file or case | 60 s (ai-test-focus default) |
| `just test-host FILE` (public) | `timeout 60 uv run FILE` for one host script under `desktop/` | 60 s |
| `just test-native CHECK` (public) | One check of the release that is already built: `native`, `native-study`, `update`, `install` or `install-study` | 600 s |
| `just test-browser SCENARIO` (public) | One scenario of `desktop-test` against the dev server, with its evidence under `test-history/` | 300 s |
| `just test-commit` (commit gate) | `test` (`check-math`, `lint-prose-citations`, and `scripts/check-decks.py`), `desktop-boundaries`, `desktop-types` (`tsc --noEmit`, after `desktop-contract` writes the schema, the types and the validators of the Study messages from their Pydantic models), `desktop-source-test`, the `StudyLifecycle.cfg` machine check, and the shared staged check of ai-review-ci | none stated; 42.7 s at a load average of 8.0 to 9.0 (148 to 181 s for the last passing commits before 1ea72c48b) |
| `just test-push` (push gate) | The shared push check of ai-review-ci (the changed test files and the test files that use a changed source file, through `just test-file`), then `test` | none stated |
| `just test-ci` (private) | The shared CI check of ai-review-ci | none stated |
| `just test-tier1` (private) | `test-commit`, `desktop-offline-test` (two cases in a container with no network, from the image that `OFFLINE_IMAGE` names), the study scenario and six study browser scenarios, the analysis test | constitution V: under five minutes; 265.8 s on 2026-12-05 ([001 plan](../001-in-app-review/plan.md), Timing triage) |
| `just test-acceptance` (private, delivery milestone) | `test-tier1`, `desktop-frontend` (`vite build`) and the remaining browser scenarios | none stated |
| `just install` (private, delivery milestone) | `desktop-dependencies`, `test-acceptance`, `test-release` and `desktop-deploy`; the Spec Kit workflow runs it after the last push of a run | none stated |
| `just test-release` (private, release milestone) | native build (`tauri build`) and native, update and installation checks | none stated |

`desktop/tests/evidence.py` keeps each run in `test-history/<timestamp>-<label>/`.
Git ignores this local directory. Keep the run directory when moving a checkout.
To inspect an older run, download `original.bundle` and `original.bundle.sha256` from
`Cloud Archive/Git archives/math-flashcards/e9440fadb539/` in Dropbox. From the
download directory, verify the bundle and read the run by its directory name.

```bash
sha256sum -c original.bundle.sha256
git clone --bare original.bundle evidence.git
git -C evidence.git show "main:test-history/$run/run.json"
```

The gates use the prepared Python environment that `desktop/runtime.txt` names. It is in the uv cache, so a cleared cache removes it, and `check-math` then fails with the path of the missing interpreter. `just desktop-dependencies` prepares it.

## User Scenarios & Testing

### User Story 1 - Check one file in seconds (Priority: P1)

**Acceptance Scenarios**:

1. **Given** a change under `desktop/`, **When** the agent runs `just test-file tests/<name>.test.ts` or `just test-host tests/<name>.py`, **Then** the run ends inside 60 s or is killed at 60 s.

### User Story 2 - Gates hold only checks that take seconds (Priority: P1)

**Acceptance Scenarios**:

1. **Given** a commit, **When** the hook runs `just test-commit`, **Then** every check in it takes seconds, does not depend on the load of the machine, and builds, installs and fetches nothing (constitution, "Development Workflow"; shared default). *Current state: met.*

## Requirements

### Functional Requirements

- **FR-001**: The focused commands MUST be `just test-file` and `just test-host`, each bounded at 60 s. *Current state: met.*
- **FR-006**: Each release check MUST have a focused command, `just test-native`, that runs it alone against the release that is already built, and each browser scenario MUST have one, `just test-browser`. After a failure of one, correct it with this command before the whole of `just install` runs again. *Current state: met.*
- **FR-002**: Tier 1 (`just test-tier1`) MUST complete, setup included, in under five minutes (constitution V). *Current state: met on 2026-12-05, at 265.8 s. `desktop-offline-test`, 20.3 s, joined the tier later and replaced the same cases of the commit gate.*
- **FR-003**: The commit and push gates MUST hold only checks that take seconds and build, install and fetch nothing. *Current state: met. `desktop-dependencies` prepares each dependency; the gates run with it.*
- **FR-004**: Each wrapped test run MUST keep its log and timings with the repository, identified by revision, environment, inputs and result (constitution XII). *Current state: met for runs wrapped by `desktop/tests/evidence.py` (`test-history/`). Runs through `ai-test-focus` keep their log under `<git-common-dir>/ai-review-ci/test-focus/`, outside Git ([ai#84](https://github.com/dzackgarza/ai/issues/84)).*
- **FR-005**: A timing problem is optimised only from a triage table at its owning design document (constitution XII).

## Success Criteria

- **SC-001**: Every focused run ends inside 60 s.
- **SC-002**: The commit gate runs no build and no dependency resolution.

## Assumptions

- No CI workflow runs the test tiers; the person runs the delivery and release checks at milestones (constitution, "Development Workflow").
