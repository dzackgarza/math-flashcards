# /// script
# requires-python = ">=3.12"
# dependencies = ["anki", "playwright", "psutil"]
# ///
"""Inspect, reject, and accept an Anki parameter fit through Study settings."""

import json
import os
import sqlite3
import struct
import tempfile
import time
from contextlib import closing
from pathlib import Path

import psutil
from anki.collection import Collection
from anki.decks import DeckConfigId
from anki.scheduler_pb2 import ComputeFsrsParamsResponse
from evidence import evidence
from presentations import latest, presented_again
from fit_history import add_history
from playwright.sync_api import Locator, Page, Route, expect, sync_playwright

INTRODUCTION = (
    "Lower log loss and RMSE mean closer predictions of the stored self-graded "
    "recall. These measures describe the history used for fitting."
)


def single(value: float) -> float:
    return struct.unpack("f", struct.pack("f", value))[0]


def shortest(value: float) -> str:
    for digits in range(1, 17):
        text = f"{value:.{digits}g}"
        if single(float(text)) == single(value):
            number = float(text)
            return str(int(number)) if number.is_integer() else repr(number)
    raise AssertionError(value)


def top(locator: Locator) -> float:
    rectangle = locator.bounding_box()
    assert rectangle is not None
    return rectangle["y"]


def bottom(locator: Locator) -> float:
    rectangle = locator.bounding_box()
    assert rectangle is not None
    return rectangle["y"] + rectangle["height"]


def unsaved_change(dialog: Locator) -> None:
    fit = dialog.get_by_role("button", name="Fit scheduler", exact=True)
    notice = dialog.get_by_text("Save changed settings before fitting.", exact=True)
    field = dialog.get_by_label("New cards per day", exact=True)
    expect(field).not_to_have_value("")
    value = field.input_value()
    expect(fit).to_be_enabled()
    expect(notice).to_have_count(0)
    field.fill(str(int(value) + 1))
    expect(fit).to_be_disabled()
    expect(notice).to_be_visible()
    field.fill(value)
    expect(fit).to_be_enabled()
    expect(notice).to_have_count(0)
    dialog.get_by_label("Copy destination", exact=True).fill("/tmp/destination")
    expect(fit).to_be_enabled()
    dialog.get_by_label("Copy destination", exact=True).fill("")


def fit_while_held(page: Page, dialog: Locator) -> dict:
    held: list[Route] = []

    def hold(route: Route) -> None:
        if route.request.post_data_json["action"] == "study-fit":
            held.append(route)
        else:
            route.continue_()

    page.route("**/api/request", hold)
    dialog.get_by_role("button", name="Fit scheduler", exact=True).click()
    expect(
        dialog.get_by_text("Fitting scheduler to stored reviews…", exact=True)
    ).to_be_visible()
    assert len(held) == 1, held
    with page.expect_response(
        lambda response: (
            response.url.endswith("/api/request")
            and response.request.post_data_json["action"] == "study-fit"
        )
    ) as fitted:
        held[0].continue_()
    page.unroute("**/api/request", hold)
    return fitted.value.json()


def fit_section(result: Locator, fit: dict) -> None:
    expect(
        result.get_by_text(f"Review observations used: {fit['reviews']}", exact=True)
    ).to_be_visible()
    expect(result.get_by_text(INTRODUCTION, exact=True)).to_be_visible()
    expect(result.get_by_role("columnheader")).to_have_text(
        ["Measure", "Current", "Fitted"]
    )
    for label, old, new in (
        ("Log loss", "current_log_loss", "log_loss"),
        ("RMSE", "current_rmse_bins", "rmse_bins"),
    ):
        row = result.get_by_role("row").filter(has_text=label)
        expect(row.get_by_role("cell")).to_have_text(
            [format(fit[old], "#.6g"), format(fit[new], "#.6g")]
        )
    for name, key in (
        ("Current parameters", "current"),
        ("Fitted parameters", "parameters"),
    ):
        values = ", ".join(shortest(value) for value in fit[key])
        section = result.locator("details").filter(has_text=name)
        expect(section).to_have_js_property("open", False)
        result.get_by_text(name, exact=True).click()
        expect(section).to_have_js_property("open", True)
        expect(section.get_by_text(values, exact=True)).to_be_visible()


def main(artifacts: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="flashcards-study-fit-") as directory:
        workspace = Path(directory)
        (workspace / "Fit.md").write_text(
            '::: {.front card-id="fit-card"}\nRecall.\n:::\n\n'
            '::: {.back card-id="fit-card"}\nAnswer.\n:::\n'
        )
        (workspace / "History.md").write_text(
            "".join(
                f'::: {{.front card-id="history-{index}"}}\nRecall {index}.\n:::\n\n'
                f'::: {{.back card-id="history-{index}"}}\nAnswer {index}.\n:::\n\n'
                for index in range(20)
            )
        )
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

            def window():
                browser = playwright.chromium.launch(headless=False)
                page = browser.new_page(viewport={"width": 900, "height": 700})
                page.goto("http://127.0.0.1:1420")
                page.get_by_role("button", name="Workspace", exact=True).click()
                page.get_by_label("Workspace folder").fill(str(workspace))
                page.get_by_role("button", name="Open workspace", exact=True).click()
                expect(page.get_by_role("status", name="Study")).to_have_text(
                    "Study cards ready", timeout=30000
                )
                page.get_by_role("button", name="Workspace", exact=True).click()
                page.get_by_role("button", name="Study", exact=True).click()
                page.get_by_role("button", name="Study settings", exact=True).click()
                return browser, page

            def stop_host():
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

            browser, page = window()
            opened = request("study-open")

            def record_dump():
                with closing(
                    sqlite3.connect(f"file:{opened['record']}?mode=ro", uri=True)
                ) as record:
                    return list(record.iterdump())

            try:
                dialog = page.get_by_role("dialog", name="Study settings")
                unsaved_change(dialog)
                before = record_dump()
                button = dialog.get_by_role("button", name="Fit scheduler", exact=True)
                button.click()
                alert = dialog.get_by_role("alert")
                expect(alert).to_have_text(
                    "Insufficient review history to perform this operation."
                )
                assert bottom(button) <= top(alert), (bottom(button), top(alert))
                expect(
                    dialog.get_by_role("region", name="Scheduler fit")
                ).to_have_count(0)
                assert record_dump() == before
                page.screenshot(path=str(artifacts / "empty-history.png"))
            finally:
                (artifacts / "empty-window.txt").write_text(
                    page.locator("body").inner_text()
                )
                browser.close()
            stop_host()
            collection = Collection(str(Path(opened["store"]) / "collection.anki2"))
            try:
                (card,) = collection.db.list(
                    "select cards.id from cards join notes on notes.id = cards.nid where notes.guid = 'fit-card'"
                )
                add_history(collection, card, 2)
                earlier = collection.db.list(
                    "select cards.id from cards join notes on notes.id = cards.nid where notes.guid like 'history-%' order by notes.guid"
                )
                assert len(earlier) == 20, earlier
                start = (int(time.time()) - 40 * 86400) * 1000
                for index, identity in enumerate(earlier):
                    for review in range(10):
                        collection.db.execute(
                            "insert into revlog values (?,?,?,?,?,?,?,?,?)",
                            start + review * 3 * 86400000 + index,
                            identity,
                            -1,
                            3 if review == 0 else (1, 3, 3, 4)[(index + review) % 4],
                            1,
                            1,
                            2500,
                            1000,
                            0 if review == 0 else 1,
                        )
                collection.sched.suspend_cards(earlier)
                preset = collection.decks.get_config(DeckConfigId(1))
                original = preset["fsrsParams6"]
            finally:
                collection.close()
            browser, page = window()
            try:
                before = record_dump()
                fit = request("study-fit")
                assert fit["reviews"] > 0 and fit["parameters"] != fit["current"], fit
                assert fit["current"] == original
                with closing(sqlite3.connect(opened["record"])) as record:
                    initial = record.execute(
                        "select id,parameters,source,reviews,log_loss,rmse_bins from parameter_set"
                    ).fetchone()
                dialog = page.get_by_role("dialog", name="Study settings")
                shown = fit_while_held(page, dialog)
                assert shown["current"] == original
                result = page.get_by_role("region", name="Scheduler fit")
                expect(result).to_be_visible()
                fit_section(result, shown)
                page.keyboard.press("Escape")
                expect(dialog).to_have_count(0)
                page.get_by_role("button", name="Study settings", exact=True).click()
                expect(result).to_be_visible()
                fit_section(result, shown)
                for value in ("Current", "Fitted", "Log loss", "RMSE", "parameters"):
                    expect(result).to_contain_text(value)
                for label, old, new in (
                    ("Log loss", "current_log_loss", "log_loss"),
                    ("RMSE", "current_rmse_bins", "rmse_bins"),
                ):
                    row = result.get_by_role("row").filter(has_text=label)
                    expect(row).to_contain_text(format(fit[old], ".6g"))
                    expect(row).to_contain_text(format(fit[new], ".6g"))
                assert record_dump() == before
                result.get_by_role("table").scroll_into_view_if_needed()
                page.screenshot(path=str(artifacts / "fit.png"))
                result.get_by_role("button", name="Close fit", exact=True).click()
                expect(result).not_to_be_visible()
                assert record_dump() == before
                page.keyboard.press("Escape")
                expect(dialog).to_have_count(0)
                page.get_by_role("button", name="Study settings", exact=True).click()
                expect(
                    dialog.get_by_label("New cards per day", exact=True)
                ).not_to_have_value("")
                expect(result).to_have_count(0)
                with page.expect_response(
                    lambda response: (
                        response.url.endswith("/api/request")
                        and response.request.post_data_json["action"] == "study-fit"
                    )
                ) as fitted:
                    page.get_by_role("button", name="Fit scheduler", exact=True).click()
                fit = fitted.value.json()
                assert fit["parameters"] != fit["current"], fit
                expect(result).to_be_visible()
                shown = latest(Path(opened["record"]))
                result.get_by_role("button", name="Apply fit", exact=True).click()
                expect(
                    page.get_by_role("dialog", name="Study settings")
                ).not_to_be_visible()
                expect(
                    page.get_by_role("button", name="Show answer", exact=False)
                ).to_be_visible()
                presented_again(page, Path(opened["record"]), shown)
                with closing(sqlite3.connect(opened["record"])) as record:
                    rows = record.execute(
                        "select id,parameters,source,reviews,log_loss,rmse_bins from parameter_set order by id"
                    ).fetchall()
                    assert len(rows) == 2, rows
                    assert rows[0] == initial and rows[0][2] == "anki-default", rows
                    assert json.loads(rows[1][1]) == fit["parameters"]
                    assert rows[1][2:] == (
                        "fit",
                        fit["reviews"],
                        fit["log_loss"],
                        fit["rmse_bins"],
                    ), rows
                    change = record.execute(
                        'select key,"before","after" from setting_change'
                    ).fetchall()
                    assert len(change) == 1 and change[0][0] == "fsrsParams6", change
                    assert (
                        json.loads(change[0][1]) == original
                        and json.loads(change[0][2]) == fit["parameters"]
                    )
                    assert record.execute(
                        "select parameter_set from presentation order by id desc limit 1"
                    ).fetchone() == (rows[1][0],)
                page.get_by_role("button", name="Show answer", exact=False).click()
                page.get_by_role("button", name="Easy", exact=False).click()
                expect(
                    page.get_by_role(
                        "heading",
                        name="Congratulations! You have finished this deck for now.",
                    )
                ).to_be_visible()
                page.get_by_role("button", name="Study settings", exact=True).click()
                dialog.get_by_role("button", name="Fit scheduler", exact=True).click()
                expect(result).to_be_visible()
                expect(
                    result.get_by_text(
                        "Anki retained the current parameters.", exact=True
                    )
                ).to_be_visible()
                expect(result.get_by_role("button", name="Apply fit")).to_have_count(0)
                expect(result.get_by_role("button", name="Close fit")).to_be_visible()
                page.screenshot(path=str(artifacts / "retained.png"))
                field = dialog.get_by_label("New cards per day", exact=True)
                field.fill(str(int(field.input_value()) + 1))
                dialog.get_by_role("button", name="Save settings", exact=True).click()
                expect(dialog).to_have_count(0)
                page.get_by_role("button", name="Study settings", exact=True).click()
                expect(
                    dialog.get_by_label("New cards per day", exact=True)
                ).not_to_have_value("")
                expect(result).to_have_count(0)
                dialog.get_by_role("button", name="Fit scheduler", exact=True).click()
                expect(result).to_be_visible()
                page.keyboard.press("Escape")
                expect(dialog).to_have_count(0)
                stop_host()
                page.get_by_role("button", name="Study settings", exact=True).click()
                expect(
                    dialog.get_by_label("New cards per day", exact=True)
                ).not_to_have_value("")
                expect(result).to_have_count(0)
            finally:
                (artifacts / "fit-window.txt").write_text(
                    page.locator("body").inner_text()
                )
                browser.close()
            stop_host()
            collection = Collection(str(Path(opened["store"]) / "collection.anki2"))
            try:
                stored = collection.decks.get_config(DeckConfigId(1))["fsrsParams6"]
                assert (
                    list(ComputeFsrsParamsResponse(params=stored).params)
                    == fit["parameters"]
                )
            finally:
                collection.close()
            api.dispose()


if __name__ == "__main__":
    with evidence("study-fit", Path(__file__).parent / "fixtures/study") as artifacts:
        main(artifacts)
