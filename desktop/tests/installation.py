# /// script
# requires-python = ">=3.12"
# ///
"""Check installation and update with real build files and desktop tools."""

import argparse
import configparser
import contextlib
import fcntl
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import zipfile
from pathlib import Path

from evidence import evidence

REPOSITORY = Path(__file__).resolve().parents[2]


def offline_container(
    environment: dict[str, str], cleanup: contextlib.ExitStack
) -> list[str]:
    home = os.environ["HOME"]
    temporary = tempfile.gettempdir()
    container = subprocess.check_output(
        [
            "docker",
            "run",
            "--detach",
            "--network",
            "none",
            "--pid",
            "host",
            "--hostname",
            socket.gethostname(),
            "--user",
            f"{os.getuid()}:{os.getgid()}",
            "-v",
            f"{home}:{home}",
            "-v",
            f"{REPOSITORY}:{REPOSITORY}",
            "-v",
            f"{temporary}:{temporary}",
            "-e",
            f"HOME={home}",
            "-e",
            "SAGE_DOCKER_CONTAINER=1",
            *[
                argument
                for name, value in environment.items()
                for argument in ("-e", f"{name}={value}")
            ],
            os.environ["OFFLINE_IMAGE"],
            "sleep",
            "infinity",
        ],
        text=True,
    ).strip()
    cleanup.callback(subprocess.run, ["docker", "rm", "--force", container], check=True)
    return ["docker", "exec", "-i", "-w", os.getcwd(), container]


def release_files(release: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(release)): path.read_bytes()
        for path in release.rglob("*")
        if path.is_file() and not path.is_symlink()
    }


def running_copy(
    command: list[str],
    environment: dict[str, str],
    application: Path,
    workspace: Path,
    artifacts: Path,
) -> None:
    release = (application / "active").resolve(strict=True)
    resources = release / "lib" / "Math Flashcards"
    files = release_files(release)
    host = subprocess.Popen(
        [
            (resources / "runtime.txt").read_text().strip(),
            "-I",
            str(resources / "backend.py"),
            "study-host",
            "--release",
            "installation-test",
        ],
        env=environment,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=(artifacts / "running-host.log").open("w"),
        text=True,
    )

    def send(action: str, **values) -> dict:
        host.stdin.write(
            json.dumps({"action": action, "workspace": str(workspace), **values}) + "\n"
        )
        host.stdin.flush()
        reply = json.loads(host.stdout.readline())
        assert reply["ok"], reply
        return reply["result"]

    try:
        send("study-open")
        source = (workspace / "Basics.md").read_bytes()
        cards = sorted(
            set(re.findall(r'card-id="([^"]+)"', source.decode())) - {"study-image"}
        )
        synced = send(
            "study-sync",
            assets=json.loads((resources / "assets.json").read_text())["identity"],
            paths=["Basics.md"],
            decks=[
                {
                    "path": "Basics.md",
                    "source_hash": hashlib.sha256(source).hexdigest(),
                    "title": "Basics",
                    "tags": [],
                    "cards": [
                        {
                            "id": card,
                            "front": f"<p>{card} front</p>",
                            "back": f"<p>{card} back</p>",
                            "tags": [],
                            "media": [],
                            "references": {},
                        }
                        for card in cards
                    ],
                }
            ],
        )
        assert synced["failed"] == [], synced
        counts = send("study-counts")["counts"]
        assert counts["new"] == len(cards), counts
        with (artifacts / "running-update.log").open("w") as log:
            subprocess.run(
                command,
                env=environment,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        assert (application / "active").resolve(strict=True) != release
        assert release_files(release) == files
        assert send("study-counts")["counts"] == counts
        begun = send("study-begin", scope={"kind": "workspace"})
        assert begun["next"]["state"] == "Card", begun
        send("study-end", session=begun["session"])
    finally:
        host.stdin.close()
        assert host.wait(timeout=30) == 0
        host.stdout.close()
    assert release_files(release) == files


def study_installation(artifacts: Path) -> None:
    """Install and update a real release while preserving isolated learning data."""
    desktop = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="flashcards-installed-study-") as directory:
        root = Path(directory)
        data = root / "data"
        workspace = root / "workspace"
        shutil.copytree(desktop / "tests" / "fixtures" / "study", workspace)
        environment = os.environ | {
            "XDG_DATA_HOME": str(data),
            "XDG_STATE_HOME": str(root / "state"),
            "XDG_CACHE_HOME": str(root / "cache"),
        }
        command = [
            "uv",
            "run",
            "--upgrade",
            str(desktop / "linux" / "install.py"),
            str(desktop / "src-tauri" / "target" / "release"),
            "--data-dir",
            str(data),
            "--bin-dir",
            str(root / "bin"),
        ]
        with (artifacts / "installation.log").open("w") as log:
            subprocess.run(
                command,
                env=environment,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        resources = (
            data / "math-flashcards" / "active" / "lib" / "Math Flashcards"
        ).resolve(strict=True)
        python = (resources / "runtime.txt").read_text().strip()
        requests = [
            {"action": "study-open", "workspace": str(workspace)},
            {
                "action": "study-view-start",
                "workspace": str(workspace),
                "deck": "Basics.md",
                "card_id": "study-absolute-value",
            },
            {
                "action": "study-viewed",
                "workspace": str(workspace),
                "view": 1,
                "shown_ms": 2000,
                "unfocused_ms": 0,
            },
        ]
        result = subprocess.run(
            [
                python,
                "-I",
                str(resources / "backend.py"),
                "study-host",
                "--release",
                "installation-test",
            ],
            input="".join(json.dumps(request) + "\n" for request in requests),
            env=environment,
            text=True,
            capture_output=True,
        )
        (artifacts / "installed-host.log").write_text(result.stdout + result.stderr)
        assert result.returncode == 0, result.stderr
        replies = [json.loads(line) for line in result.stdout.splitlines()]
        assert all(reply["ok"] for reply in replies), replies
        store = Path(replies[0]["result"]["store"])
        before = {
            str(path.relative_to(store)): path.read_bytes()
            for path in store.rglob("*")
            if path.is_file()
        }
        with (artifacts / "update.log").open("w") as log:
            subprocess.run(
                command,
                env=environment,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        assert {
            str(path.relative_to(store)): path.read_bytes()
            for path in store.rglob("*")
            if path.is_file()
        } == before
        updated = (
            data / "math-flashcards" / "active" / "lib" / "Math Flashcards"
        ).resolve(strict=True)
        assert updated != resources
        python = (updated / "runtime.txt").read_text().strip()
        result = subprocess.run(
            [
                python,
                "-I",
                str(updated / "backend.py"),
                "study-host",
                "--release",
                "installation-test",
            ],
            input=json.dumps(requests[0]) + "\n",
            env=environment,
            text=True,
            capture_output=True,
        )
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout)["result"]["store"] == str(store)
        running_copy(
            command, environment, data / "math-flashcards", workspace, artifacts
        )


def prepare_asset_update(build: Path, candidate: Path, resources: Path) -> None:
    """Prepare a changed renderer set with the real bridge's asset model."""
    candidate.mkdir()
    configuration = json.loads(
        (
            Path(__file__).resolve().parents[1] / "src-tauri" / "tauri.conf.json"
        ).read_text()
    )
    shutil.copy2(build / "desktop", candidate / "desktop")
    for name in configuration["bundle"]["resources"].values():
        if name in {"runtime.txt", "active-assets.json"}:
            continue
        if name.endswith("/"):
            shutil.copytree(build / name, candidate / name)
        else:
            shutil.copy2(build / name, candidate / name)
    python = (resources / "runtime.txt").read_text().strip()
    subprocess.run(
        [
            python,
            "-c",
            "from pathlib import Path; import backend, sys; old=backend.installed_assets(); macros=old.macros | {'maintenanceProof': r'\\mathrm{updated}'}; assets=backend.AssetSet(identity=backend.asset_identity(macros, old.stmaryrd, old.renderer), macros=macros, stmaryrd=old.stmaryrd, renderer=old.renderer); candidate=Path(sys.argv[1]); (candidate / 'assets.json').write_text(assets.model_dump_json()); (candidate / 'asset-sets' / (assets.identity + '.json')).write_text(assets.model_dump_json())",
            str(candidate),
        ],
        cwd=resources,
        check=True,
    )


def main() -> None:
    desktop = Path(__file__).resolve().parents[1]
    with (
        tempfile.TemporaryDirectory(prefix="flashcards-install-") as directory,
        contextlib.ExitStack() as cleanup,
    ):
        root = Path(directory)
        os.environ["XDG_STATE_HOME"] = str(root / "state")
        data = root / "data with spaces 100%"
        commands = root / "bin with spaces 100%"
        arguments = [
            "uv",
            "run",
            "--upgrade",
            str(desktop / "linux" / "install.py"),
            str(desktop / "src-tauri" / "target" / "release"),
            "--data-dir",
            str(data),
            "--bin-dir",
            str(commands),
        ]
        subprocess.run(arguments, check=True)
        entry_path = data / "applications" / "dev.math.flashcards.desktop"
        entry = configparser.ConfigParser(interpolation=None)
        entry.read(entry_path)
        assert entry["Desktop Entry"]["Name"] == "Math Flashcards"
        subprocess.run(["desktop-file-validate", str(entry_path)], check=True)
        resources = (
            data / "math-flashcards" / "active" / "lib" / "Math Flashcards"
        ).resolve(strict=True)
        for name in ("backend.py", "paired-cards.lua", "assets.json"):
            assert (resources / name).read_bytes() == (
                desktop / "src-tauri" / "target" / "release" / name
            ).read_bytes()
        tikz_files = sorted(
            file.relative_to(resources / "tikz-assets")
            for file in (resources / "tikz-assets").rglob("*")
            if file.is_file()
        )
        assert tikz_files
        for name in tikz_files:
            assert (resources / "tikz-assets" / name).read_bytes() == (
                desktop / "src-tauri" / "target" / "release" / "tikz-assets" / name
            ).read_bytes()
        python = (resources / "runtime.txt").read_text().strip()
        workspace = root / "offline workspace"
        workspace.mkdir()
        source = (desktop.parent / "decks" / "Analysis" / "Precalculus.md").read_text()
        deck = workspace / "Study.md"
        deck.write_text(source)
        offline_values = {
            "XDG_CACHE_HOME": str(root / "fresh cache"),
            "UV_OFFLINE": "1",
        }
        environment = os.environ | offline_values
        container = offline_container(offline_values, cleanup)
        offline = [*container, python, str(resources / "backend.py")]
        listed = subprocess.run(
            offline,
            input=json.dumps({"action": "list", "workspace": str(workspace)}),
            text=True,
            capture_output=True,
            check=True,
            env=environment,
        )
        listing = json.loads(listed.stdout)
        assert [item["path"] for item in listing["decks"]] == ["Study.md"]
        assert listing["decks"][0]["source"] == source
        assert (
            listing["macros"]
            == json.loads((resources / "assets.json").read_text())["macros"]
        )
        loaded = subprocess.run(
            offline,
            input=json.dumps(
                {
                    "action": "load",
                    "workspace": str(workspace),
                    "path": "Study.md",
                    "generation": 0,
                }
            ),
            text=True,
            capture_output=True,
            check=True,
            env=environment,
        )
        document = json.loads(loaded.stdout)
        assert document["source"] == source
        assert document["hash"] == hashlib.sha256(source.encode()).hexdigest()
        edited = source.replace("Precalculus", "Offline study")
        subprocess.run(
            offline,
            input=json.dumps(
                {
                    "action": "save",
                    "generation": 0,
                    "workspace": str(workspace),
                    "path": "Study.md",
                    "source": edited,
                    "expected": document["hash"],
                }
            ),
            text=True,
            capture_output=True,
            check=True,
            env=environment,
        )
        assert deck.read_text() == edited
        assets = json.loads((resources / "assets.json").read_text())
        assert (
            resources / "asset-sets" / (assets["identity"] + ".json")
        ).read_bytes() == (resources / "assets.json").read_bytes()
        generated = subprocess.run(
            offline,
            input=json.dumps(
                {
                    "action": "generate",
                    "workspace": str(workspace),
                    "path": "Study.md",
                    "assets": assets["identity"],
                }
            ),
            text=True,
            capture_output=True,
            check=True,
            env=environment,
        )
        result = json.loads(generated.stdout)
        assert result["status"] == "Up to date"
        with zipfile.ZipFile(result["package"]) as package:
            media = json.loads(package.read("media"))
            macro_file = next(
                name for name, value in media.items() if value == "_ankdown_macros.js"
            )
            stmaryrd, assignment = (
                package.read(macro_file).decode().split("\nwindow.ANKDOWN_MACROS = ")
            )
            assert stmaryrd == assets["stmaryrd"]
            assert json.loads(assignment.removesuffix(";")) == assets["macros"]
        command = commands / "math-flashcards"
        assert command.is_symlink()
        assert command.resolve() == data / "math-flashcards" / "launch"
        original_entry = entry_path.read_bytes()
        entry_path.write_text(
            "[Desktop Entry]\nType=Application\nName=Old installation\nExec=false\n"
        )
        subprocess.run(arguments, check=True)
        assert entry_path.read_bytes() == original_entry
        assert (
            data / "math-flashcards" / "active" / "bin" / "desktop"
        ).read_bytes() == (
            desktop / "src-tauri" / "target" / "release" / "desktop"
        ).read_bytes()
        application = data / "math-flashcards"
        active_release = (application / "active").resolve(strict=True)
        current_resources = active_release / "lib" / "Math Flashcards"
        assert current_resources != resources
        window = os.open(active_release, os.O_DIRECTORY)
        cleanup.callback(os.close, window)
        fcntl.flock(window, fcntl.LOCK_SH)
        current_python = (current_resources / "runtime.txt").read_text().strip()
        current_offline = [
            *container,
            current_python,
            str(current_resources / "backend.py"),
        ]
        original_assets = (current_resources / "assets.json").read_bytes()
        original_launcher = (application / "launch").read_bytes()
        original_runtime = (current_resources / "runtime.txt").read_bytes()
        original_releases = sorted(
            path.name for path in (application / "releases").iterdir()
        )
        candidate = root / "next build"
        build = desktop / "src-tauri" / "target" / "release"
        prepare_asset_update(build, candidate, current_resources)
        installer = desktop / "linux" / "install.py"
        installer_python = subprocess.check_output(
            ["uv", "python", "find", "--script", str(installer)], text=True
        ).strip()
        failed_environment = os.environ.copy()
        failed_environment.pop("UV_OFFLINE", None)
        failed_environment.update(
            {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        )
        failed = subprocess.run(
            [
                "unshare",
                "--user",
                "--map-root-user",
                "--net",
                installer_python,
                str(installer),
                str(candidate),
                "--data-dir",
                str(data),
                "--bin-dir",
                str(commands),
            ],
            text=True,
            capture_output=True,
            env=failed_environment,
            check=False,
        )
        assert failed.returncode != 0, (
            "The disconnected dependency update unexpectedly succeeded."
        )
        assert (application / "active").resolve(strict=True) == active_release
        assert (
            sorted(path.name for path in (application / "releases").iterdir())
            == original_releases
        )
        assert (current_resources / "assets.json").read_bytes() == original_assets, (
            failed.stderr
        )
        assert (application / "launch").read_bytes() == original_launcher
        assert (current_resources / "runtime.txt").read_bytes() == original_runtime
        retained = subprocess.run(
            current_offline,
            input=json.dumps({"action": "list", "workspace": str(workspace)}),
            text=True,
            capture_output=True,
            check=True,
            env=environment,
        )
        assert json.loads(retained.stdout)["macros"] == assets["macros"]
        assert json.loads(retained.stdout)["decks"][0]["status"] == "Up to date"
        assert deck.read_text() == edited
        assert entry_path.read_bytes() == original_entry
        subprocess.run(
            [
                installer_python,
                str(installer),
                str(candidate),
                "--data-dir",
                str(data),
                "--bin-dir",
                str(commands),
            ],
            check=True,
        )
        updated_resources = (
            application / "active" / "lib" / "Math Flashcards"
        ).resolve(strict=True)
        updated_python = (updated_resources / "runtime.txt").read_text().strip()
        updated_offline = [
            *container,
            updated_python,
            str(updated_resources / "backend.py"),
        ]
        original = subprocess.run(
            current_offline,
            input='{"action":"assets"}',
            text=True,
            capture_output=True,
            check=True,
            env=environment,
        )
        original_set = json.loads(original.stdout)
        adopted = subprocess.run(
            updated_offline,
            input='{"action":"assets"}',
            text=True,
            capture_output=True,
            check=True,
            env=environment,
        )
        adopted_set = json.loads(adopted.stdout)
        assert original_set["identity"] == assets["identity"]
        assert adopted_set["identity"] != original_set["identity"]
        version = subprocess.run(
            current_offline,
            input='{"action":"asset-version"}',
            text=True,
            capture_output=True,
            check=True,
            env=environment,
        )
        assert json.loads(version.stdout)["identity"] == adopted_set["identity"]
        for runtime, renderer in (
            (current_offline, original_set),
            (updated_offline, adopted_set),
        ):
            generated = subprocess.run(
                runtime,
                input=json.dumps(
                    {
                        "action": "generate",
                        "workspace": str(workspace),
                        "path": "Study.md",
                        "assets": renderer["identity"],
                    }
                ),
                text=True,
                capture_output=True,
                check=True,
                env=environment,
            )
            exported = json.loads(generated.stdout)
            assert exported["status"] == "Up to date"
            with zipfile.ZipFile(exported["package"]) as package:
                media = json.loads(package.read("media"))
                macro_file = next(
                    name
                    for name, value in media.items()
                    if value == "_ankdown_macros.js"
                )
                script, assignment = (
                    package.read(macro_file)
                    .decode()
                    .split("\nwindow.ANKDOWN_MACROS = ")
                )
                assert script == renderer["stmaryrd"]
                assert json.loads(assignment.removesuffix(";")) == renderer["macros"]
    print(
        "Installation and update preserve the native build and refresh the validated desktop entry."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--study",
        action="store_true",
        help="Check native Study installation and retained learning data.",
    )
    if parser.parse_args().study:
        with evidence(
            "installed-study", Path(__file__).parent / "fixtures" / "study"
        ) as artifacts:
            study_installation(artifacts)
    else:
        main()
