# /// script
# requires-python = ">=3.12"
# dependencies = ["inotify-simple", "playwright", "psutil"]
# ///
"""Save a complete learning store while Study is active."""

import argparse
import configparser
import json
import os
import re
import shutil
import sqlite3
import subprocess
import tempfile
import time
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote

import psutil
from inotify_simple import INotify, flags
from evidence import evidence
from presentations import latest, presented_again
from playwright.sync_api import Locator, Page, Request, Route, expect, sync_playwright

type RecordCell = str | int | float | None


def rows(path: Path) -> dict[str, list[list[RecordCell]]]:
    with closing(sqlite3.connect(path)) as connection:
        tables = [
            name
            for (name,) in connection.execute(
                "select name from sqlite_master where type='table' order by name"
            )
        ]
        return {
            name: [
                list(row)
                for row in connection.execute(f'select * from "{name}" order by id')
            ]
            for name in tables
        }


INTRODUCTION = (
    "Copy the complete study store to a chosen folder. This includes scheduling, "
    "recorded history, and retained images."
)


def destination_rules(page: Page, dialog: Locator) -> None:
    sent: list[Request] = []

    def watch(request: Request) -> None:
        if (
            request.url.endswith("/api/request")
            and request.post_data_json["action"] == "study-copy"
        ):
            sent.append(request)

    page.on("request", watch)
    expect(dialog.get_by_text(INTRODUCTION, exact=True)).to_be_visible()
    field = dialog.get_by_label("Copy destination", exact=True)
    save = dialog.get_by_role("button", name="Save a copy", exact=True)
    expect(field).to_have_value("")
    expect(save).to_be_disabled()
    for relative in ("copies", "~/copies"):
        field.fill(relative)
        expect(save).to_be_enabled()
        save.click()
        expect(
            dialog.get_by_text("Enter an absolute folder path.", exact=True)
        ).to_be_visible()
        page.wait_for_timeout(300)
        assert sent == [], sent
    page.remove_listener("request", watch)


def held_copy(page: Page, dialog: Locator) -> None:
    held: list[Route] = []

    def hold(route: Route) -> None:
        if route.request.post_data_json["action"] == "study-copy":
            held.append(route)
        else:
            route.continue_()

    page.route("**/api/request", hold)
    with page.expect_request(
        lambda request: (
            "/api/request" in request.url
            and request.post_data_json["action"] == "study-copy"
        )
    ):
        dialog.get_by_role("button", name="Save a copy", exact=True).click()
    expect(dialog.get_by_text("Saving the study store…", exact=True)).to_be_visible()
    deadline = time.monotonic() + 10
    while not held and time.monotonic() < deadline:
        page.wait_for_timeout(50)
    assert len(held) == 1, held
    held[0].continue_()
    page.unroute("**/api/request", hold)


def choose_store(page: Page, workspace: Path, original: str, store: dict) -> None:
    dialog = page.get_by_role("dialog", name="Choose a study store")
    expect(
        dialog.get_by_text(
            "Attach the learning history for this workspace, or start a new store.",
            exact=True,
        )
    ).to_be_visible()
    entry = dialog.get_by_role("region", name=original, exact=True)
    expect(entry.get_by_text(original, exact=True)).to_be_visible()
    expect(entry.get_by_text("Folder exists", exact=True)).to_be_visible()
    used = page.evaluate(
        "value => new Date(value).toLocaleString()", store["last_used"]
    )
    expect(entry.get_by_text(f"Last used: {used}", exact=True)).to_be_visible()
    expect(entry.get_by_text("Cards: 3", exact=True)).to_be_visible()
    expect(entry.get_by_text("Grades: 2", exact=True)).to_be_visible()
    expect(entry).not_to_contain_text("Earlier paths")
    dialog.get_by_role("button", name="Keep editing", exact=True).click()
    expect(dialog).to_have_count(0)
    expect(page.get_by_role("status", name="Study")).to_have_text(
        "Choose a study store"
    )
    page.get_by_role("button", name="Workspace", exact=True).click()
    page.get_by_role("button", name="Study", exact=True).click()
    expect(dialog).to_be_visible()
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    page.get_by_role("button", name="Workspace", exact=True).click()
    page.get_by_role("button", name="Study", exact=True).click()
    dialog.get_by_role("button", name=f"Attach {original}", exact=True).click()
    expect(dialog).to_have_count(0)
    expect(page.get_by_role("status", name="Study")).to_have_text(
        "Study cards ready", timeout=30000
    )
    expect(page.get_by_role("region", name="Study session")).to_have_count(0)


def study_hosts(data: Path) -> list[psutil.Process]:
    hosts = []
    for process in psutil.process_iter(["cmdline"]):
        try:
            if (
                process.info["cmdline"] is not None
                and "study-host" in process.info["cmdline"]
                and process.environ().get("XDG_DATA_HOME") == str(data)
            ):
                hosts.append(process)
        except psutil.NoSuchProcess:
            continue
    return hosts


def trashed_copy(parent: Path) -> Path:
    trash = Path(os.environ["XDG_DATA_HOME"]) / "Trash"
    entries = []
    for info in (trash / "info").glob("*.trashinfo"):
        entry = configparser.ConfigParser(interpolation=None)
        entry.read(info)
        entries.append((str(trash.parent / unquote(entry["Trash Info"]["Path"])), info))
    matches = [info for original, info in entries if original == str(parent)]
    assert len(matches) == 1, entries
    return trash / "files" / matches[0].stem


def read_only_copy(page: Page, dialog: Locator, root: Path, store: Path) -> None:
    destination = root / "read-only-copies"
    destination.mkdir()
    media = store / "record-media"
    large = []
    for index in range(2):
        data = os.urandom(128 * 1024 * 1024)
        path = media / sha256(data).hexdigest()
        path.write_bytes(data)
        large.append(path)
    [host] = study_hosts(Path(os.environ["XDG_DATA_HOME"]))
    watcher = INotify()
    watcher.add_watch(media, flags.OPEN)
    dialog.get_by_label("Copy destination", exact=True).fill(str(destination))
    try:
        with page.expect_response(
            lambda response: (
                response.url.endswith("/api/request")
                and response.request.post_data_json["action"] == "study-copy"
            )
        ) as failed:
            dialog.get_by_role("button", name="Save a copy", exact=True).click()
            opened = []
            while not {path.name for path in large} & set(opened):
                events = watcher.read(timeout=30000)
                assert events, "The copy opened no large file."
                opened += [event.name for event in events]
            host.suspend()
            try:
                [copied] = destination.glob("math-flashcards-study-*/*")
                for directory in [copied, *copied.rglob("*")]:
                    if directory.is_dir():
                        directory.chmod(0o555)
            finally:
                host.resume()
        assert (
            failed.value.status == 422 and failed.value.json()["kind"] == "CopyFailed"
        )
        expect(dialog.get_by_role("alert")).to_contain_text(
            "[Errno 13] Permission denied"
        )
        assert list(destination.iterdir()) == []
        trashed = trashed_copy(copied.parent)
        written = [path for path in trashed.rglob("*") if path.is_file()]
        assert written, trashed
        for directory in [trashed, *trashed.rglob("*")]:
            if directory.is_dir():
                directory.chmod(0o755)
    finally:
        watcher.close()
        for path in large:
            path.unlink()


def one_directory(store: Path) -> None:
    data = Path(os.environ["XDG_DATA_HOME"]) / "math-flashcards"
    files = [path for path in data.rglob("*") if path.is_file()]
    outside = [path for path in files if not path.is_relative_to(store)]
    assert outside == [], outside
    assert any(path.parent.name == "backups" for path in files), files


def restore(artifacts: Path) -> None:
    manifest = json.loads(Path(os.environ["FLASHCARDS_COPY_MANIFEST"]).read_text())
    workspace = Path(manifest["workspace"])
    record = (
        Path(os.environ["XDG_DATA_HOME"])
        / "math-flashcards/study"
        / manifest["store"]
        / "record.sqlite3"
    )
    assert rows(record) == manifest["rows"]
    with sync_playwright() as playwright:
        api = playwright.request.new_context(
            base_url="http://127.0.0.1:1421", extra_http_headers={"x-flashcards": "1"}
        )
        browser = playwright.chromium.launch(headless=False)
        page = browser.new_page(viewport={"width": 900, "height": 700})
        try:
            page.goto("http://127.0.0.1:1421")
            page.get_by_role("button", name="Workspace", exact=True).click()
            page.get_by_label("Workspace folder").fill(str(workspace))
            page.get_by_role("button", name="Open workspace", exact=True).click()
            dialog = page.get_by_role("dialog", name="Choose a study store")
            expect(dialog).to_contain_text("Grades: 2")
            page.screenshot(path=str(artifacts / "attach-copy.png"))
            unattached = api.post(
                "/api/request",
                data={"action": "study-open", "workspace": str(workspace)},
            )
            assert unattached.ok, unattached.text()
            (store,) = unattached.json()["stores"]
            choose_store(page, workspace, manifest["original_workspace"], store)
            opened = api.post(
                "/api/request",
                data={"action": "study-open", "workspace": str(workspace)},
            )
            assert opened.ok, opened.text()
            assert opened.json()["counts"]["counts"] == manifest["counts"]
            assert opened.json()["settings"] == manifest["settings"]
            current = rows(record)
            for table, original in manifest["rows"].items():
                assert current[table][: len(original)] == original, table
            page.get_by_role("button", name="Workspace", exact=True).click()
            page.get_by_role("button", name="Study", exact=True).click()
            study = page.get_by_role("region", name="Study session")
            image = study.get_by_role("img", name="Triangle", exact=True)
            expect(image).to_be_visible()
            expect(image).not_to_have_js_property("naturalWidth", 0)
            study.get_by_role("button", name="Show answer", exact=False).click()
            study.get_by_role("button", name="Easy", exact=False).click()
            expect(
                study.get_by_role(
                    "heading",
                    name="Congratulations! You have finished this deck for now.",
                )
            ).to_be_visible()
            assert len(rows(record)["response"]) == 3
            page.screenshot(path=str(artifacts / "restored-study.png"))
        finally:
            (artifacts / "window.txt").write_text(page.locator("body").inner_text())
            browser.close()
            api.dispose()


def main(artifacts: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="flashcards-study-copy-") as directory:
        root = Path(directory)
        workspace = root / "workspace"
        workspace.mkdir()
        (workspace / "triangle.svg").write_bytes(
            (Path(__file__).parent / "fixtures/study/triangle.svg").read_bytes()
        )
        (workspace / "Copy.md").write_text(
            "".join(
                f'::: {{.front card-id="copy-{i}"}}\nRecall {i}.\n![Triangle](triangle.svg)\n:::\n\n'
                f'::: {{.back card-id="copy-{i}"}}\nAnswer {i}.\n:::\n\n'
                for i in range(3)
            )
        )
        destination = root / "copies"
        destination.mkdir()
        with sync_playwright() as playwright:
            api = playwright.request.new_context(
                base_url="http://127.0.0.1:1420",
                extra_http_headers={"x-flashcards": "1"},
            )

            def request(action: str, **values):
                response = api.post(
                    "/api/request",
                    data={"action": action, "workspace": str(workspace), **values},
                )
                assert response.ok, response.text()
                return response.json()

            browser = playwright.chromium.launch(headless=False)
            page = browser.new_page(viewport={"width": 900, "height": 700})
            try:
                page.goto("http://127.0.0.1:1420")
                page.get_by_role("button", name="Workspace", exact=True).click()
                page.get_by_label("Workspace folder").fill(str(workspace))
                page.get_by_role("button", name="Open workspace", exact=True).click()
                expect(page.get_by_role("status", name="Study")).to_have_text(
                    "Study cards ready", timeout=30000
                )
                opened = request("study-open")
                record = Path(opened["record"])
                page.get_by_role("button", name="Workspace", exact=True).click()
                page.get_by_role("button", name="Study", exact=True).click()
                study = page.get_by_role("region", name="Study session")
                study.get_by_role("button", name="Show answer", exact=False).click()
                study.get_by_role("button", name="Easy", exact=False).click()
                expect(
                    study.get_by_role("button", name="Show answer", exact=False)
                ).to_be_visible()
                expect(
                    study.get_by_role("button", name="Undo", exact=True)
                ).to_be_enabled()
                study.get_by_role("button", name="Study settings", exact=True).click()
                dialog = page.get_by_role("dialog", name="Study settings")
                limit = dialog.get_by_label("New cards per day", exact=True)
                expect(limit).to_have_value("20")
                limit.fill("19")
                dialog.get_by_role("button", name="Save settings", exact=True).click()
                expect(dialog).to_have_count(0)
                settings = request("study-open")["settings"]
                assert settings["new_per_day"] == 19, settings
                with closing(sqlite3.connect(record)) as saved:
                    assert (
                        saved.execute(
                            "select count(*) from store_event where kind='backed-up'"
                        ).fetchone()[0]
                        >= 1
                    )
                    assert saved.execute(
                        "select count(*) from setting_change"
                    ).fetchone() == (1,)
                one_directory(Path(opened["store"]))
                study.get_by_role("button", name="Show answer", exact=False).click()
                study.get_by_role("button", name="Easy", exact=False).click()
                expect(
                    study.get_by_role("button", name="Show answer", exact=False)
                ).to_be_visible()
                study.get_by_role("button", name="Study settings", exact=True).click()
                destination_rules(page, dialog)
                before = rows(record)
                counts_before = request("study-counts")["counts"]
                dialog.get_by_label("Copy destination", exact=True).fill(
                    str(root / "absent")
                )
                with page.expect_response(
                    lambda response: (
                        response.url.endswith("/api/request")
                        and response.request.post_data_json["action"] == "study-copy"
                    )
                ) as failed:
                    dialog.get_by_role("button", name="Save a copy", exact=True).click()
                assert (
                    failed.value.status == 422
                    and failed.value.json()["kind"] == "CopyFailed"
                )
                expect(dialog.get_by_role("alert")).to_contain_text(
                    str(root / "absent")
                )
                assert rows(record) == before
                dialog.get_by_label("Copy destination", exact=True).fill(
                    str(destination)
                )
                shown = latest(record)
                held_copy(page, dialog)
                expect(dialog.get_by_role("status")).to_contain_text("Copy saved:")
                expect(dialog.get_by_role("status")).to_be_in_viewport()
                copied = list(destination.glob("math-flashcards-study-*/*"))
                assert len(copied) == 1, copied
                copied = copied[0]
                assert re.fullmatch(
                    r"math-flashcards-study-\d{8}T\d{6}\.\d{6}Z", copied.parent.name
                ), copied
                expect(dialog.get_by_role("status")).to_have_text(
                    f"Copy saved: {copied.parent}"
                )
                assert copied.name == Path(opened["store"]).name
                assert {
                    "store.json",
                    "collection.anki2",
                    "record.sqlite3",
                    "record-media",
                    "record-assets",
                } <= {path.name for path in copied.iterdir()}
                assert rows(copied / "record.sqlite3") == before
                with closing(sqlite3.connect(copied / "record.sqlite3")) as saved:
                    for (digest,) in saved.execute("select distinct digest from media"):
                        assert (
                            sha256(
                                (copied / "record-media" / digest).read_bytes()
                            ).hexdigest()
                            == digest
                        )
                    for (identity,) in saved.execute(
                        "select distinct assets from content"
                    ):
                        asset = copied / "record-assets" / f"{identity}.json"
                        assert json.loads(asset.read_text())["identity"] == identity
                        assert (
                            asset.read_bytes()
                            == (
                                Path(opened["store"]) / "record-assets" / asset.name
                            ).read_bytes()
                        )
                with closing(
                    sqlite3.connect(copied / "collection.anki2")
                ) as collection:
                    assert collection.execute(
                        "select count(*) from revlog"
                    ).fetchone() == (2,)
                with closing(sqlite3.connect(record)) as saved:
                    assert saved.execute(
                        "select path from store_event where kind='copied'"
                    ).fetchall() == [(str(copied),)]
                read_only_copy(page, dialog, root, Path(opened["store"]))
                with closing(sqlite3.connect(record)) as saved:
                    assert saved.execute(
                        "select path from store_event where kind='copied'"
                    ).fetchall() == [(str(copied),)]
                page.screenshot(path=str(artifacts / "copy-saved.png"))
                page.keyboard.press("Escape")
                expect(dialog).not_to_be_visible()
                expect(
                    study.get_by_role("button", name="Undo", exact=True)
                ).to_be_disabled()
                presented_again(page, record, shown)
                study.get_by_role("button", name="Show answer", exact=False).click()
                study.get_by_role("button", name="Easy", exact=False).click()
                expect(
                    study.get_by_role(
                        "heading",
                        name="Congratulations! You have finished this deck for now.",
                    )
                ).to_be_visible()
                expect(
                    study.get_by_role("button", name="Undo", exact=True)
                ).to_be_enabled()
                assert len(rows(record)["response"]) == 3
            finally:
                (artifacts / "window.txt").write_text(page.locator("body").inner_text())
                browser.close()
                api.dispose()
        hosts = [
            p
            for p in psutil.process_iter(["cmdline"])
            if p.info["cmdline"] is not None
            and "study-host" in p.info["cmdline"]
            and p.environ().get("XDG_DATA_HOME") == os.environ["XDG_DATA_HOME"]
        ]
        assert len(hosts) == 1
        hosts[0].terminate()
        hosts[0].wait(timeout=10)
        restored_data = root / "restored-data"
        shutil.copytree(copied, restored_data / "math-flashcards/study" / copied.name)
        moved = root / "moved-workspace"
        shutil.copytree(workspace, moved)
        manifest = artifacts / "restore-input.json"
        manifest.write_text(
            json.dumps(
                {
                    "workspace": str(moved),
                    "original_workspace": str(workspace),
                    "store": copied.name,
                    "rows": before,
                    "counts": counts_before,
                    "settings": settings,
                },
                indent=2,
            )
        )
        state = root / "restored-state"
        environment = os.environ | {
            "XDG_DATA_HOME": str(restored_data),
            "XDG_STATE_HOME": str(state),
            "XDG_CACHE_HOME": str(root / "restored-cache"),
            "FLASHCARDS_COPY_MANIFEST": str(manifest),
        }
        try:
            with (artifacts / "restore-server.log").open("w") as log:
                subprocess.run(
                    [
                        "bunx",
                        "start-server-and-test",
                        "bunx vite --host 127.0.0.1 --port 1421 --strictPort --bypass-lock",
                        "http-get://127.0.0.1:1421",
                        "uv run --upgrade tests/study-copy.py restore",
                    ],
                    cwd=Path(__file__).resolve().parents[1],
                    env=environment,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    check=True,
                )
        finally:
            for host in study_hosts(restored_data):
                host.wait(timeout=10)
            if state.exists():
                shutil.copytree(state, artifacts / "restored-application-state")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("copy", "restore"), nargs="?", default="copy")
    mode = parser.parse_args().mode
    with evidence(
        "study-copy" if mode == "copy" else "study-copy-restore",
        Path(__file__).parent / "fixtures/study",
    ) as artifacts:
        (main if mode == "copy" else restore)(artifacts)
