# /// script
# requires-python = ">=3.12"
# dependencies = ["playwright"]
# ///
"""Exercise the locally packaged Quiver editor and real offline Anki export."""

import json
import re
import sqlite3
import tempfile
import time
import zipfile
from pathlib import Path
from urllib.parse import unquote, urlparse
from xml.etree import ElementTree

from playwright.sync_api import (
    APIResponse,
    Page,
    Request,
    Route,
    expect,
    sync_playwright,
)

NOT_COMPILED = "Diagram not compiled yet. The diagram job compiles it."


class DiagramJobs:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.runs: list[Request] = []
        self.saves: list[Request] = []
        self.open: set[Request] = set()
        self.overlaps = 0
        page.on("request", self.sent)
        page.on("requestfinished", self.ended)
        page.on("requestfailed", self.ended)

    @staticmethod
    def action(request: Request) -> str | None:
        if not request.url.endswith("/api/request") or request.method != "POST":
            return None
        return request.post_data_json["action"]

    @staticmethod
    def span(request: Request) -> tuple[float, float]:
        timing = request.timing
        return timing["startTime"], timing["startTime"] + timing["responseEnd"]

    def sent(self, request: Request) -> None:
        if self.action(request) == "compile-diagrams":
            self.overlaps += len(self.open)
            self.runs.append(request)
            self.open.add(request)

    def ended(self, request: Request) -> None:
        self.open.discard(request)
        if self.action(request) == "save":
            self.saves.append(request)

    def settle(self, count: int) -> None:
        for _ in range(1200):
            if len(self.runs) >= count and not self.open:
                break
            self.page.wait_for_timeout(100)
        self.page.wait_for_timeout(3000)
        assert len(self.runs) == count and not self.open, (count, len(self.runs))

    def of(self, workspace: Path) -> int:
        return sum(
            Path(run.post_data_json["workspace"]).resolve() == workspace.resolve()
            for run in self.runs
        )

    def sequential(self) -> None:
        assert self.overlaps == 0, self.overlaps

    def after_saves(self, first: int) -> None:
        for _ in range(1200):
            if not self.open:
                break
            self.page.wait_for_timeout(100)
        assert not self.open, "A job without a reply has no timing."
        saves = sorted(self.span(save)[1] for save in self.saves)
        for run in self.runs[first:]:
            start = self.span(run)[0]
            earlier = [end for end in saves if end < start]
            assert earlier and start - earlier[-1] >= 1950, (start, saves)


def compile_command(page: Page) -> None:
    page.keyboard.press("Control+K")
    page.locator("[data-action]").filter(
        has_text=re.compile(r"^Compile diagrams$")
    ).click()


def held_compile(page: Page, jobs: DiagramJobs) -> None:
    held: list[Route] = []

    def hold(route: Route) -> None:
        if route.request.post_data_json["action"] == "compile-diagrams" and not held:
            held.append(route)
        else:
            route.continue_()

    page.route("**/api/request", hold)
    count = len(jobs.runs)
    compile_command(page)
    for _ in range(100):
        if held:
            break
        page.wait_for_timeout(100)
    assert held, "Compile diagrams sent no request"
    compile_command(page)
    compile_command(page)
    page.wait_for_timeout(1000)
    assert len(jobs.runs) == count + 1, jobs.runs
    held[0].continue_()
    page.unroute("**/api/request", hold)
    jobs.settle(count + 2)
    jobs.sequential()


def other_workspace(page: Page, jobs: DiagramJobs, other: Path) -> None:
    (other / "Second.md").write_text(
        '::: {.front card-id="second-diagram"}\nAn arrow:\n\n'
        "\\begin{tikzcd}\n\tP \\arrow[r] & Q\n\\end{tikzcd}\n"
        ":::\n\n"
        '::: {.back card-id="second-diagram"}\nAn arrow.\n:::\n'
    )
    page.get_by_role("button", name="Workspace", exact=True).click()
    page.get_by_label("Workspace folder").fill(str(other))
    page.get_by_role("button", name="Open workspace").click()
    chooser = page.get_by_role("dialog", name="Choose a study store")
    chooser.get_by_role("button", name="Start new", exact=True).click()
    page.get_by_text("Second", exact=True).last.click()
    front = page.locator(".side-editor.front")
    expect(front.get_by_text(NOT_COMPILED, exact=True)).to_be_visible(timeout=30000)
    page.wait_for_timeout(3000)
    assert jobs.of(other) == 0, jobs.of(other)
    compile_command(page)
    expect(front.get_by_role("img", name="Rendered commutative diagram")).to_be_visible(
        timeout=120000
    )
    page.wait_for_timeout(3000)
    assert jobs.of(other) == 1, jobs.of(other)
    jobs.sequential()


def late_reply(page: Page, jobs: DiagramJobs, other: Path) -> None:
    """The job ends between the request of an open face and its reply."""
    (other / "Third.md").write_text(
        '::: {.front card-id="late-diagram"}\nAn arrow:\n\n'
        "\\begin{tikzcd}\n\tR \\arrow[r] & T\n\\end{tikzcd}\n"
        ":::\n\n"
        '::: {.back card-id="late-diagram"}\nAn arrow.\n:::\n'
    )
    page.get_by_role("button", name="Workspace", exact=True).click()
    page.get_by_label("Workspace folder").fill(str(other))
    page.get_by_role("button", name="Open workspace").click()
    chooser = page.get_by_role("dialog", name="Choose a study store")
    chooser.get_by_role("button", name="Start new", exact=True).click()
    held: list[tuple[Route, APIResponse]] = []

    def hold(route: Route) -> None:
        shown = route.request.post_data_json["action"] == "render-diagram"
        if shown and len(held) < 2:
            held.append((route, route.fetch()))
        else:
            route.continue_()

    page.route("**/api/request", hold)
    page.get_by_text("Third", exact=True).last.click()
    for _ in range(300):
        if len(held) == 2:
            break
        page.wait_for_timeout(100)
    assert len(held) == 2, "StrictMode runs the request of an open face two times"
    assert all(reply.json()["svg"] is None for _, reply in held), held
    count = len(jobs.runs)
    compile_command(page)
    jobs.settle(count + 1)
    for route, reply in held:
        route.fulfill(response=reply)
    expect(
        page.locator(".side-editor.front").get_by_role(
            "img", name="Rendered commutative diagram"
        )
    ).to_be_visible(timeout=15000)
    page.unroute("**/api/request", hold)


def pair_deck(before: str, between: str, after: str) -> str:
    first = "\\begin{tikzcd}\nA \\arrow[r] & B\n\\end{tikzcd}"
    second = "\\begin{tikzcd}\nC \\arrow[r] & D\n\\end{tikzcd}"
    face = "\n\n".join([before, first, between, second, after])
    return (
        '---\ntitle: "Pair"\n---\n\n'
        f'::: {{.front card-id="pair"}}\n{face}\n:::\n\n'
        '::: {.back card-id="pair"}\nUnfinished:\n\n'
        "\\begin{tikzcd}\nE \\arrow[r] & F\n:::\n"
    )


def awaited(deck: Path, expected: str) -> None:
    deadline = time.monotonic() + 30
    while deck.read_text() != expected and time.monotonic() < deadline:
        time.sleep(0.1)
    assert deck.read_text() == expected, deck.read_text()


def authored_faces(page: Page, root: Path) -> None:
    deck = root / "Pair.md"
    deck.write_text(pair_deck("Before.", "Between.", "After."))
    front = page.locator(".side-editor.front")
    back = page.locator(".side-editor.back")

    def open_deck() -> None:
        page.get_by_role("button", name="Workspace", exact=True).click()
        page.get_by_label("Workspace folder").fill(str(root))
        page.get_by_role("button", name="Open workspace").click()

    open_deck()
    chooser = page.get_by_role("dialog", name="Choose a study store")
    chooser.get_by_role("button", name="Start new", exact=True).click()
    page.get_by_text("Pair", exact=True).last.click()
    edits = front.get_by_role("button", name="Edit in Quiver")
    expect(edits).to_have_count(2)
    expect(back).to_contain_text("\\begin{tikzcd}")
    expect(back.get_by_role("button", name="Edit in Quiver")).to_have_count(0)
    for text in ("Before.", "Between.", "After."):
        front.get_by_text(text, exact=True).click()
        page.keyboard.press("End")
        page.keyboard.type(" Typed.")
    typed = pair_deck("Before. Typed.", "Between. Typed.", "After. Typed.")
    awaited(deck, typed)

    page.reload()
    open_deck()
    page.get_by_text("Pair", exact=True).last.click()
    expect(edits).to_have_count(2)
    front.get_by_role("button", name="Edit source").click()
    face = typed.split('card-id="pair"}\n', 1)[1].split("\n:::", 1)[0]
    expect(front.locator(".cm-line")).to_have_text(face.split("\n"))
    front.get_by_role("button", name="Visual view").click()
    assert deck.read_text() == typed

    edits.last.click()
    frame = page.frame_locator('iframe[title="Quiver diagram editor"]')
    expect(frame.locator(".vertex")).to_have_count(2, timeout=30000)
    apply = page.get_by_role("button", name="Use diagram")
    expect(apply).to_be_enabled(timeout=30000)
    elsewhere = pair_deck("Before. Typed.", "Saved elsewhere.", "After. Typed.")
    deck.write_text(elsewhere)
    expect(front.locator(".cm-content")).to_contain_text(
        "Saved elsewhere.", timeout=30000
    )
    apply.click()
    expect(
        page.get_by_text(
            "The card changed while Quiver was open. Reopen its current diagram."
        )
    ).to_be_visible()
    expect(edits).to_have_count(2)
    page.wait_for_timeout(1000)
    assert deck.read_text() == elsewhere


def main() -> None:
    desktop = Path(__file__).resolve().parents[1]
    artifacts = desktop / "test-artifacts"
    artifacts.mkdir(exist_ok=True)
    legacy = (desktop / "tests/fixtures/quiver-limit-url.txt").read_text().strip()
    with tempfile.TemporaryDirectory(prefix="flashcards-quiver-") as directory:
        root = Path(directory)
        deck = root / "Diagrams.md"
        deck.write_text(
            '---\ntitle: "Diagrams"\n---\n\n'
            '::: {.front card-id="limits"}\nWhat is a limit?\n:::\n\n'
            '::: {.back card-id="limits"}\nRemember: '
            + legacy
            + "\n\n~~~tex\n\\begin{tikzcd}\n\\undefinedLiteralExample\n"
            + "\\end{tikzcd}\n~~~\n:::\n"
        )
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            errors: list[str] = []
            outside: list[str] = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            jobs = DiagramJobs(page)
            page.on(
                "request",
                lambda request: (
                    outside.append(request.url)
                    if urlparse(request.url).scheme in ("http", "https")
                    and urlparse(request.url).hostname not in ("127.0.0.1", "localhost")
                    else None
                ),
            )
            try:
                page.goto("http://127.0.0.1:1420")
                page.get_by_role("button", name="Workspace", exact=True).click()
                page.get_by_label("Workspace folder").fill(str(root))
                page.get_by_role("button", name="Open workspace").click()
                page.get_by_text("Diagrams", exact=True).last.click()
                back = page.locator(".side-editor.back")
                expect(back.get_by_text(NOT_COMPILED, exact=True)).to_be_visible(
                    timeout=30000
                )
                jobs.settle(1)
                held_compile(page, jobs)

                back = page.locator(".side-editor.back")
                edit = back.get_by_role("button", name="Edit in Quiver")
                expect(edit).to_be_visible(timeout=30000)
                preview = back.get_by_role("img", name="Rendered commutative diagram")
                expect(preview).to_be_visible(timeout=120000)
                page.wait_for_function(
                    """() => {
                      const img = document.querySelector(
                        '.side-editor.back img[alt="Rendered commutative diagram"]');
                      return img?.complete && img.naturalWidth > 200 && img.naturalHeight > 100;
                    }""",
                    timeout=120000,
                )
                src = preview.get_attribute("src")
                assert src is not None and src.startswith(
                    "data:image/svg+xml;charset=utf-8,"
                )
                svg = unquote(src.split(",", 1)[1])
                document = ElementTree.fromstring(svg)
                assert document.tag == "{http://www.w3.org/2000/svg}svg"
                assert len(document.findall(".//{http://www.w3.org/2000/svg}path")) > 50
                assert (
                    back.locator('iframe[title="Rendered commutative diagram"]').count()
                    == 0
                )
                assert "q.uiver.app" in deck.read_text()
                page.screenshot(path=str(artifacts / "quiver-card-preview.png"))
                back.get_by_role("button", name="View larger").click()
                enlarged = page.get_by_role("dialog", name="Commutative diagram")
                expect(enlarged).to_be_visible()
                bigger = enlarged.get_by_role(
                    "img", name="Rendered commutative diagram"
                )
                expect(bigger).to_be_visible(timeout=30000)
                assert bigger.get_attribute("src") == src
                page.screenshot(
                    path=str(artifacts / "quiver-card-enlarged.png"),
                    animations="disabled",
                )
                page.keyboard.press("Escape")
                expect(enlarged).not_to_be_visible()
                assert all(
                    "q.uiver.app" not in text
                    for text in back.locator(".cm-content").all_inner_texts()
                )
                back.get_by_role("button", name="Edit source").click()
                expect(back.locator(".cm-content")).to_contain_text("q.uiver.app")
                back.get_by_role("button", name="Visual view").click()
                back.get_by_text("Remember:").click(position={"x": 4, "y": 8})
                page.keyboard.press("Home")
                page.keyboard.type("Categorical limits. ")
                expect(back.locator(".cm-content")).to_contain_text(
                    "Categorical limits. Remember:"
                )
                edit.click()
                frame = page.frame_locator('iframe[title="Quiver diagram editor"]')
                expect(frame.locator(".vertex")).to_have_count(15, timeout=30000)
                page.screenshot(path=str(artifacts / "quiver-diagram-editor.png"))
                apply = page.get_by_role("button", name="Use diagram")
                expect(apply).to_be_enabled(timeout=30000)
                apply.click()

                deadline = time.monotonic() + 75
                while time.monotonic() < deadline:
                    saved = deck.read_text()
                    if r"\begin{tikzcd}" in saved and "q.uiver.app" not in saved:
                        break
                    time.sleep(0.1)
                else:
                    raise AssertionError("The Quiver import was not saved in the deck.")
                assert r"\arrow[" in saved and "nfold" in saved
                assert "Categorical limits. Remember:" in saved
                assert saved.count(r"\begin{tikzcd}") == 2
                authored = re.search(r"\\begin\{tikzcd\}[\s\S]*?\\end\{tikzcd\}", saved)
                assert authored is not None
                compiled = page.request.post(
                    "http://127.0.0.1:1420/api/request",
                    headers={"x-flashcards": "1", "content-type": "application/json"},
                    data=json.dumps(
                        {
                            "action": "compile-diagrams",
                            "workspace": str(root),
                            "shown": [],
                        }
                    ),
                    timeout=120000,
                )
                assert compiled.ok, compiled.text()
                response = compiled.json()
                assert response["failures"] == [], response["failures"]
                svgs = [
                    diagram["svg"]
                    for diagram in response["diagrams"]
                    if diagram["path"] == "Diagrams.md"
                    and diagram["source"].strip() == authored.group().strip()
                ]
                assert len(svgs) == 1, (
                    authored.group(),
                    [diagram["source"] for diagram in response["diagrams"]],
                )
                now = back.get_by_role("img", name="Rendered commutative diagram")
                expect(now).to_be_visible(timeout=120000)
                page.wait_for_function(
                    """svg => [...document.querySelectorAll(
                        '.side-editor.back img[alt="Rendered commutative diagram"]'
                    )].some(image => decodeURIComponent(
                        image.src.split(",", 2)[1]) === svg)""",
                    arg=svgs[0],
                    timeout=120000,
                )
                expect(back.get_by_role("button", name="Edit in Quiver")).to_have_count(
                    1
                )

                edit = back.get_by_role("button", name="Edit in Quiver")
                edit.click()
                expect(frame.locator(".vertex")).to_have_count(15, timeout=30000)
                expect(page.get_by_role("button", name="Use diagram")).to_be_enabled()
                page.get_by_role("button", name="Cancel", exact=True).click()
                assert deck.read_text() == saved

                page.locator(".side-editor.front").get_by_role(
                    "button", name="New diagram"
                ).click()
                expect(apply).to_be_enabled(timeout=30000)
                expect(frame.locator(".vertex")).to_have_count(0)
                frame.locator("body").click(position={"x": 330, "y": 300})
                frame.locator(".focus-point").click(force=True)
                expect(frame.locator(".vertex")).to_have_count(1)
                apply.click()
                deadline = time.monotonic() + 75
                while time.monotonic() < deadline:
                    saved = deck.read_text()
                    if saved.count(r"\begin{tikzcd}") == 3:
                        break
                    time.sleep(0.1)
                else:
                    raise AssertionError("The new Quiver diagram was not saved.")

                def backend(payload: dict[str, object]) -> dict[str, object]:
                    response = page.request.post(
                        "http://127.0.0.1:1420/api/request",
                        headers={
                            "x-flashcards": "1",
                            "content-type": "application/json",
                        },
                        data=json.dumps(payload),
                        timeout=120000,
                    )
                    assert response.ok, response.text()
                    return response.json()

                assets = backend({"action": "assets"})["identity"]
                exported = backend(
                    {
                        "action": "generate",
                        "workspace": str(root),
                        "path": "Diagrams.md",
                        "assets": assets,
                    }
                )
                assert exported["status"] == "Up to date"
                with zipfile.ZipFile(exported["package"]) as archive:
                    collection = archive.read("collection.anki2")
                sqlite = root / "collection-verify.sqlite3"
                sqlite.write_bytes(collection)
                with sqlite3.connect(sqlite) as database:
                    fields = [
                        record[0]
                        for record in database.execute("SELECT flds FROM notes")
                    ]
                assert len(fields) == 1 and fields[0].count("<svg") == 2
                assert "undefinedLiteralExample" in fields[0]
                assert "q.uiver.app" not in fields[0]
                jobs.after_saves(3)
                with tempfile.TemporaryDirectory(
                    prefix="flashcards-quiver-other-"
                ) as other:
                    other_workspace(page, jobs, Path(other))
                with tempfile.TemporaryDirectory(
                    prefix="flashcards-quiver-late-"
                ) as late:
                    late_reply(page, jobs, Path(late))
                with tempfile.TemporaryDirectory(
                    prefix="flashcards-quiver-pair-"
                ) as pair:
                    authored_faces(page, Path(pair))
                assert not outside, outside
                assert not errors, errors
            finally:
                browser.close()
    print(
        "Quiver legacy import, editing, graphical creation, save, offline Anki SVG: passed."
    )


if __name__ == "__main__":
    main()
