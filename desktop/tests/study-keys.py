# /// script
# requires-python = ">=3.12"
# dependencies = ["anki", "playwright", "psutil"]
# ///
"""Grade native cards with each keyboard choice and inspect Anki's review rows."""

import os
import re
import sqlite3
import tempfile
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

import psutil
from anki.collection import Collection
from evidence import evidence
from playwright.sync_api import (
    APIRequestContext,
    Locator,
    Page,
    Route,
    expect,
    sync_playwright,
)

POINTER_PROBE = """() => {
  window.pointerActions = 0;
  window.addEventListener("pointerdown", () => window.pointerActions++, true);
}"""


def command(page: Page, name: str) -> None:
    search = page.get_by_placeholder("Search decks, cards, and commands")
    page.keyboard.press("Control+K")
    expect(search).to_be_focused()
    page.keyboard.type(name)
    selected = page.locator("[data-action][data-selected]")
    for _ in range(10):
        page.keyboard.press("ArrowDown")
        if selected.inner_text().strip() == name:
            break
    expect(selected).to_have_text(name)
    page.keyboard.press("Enter")
    expect(search).to_have_count(0)


def tab_to(page: Page, target: Locator) -> None:
    for _ in range(40):
        if target.evaluate("element => element === document.activeElement"):
            return
        page.keyboard.press("Tab")
    raise AssertionError(f"Tab did not reach {target}")


def answered_by(page: Page, press: Callable[[], None], grade: str) -> None:
    with page.expect_response(
        lambda response: (
            response.url.endswith("/api/request")
            and response.request.post_data_json.get("action") == "study-answer"
        )
    ) as answered:
        press()
    assert answered.value.ok, answered.value.text()
    assert answered.value.request.post_data_json["grade"] == grade


def undone_by(page: Page, key: str) -> None:
    """Undo one grade by key, from and to a screen that accepts the next key."""
    undo = page.get_by_role("button", name="Undo", exact=True)
    expect(undo).to_be_enabled()
    with page.expect_response(
        lambda response: (
            response.url.endswith("/api/request")
            and response.request.post_data_json.get("action") == "study-undo"
        )
    ) as undone:
        page.keyboard.press(key)
    assert undone.value.ok, undone.value.text()
    expect(undo).to_be_enabled()


def left_while_ending(page: Page, record: str) -> None:
    held: list[Route] = []

    def hold(route: Route) -> None:
        if route.request.post_data_json["action"] == "study-end" and not held:
            held.append(route)
        else:
            route.continue_()

    page.route("**/api/request", hold)
    page.locator(".tree-row").filter(
        has=page.get_by_label("Study counts for easy.md", exact=True)
    ).click(button="right")
    with page.expect_request(
        lambda request: (
            request.url.endswith("/api/request")
            and request.post_data_json["action"] == "study-end"
        )
    ):
        page.get_by_role("menuitem", name="Study", exact=True).click()
    study = page.get_by_role("region", name="Study session")
    expect(study).to_contain_text("You have finished this deck for now.")
    page.keyboard.press("Escape")
    with page.expect_response(
        lambda response: response.request == held[0].request
    ) as ended:
        held[0].continue_()
    assert ended.value.ok, ended.value.text()
    page.unroute("**/api/request", hold)
    expect(study).not_to_be_visible()
    expect(
        page.get_by_role("alert").filter(has_text="Action failed")
    ).not_to_be_visible()
    with closing(sqlite3.connect(record)) as connection:
        assert connection.execute(
            "select cause from session_end order by id desc limit 1"
        ).fetchone() == ("finished",)


def keyboard_session(
    page: Page, api: APIRequestContext, workspace: Path, artifacts: Path
) -> None:
    (workspace / "Keyboard.md").write_text(
        "".join(
            f'::: {{.front card-id="key{number}"}}\nRecall key{number}.\n:::\n\n'
            f'::: {{.back card-id="key{number}"}}\nAnswer key{number}.\n:::\n\n'
            for number in range(1, 7)
        )
    )
    page.get_by_role("button", name="Workspace", exact=True).click()
    folder = page.get_by_label("Workspace folder")
    expect(folder).to_be_visible()
    page.keyboard.press("Escape")
    expect(folder).to_have_count(0)
    page.get_by_role("button", name="Workspace", exact=True).click()
    folder.fill(str(workspace))
    page.get_by_role("button", name="Open workspace", exact=True).click()
    stores = page.get_by_role("dialog", name="Choose a study store")
    expect(stores).to_be_visible(timeout=30000)
    page.evaluate(POINTER_PROBE)
    page.keyboard.press("Escape")
    expect(stores).not_to_be_visible()
    expect(page.get_by_role("status", name="Study")).to_have_text(
        "Choose a study store"
    )
    command(page, "Study")
    expect(stores).to_be_visible()
    tab_to(page, stores.get_by_role("button", name="Start new", exact=True))
    page.keyboard.press("Enter")
    expect(stores).not_to_be_visible()
    expect(page.get_by_role("status", name="Study")).to_have_text(
        "Study cards ready", timeout=30000
    )
    record = api.post(
        "/api/request",
        data={"action": "study-open", "workspace": str(workspace)},
    ).json()["record"]

    page.keyboard.press("Control+K")
    for name in ("Study", "Statistics", "Compile diagrams"):
        expect(
            page.locator("[data-action]").filter(has_text=re.compile(rf"^{name}$"))
        ).to_have_count(1)
    page.keyboard.press("Escape")
    command(page, "Study")
    study = page.get_by_role("region", name="Study session")
    show = study.get_by_role("button", name="Show Answer", exact=False)
    easy = study.get_by_role("button", name="Easy", exact=False)
    expect(show).to_be_focused()

    page.keyboard.press("Space")
    expect(study).to_contain_text("Answer key1.")
    answered_by(page, lambda: page.keyboard.press("Enter"), "good")
    expect(show).to_be_focused()
    page.keyboard.press("Enter")
    expect(study).to_contain_text("Answer key2.")
    page.keyboard.press("Tab")
    expect(easy).to_be_focused()
    answered_by(page, lambda: page.keyboard.press("Space"), "easy")
    for key, grade in (("1", "again"), ("2", "hard"), ("3", "good")):
        expect(show).to_be_focused()
        page.keyboard.press(key)
        expect(easy).to_have_count(0)
        page.keyboard.press("Space")
        expect(easy).to_be_visible()
        answered_by(page, lambda key=key: page.keyboard.press(key), grade)
    expect(show).to_be_focused()
    undone_by(page, "u")
    expect(show).to_be_focused()
    expect(study).to_contain_text("Recall key5.")
    undone_by(page, "Control+z")
    expect(show).to_be_focused()
    expect(study).to_contain_text("Recall key4.")

    page.keyboard.press("e")
    returning = page.get_by_role("button", name="Return to Study", exact=True)
    expect(returning).to_be_visible()
    command(page, "Study")
    expect(returning).not_to_be_visible()
    expect(show).to_be_focused()

    page.keyboard.press("o")
    settings = page.get_by_role("dialog", name="Study settings")
    new_cards = settings.get_by_label("New cards per day", exact=True)
    expect(new_cards).to_have_value("20")
    tab_to(page, new_cards)
    page.keyboard.press("Control+a")
    page.keyboard.type("25")
    tab_to(page, settings.get_by_role("button", name="Save settings", exact=True))
    page.keyboard.press("Enter")
    expect(settings).not_to_be_visible()
    assert (
        api.post(
            "/api/request",
            data={"action": "study-open", "workspace": str(workspace)},
        ).json()["settings"]["new_per_day"]
        == 25
    )
    page.keyboard.press("o")
    expect(settings).to_be_visible()
    page.keyboard.press("Escape")
    expect(settings).not_to_be_visible()

    command(page, "Statistics")
    statistics = page.get_by_role("dialog", name="Statistics")
    calibration = statistics.get_by_role("button", name="Calibration", exact=True)
    expect(calibration).to_be_visible()
    tab_to(page, calibration)
    page.keyboard.press("Enter")
    expect(statistics.locator("caption")).to_have_text("Calibration")
    page.screenshot(path=str(artifacts / "keyboard-statistics.png"))
    page.keyboard.press("Escape")
    expect(statistics).not_to_be_visible()
    expect(show).to_be_visible()

    page.keyboard.press("Escape")
    expect(study).not_to_be_visible()
    assert page.evaluate("window.pointerActions") == 0
    with closing(sqlite3.connect(record)) as connection:
        assert connection.execute(
            "select grade from response order by id"
        ).fetchall() == [("good",), ("easy",), ("again",), ("hard",), ("good",)]
        assert connection.execute("select count(*) from undo").fetchone() == (2,)
        assert connection.execute(
            "select cause from session_end order by id"
        ).fetchall() == [("left",)]


def main(artifacts: Path) -> None:
    grades = ("again", "hard", "good", "easy")
    with (
        tempfile.TemporaryDirectory(prefix="flashcards-study-keys-") as directory,
        tempfile.TemporaryDirectory(prefix="flashcards-study-keys-second-") as second,
    ):
        workspace = Path(directory)
        for grade in grades:
            (workspace / f"{grade}.md").write_text(
                f'::: {{.front card-id="{grade}"}}\nRecall {grade}.\n:::\n\n'
                f'::: {{.back card-id="{grade}"}}\nAnswer {grade}.\n:::\n'
            )
        with sync_playwright() as playwright:
            api = playwright.request.new_context(
                base_url="http://127.0.0.1:1420",
                extra_http_headers={"x-flashcards": "1"},
            )
            browser = playwright.chromium.launch(headless=False)
            page = browser.new_page()
            try:
                page.goto("http://127.0.0.1:1420")
                page.get_by_role("button", name="Workspace", exact=True).click()
                page.get_by_label("Workspace folder").fill(str(workspace))
                page.get_by_role("button", name="Open workspace", exact=True).click()
                expect(page.get_by_role("status", name="Study")).to_have_text(
                    "Study cards ready", timeout=30000
                )
                opened = api.post(
                    "/api/request",
                    data={"action": "study-open", "workspace": str(workspace)},
                )
                assert opened.ok, opened.text()
                store = opened.json()
                for number, grade in enumerate(grades, 1):
                    page.locator(".tree-row").filter(
                        has=page.get_by_label(
                            f"Study counts for {grade}.md", exact=True
                        )
                    ).click(button="right")
                    with page.expect_response(
                        lambda response: (
                            response.url.endswith("/api/request")
                            and response.request.post_data_json.get("action")
                            == "study-begin"
                        )
                    ) as begun:
                        page.get_by_role("menuitem", name="Study", exact=True).click()
                    assert begun.value.ok, begun.value.text()
                    offered = begun.value.json()["next"]
                    assert offered["card_id"] == grade
                    study = page.get_by_role("region", name="Study session")
                    expect(study).to_contain_text(f"Recall {grade}.")
                    expect(study.locator(".side-editor.back")).not_to_be_visible()
                    expect(
                        study.get_by_role("button", name="Easy", exact=False)
                    ).not_to_be_visible()
                    (artifacts / f"focus-before-{grade}.txt").write_text(
                        page.evaluate("document.activeElement.outerHTML")
                    )
                    page.keyboard.press("Space")
                    expect(study).to_contain_text(f"Answer {grade}.")
                    for choice in grades:
                        expect(
                            study.get_by_role(
                                "button", name=choice.title(), exact=False
                            ).locator("xpath=..")
                        ).to_contain_text(offered["labels"][choice])
                    with page.expect_response(
                        lambda response: (
                            response.url.endswith("/api/request")
                            and response.request.post_data_json.get("action")
                            == "study-answer"
                        )
                    ) as answered:
                        page.keyboard.press(str(number))
                    assert answered.value.ok, answered.value.text()
                    if answered.value.json()["state"] == "Finished":
                        expect(
                            study.get_by_role(
                                "heading",
                                name="Congratulations! You have finished this deck for now.",
                            )
                        ).to_be_visible()
                    else:
                        expect(
                            study.get_by_role("button", name="Show answer", exact=False)
                        ).to_be_visible()
                    with closing(sqlite3.connect(store["record"])) as record:
                        record.row_factory = sqlite3.Row
                        review = record.execute(
                            "select * from review where id=?",
                            (offered["presentation"],),
                        ).fetchone()
                        assert review["grade"] == grade
                        interval = review["revlog_ivl"]
                        assert review[f"offer_{grade}_s"] == (
                            interval * 86400 if interval > 0 else -interval
                        )
                        assert (
                            record.execute("select count(*) from response").fetchone()[
                                0
                            ]
                            == number
                        )
                    page.keyboard.press("Escape")
                    expect(study).not_to_be_visible()
                left_while_ending(page, store["record"])
                with closing(sqlite3.connect(store["record"])) as record:
                    responses = record.execute(
                        "select revlog_id,revlog_cid,revlog_usn,revlog_ease,revlog_ivl,revlog_last_ivl,revlog_factor,revlog_time_ms,revlog_type from response order by revlog_id"
                    ).fetchall()
                assert [row[3] for row in responses] == [1, 2, 3, 4]
                keyboard_session(page, api, Path(second), artifacts)
            finally:
                (artifacts / "window.txt").write_text(page.locator("body").inner_text())
                browser.close()
                api.dispose()
        hosts = [
            process
            for process in psutil.process_iter(["cmdline"])
            if process.info["cmdline"]
            and "study-host" in process.info["cmdline"]
            and process.environ().get("XDG_DATA_HOME") == os.environ["XDG_DATA_HOME"]
        ]
        assert len(hosts) == 1
        hosts[0].kill()
        hosts[0].wait(timeout=10)
        collection = Collection(str(Path(store["store"]) / "collection.anki2"))
        try:
            assert collection.db.all(
                "select id,cid,usn,ease,ivl,lastIvl,factor,time,type from revlog order by id"
            ) == [list(row) for row in responses]
        finally:
            collection.close()


if __name__ == "__main__":
    with evidence("study-keys", Path(__file__).parent / "fixtures/study") as artifacts:
        main(artifacts)
