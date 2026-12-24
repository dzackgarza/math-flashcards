ai_review_ci_schema_version := "1"
ai_review_ci_profile := "rust"
ai_review_ci_ref := "main"
ai_review_ci_release_channel := "main"
ai_review_ci_workflow_template_version := "1"
ai_review_ci_local_delegation := "global-justfile"
ai_review_ci_default_branch := "main"
export OFFLINE_IMAGE := env("OFFLINE_IMAGE", "ghcr.io/dzackgarza/sage:develop-documents")

[private]
default:
    @just --list

[private]
build: desktop-dependencies
    "$(uv python find --script desktop/backend.py)" desktop/backend.py build decks

[private]
compile-diagrams workspace="decks":
    "$(uv python find --script desktop/backend.py)" desktop/backend.py diagrams "{{workspace}}"

[private]
test: check-math lint-prose-citations
    uv run --offline scripts/check-decks.py

[private]
check-math:
    cd desktop && bun scripts/check-math.ts ../decks

[private]
check-citations:
    uv run --upgrade scripts/check-citations.py

[private]
lint-prose-citations:
    uv run --offline scripts/lint-prose-citations.py

[private]
test-push: && test
    @just -f ~/ai-review-ci/justfiles/rust.just -d . test-push

[private]
test-ci:
    @just -f ~/ai-review-ci/justfiles/rust.just -d . test-ci

[private]
test-commit: && test desktop-boundaries desktop-types desktop-source-test (machine "specs/001-in-app-review/machines/StudyLifecycle.cfg")
    @just -f ~/ai-review-ci/justfiles/rust.just -d . test-commit

[doc("Run one test file, as tests/NAME.test.ts or desktop/tests/NAME.test.ts, or one exact case of it")]
[working-directory("desktop")]
test-file file case="":
    ai-test-focus --runner bun --file {{quote(trim_start_match(file, "desktop/"))}} {{if case == "" { "" } else { "--case " + quote(case) }}}

[doc("Run one host test script under desktop/ that needs no browser, as tests/study-core.py, or one named case of it")]
[working-directory("desktop")]
test-host file case="":
    timeout 60 uv run {{quote(file)}} {{if case == "" { "" } else { quote(case) }}}

[doc("Run one check of the release that is already built: native, native-study, update, install or install-study")]
test-native check:
    timeout 600 just desktop-{{quote(check)}}-test

[doc("Run one browser scenario against the dev server: study, study-changes, study-interface, editor, quiver, startup, …")]
test-browser scenario:
    timeout 300 just desktop-test {{quote(scenario)}}

[doc("Run tier 1: the commit checks and one browser scenario for each user story")]
[private]
test-tier1: test-commit desktop-offline-test desktop-study-test (desktop-test "study-changes") (desktop-test "study-scopes") (desktop-test "study-corrections") (desktop-test "study-settings") (desktop-test "study-fit") (desktop-test "study-statistics") desktop-analysis-test

[doc("Build the native release and run the native and installation checks once at the feature-release milestone")]
[private]
test-release: desktop-build desktop-native-test desktop-native-study-test desktop-update-test desktop-install-test desktop-install-study-test

[doc("Run the browser scenarios once at a delivery milestone")]
[private]
test-acceptance: test-tier1 desktop-frontend desktop-corpus-test desktop-editor-test desktop-test (desktop-test "startup") (desktop-test "missing-pandoc") (desktop-test "study-duplicates") (desktop-test "study-timing") (desktop-test "study-draft") (desktop-test "study-copy") (desktop-test "study-preservation") (desktop-test "study-keys") (desktop-test "study-interface") (desktop-test "connections") desktop-diagram-test desktop-organization-test

[private]
_prepare-test: desktop-dependencies

[doc("Run the release and acceptance checks of a delivered milestone, then install the app. The workflow runs it after its last push.")]
[private]
install: desktop-dependencies test-acceptance test-release desktop-deploy

[private]
desktop-browser:
    uv run --upgrade --no-project --with playwright playwright install chromium

[private]
desktop-dependencies: && desktop-contract
    [ -d desktop/.parser ] || env -u GIT_INDEX_FILE git clone --quiet --filter=tree:0 --sparse --branch develop https://github.com/dzackgarza/Zettlr-pandoc-mathjax desktop/.parser
    env -u GIT_INDEX_FILE git -C desktop/.parser sparse-checkout set vendor/lezer-markdown-pandoc
    env -u GIT_INDEX_FILE git -C desktop/.parser pull --quiet --ff-only --no-recurse-submodules
    [ -d desktop/.renderer ] || env -u GIT_INDEX_FILE git clone --quiet --filter=tree:0 --sparse --branch main https://github.com/dzackgarza/pandoc-config desktop/.renderer
    env -u GIT_INDEX_FILE git -C desktop/.renderer sparse-checkout set styles filters templates
    env -u GIT_INDEX_FILE git -C desktop/.renderer pull --quiet --ff-only --no-recurse-submodules
    cd desktop && bun update --backend=copyfile
    cd desktop/src-tauri && cargo update --quiet
    uv run --upgrade desktop/backend.py prepare
    "$(cat desktop/runtime.txt)" -I desktop/scripts/anki-release.py
    uv run --upgrade desktop/scripts/prepare-diagrams.py
    uvx --refresh --from import-linter lint-imports --help

[private]
desktop-install: desktop-dependencies desktop-build desktop-deploy

[private]
desktop-update: desktop-install

[private]
desktop-deploy:
    uv run --upgrade desktop/linux/install.py desktop/src-tauri/target/release

[private]
desktop-install-test:
    uv run --upgrade desktop/tests/installation.py

[private]
desktop-install-study-test:
    uv run --upgrade desktop/tests/installation.py --study

[private]
desktop-dev:
    cd desktop && bunx tauri dev

[private]
desktop-run:
    desktop/src-tauri/target/release/desktop

[private]
desktop-web:
    cd desktop && bunx vite --host 127.0.0.1

[private]
desktop-build: desktop-types
    cd desktop && bunx tauri build --no-bundle
    @just -f ~/ai-review-ci/justfiles/rust.just -d . _rust-sweep

[doc("Generate the window's Study types and validators from the models of the host")]
[private]
[working-directory("desktop")]
desktop-contract:
    mkdir -p src/generated
    PYTHONPATH=. "$(cat runtime.txt)" scripts/study-schema.py > src/generated/study.schema.json
    bun scripts/study-contract.ts

[private]
desktop-types: desktop-contract
    cd desktop && bunx tsc --noEmit

[private]
desktop-frontend: desktop-types
    cd desktop && bunx vite build

[private]
desktop-editor-test: (desktop-test "editor")

[private]
desktop-diagram-test: (desktop-test "quiver")
    uv run --no-project desktop/tests/diagram-runtime.py

[doc("Run one browser scenario of the desktop app against the dev server, with its evidence under test-history/.")]
[private]
desktop-test scenario="full": desktop-browser
    #!/usr/bin/env -S uv run --no-project --with psutil --script
    import os
    import shutil
    import subprocess
    import sys
    import tempfile
    from pathlib import Path
    sys.path.insert(0, str(Path("desktop/tests").resolve()))
    from app_processes import wait_for_app
    from evidence import evidence
    scenarios = {"full": "uv run --upgrade tests/workbench.py", "startup": "uv run --upgrade tests/workbench.py --startup", "study": "xvfb-run -a uv run --upgrade tests/study.py", "study-changes": "xvfb-run -a uv run --upgrade tests/study-changes.py", "study-timing": "xvfb-run -a uv run --upgrade tests/study-timing.py", "study-scopes": "xvfb-run -a uv run --upgrade tests/study-scopes.py", "study-corrections": "xvfb-run -a uv run --upgrade tests/study-corrections.py", "study-draft": "xvfb-run -a uv run --upgrade tests/study-draft.py", "study-settings": "xvfb-run -a uv run --upgrade tests/study-settings.py"}
    environment = os.environ.copy()
    environment.pop("WAYLAND_DISPLAY", None)
    scenarios["study-fit"] = "xvfb-run -a uv run --upgrade tests/study-fit.py"
    scenarios["study-statistics"] = "xvfb-run -a uv run --upgrade tests/study-statistics.py"
    scenarios["study-copy"] = "xvfb-run -a uv run --upgrade tests/study-copy.py"
    scenarios["study-preservation"] = "xvfb-run -a uv run --upgrade tests/study-preservation.py"
    scenarios["study-keys"] = "xvfb-run -a uv run --upgrade tests/study-keys.py"
    scenarios["study-interface"] = "xvfb-run -a uv run --upgrade tests/study-interface.py"
    scenarios["editor"] = "uv run --upgrade tests/editor.py"
    scenarios["quiver"] = "uv run --upgrade tests/quiver.py"
    scenarios["connections"] = "uv run --upgrade tests/connections.py"
    scenarios["missing-pandoc"] = "uv run --upgrade tests/workbench.py --missing-pandoc"
    scenarios["study-duplicates"] = "xvfb-run -a uv run --upgrade tests/study-changes.py --duplicates"
    environment.setdefault("UV_CACHE_DIR", subprocess.check_output(["uv", "cache", "dir"], text=True).strip())
    environment.setdefault("UV_PYTHON_INSTALL_DIR", subprocess.check_output(["uv", "python", "dir"], text=True).strip())
    environment.setdefault("BUN_INSTALL_CACHE_DIR", subprocess.check_output(["bun", "pm", "cache"], text=True).strip())
    environment.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(Path(os.environ.get("XDG_CACHE_HOME", str(Path.home() / ".cache"))) / "ms-playwright"))
    environment["WAIT_ON_INTERVAL"] = "100"
    environment.setdefault("MESA_SHADER_CACHE_DIR", str(Path(os.environ.get("XDG_CACHE_HOME", str(Path.home() / ".cache"))) / "mesa_shader_cache"))
    with evidence("browser-{{scenario}}", Path("desktop/tests/fixtures")) as artifacts, tempfile.TemporaryDirectory(prefix="flashcards-browser-cache-") as directory:
        environment["XDG_CACHE_HOME"] = str(Path(directory) / "cache")
        environment["XDG_DATA_HOME"] = str(Path(directory) / "data")
        environment["XDG_STATE_HOME"] = str(Path(directory) / "state")
        environment["XDG_CONFIG_HOME"] = str(Path(directory) / "config")
        environment["HOME"] = str(Path(directory))
        if "{{scenario}}" not in ("full", "startup"):
            environment["FLASHCARDS_WORKSPACE"] = ""
        try:
            with (artifacts / "server.log").open("w") as log:
                subprocess.run(
                    ["bunx", "start-server-and-test", "just -f ../justfile desktop-web", "http-get://127.0.0.1:1420", scenarios["{{scenario}}"]],
                    cwd="desktop", check=True, env=environment,
                    stdout=log, stderr=subprocess.STDOUT,
                )
        finally:
            state = Path(environment["XDG_STATE_HOME"])
            wait_for_app(state)
            if state.is_dir():
                shutil.copytree(state, artifacts / "application-state")

[private]
desktop-study-test: (desktop-test "study")
    uv run --upgrade desktop/tests/study-core.py
    uv run --upgrade desktop/tests/study-recording.py
    uv run --upgrade desktop/tests/study-bridge.py

[private]
desktop-analysis-test:
    uv run --no-project python desktop/tests/analysis.py

[private]
desktop-boundaries: desktop-contract
    UV_OFFLINE=1 uv run --no-project desktop/tests/evidence.py boundaries desktop/tests/fixtures -- uv run --no-project desktop/tests/boundaries.py

[private]
desktop-organization-test: desktop-browser
    uv run --no-project desktop/tests/evidence.py organization desktop/tests/fixtures -- uv run --upgrade desktop/tests/organization.py

[private]
desktop-corpus-test:
    uv run --no-project desktop/tests/evidence.py corpus desktop/tests/fixtures -- bun test --cwd desktop tests/source-roundtrip.test.ts

[private]
desktop-source-test:
    uv run --no-project desktop/tests/evidence.py source desktop/tests/fixtures -- bun test --cwd desktop tests/paired-cards.test.ts tests/organization.test.ts tests/workspace.test.ts tests/cache-lock.test.ts tests/diagram-view.test.ts tests/study-contract.test.ts

[private]
desktop-offline-test:
    uv run --no-project desktop/tests/evidence.py offline desktop/tests/fixtures -- bun test --cwd desktop tests/offline.test.ts

[private]
desktop-native-test *arguments:
    uv run --no-project desktop/tests/evidence.py native desktop/tests/fixtures -- env -u WAYLAND_DISPLAY xvfb-run -a -s '-screen 0 1600x1200x24' dbus-run-session -- uv run --upgrade desktop/tests/native.py {{arguments}}

[private]
desktop-native-study-test:
    uv run --no-project desktop/tests/evidence.py native-study desktop/tests/fixtures -- env -u WAYLAND_DISPLAY xvfb-run -a -s '-screen 0 1600x1200x24' dbus-run-session -- uv run desktop/tests/native-study.py

[private]
desktop-installed-test *arguments:
    env -u WAYLAND_DISPLAY xvfb-run -a -s '-screen 0 1600x1200x24' uv run --upgrade desktop/tests/native.py --entry '{{env_var_or_default("XDG_DATA_HOME", env_var("HOME") / ".local/share")}}/applications/dev.math.flashcards.desktop' {{arguments}}

[private]
desktop-update-test:
    docker build --build-arg OFFLINE_IMAGE --tag math-flashcards-update-test - < desktop/tests/update.Dockerfile
    OFFLINE_IMAGE=math-flashcards-update-test uv run --no-project desktop/tests/evidence.py native-update desktop/tests/fixtures -- env -u WAYLAND_DISPLAY xvfb-run -a -s '-screen 0 1600x1200x24' dbus-run-session -- uv run --upgrade desktop/tests/native.py --updates --offline

[private]
trace-costs trace:
    unzip -p {{trace}} trace.trace | jq --slurp --raw-output --from-file desktop/tests/trace-costs.jq

[private]
desktop-format:
    uvx ruff check --fix desktop/backend.py desktop/tests desktop/linux/install.py
    uvx ruff format desktop/backend.py desktop/tests desktop/linux/install.py
    cd desktop && bunx prettier --write src tests/*.ts vite.config.ts index.html
    cd desktop/src-tauri && cargo fmt

[doc("Check one model of specs/: a TLA+ .cfg with TLC on its module, or a .dot graph with Graphviz.")]
machine file:
    #!/usr/bin/env bash
    set -euo pipefail
    file=$(realpath -e --relative-to=. -- {{quote(file)}})
    case "$file" in
        specs/*.dot) exec dot -Tsvg "$file" -o /dev/null ;;
        specs/*/machines/*.cfg) ;;
        *) echo "Select one specs/*/machines/*.cfg file or one .dot file under specs/." >&2; exit 2 ;;
    esac
    jar="$HOME/.cache/tla2tools/tla2tools-1.7.4.jar"
    if [ ! -f "$jar" ]; then
        mkdir -p "$(dirname "$jar")"
        curl -sSfL -o "$jar" https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar
    fi
    echo "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88  $jar" | sha256sum -c --quiet
    module=$(basename "$file" .cfg)
    meta=$(mktemp -d)
    trap 'trash "$meta"' EXIT
    cd "$(dirname "$file")"
    java -Xmx1g -XX:+UseParallelGC -cp "$jar" tlc2.TLC -workers 1 -fp 0 -seed 0 \
        -metadir "$meta" -config "$module.cfg" "$module.tla"
