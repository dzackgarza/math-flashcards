# /// script
# requires-python = ">=3.12"
# dependencies = ["libfaketime", "playwright"]
# ///
"""Measure Study events through the window with Playwright's browser clock."""

import hashlib
import json
import os
import sqlite3
import subprocess
import tempfile
import time
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

import libfaketime
from evidence import evidence
from playwright.sync_api import expect, sync_playwright


def main(artifacts: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="flashcards-study-timing-") as directory:
        workspace = Path(directory)
        folder = workspace / "Timing"
        folder.mkdir()
        faces = {
            "elapsed": ("Measure elapsed time.", "Elapsed answer."),
            "focus": ("Measure time without focus.", "Focus answer."),
            "long": (r"Unknown $\undefinedmacro x$.", "Long answer."),
        }
        source = "---\ntitle: Timing\ntags: [timing]\n---\n\n" + "".join(
            f'::: {{.front card-id="{identity}" tags="elapsed"}}\n{front}\n:::\n\n'
            f'::: {{.back card-id="{identity}"}}\n{back}\n:::\n\n'
            for identity, (front, back) in faces.items()
        )
        (folder / "Checks.md").write_text(source)
        with sync_playwright() as playwright:
            api = playwright.request.new_context(
                base_url="http://127.0.0.1:1420",
                extra_http_headers={"x-flashcards": "1"},
            )
            response = api.post(
                "/api/request",
                data={"action": "study-open", "workspace": str(workspace)},
            )
            assert response.ok, response.text()
            record_path = Path(response.json()["record"])
            browser = playwright.chromium.launch(headless=False)
            page = browser.new_page()
            page.clock.install(time="2030-01-01T00:00:00Z")
            try:
                page.goto("http://127.0.0.1:1420")
                page.context.new_cdp_session(page).send(
                    "Emulation.setFocusEmulationEnabled", {"enabled": False}
                )
                page.get_by_role("button", name="Workspace", exact=True).click()
                page.get_by_label("Workspace folder").fill(str(workspace))
                page.get_by_role("button", name="Open workspace", exact=True).click()
                expect(page.get_by_role("status", name="Study")).to_have_text(
                    "Study cards ready"
                )
                expect(page.get_by_role("button", name="Show problems")).to_have_text(
                    "Problems1"
                )
                page.get_by_text("Timing", exact=True).click()
                page.get_by_text("Checks", exact=True).click()
                editor = page.locator(".editor-column .side-editor.front .cm-content")
                expect(editor).to_contain_text("Measure elapsed time.")
                page.clock.pause_at(
                    page.evaluate("new Date(Date.now() + 1000).toISOString()")
                )
                with page.expect_response(
                    lambda response: (
                        response.url.endswith("/api/request")
                        and response.request.post_data_json.get("action")
                        == "study-view-start"
                        and response.request.post_data_json["card_id"] == "focus"
                    )
                ) as opened:
                    page.locator(".card-row-label").filter(
                        has_text="Measure time without focus."
                    ).click()
                    page.clock.run_for(16)
                assert opened.value.ok, opened.value.text()
                view = opened.value.json()["view"]
                with closing(sqlite3.connect(record_path)) as record:
                    started = record.execute(
                        "select s.card_id, s.deck_path, v.id from editor_view_start s left join editor_view v on v.view_start=s.id where s.id=?",
                        (view,),
                    ).fetchone()
                assert started == ("focus", "Timing/Checks.md", None), started
                expect(editor).to_contain_text("Measure time without focus.")
                page.clock.fast_forward(1000)
                focused = subprocess.check_output(
                    ["xdotool", "getwindowfocus"], text=True
                ).strip()
                subprocess.run(["xdotool", "windowfocus", "0"], check=True)
                assert not page.evaluate("document.hasFocus()")
                page.clock.fast_forward(1000)
                subprocess.run(["xdotool", "windowfocus", focused], check=True)
                with page.expect_response(
                    lambda response: (
                        response.url.endswith("/api/request")
                        and response.request.post_data_json.get("action")
                        == "study-viewed"
                        and response.request.post_data_json["view"] == view
                    )
                ) as viewed:
                    page.locator(".card-row-label").filter(has_text="Unknown").click()
                    page.clock.run_for(16)
                assert viewed.value.ok, viewed.value.text()
                with closing(sqlite3.connect(record_path)) as record:
                    editor_view = record.execute(
                        "select card_id,deck_path,shown_ms,unfocused_ms from editor_view where view_start=?",
                        (view,),
                    ).fetchone()
                assert editor_view[:2] == ("focus", "Timing/Checks.md"), editor_view
                assert abs(editor_view[2] - 2000) <= 100, editor_view
                assert abs(editor_view[3] - 1000) <= 100, editor_view
                with closing(
                    sqlite3.connect(f"file:{record_path}?mode=ro", uri=True)
                ) as reader:
                    reader.execute("begin")
                    tables = [
                        row[0]
                        for row in reader.execute(
                            "select name from sqlite_master where type='table'"
                        )
                    ]
                    for table in tables:
                        reader.execute(f'SELECT * FROM "{table}"').fetchall()
                    assert reader.execute(
                        "select count(*) from response"
                    ).fetchone() == (0,)
                    sent: list[str] = []
                    page.on(
                        "request",
                        lambda request: (
                            sent.append(request.post_data_json["action"])
                            if request.url.endswith("/api/request")
                            else None
                        ),
                    )
                    page.evaluate(
                        """() => {
                            const status = document.querySelector('[role="status"][aria-label="Study"]');
                            window.studyStatuses = [];
                            new MutationObserver(() => window.studyStatuses.push(status.textContent))
                                .observe(status, { childList: true, characterData: true, subtree: true });
                        }"""
                    )
                    page.get_by_role("button", name="Workspace", exact=True).click()
                    page.clock.resume()
                    with page.expect_response(
                        lambda response: (
                            response.url.endswith("/api/request")
                            and response.request.post_data_json.get("action")
                            == "sources"
                        )
                    ):
                        page.get_by_role(
                            "button", name="Refresh workspace", exact=True
                        ).click()
                    expect(
                        page.get_by_text("Workspace checks complete", exact=True)
                    ).to_be_visible(timeout=30000)
                    page.clock.pause_at(
                        page.evaluate("new Date(Date.now() + 1000).toISOString()")
                    )
                    expect(page.get_by_role("status", name="Study")).to_have_text(
                        "Study cards ready"
                    )
                    assert "study-sync" not in sent, sent
                    assert page.evaluate("window.studyStatuses") == [], page.evaluate(
                        "window.studyStatuses"
                    )
                    page.keyboard.press("Escape")
                    page.clock.run_for(250)
                    page.get_by_role("button", name="Workspace", exact=True).click()
                    page.clock.run_for(250)
                    page.get_by_role("button", name="Study", exact=True).click()
                    study = page.get_by_role("region", name="Study session")
                    seen = set()
                    for _ in faces:
                        show = study.get_by_role(
                            "button", name="Show answer", exact=False
                        )
                        deadline = time.monotonic() + 10
                        while not show.is_visible() and time.monotonic() < deadline:
                            page.clock.run_for(16)
                        expect(show).to_be_visible()
                        with closing(sqlite3.connect(record_path)) as record:
                            identity = record.execute(
                                "select card_id from presentation order by id desc limit 1"
                            ).fetchone()[0]
                        assert identity not in seen, identity
                        seen.add(identity)
                        if identity == "long":
                            expect(study.locator("mjx-merror")).to_be_visible()
                            page.screenshot(path=str(artifacts / "study-tex-error.png"))
                        if identity == "focus":
                            focused = subprocess.check_output(
                                ["xdotool", "getwindowfocus"], text=True
                            ).strip()
                            subprocess.run(["xdotool", "windowfocus", "0"], check=True)
                            assert page.evaluate("document.hasFocus()") is False
                            page.clock.fast_forward(2000)
                            subprocess.run(
                                ["xdotool", "windowfocus", focused], check=True
                            )
                            assert page.evaluate("document.hasFocus()") is True
                        elif identity == "elapsed":
                            dialog = page.get_by_role("dialog", name="Study settings")
                            study.get_by_role(
                                "button", name="Study settings", exact=True
                            ).click()
                            page.clock.run_for(250)
                            expect(dialog).to_be_visible()
                            page.clock.fast_forward(1000)
                            page.keyboard.press("Escape")
                            page.clock.run_for(250)
                            expect(dialog).to_have_count(0)
                            page.clock.fast_forward(500)
                        else:
                            page.clock.fast_forward(2000)
                        with page.expect_response(
                            lambda response: (
                                response.url.endswith("/api/request")
                                and response.request.post_data_json.get("action")
                                == "study-reveal"
                            )
                        ) as revealed:
                            page.keyboard.press("Space")
                            page.clock.run_for(16)
                        assert revealed.value.ok, revealed.value.text()
                        with closing(sqlite3.connect(record_path)) as record:
                            shown, reveal_ms = record.execute(
                                "select p.card_id, r.reveal_ms from reveal r join presentation p on p.id=r.presentation order by r.id desc limit 1"
                            ).fetchone()
                        assert shown == identity, shown
                        assert abs(reveal_ms - 2000) <= 100, (identity, reveal_ms)
                        expect(
                            study.get_by_role("button", name="Easy", exact=False)
                        ).to_be_visible()
                        page.clock.fast_forward(
                            10800000 if identity == "long" else 1000
                        )
                        page.keyboard.press("4")
                        page.clock.run_for(16)
                    page.clock.resume()
                    expect(
                        study.get_by_role(
                            "heading",
                            name="Congratulations! You have finished this deck for now.",
                        )
                    ).to_be_visible()
                    assert seen == set(faces)
                    with closing(sqlite3.connect(record_path)) as record:
                        assert record.execute(
                            "select card_id from editor_view order by id desc limit 1"
                        ).fetchone() == ("long",)
                    assert reader.execute(
                        "select count(*) from response"
                    ).fetchone() == (0,)
                    reader.execute("commit")
                    rows = reader.execute(
                        "select card_id,reveal_ms,grade_ms,unfocused_ms,revlog_time_ms,front,back from review order by id"
                    ).fetchall()
                    assert len(rows) == 3, rows
                    for identity, reveal, grade, away, limited, front, back in rows:
                        assert abs(reveal - 2000) <= 100, (identity, reveal)
                        expected_grade = 10800000 if identity == "long" else 1000
                        assert abs(grade - expected_grade) <= 100, (identity, grade)
                        assert (
                            abs(away - (2000 if identity == "focus" else 0)) <= 100
                        ), (identity, away)
                        assert limited == min(reveal + grade, 9999000), (
                            identity,
                            limited,
                        )
                        assert (front, back) == faces[identity]
                    folder_rows = reader.execute(
                        "SELECT folder,strftime('%Y-%m',at_ms/1000,'unixepoch'),count(*),avg(grade='again'),avg(reveal_ms) FROM review WHERE undone_at_ms IS NULL GROUP BY folder,2"
                    ).fetchall()
                    assert len(folder_rows) == 1
                    assert folder_rows[0][:4] == (
                        "Timing",
                        datetime.now(UTC).strftime("%Y-%m"),
                        3,
                        0.0,
                    ), folder_rows
                    assert abs(folder_rows[0][4] - 2000) <= 100, folder_rows
                    tag_rows = reader.execute(
                        "SELECT tag.value,count(*),avg(grade='again'),avg(reveal_ms) FROM review,json_each(review.tags) AS tag WHERE undone_at_ms IS NULL GROUP BY tag.value"
                    ).fetchall()
                    assert [(row[0], row[1], row[2]) for row in tag_rows] == [
                        ("elapsed", 3, 0.0),
                        ("timing", 3, 0.0),
                    ], tag_rows
                    assert all(abs(row[3] - 2000) <= 100 for row in tag_rows), tag_rows
                    history = reader.execute(
                        "SELECT at_ms,grade,front,back FROM review WHERE card_id=? ORDER BY at_ms",
                        ("long",),
                    ).fetchall()
                    assert len(history) == 1 and history[0][1:] == (
                        "easy",
                        *faces["long"],
                    ), history
            finally:
                (artifacts / "window.txt").write_text(page.locator("body").inner_text())
                browser.close()
                api.dispose()


def day_start(artifacts: Path) -> None:
    desktop = Path(__file__).resolve().parents[1]
    _, preload = libfaketime.get_reload_information()
    with tempfile.TemporaryDirectory(prefix="flashcards-day-start-") as directory:
        root = Path(directory)
        workspace = root / "workspace"
        workspace.mkdir()
        cards = ["first", "second", "third"]
        source = "---\ntitle: Day\ntags: []\n---\n\n" + "".join(
            f'::: {{.front card-id="{card}"}}\nFront {card}.\n:::\n\n'
            f'::: {{.back card-id="{card}"}}\nBack {card}.\n:::\n\n'
            for card in cards
        )
        (workspace / "Day.md").write_text(source)
        clock = root / "clock"
        clock.write_text("@2030-01-01 03:50:00")
        host = subprocess.Popen(
            [
                (desktop / "runtime.txt").read_text().strip(),
                "-I",
                str(desktop / "backend.py"),
                "study-host",
                "--release",
                "study-timing",
            ],
            env=os.environ
            | preload
            | {
                "FAKETIME_TIMESTAMP_FILE": str(clock),
                "TZ": "UTC",
                "XDG_DATA_HOME": str(root / "data"),
                "XDG_STATE_HOME": str(root / "state"),
                "XDG_CACHE_HOME": str(root / "cache"),
            },
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=(artifacts / "day-start-host.log").open("w"),
            text=True,
        )

        def send(action: str, **values) -> dict:
            host.stdin.write(
                json.dumps({"action": action, "workspace": str(workspace), **values})
                + "\n"
            )
            host.stdin.flush()
            reply = json.loads(host.stdout.readline())
            assert reply["ok"], reply
            return reply["result"]

        try:
            opened = send("study-open")
            send(
                "study-set-settings",
                settings=opened["settings"] | {"new_per_day": 1},
            )
            synced = send(
                "study-sync",
                assets=json.loads((desktop / "assets.json").read_text())["identity"],
                paths=["Day.md"],
                decks=[
                    {
                        "path": "Day.md",
                        "source_hash": hashlib.sha256(source.encode()).hexdigest(),
                        "title": "Day",
                        "tags": [],
                        "cards": [
                            {
                                "id": card,
                                "front": f"<p>Front {card}.</p>",
                                "back": f"<p>Back {card}.</p>",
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
            begun = send("study-begin", scope={"kind": "workspace"})
            first = begun["next"]
            assert first["state"] == "Card", first
            assert first["queue"] == "new", first
            assert first["counts"] == {"new": 1, "learning": 0, "review": 0}, first
            finished = send(
                "study-answer",
                session=begun["session"],
                presentation=first["presentation"],
                grade="easy",
                timing={"reveal_ms": 1000, "grade_ms": 1000, "unfocused_ms": 0},
            )
            assert finished["state"] == "Finished", finished
            assert finished["new_limit_reached"], finished
            assert finished["counts"] == {"new": 0, "learning": 0, "review": 0}
            clock.write_text("@2030-01-01 04:10:00")
            following = send("study-next", session=begun["session"])
            assert following["state"] == "Card", following
            assert following["queue"] == "new", following
            assert following["card_id"] != first["card_id"], following
            assert following["counts"] == {"new": 1, "learning": 0, "review": 0}, (
                following
            )
            send("study-end", session=begun["session"])
        finally:
            host.stdin.close()
            assert host.wait(timeout=30) == 0
            host.stdout.close()


if __name__ == "__main__":
    with evidence(
        "study-timing", Path(__file__).parent / "fixtures/study"
    ) as artifacts:
        day_start(artifacts)
        main(artifacts)
