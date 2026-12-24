# /// script
# requires-python = ">=3.12"
# dependencies = ["anki", "playwright", "psutil"]
# ///
"""Read Statistics during Study without changing the learning record."""

import os
import re
import sqlite3
import subprocess
import tempfile
import time
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from uuid import uuid4

import psutil
from anki.cards_pb2 import FsrsMemoryState
from anki.collection import Collection
from evidence import evidence
from playwright.sync_api import Locator, Page, Route, expect, sync_playwright

ANALYSES = {
    "Calibration": (
        "Predicted recall and self-graded recall from review grades, grouped in probability bands.",
        [
            ("Predicted recall band", None),
            ("Self-graded reviews", None),
            ("Mean predicted recall", "probability"),
            ("Self-graded recall", "proportion"),
        ],
    ),
    "Recall by folder": (
        "Presentations, self-graded Again share, and reveal time for recall of the cards in each folder and month.",
        [
            ("Folder", None),
            ("Month", "UTC"),
            ("Presentations", None),
            ("Self-graded Again share", "proportion"),
            ("Mean time to reveal", "ms"),
        ],
    ),
}


def grouped(digits: str) -> str:
    return f"{int(digits):,}"


def displayed(value: float) -> str:
    if float(value).is_integer():
        return grouped(str(int(value)))
    text = f"{value:.6g}"
    assert "e" not in text, text
    whole, _, fraction = text.partition(".")
    sign = "-" if whole.startswith("-") else ""
    return f"{sign}{grouped(whole.lstrip('-'))}.{fraction}"


def held_run(page: Page, dialog: Locator, title: str) -> None:
    held: list[Route] = []

    def hold(route: Route) -> None:
        if route.request.post_data_json["action"] == "analysis-run":
            held.append(route)
        else:
            route.continue_()

    page.route("**/api/request", hold)
    dialog.get_by_role("button", name=title, exact=True).click()
    expect(dialog.get_by_text("Running analysis", exact=True)).to_be_visible()
    for name in ANALYSES:
        expect(dialog.get_by_role("button", name=name, exact=True)).to_be_disabled()
    assert len(held) == 1, held
    held[0].continue_()
    page.unroute("**/api/request", hold)
    for name in ANALYSES:
        expect(dialog.get_by_role("button", name=name, exact=True)).to_be_enabled()


def dialog_rows(page: Page, dialog: Locator, record: str) -> None:
    buttons = dialog.get_by_role("button").filter(
        has_text=re.compile("^(" + "|".join(map(re.escape, ANALYSES)) + ")$")
    )
    expect(buttons).to_have_text(sorted(ANALYSES))
    for title, (summary, columns) in ANALYSES.items():
        button = dialog.get_by_role("button", name=title, exact=True)
        text = dialog.get_by_text(summary, exact=True)
        expect(text).to_be_visible()
        assert button.bounding_box()["y"] < text.bounding_box()["y"], title
        held_run(page, dialog, title)
        table = dialog.get_by_role("table", name=title, exact=True)
        expect(table.locator("caption")).to_have_text(title)
        headings = table.locator("thead th")
        expect(headings).to_have_count(len(columns))
        for index, (name, unit) in enumerate(columns):
            heading = headings.nth(index)
            expect(heading).to_have_text(name + (unit or ""))
            if unit is not None:
                label = heading.get_by_text(unit, exact=True)
                assert label.evaluate(
                    "element => getComputedStyle(element).fontSize"
                ) == page.evaluate(
                    "() => { const probe = document.createElement('span'); probe.style.fontSize = 'var(--mantine-font-size-sm)'; document.body.append(probe); const value = getComputedStyle(probe).fontSize; probe.remove(); return value; }"
                ), (title, unit)
                assert label.evaluate(
                    "element => getComputedStyle(element).color"
                ) == page.evaluate(
                    "() => { const probe = document.createElement('span'); probe.style.color = 'var(--mantine-color-dimmed)'; document.body.append(probe); const value = getComputedStyle(probe).color; probe.remove(); return value; }"
                ), (title, unit)
        cells = table.locator("tbody tr").evaluate_all(
            "rows => rows.map(row => [...row.cells].map(cell => cell.textContent))"
        )
        if title == "Calibration":
            labels = [row[0] for row in cells]
            assert all(
                re.fullmatch(r"\d\.\d–\d\.\d", label)
                for label in labels
                if label != "Not recorded"
            ), labels
            assert labels == sorted(
                labels, key=lambda label: (label != "Not recorded", label)
            ), labels
        else:
            assert [row[0] for row in cells] == ["Algebra"] * len(cells), cells
            assert all(re.fullmatch(r"\d{4}-\d{2}", row[1]) for row in cells), cells
    Path(record).rename(record + ".moved")
    try:
        dialog.get_by_role("button", name="Calibration", exact=True).click()
        alert = dialog.get_by_role("alert")
        expect(alert).to_contain_text("Analysis could not run")
        expect(alert).to_contain_text(f"{record}: ")
        expect(alert).not_to_contain_text("Error")
        expect(
            dialog.get_by_role("button", name="Recall by folder", exact=True)
        ).to_be_enabled()
    finally:
        Path(record + ".moved").rename(record)


ADDED = """import sqlite3

from analysis import Analysis, AnalysisTable, Column

title = "Added analysis"
summary = "Count of self-graded presentations, added while the app runs."


def run(connection: sqlite3.Connection) -> AnalysisTable:
    (count,) = connection.execute("select count(*) from review").fetchone()
    return AnalysisTable(
        analysis=Analysis(name=__name__.rpartition(".")[2], title=title, summary=summary),
        columns=[Column(name="Presentations")],
        rows=[[count]],
    )
"""


@contextmanager
def added_analysis() -> Iterator[None]:
    catalog = Path(__file__).resolve().parents[1] / "analysis" / "catalog"
    module = catalog / f"added_{uuid4().hex}.py"
    module.write_text(ADDED)
    try:
        yield
    finally:
        compiled = list((catalog / "__pycache__").glob(f"{module.stem}.*.pyc"))
        subprocess.run(["trash", str(module), *map(str, compiled)], check=True)


def main(artifacts: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="flashcards-statistics-") as directory:
        workspace = Path(directory)
        (workspace / "Algebra").mkdir()
        (workspace / "Algebra/Recall.md").write_text(
            "".join(
                f'::: {{.front card-id="recall-{i}"}}\nRecall {i}.\n:::\n\n'
                f'::: {{.back card-id="recall-{i}"}}\nAnswer {i}.\n:::\n\n'
                for i in range(3)
            )
        )
        with sync_playwright() as playwright:
            api = playwright.request.new_context(
                base_url="http://127.0.0.1:1420",
                extra_http_headers={"x-flashcards": "1"},
            )

            def request(action: str, **values):
                response = api.post("/api/request", data={"action": action, **values})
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
                return browser, page

            browser, page = window()
            opened = request("study-open", workspace=str(workspace))
            browser.close()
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
            collection = Collection(str(Path(opened["store"]) / "collection.anki2"))
            try:
                for identity in collection.find_cards(""):
                    card = collection.get_card(identity)
                    card.type = card.queue = 2
                    card.ivl = 10
                    card.due = collection.sched.today
                    card.reps = 5
                    card.memory_state = FsrsMemoryState(stability=10, difficulty=5)
                    card.last_review_time = int(time.time()) - 10 * 86400
                    collection.update_card(card)
            finally:
                collection.close()
            browser, page = window()
            try:
                page.get_by_role("button", name="Workspace", exact=True).click()
                page.get_by_role("button", name="Study", exact=True).click()
                study = page.get_by_role("region", name="Study session")
                for undo in (True, False, False):
                    study.get_by_role("button", name="Show answer", exact=False).click()
                    shown = study.locator(".side-editor.front .cm-content").inner_text()
                    study.get_by_role("button", name="Easy", exact=False).click()
                    expect(
                        study.get_by_role("button", name="Show answer", exact=False)
                    ).to_be_visible()
                    if undo:
                        page.keyboard.press("Control+z")
                        expect(
                            study.locator(".side-editor.front .cm-content")
                        ).to_have_text(shown)
                        expect(
                            study.get_by_role("button", name="Show answer", exact=False)
                        ).to_be_visible()
                        expect(
                            study.get_by_role("button", name="Undo", exact=True)
                        ).to_be_disabled()
                with page.expect_response(
                    lambda response: (
                        response.url.endswith("/api/request")
                        and response.request.post_data_json["action"] == "study-reveal"
                    )
                ) as revealed:
                    study.get_by_role("button", name="Show answer", exact=False).click()
                assert revealed.value.ok, revealed.value.text()
                with closing(sqlite3.connect(opened["record"])) as record:
                    before = list(record.iterdump())
                    recall = [
                        list(row)
                        for row in record.execute(
                            "select folder,strftime('%Y-%m',at_ms / 1000,'unixepoch') as month,count(*),avg(grade='again'),avg(reveal_ms) from review where undone_at_ms is null group by folder,month order by folder,month"
                        )
                    ]
                    reviews = record.execute(
                        "select count(*) from review where kind='review' and grade is not null and undone_at_ms is null"
                    ).fetchone()[0]
                assert reviews == 2
                page.get_by_role("button", name="Workspace", exact=True).click()
                page.get_by_role("button", name="Statistics", exact=True).click()
                dialog = page.get_by_role("dialog", name="Statistics")
                dialog_rows(page, dialog, opened["record"])
                catalog = request("analysis-list")
                for item in catalog:
                    expect(dialog).to_contain_text(item["summary"])
                    assert "self-graded" in item["summary"]
                    dialog.get_by_role("button", name=item["title"], exact=True).click()
                    table = dialog.get_by_role("table", name=item["title"], exact=True)
                    expect(table).to_be_visible()
                    result = request(
                        "analysis-run", record=opened["record"], name=item["name"]
                    )
                    if item["name"] == "recall_by_folder":
                        assert result["rows"] == recall
                        assert "recall of the cards" in item["summary"]
                    else:
                        assert sum(row[1] for row in result["rows"]) == reviews
                    rows = table.locator("tbody tr")
                    expect(rows).to_have_count(len(result["rows"]))
                    for index, expected in enumerate(result["rows"]):
                        cells = rows.nth(index).locator("td").all_text_contents()
                        for actual, value in zip(cells, expected, strict=True):
                            if isinstance(value, (float, int)):
                                assert actual == displayed(value), (actual, value)
                            else:
                                assert actual == ("—" if value is None else value)
                    with closing(sqlite3.connect(opened["record"])) as record:
                        assert list(record.iterdump()) == before
                    page.screenshot(path=str(artifacts / f"{item['name']}.png"))
                page.keyboard.press("1")
                with closing(sqlite3.connect(opened["record"])) as record:
                    assert list(record.iterdump()) == before
                page.keyboard.press("Escape")
                expect(dialog).not_to_be_visible()
                expect(study).to_be_visible()
                study.get_by_role("button", name="Easy", exact=False).click()
                expect(
                    study.get_by_role(
                        "heading",
                        name="Congratulations! You have finished this deck for now.",
                    )
                ).to_be_visible()
                with closing(sqlite3.connect(opened["record"])) as record:
                    assert record.execute(
                        "select count(*) from response"
                    ).fetchone() == (4,)
                with added_analysis():
                    page.keyboard.press("Control+k")
                    page.get_by_placeholder("Search decks, cards, and commands").fill(
                        "Statistics"
                    )
                    page.get_by_role("button", name="Statistics", exact=True).click()
                    expect(dialog).to_be_visible()
                    expect(
                        dialog.get_by_role("button", name="Added analysis", exact=True)
                    ).to_be_visible()
                    expect(dialog).to_contain_text(
                        "Count of self-graded presentations, added while the app runs."
                    )
            finally:
                (artifacts / "window.txt").write_text(page.locator("body").inner_text())
                browser.close()
                api.dispose()


if __name__ == "__main__":
    with evidence(
        "study-statistics", Path(__file__).parent / "fixtures/study"
    ) as artifacts:
        main(artifacts)
