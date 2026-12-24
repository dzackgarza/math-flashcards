# /// script
# requires-python = ">=3.12"
# dependencies = ["anki", "playwright", "psutil"]
# ///
"""Study native deck and folder scopes with their visible scheduler counts."""

import os
import re
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

import psutil
from anki.collection import Collection
from evidence import evidence
from playwright.sync_api import (
    Locator,
    Page,
    Playwright,
    Response,
    Route,
    expect,
    sync_playwright,
)


def card(identity: str) -> str:
    return (
        f'::: {{.front card-id="{identity}"}}\nRecall {identity}.\n:::\n\n'
        f'::: {{.back card-id="{identity}"}}\nAnswer {identity}.\n:::\n\n'
    )


def open_workspace(page: Page, workspace: Path) -> None:
    page.goto("http://127.0.0.1:1420")
    page.get_by_role("button", name="Workspace", exact=True).click()
    page.get_by_label("Workspace folder").fill(str(workspace))
    page.get_by_role("button", name="Open workspace", exact=True).click()


def deck_row(page: Page, path: str) -> Locator:
    return page.locator(".tree-row").filter(
        has=page.get_by_label(f"Study counts for {path}", exact=True)
    )


def ready_when_decks_are_read(playwright: Playwright, artifacts: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="flashcards-study-ready-") as directory:
        workspace = Path(directory)
        for number in range(1, 10):
            (workspace / f"Deck {number}.md").write_text(card(f"ready-{number}"))
        browser = playwright.chromium.launch(headless=False)
        page = browser.new_page()
        open_workspace(page, workspace)
        page.get_by_role("dialog", name="Choose a study store").get_by_role(
            "button", name="Start new", exact=True
        ).click()
        expect(page.get_by_role("status", name="Study")).to_have_text(
            "Study cards ready", timeout=30000
        )
        browser.close()
        browser = playwright.chromium.launch(headless=False)
        page = browser.new_page()
        status = page.get_by_role("status", name="Study")
        held: dict[str, list[Route]] = {"sources": [], "checks": []}

        def hold(route: Route) -> None:
            payload = route.request.post_data_json
            action = payload["action"]
            if action in held and payload["workspace"] == str(workspace):
                held[action].append(route)
            else:
                route.continue_()

        def counted(response: Response) -> bool:
            if not response.url.endswith("/api/request"):
                return False
            payload = response.request.post_data_json
            return payload["action"] == "study-counts" and payload["workspace"] == str(
                workspace
            )

        page.route("**/api/request", hold)
        try:
            with page.expect_response(counted):
                open_workspace(page, workspace)
            page.evaluate(
                "() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))"
            )
            expect(status).to_have_text(re.compile("^Preparing study cards"))
            deck_row(page, "Deck 1.md").click(button="right")
            study_item = page.get_by_role("menuitem", name="Study", exact=True)
            expect(study_item).to_be_disabled()
            for route in held.pop("sources"):
                route.continue_()
            expect(status).to_have_text("Study cards ready")
            study_item.click()
            expect(
                page.get_by_role("region", name="Study session").get_by_role(
                    "button", name="Show answer", exact=False
                )
            ).to_be_visible()
            for route in held.pop("checks"):
                route.continue_()
            expect(page.locator(".workspace-progress")).to_have_text(
                "Workspace checks complete", timeout=30000
            )
        finally:
            (artifacts / "ready-window.txt").write_text(
                page.locator("body").inner_text()
            )
            browser.close()


def main(artifacts: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="flashcards-study-scopes-") as directory:
        workspace = Path(directory)
        decks = {
            "Algebra/Groups.md": ["g1", "g2", "g3"],
            "Algebra/Rings.md": ["r1"],
            "Analysis/Real.md": ["a1"],
            "Algebra.md": ["standalone"],
        }
        for path, identities in decks.items():
            target = workspace / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("".join(card(identity) for identity in identities))
        with sync_playwright() as playwright:
            api = playwright.request.new_context(
                base_url="http://127.0.0.1:1420",
                extra_http_headers={"x-flashcards": "1"},
            )

            def request(action: str, **values):
                response = api.post(
                    "/api/request",
                    data={
                        "action": action,
                        "workspace": str(workspace),
                        **values,
                    },
                )
                assert response.ok, response.text()
                return response.json()

            def open_window():
                browser = playwright.chromium.launch(headless=False)
                page = browser.new_page()
                open_workspace(page, workspace)
                expect(page.get_by_role("status", name="Study")).to_have_text(
                    "Study cards ready"
                )
                return browser, page

            browser, page = open_window()
            try:
                opened = request("study-open")
                cached = request("cache-manifest", generation=1)
                assert cached["state"] == "cached", cached
                assert request("cached-manifest", generation=1) == cached
                root = opened["counts"]
                assert root["counts"] == {"new": 6, "learning": 0, "review": 0}, root
                assert {
                    (child["kind"], child["path"]) for child in root["children"]
                } == {
                    ("folder", "Algebra"),
                    ("folder", "Analysis"),
                    ("deck", "Algebra.md"),
                }, root
                assert request("study-counts") == root
                begun = request(
                    "study-begin", scope={"kind": "deck", "path": "Algebra/Groups.md"}
                )
                current = begun["next"]
                for grade in ("again", "easy"):
                    assert current["card_id"] in decks["Algebra/Groups.md"], current
                    current = request(
                        "study-answer",
                        session=begun["session"],
                        presentation=current["presentation"],
                        grade=grade,
                        timing={"reveal_ms": 2000, "grade_ms": 1000, "unfocused_ms": 0},
                    )
                request("study-end", session=begun["session"])
            finally:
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
                review = collection.find_cards("is:review")
                assert len(review) == 1
                collection.sched.set_due_date(review, "0")
            finally:
                collection.close()
            browser, page = open_window()
            try:
                deck_row(page, "Algebra").click()
                deck_row(page, "Analysis").click()
                for path, text in {
                    "workspace": "New: 4 Learn: 1 Due: 1",
                    "Algebra": "New: 2 Learn: 1 Due: 1",
                    "Algebra/Groups.md": "New: 1 Learn: 1 Due: 1",
                    "Algebra/Rings.md": "New: 1 Learn: 0 Due: 0",
                    "Algebra.md": "New: 1 Learn: 0 Due: 0",
                    "Analysis": "New: 1 Learn: 0 Due: 0",
                }.items():
                    expect(
                        page.get_by_label(f"Study counts for {path}", exact=True)
                    ).to_have_text(text)

                def study_scope(kind: str, path: str, expected: set[str]):
                    deck_row(page, path).click(button="right")
                    page.get_by_role("menuitem", name="Study", exact=True).click()
                    study = page.get_by_role("region", name="Study session")
                    seen = set()
                    for _ in expected:
                        show = study.get_by_role(
                            "button", name="Show answer", exact=False
                        )
                        expect(show).to_be_visible()
                        with closing(sqlite3.connect(opened["record"])) as record:
                            identity = record.execute(
                                "select card_id from presentation order by id desc limit 1"
                            ).fetchone()[0]
                        assert identity in expected and identity not in seen, identity
                        seen.add(identity)
                        show.click()
                        study.get_by_role("button", name="Easy", exact=False).click()
                    expect(
                        study.get_by_role(
                            "heading",
                            name="Congratulations! You have finished this deck for now.",
                        )
                    ).to_be_visible()
                    assert seen == expected
                    with closing(sqlite3.connect(opened["record"])) as record:
                        assert record.execute(
                            "select scope_kind,scope_path from session order by id desc limit 1"
                        ).fetchone() == (kind, path)
                    study.get_by_role(
                        "button", name="Return to editor", exact=False
                    ).click()

                study_scope(
                    "folder",
                    "Algebra",
                    {*decks["Algebra/Groups.md"], *decks["Algebra/Rings.md"]},
                )
                expect(
                    page.get_by_label("Study counts for Algebra", exact=True)
                ).to_have_text("New: 0 Learn: 0 Due: 0")
                expect(
                    page.get_by_label("Study counts for workspace", exact=True)
                ).to_have_text("New: 2 Learn: 0 Due: 0")
                expect(
                    page.get_by_label("Study counts for Analysis", exact=True)
                ).to_have_text("New: 1 Learn: 0 Due: 0")
                study_scope("deck", "Algebra.md", {"standalone"})
                expect(
                    page.get_by_label("Study counts for workspace", exact=True)
                ).to_have_text("New: 1 Learn: 0 Due: 0")
                expect(
                    page.get_by_label("Study counts for Analysis", exact=True)
                ).to_have_text("New: 1 Learn: 0 Due: 0")
                page.screenshot(path=str(artifacts / "scoped-counts.png"))
                response = api.post(
                    "/api/request",
                    data={
                        "action": "study-begin",
                        "workspace": str(workspace),
                        "scope": {"kind": "deck", "path": "Missing.md"},
                    },
                )
                assert not response.ok and "UnknownScope" in response.text(), (
                    response.text()
                )
            finally:
                (artifacts / "window.txt").write_text(page.locator("body").inner_text())
                browser.close()
                api.dispose()
            ready_when_decks_are_read(playwright, artifacts)


if __name__ == "__main__":
    with evidence(
        "study-scopes", Path(__file__).parent / "fixtures/study"
    ) as artifacts:
        main(artifacts)
