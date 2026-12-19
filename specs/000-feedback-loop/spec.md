# Feature Specification: Feedback loop of work on math-flashcards

**Feature Branch**: `000-feedback-loop`
**Created**: 2026-12-12
**Status**: Draft
**Input**: The shared constitution defaults require one specification per Spec Kit setup for the feedback loop of work on the repository: what the focused loop runs, its process bound, how each run records its timing, and the triage of a loop that gets slow. Constitution V (tiers, five-minute tier 1), XII (timing history) and "Development Workflow" (commit and push gates hold only checks that take seconds) state the rules; this specification records the recipes that carry them.

## Current state (measured at 92b390412)

| Recipe | What it runs | Bound |
|---|---|---|
| `just test-file FILE [CASE]` (public) | `ai-test-focus --runner bun` on one `desktop/tests/*.test.ts` file or case | 60 s (ai-test-focus default) |
| `just test-host FILE` (public) | `timeout 60 uv run FILE` for one host script under `desktop/` | 60 s |
| `just test-commit` (commit gate) | `test` (`check-math`, `lint-prose-citations`, `uv run --upgrade scripts/check-decks.py`), `desktop-boundaries`, `desktop-frontend` (`tsc --noEmit` and `vite build`), `desktop-source-test` (four `bun test` files), and the `StudyLifecycle.cfg` machine check | none stated |
| `just test-push` (push gate) | `test` | none stated |
| `just test-tier1` (private) | `test-commit`, the study scenario and six study browser scenarios, the analysis test | constitution V: under five minutes; not measured here |
| `just test-acceptance` (private, delivery milestone) | `test-tier1` and the remaining browser scenarios | none stated |
| `just test-release` (private, release milestone) | native build (`tauri build`) and native, update and installation checks | none stated |

There is no `.github` directory; no CI runs any recipe. `desktop/tests/evidence.py` writes each wrapped run to `test-history/<timestamp>-<label>/`, which is tracked (1,384 run directories at 92b390412).

## User Scenarios & Testing

### User Story 1 - Check one file in seconds (Priority: P1)

**Acceptance Scenarios**:

1. **Given** a change under `desktop/`, **When** the agent runs `just test-file tests/<name>.test.ts` or `just test-host tests/<name>.py`, **Then** the run ends inside 60 s or is killed at 60 s.

### User Story 2 - Gates hold only checks that take seconds (Priority: P1)

**Acceptance Scenarios**:

1. **Given** a commit, **When** the hook runs `just test-commit`, **Then** every check in it takes seconds, does not depend on the load of the machine, and builds, installs and fetches nothing (constitution, "Development Workflow"; shared default). *Current state: not met; see FR-003.*

## Requirements

### Functional Requirements

- **FR-001**: The focused commands MUST be `just test-file` and `just test-host`, each bounded at 60 s. *Current state: met.*
- **FR-002**: Tier 1 (`just test-tier1`) MUST complete, setup included, in under five minutes (constitution V). *Current state: no recipe measures the tier as a whole against this limit.*
- **FR-003**: The commit and push gates MUST hold only checks that take seconds and build, install and fetch nothing. *Current state: not met. `test-commit` runs `vite build` (`desktop-frontend`), and `test` runs `uv run --upgrade`, which re-resolves dependencies against the package index on each run.*
- **FR-004**: Each wrapped test run MUST keep its log and timings with the repository, identified by revision, environment, inputs and result (constitution XII). *Current state: met for runs wrapped by `desktop/tests/evidence.py` (`test-history/`). Runs through `ai-test-focus` keep their log under `<git-common-dir>/ai-review-ci/test-focus/`, outside Git ([ai#84](https://github.com/dzackgarza/ai/issues/84)).*
- **FR-005**: A timing problem is optimised only from a triage table at its owning design document (constitution XII).

## Success Criteria

- **SC-001**: Every focused run ends inside 60 s.
- **SC-002**: The commit gate runs no build and no dependency resolution.

## Assumptions

- The repository has no CI; delivery and release checks are run by the person at milestones (constitution, "Development Workflow"). This specification does not add CI.
