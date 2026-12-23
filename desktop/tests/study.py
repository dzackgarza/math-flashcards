# /// script
# requires-python = ">=3.12"
# dependencies = ["anki", "playwright", "psutil"]
# ///
"""Exercise Study through the real bridge with disposable learning data."""

import json
import os
import pstats
import re
import shutil
import sqlite3
import subprocess
import tempfile
import time
from contextlib import closing
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlencode
from uuid import UUID, uuid4

import psutil
from anki.collection import Collection
from anki.scheduler.v3 import CardAnswer
from bridges import open_workspace, second_bridge
from evidence import evidence
from playwright.sync_api import expect, sync_playwright


def authored_facts(workspace: Path, card_id: str) -> dict[str, str]:
    """Read the deck facts of a card from the fixture text, not from the app."""
    for deck in sorted(workspace.rglob("*.md")):
        text = deck.read_text()
        card = re.search(
            r'\{\.front card-id="' + re.escape(card_id) + r'"(?: tags="([^"]*)")?\}',
            text,
        )
        if card is None:
            continue
        path = deck.relative_to(workspace).as_posix()
        title = re.search(r"^title: (.*)$", text, re.MULTILINE)
        deck_tags = re.search(r"^tags: \[(.*)\]$", text, re.MULTILINE)
        assert title is not None and deck_tags is not None, deck
        tags = set(deck_tags.group(1).replace(" ", "").split(",")) | set(
            (card.group(1) or "").split()
        )
        return {
            "deck_path": path,
            "folder": path.rpartition("/")[0],
            "deck_title": title.group(1),
            "tags": json.dumps(sorted(tags)),
        }
    raise AssertionError(f"No fixture card {card_id}")


def documented_columns(document: Path) -> set[tuple[str, str]]:
    """Read (table, column) from the field tables; '*' is a common column."""
    columns = set()
    table = None
    for line in document.read_text().splitlines():
        if line.startswith("## Common columns"):
            table = "*"
        heading = re.match(r"\| Column in `(\w+)` \|", line)
        if heading:
            table = heading.group(1)
        if line.startswith("| Table.column |"):
            table = None
        cell = re.match(r"\| `(\w+)(?:\.(\w+))?` \|", line)
        if cell and cell.group(2):
            columns.add((cell.group(1), cell.group(2)))
        elif cell and table:
            columns.add((table, cell.group(1)))
    return columns


def synchronized_state(store: Path, snapshot: Path) -> dict[str, object]:
    """Read the notes, their decks, and each card's current content of a store.

    Anki holds its collection with an exclusive lock, so this stops the
    scenario's study hosts first; the next request starts a new one.
    """
    for process in psutil.process_iter(["cmdline"]):
        if (
            process.info["cmdline"] is not None
            and "study-host" in process.info["cmdline"]
            and process.environ().get("XDG_DATA_HOME") == os.environ["XDG_DATA_HOME"]
        ):
            process.kill()
            process.wait(timeout=10)
    with (
        closing(
            sqlite3.connect(f"file:{store / 'collection.anki2'}?mode=ro", uri=True)
        ) as source,
        closing(sqlite3.connect(snapshot)) as copy,
    ):
        source.backup(copy)
    collection = Collection(str(snapshot))
    try:
        notes = {
            guid: (fields, collection.decks.name(deck))
            for guid, fields, deck in collection.db.all(
                "select n.guid, n.flds, c.did from notes n join cards c on c.nid=n.id"
            )
        }
    finally:
        collection.close()
    with closing(
        sqlite3.connect(f"file:{store / 'record.sqlite3'}?mode=ro", uri=True)
    ) as record:
        content = dict(
            record.execute(
                "select card_id, json_array(c.digest, c.front, c.back, c.assets) "
                "from card_change k join content c on c.id=k.content "
                "where k.id in (select max(id) from card_change group by card_id)"
            ).fetchall()
        )
    return {"notes": notes, "content": content}


def labelled(diagnostics: Path, label: str) -> list[Path]:
    return [
        log
        for log in diagnostics.glob("*/events.jsonl")
        if json.loads((log.parent / "context.json").read_text())["label"] == label
    ]


def bridge_operations(diagnostics: Path) -> set[str]:
    names = set()
    for log in labelled(diagnostics, "bridge"):
        events = [json.loads(line) for line in log.read_text().splitlines()]
        for completed in [event for event in events if event["event"] == "completed"]:
            started = next(
                event
                for event in events
                if event["event"] == "started" and event["id"] == completed["id"]
            )
            assert started["operation"] == completed["operation"]
            assert datetime.fromisoformat(started["at"]) <= datetime.fromisoformat(
                completed["at"]
            )
            assert completed["outcome"] in ("ok", "error"), completed
            assert completed["elapsed_seconds"] >= 0, completed
            names.add(completed["operation"])
    return names


def host_stopped(
    desktop: Path, workspace: Path, record_path: Path, artifacts: Path
) -> None:
    hosts = [
        process
        for process in psutil.process_iter(["cmdline"])
        if process.info["cmdline"] is not None
        and "study-host" in process.info["cmdline"]
        and process.environ().get("XDG_DATA_HOME") == os.environ["XDG_DATA_HOME"]
    ]
    assert len(hosts) == 1, hosts
    hosts[0].kill()
    hosts[0].wait(timeout=10)
    with (artifacts / "stopped-host.log").open("w") as log:
        host = subprocess.Popen(
            [
                (desktop / "runtime.txt").read_text().strip(),
                "-I",
                str(desktop / "backend.py"),
                "study-host",
                "--release",
                "study-test",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=log,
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
        begun = send("study-begin", scope={"kind": "workspace"})
        assert begun["next"]["state"] == "Card", begun
    finally:
        host.stdin.close()
        assert host.wait(timeout=30) == 0
        host.stdout.close()
    with closing(sqlite3.connect(record_path)) as record:
        assert record.execute(
            "select cause from session_end where session=?", (begun["session"],)
        ).fetchone() == ("host-stopped",)


def main(artifacts: Path) -> None:
    desktop = Path(__file__).resolve().parents[1]
    stores = Path(os.environ["XDG_DATA_HOME"]) / "math-flashcards" / "study"
    with tempfile.TemporaryDirectory(prefix="flashcards-study-") as temporary:
        root = Path(temporary)
        workspace = root / "workspace"
        shutil.copytree(desktop / "tests" / "fixtures" / "study", workspace)
        with sync_playwright() as playwright:
            api = playwright.request.new_context(
                base_url="http://127.0.0.1:1420",
                extra_http_headers={"x-flashcards": "1"},
            )
            try:
                response = api.post(
                    "/api/request",
                    data={"action": "study-open", "workspace": str(workspace)},
                )
                assert response.ok, response.text()
                opened = response.json()
                assert opened["state"] == "Open", opened
                diagnostics = (
                    Path(os.environ["XDG_STATE_HOME"])
                    / "math-flashcards"
                    / "diagnostics"
                )
                logs = labelled(diagnostics, "study-host")
                assert len(logs) == 1, (
                    "Opening Study must retain its operation log in XDG state."
                )
                events = [json.loads(line) for line in logs[0].read_text().splitlines()]
                completed = [event for event in events if event["event"] == "completed"]
                opened_event = next(
                    event for event in completed if event.get("action") == "study-open"
                )
                assert opened_event["outcome"] == "ok", opened_event
                assert opened_event["workspace"] == str(workspace)
                assert opened_event["elapsed_seconds"] > 0
                context = json.loads((logs[0].parent / "context.json").read_text())
                assert (
                    context["app_release"]
                    == json.loads((desktop / "package.json").read_text())["version"]
                )
                assert (
                    context["sources"]["study/host.py"]
                    == sha256((desktop / "study" / "host.py").read_bytes()).hexdigest()
                )
                pstats.Stats(str(logs[0].parent / opened_event["profile"]))
                store = Path(opened["store"])
                assert store.parent == stores, store
                UUID(store.name)
                metadata = json.loads((store / "store.json").read_text())
                assert metadata["id"] == store.name
                assert metadata["paths"][-1]["path"] == str(workspace)
                record_path = store / "record.sqlite3"
                assert opened["record"] == str(record_path)
                assert opened["media"] == str(store / "record-media")
                image = (workspace / "triangle.svg").read_bytes()
                retained = store / "record-media" / sha256(image).hexdigest()
                forbidden = api.get(
                    "/api/study-media?"
                    + urlencode(
                        {"path": str(store / "store.json"), "name": "store.json"}
                    )
                )
                assert forbidden.status == 403, forbidden.text()
                missing = api.get(
                    "/api/study-media?"
                    + urlencode(
                        {
                            "path": str(retained.parent / ("0" * 64)),
                            "name": "missing.svg",
                        }
                    )
                )
                assert missing.status == 404, missing.text()
                assert opened["settings"] == {
                    "new_per_day": 20,
                    "reviews_per_day": 200,
                    "desired_retention": 0.9,
                }
                with closing(sqlite3.connect(record_path)) as record:
                    assert record.execute("pragma journal_mode").fetchone() == ("wal",)
                    tables = {
                        name
                        for (name,) in record.execute(
                            "select name from sqlite_master where type='table'"
                        )
                    }
                    assert {
                        "writer",
                        "schema",
                        "store_event",
                        "editor_view",
                        "session",
                        "session_end",
                        "content",
                        "media",
                        "card_change",
                        "presentation",
                        "response",
                        "undo",
                        "setting_change",
                        "parameter_set",
                        "presentation_end",
                        "editor_view_start",
                        "reveal",
                        "grade_intent",
                    } <= tables, tables
                    response_columns = {
                        column[1]
                        for column in record.execute("pragma table_info(response)")
                    }
                    assert {"revlog_cid", "revlog_usn"} <= response_columns, (
                        response_columns
                    )
                    assert record.execute(
                        'select version from "schema"'
                    ).fetchall() == [(1,), (2,), (3,), (4,)]
                    writer = record.execute(
                        "select app_release, anki_version, schema_version from writer"
                    ).fetchone()
                    assert writer[0] and writer[1] and writer[2] == 4, writer
                    assert record.execute(
                        "select kind, path from store_event where kind!='backed-up'"
                    ).fetchall() == [("created", str(workspace))]
                    assert record.execute(
                        "select source from parameter_set"
                    ).fetchall() == [("anki-default",)]
                    assert record.execute("select * from review").fetchall() == []

                browser = playwright.chromium.launch(headless=False)
                context = browser.new_context()
                page = context.new_page()
                page.add_init_script("""
                    window.observedFocus = [];
                    for (const kind of ['focus', 'blur', 'visibilitychange']) {
                      const target = kind === 'visibilitychange' ? document : window;
                      target.addEventListener(kind, event => window.observedFocus.push({
                        kind, at: event.timeStamp, handled: performance.now(),
                        focused: document.hasFocus(), hidden: document.hidden
                      }));
                    }
                """)
                try:
                    page.goto("http://127.0.0.1:1420")
                    page.context.new_cdp_session(page).send(
                        "Emulation.setFocusEmulationEnabled", {"enabled": False}
                    )
                    page.get_by_role("button", name="Workspace", exact=True).click()
                    page.get_by_label("Workspace folder").fill(str(workspace))
                    page.get_by_role(
                        "button", name="Open workspace", exact=True
                    ).click()
                    expect(
                        page.get_by_role("button", name="Workspace", exact=True)
                    ).to_have_text(workspace.name)
                    expect(page.get_by_role("status", name="Study")).to_have_text(
                        "Study cards ready"
                    )
                    media = api.get(
                        "/api/study-media?"
                        + urlencode({"path": str(retained), "name": "triangle.svg"})
                    )
                    assert media.ok, media.text()
                    assert media.headers["content-type"] == "image/svg+xml", (
                        media.headers
                    )
                    assert media.body() == image
                    with closing(sqlite3.connect(record_path)) as record:
                        added = record.execute(
                            "select card_id, to_deck, kind from card_change order by id"
                        ).fetchall()
                        assert len(added) == 12 and all(
                            row[2] == "added" for row in added
                        ), added
                        assert ("study-absolute-value", "Basics.md", "added") in added
                        content = record.execute(
                            "select c.front, c.back, c.assets from content c join card_change a on a.content=c.id where a.card_id='study-absolute-value'"
                        ).fetchone()
                        assert content[:2] == (
                            r"Evaluate $\abs{-2}$.",
                            r"$\abs{-2}=2$.",
                        ), content
                        assert (
                            store / "record-assets" / (content[2] + ".json")
                        ).is_file()
                        retained_image = record.execute(
                            "select m.name, m.digest from media m join card_change a on a.content=m.content where a.card_id='study-image'"
                        ).fetchone()
                        assert retained_image == (
                            "triangle.svg",
                            sha256(image).hexdigest(),
                        ), retained_image
                        assert (
                            store / "record-media" / retained_image[1]
                        ).read_bytes() == image
                    page.get_by_text("Basics", exact=True).click()
                    front = page.locator(".side-editor.front .cm-content")
                    expect(front).to_contain_text("Evaluate")
                    page.screenshot(path=str(artifacts / "study-ready.png"))
                    page.wait_for_timeout(2000)
                    with page.expect_response(
                        lambda response: (
                            response.url.endswith("/api/request")
                            and response.request.post_data_json["action"]
                            == "study-viewed"
                        )
                    ):
                        page.locator(".card-row-label").nth(1).click()
                    expect(front).to_contain_text("Which shape")
                    editor_image = page.get_by_role(
                        "img", name="A triangle", exact=True
                    )
                    expect(editor_image).to_be_visible()
                    expect(editor_image).to_have_js_property("complete", True)
                    assert editor_image.evaluate("image => image.naturalWidth > 0")
                    page.screenshot(path=str(artifacts / "editor-reference-image.png"))
                    response = api.post(
                        "/api/request",
                        data={"action": "study-open", "workspace": str(workspace)},
                    )
                    assert response.ok, response.text()
                    with closing(sqlite3.connect(record_path)) as record:
                        views = record.execute(
                            "select card_id, deck_path, shown_ms, unfocused_ms from editor_view"
                        ).fetchall()
                    assert len(views) == 1, (
                        f"Leaving a card in the editor must record its view: {views}"
                    )
                    assert views[0][:2] == ("study-absolute-value", "Basics.md"), views
                    assert views[0][2] >= 2000, views
                    assert 0 <= views[0][3] <= views[0][2], views
                    focused = subprocess.check_output(
                        ["xdotool", "getwindowfocus"], text=True
                    ).strip()
                    assert page.evaluate("document.hasFocus()")
                    subprocess.run(
                        [
                            "xdotool",
                            "windowfocus",
                            "0",
                            "sleep",
                            "1",
                            "windowfocus",
                            focused,
                        ],
                        check=True,
                    )
                    assert page.evaluate("document.hasFocus()")
                    with page.expect_response(
                        lambda response: (
                            response.url.endswith("/api/request")
                            and response.request.post_data_json["action"]
                            == "study-viewed"
                        )
                    ):
                        page.locator(".card-row-label").nth(2).click()
                    expect(
                        front.get_by_role("img", name="3 squared, math", exact=True)
                    ).to_be_visible()
                    response = api.post(
                        "/api/request",
                        data={"action": "study-open", "workspace": str(workspace)},
                    )
                    assert response.ok, response.text()
                    with closing(sqlite3.connect(record_path)) as record:
                        assert record.execute(
                            "select count(*) from card_change"
                        ).fetchone() == (12,)
                        views = record.execute(
                            "select card_id, deck_path, shown_ms, unfocused_ms from editor_view order by id"
                        ).fetchall()
                    assert len(views) == 2, views
                    assert views[1][:2] == ("study-image", "Basics.md"), views
                    events = page.evaluate("window.observedFocus")
                    (artifacts / "focus-events.json").write_text(
                        json.dumps(events, indent=2) + "\n"
                    )
                    away = max(
                        index
                        for index, event in enumerate(events)
                        if event["kind"] == "blur"
                    )
                    back = next(
                        event for event in events[away:] if event["kind"] == "focus"
                    )
                    observed = back["at"] - events[away]["at"]
                    assert observed > 0 and abs(views[1][3] - observed) <= 1, (
                        views,
                        observed,
                    )
                    (artifacts / "editor-views.json").write_text(
                        json.dumps(views, indent=2) + "\n"
                    )

                    unattached_workspace = root / "unattached-workspace"
                    shutil.copytree(workspace, unattached_workspace)
                    page.get_by_role("button", name="Workspace", exact=True).click()
                    page.get_by_label("Workspace folder").fill(
                        str(unattached_workspace)
                    )
                    page.get_by_role(
                        "button", name="Open workspace", exact=True
                    ).click()
                    expect(
                        page.get_by_role("button", name="Workspace", exact=True)
                    ).to_have_text(unattached_workspace.name)
                    response = api.post(
                        "/api/request",
                        data={
                            "action": "study-open",
                            "workspace": str(unattached_workspace),
                        },
                    )
                    assert response.ok and response.json()["state"] == "Unattached", (
                        response.text()
                    )
                    with closing(sqlite3.connect(record_path)) as record:
                        before_views = record.execute(
                            "select * from editor_view order by id"
                        ).fetchall()
                    assert len(before_views) == 3, before_views
                    chooser = page.get_by_role("dialog", name="Choose a study store")
                    expect(chooser).to_be_visible()
                    expect(chooser).to_contain_text(str(workspace))
                    page.screenshot(path=str(artifacts / "study-store-choice.png"))
                    chooser.get_by_role(
                        "button", name="Keep editing", exact=True
                    ).click()
                    page.get_by_text("Basics", exact=True).click()
                    expect(front).to_contain_text("Evaluate")
                    page.locator(".card-row-label").nth(1).click()
                    expect(front).to_contain_text("Which shape")
                    response = api.post(
                        "/api/request",
                        data={
                            "action": "study-open",
                            "workspace": str(unattached_workspace),
                        },
                    )
                    assert response.ok, response.text()
                    with closing(sqlite3.connect(record_path)) as record:
                        assert (
                            record.execute(
                                "select * from editor_view order by id"
                            ).fetchall()
                            == before_views
                        )
                    assert list(stores.iterdir()) == [store]
                    page.get_by_role("button", name="Workspace", exact=True).click()
                    page.get_by_label("Workspace folder").fill(str(workspace))
                    page.get_by_role(
                        "button", name="Open workspace", exact=True
                    ).click()
                    expect(page.get_by_role("status", name="Study")).to_have_text(
                        "Study cards ready"
                    )
                    page.get_by_role("button", name="Workspace", exact=True).click()
                    page.get_by_role("button", name="Study", exact=True).click()
                    study = page.get_by_role("region", name="Study session")
                    expect(study.locator(".side-editor.front")).to_be_visible()
                    expect(study.locator(".side-editor.back")).to_have_count(0)
                    expect(
                        study.get_by_role("button", name="Good", exact=False)
                    ).to_have_count(0)
                    page.screenshot(path=str(artifacts / "study-front.png"))
                    page.wait_for_timeout(2000)
                    page.keyboard.press("Space")
                    expect(study.locator(".side-editor.back")).to_be_visible()
                    expect(
                        study.get_by_role("button", name="Good", exact=False)
                    ).to_be_visible()
                    page.screenshot(path=str(artifacts / "study-answer.png"))
                    page.wait_for_timeout(1000)
                    page.keyboard.press("3")
                    expect(
                        study.get_by_role("button", name="Show answer", exact=False)
                    ).to_be_visible()
                    with closing(sqlite3.connect(record_path)) as record:
                        response_row = record.execute(
                            "select grade, reveal_ms, grade_ms, recovered from response"
                        ).fetchone()
                        assert response_row[0] == "good" and response_row[3] == 0, (
                            response_row
                        )
                        assert response_row[1] >= 2000 and response_row[2] >= 1000, (
                            response_row
                        )
                    page.keyboard.press("Escape")
                    expect(study).to_have_count(0)
                    with closing(sqlite3.connect(record_path)) as record:
                        assert record.execute(
                            "select count(*), count(response) from review"
                        ).fetchone() == (2, 1)
                finally:
                    (artifacts / "initial-window.txt").write_text(
                        page.locator("body").inner_text()
                    )
                    browser.close()

                response = api.post(
                    "/api/request",
                    data={
                        "action": "study-begin",
                        "workspace": str(workspace),
                        "scope": {"kind": "workspace"},
                    },
                )
                assert response.ok, response.text()
                session = response.json()["session"]
                offered = response.json()["next"]
                assert offered["state"] == "Card", offered
                first_presentation = offered["presentation"]
                graded: list[dict[str, object]] = []
                for grade in ("good", "again", "hard", "easy"):
                    assert offered["state"] == "Card", offered
                    assert set(offered["labels"]) == {"again", "hard", "good", "easy"}
                    response = api.post(
                        "/api/request",
                        data={
                            "action": "study-answer",
                            "workspace": str(workspace),
                            "session": session,
                            "presentation": offered["presentation"],
                            "grade": grade,
                            "timing": {
                                "reveal_ms": 2000,
                                "grade_ms": 1000,
                                "unfocused_ms": 0,
                            },
                        },
                    )
                    assert response.ok, response.text()
                    with closing(sqlite3.connect(record_path)) as record:
                        record.row_factory = sqlite3.Row
                        review = record.execute(
                            "select * from review where id=?",
                            (offered["presentation"],),
                        ).fetchone()
                        assert review["card_id"] == offered["card_id"]
                        assert (review["front"], review["back"]) == (
                            offered["front"],
                            offered["back"],
                        )
                        assert review["grade"] == grade
                        assert (
                            review["reveal_ms"],
                            review["grade_ms"],
                            review["unfocused_ms"],
                        ) == (2000, 1000, 0)
                        assert review["before_stability"] is None
                        assert review["after_stability"] > 0
                        interval = review["revlog_ivl"]
                        assert review["offer_" + grade + "_s"] == (
                            interval * 86400 if interval > 0 else -interval
                        )
                        assert review["revlog_time_ms"] == 3000
                        facts = authored_facts(workspace, review["card_id"])
                        assert {key: review[key] for key in facts} == facts
                        offset = datetime.now().astimezone().utcoffset()
                        assert offset is not None
                        assert (
                            review["utc_offset_min"]
                            == review["response_utc_offset_min"]
                            == offset.total_seconds() // 60
                        )
                        assert (review["session"], review["position"]) == (
                            session,
                            len(graded) + 1,
                        )
                        assert review["kind"] == (
                            "new" if review["before_reps"] == 0 else "learning"
                        ), dict(review)
                        assert (
                            review["writer"]
                            == review["response_writer"]
                            == record.execute("select max(id) from writer").fetchone()[
                                0
                            ]
                        )
                        assert (
                            review["parameter_set"]
                            == record.execute(
                                "select max(id) from parameter_set"
                            ).fetchone()[0]
                        )
                        graded.append(dict(review))
                    offered = response.json()
                stale = api.post(
                    "/api/request",
                    data={
                        "action": "study-answer",
                        "workspace": str(workspace),
                        "session": session,
                        "presentation": first_presentation,
                        "grade": "easy",
                        "timing": {"reveal_ms": 0, "grade_ms": 0, "unfocused_ms": 0},
                    },
                )
                assert not stale.ok and "StaleCard" in stale.text(), stale.text()
                response = api.post(
                    "/api/request",
                    data={
                        "action": "study-end",
                        "workspace": str(workspace),
                        "session": session,
                    },
                )
                assert response.ok, response.text()
                with closing(sqlite3.connect(record_path)) as record:
                    assert record.execute(
                        "select count(*) from response"
                    ).fetchone() == (5,)
                    assert record.execute(
                        "select cause from session_end where session=?", (session,)
                    ).fetchone() == ("left",)

                response = api.post(
                    "/api/request",
                    data={
                        "action": "study-begin",
                        "workspace": str(workspace),
                        "scope": {"kind": "workspace"},
                    },
                )
                assert response.ok, response.text()
                interrupted_session = response.json()["session"]
                hosts = [
                    process
                    for process in psutil.process_iter(["cmdline"])
                    if process.info["cmdline"] is not None
                    and "study-host" in process.info["cmdline"]
                    and process.environ().get("XDG_DATA_HOME")
                    == os.environ["XDG_DATA_HOME"]
                ]
                assert len(hosts) == 1, hosts
                hosts[0].kill()
                hosts[0].wait(timeout=10)
                snapshot = root / "snapshot.anki2"
                with (
                    closing(
                        sqlite3.connect(
                            f"file:{store / 'collection.anki2'}?mode=ro", uri=True
                        )
                    ) as source,
                    closing(sqlite3.connect(snapshot)) as copy,
                ):
                    source.backup(copy)
                collection = Collection(str(snapshot))
                try:
                    identities = collection.db.all("select guid, flds from notes")
                    assert len(identities) == 12 and all(
                        guid == fields for guid, fields in identities
                    ), identities
                    assert [
                        field["name"]
                        for field in collection.get_note(
                            collection.find_notes("CardId:study-absolute-value")[0]
                        ).note_type()["flds"]
                    ] == ["CardId"]
                    assert collection.get_config("fsrs") is True
                    assert collection.get_config("applyAllParentLimits") is True
                    preset = collection.decks.get_config(1)
                    for review in graded:
                        assert review["scheduler_day"] == collection.sched.today
                        assert (
                            review["new_per_day"],
                            review["reviews_per_day"],
                            review["desired_retention"],
                        ) == (
                            preset["new"]["perDay"],
                            preset["rev"]["perDay"],
                            preset["desiredRetention"],
                        ), review
                    assert preset["lapse"]["leechAction"] == 1
                    assert preset["reviewOrder"] == 7
                    assert preset["maxTaken"] == 9999
                finally:
                    collection.close()

                collection = Collection(str(store / "collection.anki2"))
                try:
                    queued = collection.sched.get_queued_cards(fetch_limit=1).cards[0]
                    card = collection.get_card(queued.card.id)
                    card.start_timer()
                    collection.sched.answer_card(
                        collection.sched.build_answer(
                            card=card, states=queued.states, rating=CardAnswer.EASY
                        )
                    )
                    collection.sched.set_due_date([card.id], "7")
                    revlogs = [
                        tuple(row)
                        for row in collection.db.all(
                            "select id,cid,usn,ease,ivl,lastIvl,factor,time,type from revlog order by id"
                        )
                    ]
                    assert len(revlogs) == 7, revlogs
                finally:
                    collection.close()
                response = api.post(
                    "/api/request",
                    data={"action": "study-open", "workspace": str(workspace)},
                )
                assert response.ok, response.text()
                with closing(sqlite3.connect(record_path)) as record:
                    recorded = record.execute(
                        "select revlog_id,revlog_cid,revlog_usn,revlog_ease,revlog_ivl,revlog_last_ivl,revlog_factor,revlog_time_ms,revlog_type from response order by revlog_id"
                    ).fetchall()
                    assert recorded == revlogs, (recorded, revlogs)
                    recovered = record.execute(
                        "select presentation,reveal_ms,grade_ms,unfocused_ms,after_interval_days,after_due,after_stability,after_difficulty from response where recovered=1"
                    ).fetchall()
                    assert recovered == [(None,) * 8, (None,) * 8], recovered
                    assert record.execute(
                        "select cause from session_end where session=?",
                        (interrupted_session,),
                    ).fetchone() == ("recovered",)
                host_stopped(desktop, workspace, record_path, artifacts)

                other = root / "other"
                other.mkdir()
                before = set(stores.iterdir())
                response = api.post(
                    "/api/request",
                    data={
                        "action": "study-open",
                        "workspace": str(other),
                    },
                )
                assert response.ok, response.text()
                unattached = response.json()
                assert unattached["state"] == "Unattached", unattached
                summary = unattached["stores"]
                assert len(summary) == 1, summary
                assert summary[0]["store"] == store.name
                assert summary[0]["paths"] == [str(workspace)]
                assert summary[0]["last_used"]
                assert summary[0]["cards"] == 12 and summary[0]["responses"] == 7
                assert set(stores.iterdir()) == before

                response = api.post(
                    "/api/request",
                    data={
                        "action": "study-attach",
                        "workspace": str(other),
                        "choice": {"kind": "existing", "store": store.name},
                    },
                )
                assert response.ok, response.text()
                assert response.json()["store"] == str(store)
                metadata = json.loads((store / "store.json").read_text())
                assert [item["path"] for item in metadata["paths"]] == [
                    str(workspace),
                    str(other),
                ]
                with closing(sqlite3.connect(record_path)) as record:
                    assert record.execute(
                        "select kind, path from store_event where kind!='backed-up' order by id"
                    ).fetchall() == [
                        ("created", str(workspace)),
                        ("attached", str(other)),
                    ]
                    rows = record.execute(
                        "select * from store_event order by id"
                    ).fetchall()
                metadata_before = (store / "store.json").read_bytes()
                browser = playwright.chromium.launch(headless=False)
                page = browser.new_page()
                try:
                    page.goto("http://127.0.0.1:1420")
                    page.get_by_role("button", name="Workspace", exact=True).click()
                    page.get_by_label("Workspace folder").fill(str(workspace))
                    page.get_by_role(
                        "button", name="Open workspace", exact=True
                    ).click()
                    chooser = page.get_by_role("dialog", name="Choose a study store")
                    expect(chooser).to_be_visible()
                    chooser.get_by_role("button", name="Start new", exact=True).click()
                    expect(chooser).to_have_count(0)
                    expect(page.get_by_role("status", name="Study")).to_have_text(
                        "Study cards ready"
                    )
                finally:
                    browser.close()
                response = api.post(
                    "/api/request",
                    data={"action": "study-open", "workspace": str(workspace)},
                )
                assert response.ok, response.text()
                assert response.json()["store"] != str(store)
                fresh_record = Path(response.json()["record"])
                assert (store / "store.json").read_bytes() == metadata_before
                assert synchronized_state(
                    store, root / "first.anki2"
                ) == synchronized_state(fresh_record.parent, root / "fresh.anki2")
                with closing(sqlite3.connect(record_path)) as record:
                    assert (
                        record.execute(
                            "select * from store_event order by id"
                        ).fetchall()
                        == rows
                    )
                before = set(stores.iterdir())
                response = api.post(
                    "/api/request",
                    data={
                        "action": "study-attach",
                        "workspace": str(workspace),
                        "choice": {"kind": "existing", "store": str(uuid4())},
                    },
                )
                assert not response.ok
                unknown = response.json()
                assert unknown["kind"] == "UnknownStore", response.text()
                assert set(stores.iterdir()) == before

                browser = playwright.chromium.launch(headless=False)
                page = browser.new_page()
                try:
                    page.goto("http://127.0.0.1:1420")
                    page.get_by_role("button", name="Workspace", exact=True).click()
                    page.get_by_label("Workspace folder").fill(str(workspace))
                    page.get_by_role(
                        "button", name="Open workspace", exact=True
                    ).click()
                    expect(page.get_by_role("status", name="Study")).to_have_text(
                        "Study cards ready"
                    )
                    expect(page.get_by_role("status", name="Diagrams")).to_have_text(
                        "Diagrams compiled", timeout=120000
                    )
                    page.get_by_role("button", name="Workspace", exact=True).click()
                    page.get_by_role("button", name="Study", exact=True).click()
                    study = page.get_by_role("region", name="Study session")
                    seen = set()
                    for remaining in range(12, 0, -1):
                        expect(study.get_by_label("Remaining cards")).to_have_text(
                            re.compile(rf"^{remaining} \+ \d+ \+ \d+$")
                        )
                        expect(
                            study.get_by_role("button", name="Show answer", exact=False)
                        ).to_be_visible()
                        with closing(sqlite3.connect(fresh_record)) as record:
                            identity = record.execute(
                                "select card_id from presentation order by id desc limit 1"
                            ).fetchone()[0]
                        seen.add(identity)
                        if identity == "study-image":
                            picture = study.get_by_role(
                                "img", name="A triangle", exact=True
                            )
                            expect(picture).to_be_visible()
                            expect(picture).to_have_attribute(
                                "src", re.compile("^blob:")
                            )
                            expect(picture).to_have_js_property("complete", True)
                            assert picture.evaluate(
                                "image => image.complete && image.naturalWidth > 0"
                            )
                            page.screenshot(path=str(artifacts / "study-image.png"))
                            page.set_viewport_size({"width": 760, "height": 620})
                            expect(picture).to_be_in_viewport()
                            expect(
                                study.get_by_role(
                                    "button", name="Show answer", exact=False
                                )
                            ).to_be_in_viewport()
                            page.screenshot(
                                path=str(artifacts / "study-image-small.png")
                            )
                            page.set_viewport_size({"width": 1280, "height": 720})
                        if identity == "study-diagram":
                            expect(
                                study.get_by_role(
                                    "img", name="Rendered commutative diagram"
                                )
                            ).to_be_visible()
                            page.screenshot(path=str(artifacts / "study-diagram.png"))
                        if identity == "study-absolute-value":
                            expect(study.locator("mjx-container")).to_have_count(1)
                            page.screenshot(path=str(artifacts / "study-macro.png"))
                        page.keyboard.press("Space")
                        if identity == "study-image":
                            referenced = study.get_by_role(
                                "img", name="Collapsed triangle", exact=True
                            )
                            expect(referenced).to_be_visible()
                            expect(referenced).to_have_js_property("complete", True)
                            assert referenced.evaluate(
                                "image => image.naturalWidth > 0"
                            )
                        expect(
                            study.get_by_role("button", name="Easy", exact=False)
                        ).to_be_visible()
                        if remaining == 12:
                            again = identity
                        page.keyboard.press("1" if remaining == 12 else "4")
                        expect(
                            study.get_by_role("button", name="Show answer", exact=False)
                        ).to_be_visible()
                        expect(
                            study.locator(".side-editor.front .cm-content")
                        ).not_to_be_empty()
                    expect(study.get_by_label("Remaining cards")).to_have_text(
                        re.compile(r"^\d+ \+ 1 \+ \d+$")
                    )
                    with closing(sqlite3.connect(fresh_record)) as record:
                        assert record.execute(
                            "select card_id from presentation order by id desc limit 1"
                        ).fetchone() == (again,)
                    page.keyboard.press("Space")
                    page.keyboard.press("4")
                    expect(
                        study.get_by_role(
                            "heading",
                            name="Congratulations! You have finished this deck for now.",
                        )
                    ).to_be_visible()
                    expect(study).to_contain_text(
                        re.compile("Studied ⁨13⁩ cards\\s.*today", re.DOTALL)
                    )
                    assert {
                        "study-image",
                        "study-diagram",
                        "study-absolute-value",
                    } <= seen
                    page.screenshot(path=str(artifacts / "study-finished.png"))
                    expect(study).to_contain_text(f"Learning record: {fresh_record}")
                    with closing(sqlite3.connect(fresh_record)) as record:
                        assert record.execute(
                            "select count(*) from response"
                        ).fetchone() == (13,)
                        documented = documented_columns(
                            desktop.parent / "docs" / "study-record.md"
                        )
                        undocumented = [
                            f"{table}.{column}"
                            for (table,) in record.execute(
                                "select name from sqlite_master where type='table'"
                            )
                            for (column,) in record.execute(
                                f"select name from pragma_table_info('{table}')"
                            )
                            if (table, column) not in documented
                            and ("*", column) not in documented
                        ]
                        assert not undocumented, undocumented
                        by_deck = record.execute(
                            "SELECT deck_path, count(*), avg(grade = 'again'), avg(reveal_ms) "
                            "FROM review WHERE undone_at_ms IS NULL GROUP BY deck_path"
                        ).fetchall()
                        again_deck = authored_facts(workspace, again)["deck_path"]
                        expected = {
                            deck.relative_to(
                                workspace
                            ).as_posix(): deck.read_text().count("{.front card-id=")
                            for deck in workspace.rglob("*.md")
                        }
                        expected[again_deck] += 1
                        assert {
                            path: (count, share) for path, count, share, _ in by_deck
                        } == {
                            path: (count, 1 / count if path == again_deck else 0.0)
                            for path, count in expected.items()
                        }, by_deck
                        assert all(reveal > 0 for *_, reveal in by_deck), by_deck
                        assert record.execute(
                            "select cause from session_end"
                        ).fetchall() == [("finished",)]
                    page.keyboard.press("Escape")
                    expect(study).to_have_count(0)
                    with closing(sqlite3.connect(fresh_record)) as record:
                        tables = [
                            row[0]
                            for row in record.execute(
                                "select name from sqlite_master where type='table'"
                            )
                        ]
                        before_rows = {
                            table: record.execute(
                                f'select * from "{table}" order by id'
                            ).fetchall()
                            for table in tables
                        }
                    moved_workspace = root / "moved-workspace"
                    workspace.rename(moved_workspace)
                    before_stores = set(stores.iterdir())
                    page.get_by_role("button", name="Workspace", exact=True).click()
                    page.get_by_label("Workspace folder").fill(str(moved_workspace))
                    page.get_by_role(
                        "button", name="Open workspace", exact=True
                    ).click()
                    chooser = page.get_by_role("dialog", name="Choose a study store")
                    expect(chooser).to_be_visible()
                    expect(chooser).to_contain_text("Grades: 13")
                    page.screenshot(path=str(artifacts / "study-store-moved.png"))
                    chooser.get_by_role(
                        "button", name=f"Attach {workspace}", exact=True
                    ).click()
                    expect(chooser).to_have_count(0)
                    expect(page.get_by_role("status", name="Study")).to_have_text(
                        "Study cards ready"
                    )
                    assert set(stores.iterdir()) == before_stores
                    metadata = json.loads(
                        (fresh_record.parent / "store.json").read_text()
                    )
                    assert metadata["paths"][-1]["path"] == str(moved_workspace)
                    with closing(sqlite3.connect(fresh_record)) as record:
                        for table, rows in before_rows.items():
                            after = record.execute(
                                f'select * from "{table}" order by id'
                            ).fetchall()
                            assert after[: len(rows)] == rows, table
                finally:
                    browser.close()

                for defect in (
                    "corrupt-collection",
                    "absent-collection",
                    "absent-record",
                ):
                    broken_workspace = root / defect
                    broken_workspace.mkdir()
                    broken = stores / str(uuid4())
                    broken.mkdir()
                    (broken / "store.json").write_text(
                        json.dumps(
                            {
                                "id": broken.name,
                                "created": metadata["created"],
                                "paths": [
                                    {
                                        "path": str(broken_workspace),
                                        "at": metadata["created"],
                                    }
                                ],
                            }
                        )
                    )
                    if defect == "corrupt-collection":
                        (broken / "collection.anki2").write_bytes(
                            b"unreadable collection"
                        )
                    if defect == "absent-record":
                        shutil.copyfile(snapshot, broken / "collection.anki2")
                    if defect != "absent-record":
                        with closing(
                            sqlite3.connect(broken / "record.sqlite3")
                        ) as record:
                            record.execute("create table preserved (value text)")
                    files_before = {
                        path.name: path.read_bytes() for path in broken.iterdir()
                    }
                    response = api.post(
                        "/api/request",
                        data={
                            "action": "study-open",
                            "workspace": str(broken_workspace),
                        },
                    )
                    assert not response.ok
                    failure = response.json()
                    assert failure["kind"] == "StoreUnreadable", failure
                    expected = (
                        "record.sqlite3"
                        if defect == "absent-record"
                        else "collection.anki2"
                    )
                    assert str(broken / expected) in failure["message"], failure
                    assert {
                        path.name: path.read_bytes() for path in broken.iterdir()
                    } == files_before, defect
                historical_workspace = root / "schema-one-workspace"
                historical_workspace.mkdir()
                historical = stores / str(uuid4())
                historical.mkdir()
                for folder in ("record-media", "record-assets", "backups"):
                    (historical / folder).mkdir()
                fixtures = desktop / "tests" / "fixtures" / "study"
                shutil.copyfile(
                    fixtures / "record-v1.sqlite3", historical / "record.sqlite3"
                )
                shutil.copyfile(
                    fixtures / "collection-v1.anki2", historical / "collection.anki2"
                )
                (historical / "store.json").write_text(
                    json.dumps(
                        {
                            "id": historical.name,
                            "created": metadata["created"],
                            "paths": [
                                {
                                    "path": str(historical_workspace),
                                    "at": metadata["created"],
                                }
                            ],
                        }
                    )
                )
                expected_rows = json.loads((fixtures / "record-v1.json").read_text())
                response = api.post(
                    "/api/request",
                    data={
                        "action": "study-open",
                        "workspace": str(historical_workspace),
                    },
                )
                assert response.ok, response.text()
                assert response.json()["store"] == str(historical)
                with closing(sqlite3.connect(historical / "record.sqlite3")) as record:
                    for table, rows in expected_rows.items():
                        width = len(rows[0]) if rows else None
                        actual = [
                            list(row)[:width]
                            for row in record.execute(
                                f'SELECT * FROM "{table}" ORDER BY id'
                            )
                        ]
                        assert actual[: len(rows)] == rows, table
                        added = actual[len(rows) :]
                        if table == "store_event":
                            (package,) = (historical / "backups").glob("*.colpkg")
                            assert [row[4:] for row in added] == [
                                ["backed-up", str(package)]
                            ], added
                        elif table not in {"writer", "schema"}:
                            assert not added, (table, added)
                    assert record.execute(
                        'select version from "schema" order by version'
                    ).fetchall() == [(1,), (2,), (3,), (4,)]
                    assert record.execute(
                        "select count(*) from image_reference"
                    ).fetchone() == (0,)
                    assert record.execute(
                        "select card_id, grade from review"
                    ).fetchall() == [("schema-one-card", "easy")]
                failures = [
                    json.loads(line)
                    for log in diagnostics.glob("*/events.jsonl")
                    for line in log.read_text().splitlines()
                    if json.loads(line).get("outcome") == "error"
                ]
                assert any(
                    event["error_message"] == unknown["message"] and event["traceback"]
                    for event in failures
                ), failures
                assert {"manifest", "checks"} <= bridge_operations(diagnostics), (
                    bridge_operations(diagnostics)
                )
                home = Path(os.environ["HOME"])
                directories = {
                    Path(os.environ[name]).relative_to(home).parts[0]
                    for name in (
                        "XDG_CONFIG_HOME",
                        "XDG_CACHE_HOME",
                        "XDG_DATA_HOME",
                        "XDG_STATE_HOME",
                    )
                }
                misplaced = [
                    str(path.relative_to(home))
                    for path in home.rglob("*")
                    if path.is_file()
                    and path.relative_to(home).parts[0] not in directories
                ]
                assert not misplaced, misplaced
            finally:
                api.dispose()
                diagnostics = (
                    Path(os.environ["XDG_STATE_HOME"])
                    / "math-flashcards"
                    / "diagnostics"
                )
                if diagnostics.is_dir():
                    shutil.copytree(diagnostics, artifacts / "application")


def ended(record_path: Path, count: int) -> list[tuple[int, int, int | None, int]]:
    deadline = time.monotonic() + 10
    while True:
        with closing(sqlite3.connect(record_path)) as record:
            rows = record.execute(
                "select presentation, back_shown, reveal_ms, unfocused_ms from presentation_end order by id"
            ).fetchall()
        if len(rows) >= count or time.monotonic() > deadline:
            return rows
        time.sleep(0.1)


def ungraded_ends(artifacts: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="flashcards-ungraded-") as directory:
        workspace = Path(directory) / "workspace"
        workspace.mkdir()
        (workspace / "Ends.md").write_text(
            "".join(
                f'::: {{.front card-id="end-{index}"}}\nFront {index}.\n:::\n\n'
                f'::: {{.back card-id="end-{index}"}}\nBack {index}.\n:::\n\n'
                for index in range(2)
            )
        )
        with second_bridge(
            Path(directory), os.environ["PATH"], "ungraded", headless=False
        ) as page:
            open_workspace(page, workspace)
            expect(page.get_by_role("status", name="Study")).to_have_text(
                "Study cards ready", timeout=30000
            )
            opened = page.request.post(
                "http://127.0.0.1:1421/api/request",
                headers={"x-flashcards": "1"},
                data={"action": "study-open", "workspace": str(workspace)},
            )
            assert opened.ok, opened.text()
            record_path = Path(opened.json()["record"])
            page.get_by_role("button", name="Workspace", exact=True).click()
            page.get_by_role("button", name="Study", exact=True).click()
            study = page.get_by_role("region", name="Study session")
            show = study.get_by_role("button", name="Show answer", exact=False)
            good = study.get_by_role("button", name="Good", exact=False)
            expect(show).to_be_visible()
            page.wait_for_timeout(300)
            page.keyboard.press("Space")
            expect(good).to_be_visible()
            study.get_by_role("button", name="Study settings", exact=True).click()
            dialog = page.get_by_role("dialog", name="Study settings")
            dialog.get_by_label("New cards per day", exact=True).fill("19")
            dialog.get_by_role("button", name="Save settings", exact=True).click()
            expect(dialog).to_have_count(0)
            expect(show).to_be_visible()
            page.keyboard.press("e")
            page.get_by_role("button", name="Return to Study", exact=True).click()
            expect(show).to_be_visible()
            page.wait_for_timeout(200)
            page.keyboard.press("Space")
            expect(good).to_be_visible()
            with closing(sqlite3.connect(record_path)) as record:
                presentations = record.execute(
                    "select * from presentation order by id"
                ).fetchall()
                assert record.execute("select count(*) from response").fetchone() == (
                    0,
                )
            assert len(presentations) == 3, presentations
            page.keyboard.press("Escape")
            expect(study).to_have_count(0)
            ends = ended(record_path, 3)
            page.screenshot(path=str(artifacts / "ungraded-ends.png"))
        identities = [row[0] for row in presentations]
        assert [(row[0], row[1], row[2] is None) for row in ends] == [
            (identities[0], 1, False),
            (identities[1], 0, True),
            (identities[2], 1, False),
        ], ends
        assert ends[0][2] >= 300 and ends[2][2] >= 200, ends
        assert all(row[3] >= 0 for row in ends), ends
        with closing(sqlite3.connect(record_path)) as record:
            assert (
                record.execute("select * from presentation order by id").fetchall()
                == presentations
            )
            assert record.execute(
                "select version from schema order by version"
            ).fetchall() == [(1,), (2,), (3,), (4,)]


if __name__ == "__main__":
    with evidence("study", Path(__file__).parent / "fixtures" / "study") as artifacts:
        main(artifacts)
        ungraded_ends(artifacts)
