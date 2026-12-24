"""Check the live import contracts and prove that each forbidden dependency fails."""

import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import tempfile


DESKTOP = Path(__file__).resolve().parents[1]


def lint(directory: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["uvx", "--from", "import-linter", "lint-imports", "--no-cache"],
        cwd=directory,
        env=os.environ | {"PYTHONPATH": str(directory)},
        capture_output=True,
        text=True,
        check=False,
    )


def main() -> None:
    baseline = lint(DESKTOP)
    assert baseline.returncode == 0, baseline.stdout + baseline.stderr
    violations = (
        ("analysis.catalog.boundary_probe", "study"),
        ("analysis.catalog.boundary_probe", "anki"),
        ("analysis.catalog.boundary_probe", "backend"),
        ("study.boundary_probe", "analysis"),
        ("analysis.catalog.boundary_probe", "analysis.catalog.boundary_peer"),
    )
    for importer, imported in violations:
        with tempfile.TemporaryDirectory(prefix="flashcards-imports-") as temporary:
            directory = Path(temporary)
            for package in ("study", "analysis"):
                shutil.copytree(
                    DESKTOP / package,
                    directory / package,
                    ignore=shutil.ignore_patterns("__pycache__"),
                )
            shutil.copy2(DESKTOP / ".importlinter", directory)
            shutil.copy2(DESKTOP / "backend.py", directory)
            (directory / "analysis/catalog/boundary_peer.py").write_text("")
            target = directory / (importer.replace(".", "/") + ".py")
            target.write_text(f"import {imported}\n")
            result = lint(directory)
            report = result.stdout + result.stderr
            assert result.returncode == 1, report
            assert f"{importer} -> {imported}" in report, report
    print("Import contracts reject every forbidden dependency.")

    capabilities = {
        path: [
            entry if isinstance(entry, str) else entry["identifier"]
            for entry in json.loads(path.read_text())["permissions"]
        ]
        for path in sorted((DESKTOP / "src-tauri/capabilities").glob("*.json"))
    }
    sources = {
        path: path.read_text()
        for path in (DESKTOP / "src").rglob("*")
        if path.suffix in {".ts", ".tsx"}
    }
    contract = (
        DESKTOP.parent / "specs/001-in-app-review/contracts/study-bridge.md"
    ).read_text()
    assert sorted(sent_actions(GENERATED, sources[GENERATED])) == sorted(
        CONTRACT_ACTION.findall(contract)
    )
    assert not interface_violations(capabilities, sources, contract), (
        interface_violations(capabilities, sources, contract)
    )
    probe = DESKTOP / "src/probe.ts"
    extra = DESKTOP / "src-tauri/capabilities/probe.json"
    cases = (
        ({extra: ["fs:allow-write-file"]}, {}, [f"{extra}: fs:allow-write-file"]),
        ({extra: ["fs:default"]}, {}, [f"{extra}: fs:default"]),
        ({extra: ["shell:allow-execute"]}, {}, [f"{extra}: shell:allow-execute"]),
        ({extra: ["sql:default"]}, {}, [f"{extra}: sql:default"]),
        (
            {},
            {probe: 'import { writeFile } from "@tauri-apps/plugin-fs";\n'},
            [f"{probe}: writeFile"],
        ),
        (
            {},
            {probe: 'import Database from "@tauri-apps/plugin-sql";\n'},
            [f"{probe}: @tauri-apps/plugin-sql"],
        ),
        (
            {},
            {probe: 'request({ action: "study-erase", workspace });\n'},
            [f"{probe}: study-erase"],
        ),
        (
            {},
            {GENERATED: 'action: "study-open" | "study-erase";\n'},
            [f"{GENERATED}: study-erase"],
        ),
    )
    for granted, written, expected in cases:
        assert (
            interface_violations(capabilities | granted, sources | written, contract)
            == expected
        ), (granted, written)
    print("The window keeps to the study bridge contract.")


GENERATED = DESKTOP / "src/generated/study.d.ts"
WINDOW_FILE_ACCESS = {"fs:allow-watch", "fs:allow-unwatch"}
FILE_SYSTEM_IMPORT = re.compile(
    r"import\s*\{([^}]*)\}\s*from\s*\"@tauri-apps/plugin-fs\""
)
SQL_IMPORT = re.compile(r"from\s*\"(@tauri-apps/plugin-sql[^\"]*)\"")
STUDY_ACTION = re.compile(r"action:\s*\"(study-[a-z-]+)\"")
GENERATED_ACTION = re.compile(r"\"(study-[a-z-]+)\"")
CONTRACT_ACTION = re.compile(r"^\| `(study-[a-z-]+)` \|", re.M)


def sent_actions(path: Path, text: str) -> list[str]:
    pattern = GENERATED_ACTION if path == GENERATED else STUDY_ACTION
    return list(dict.fromkeys(pattern.findall(text)))


def interface_violations(
    capabilities: dict[Path, list[str]], sources: dict[Path, str], contract: str
) -> list[str]:
    granted = [
        f"{path}: {permission}"
        for path, permissions in capabilities.items()
        for permission in permissions
        if permission.split(":")[0] in {"fs", "shell", "sql"}
        and permission not in WINDOW_FILE_ACCESS
    ]
    imported = [
        f"{path}: {name.strip()}"
        for path, text in sources.items()
        for match in FILE_SYSTEM_IMPORT.finditer(text)
        for name in match.group(1).split(",")
        if name.strip() and name.strip() != "watch"
    ] + [
        f"{path}: {match.group(1)}"
        for path, text in sources.items()
        for match in SQL_IMPORT.finditer(text)
    ]
    allowed = set(CONTRACT_ACTION.findall(contract))
    actions = [
        f"{path}: {action}"
        for path, text in sources.items()
        for action in sent_actions(path, text)
        if action not in allowed
    ]
    return granted + imported + actions


if __name__ == "__main__":
    main()
