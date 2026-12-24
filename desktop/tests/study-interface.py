# /// script
# requires-python = ">=3.12"
# dependencies = ["anki", "playwright", "psutil"]
# ///
"""Assert the Interface section of spec.md against the Study screen in the real window."""

import base64
import hashlib
import os
import re
import sqlite3
import struct
import tempfile
import time
import zlib
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

import psutil
from anki.collection import Collection
from evidence import evidence
from image_server import WIDTH, image_server
from playwright.sync_api import (
    APIRequestContext,
    APIResponse,
    Browser,
    FloatRect,
    Locator,
    Page,
    Playwright,
    Response,
    Route,
    expect,
    sync_playwright,
)

GRADES = ("Again", "Hard", "Good", "Easy")
QUEUES = {"new": 0, "learning": 1, "relearning": 1, "review": 2}
COUNT_COLOURS = ("rgb(59, 130, 246)", "rgb(220, 38, 38)", "rgb(22, 163, 74)")
NEXT_ACTIONS = ("study-begin", "study-answer", "study-undo", "study-next")
DECKS = {
    "Course/Review.md": ["rev"],
    "Course/Learning.md": ["lrn"],
    "Course/New.md": ["new1", "new2"],
    "Faces.md": ["f1", "f2", "f3"],
    "Other.md": ["o1"],
    "Edit.md": ["e1", "e2", "e3"],
    "Done.md": ["done"],
    "Undo.md": ["u1", "u2", "u3", "u4"],
    "Leech.md": ["leech"],
    "Later.md": ["later1", "later2"],
    "Limits.md": ["limnew", "limrev"],
    "Empty.md": [],
    "Tree/A.md": ["ta"],
    "Tree/B.md": ["tb"],
}
SCHEME_COLOURS = {
    "light": ("rgb(59, 130, 246)", "rgb(220, 38, 38)", "rgb(22, 163, 74)"),
    "dark": ("rgb(147, 197, 253)", "rgb(248, 113, 113)", "rgb(34, 197, 94)"),
}
FINISHED = "Congratulations! You have finished this deck for now."
REVIEW_LIMIT = (
    "Today's review limit has been reached, but there are still cards waiting to be "
    "reviewed. For optimum memory, consider increasing the daily limit in the options."
)
NEW_LIMIT = (
    "There are more new cards available, but the daily limit has been reached. You can "
    "increase the limit in the options, but please bear in mind that the more new cards "
    "you introduce, the higher your short-term review workload will become."
)
LONG_LINES = 60
TALL_IMAGES = 3
TALL_WIDTH = 300
DIAGRAM = '\\begin{tikzcd}\nA \\arrow[r, "f"] & B\n\\end{tikzcd}'
IMAGES = (
    "![gone](gone.png)\n\n![undecodable](undecodable.png)\n\n"
    "![odd](figure.xyz)\n\n![malformed](bad%zz.png)"
)
COUNT_PROBE = """(element) => {
  const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
  const numbers = [];
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    if (!/^\\s*\\d+\\s*$/.test(node.data)) continue;
    let underlined = false;
    for (let at = node.parentElement; at && element.contains(at); at = at.parentElement)
      if (getComputedStyle(at).textDecorationLine.includes("underline")) underlined = true;
    numbers.push({text: node.data.trim(), color: getComputedStyle(node.parentElement).color, underlined});
  }
  return numbers;
}"""
CARD_AREA_PROBE = """(rule) => {
  let area = rule.parentElement;
  while (area && !(["auto", "scroll"].includes(getComputedStyle(area).overflowY) && area.scrollHeight > area.clientHeight))
    area = area.parentElement;
  return {rule: rule.getBoundingClientRect().top, area: area ? area.getBoundingClientRect().top : null};
}"""
STYLE_PROBE = """(button) => {
  const style = getComputedStyle(button);
  return [style.backgroundColor, style.color, style.borderColor, style.borderWidth, style.fontWeight, style.fontSize, style.height].join(" | ");
}"""


def card_markdown(identity: str, front: str, back: str) -> str:
    return (
        f'::: {{.front card-id="{identity}"}}\n{front}\n:::\n\n'
        f'::: {{.back card-id="{identity}"}}\n{back}\n:::\n\n'
    )


def box(locator: Locator) -> FloatRect:
    rectangle = locator.bounding_box()
    assert rectangle is not None, locator
    return rectangle


def poll(
    read: Callable[[], dict[str, float | None]],
    holds: Callable[[dict[str, float | None]], bool],
) -> dict[str, float | None]:
    deadline = time.monotonic() + 3
    observed = read()
    while not holds(observed) and time.monotonic() < deadline:
        time.sleep(0.05)
        observed = read()
    return observed


def study_hosts() -> list[psutil.Process]:
    return [
        process
        for process in psutil.process_iter(["cmdline"])
        if process.info["cmdline"] is not None
        and "study-host" in process.info["cmdline"]
        and process.environ().get("XDG_DATA_HOME") == os.environ["XDG_DATA_HOME"]
    ]


def stop_host() -> None:
    hosts = study_hosts()
    assert len(hosts) == 1, hosts
    hosts[0].kill()
    hosts[0].wait(timeout=10)


def open_workspace(playwright: Playwright, workspace: Path) -> tuple[Browser, Page]:
    browser = playwright.chromium.launch(headless=False)
    page = browser.new_page(
        viewport={"width": 1280, "height": 720},
        color_scheme="light",
        ignore_https_errors=True,
    )
    page.clock.install()
    page.goto("http://127.0.0.1:1420")
    page.get_by_role("button", name="Workspace", exact=True).click()
    page.get_by_label("Workspace folder").fill(str(workspace))
    page.get_by_role("button", name="Open workspace", exact=True).click()
    expect(page.get_by_role("status", name="Study")).to_have_text(
        "Study cards ready", timeout=30000
    )
    return browser, page


class Window:
    def __init__(self, playwright: Playwright, workspace: Path, record: str) -> None:
        self.workspace = workspace
        self.record = record
        self.responses: list[Response] = []
        self.browser, self.page = open_workspace(playwright, workspace)
        self.page.on("response", self.observe)
        self.study = self.page.get_by_role("region", name="Study session")

    def observe(self, response: Response) -> None:
        if response.url.endswith("/api/request"):
            self.responses.append(response)

    def actions(self, action: str) -> list[Response]:
        return [
            response
            for response in self.responses
            if response.request.post_data_json["action"] == action
        ]

    def latest(self):
        for response in reversed(self.responses):
            action = response.request.post_data_json["action"]
            if action in NEXT_ACTIONS and response.ok:
                body = response.json()
                return body["next"] if action == "study-begin" else body
        raise AssertionError("The window received no study card")

    def session(self) -> int:
        return self.actions("study-begin")[-1].json()["session"]

    def button(self, name: str) -> Locator:
        return self.study.get_by_role(
            "button", name=re.compile(rf"^{name}\b", re.IGNORECASE)
        )

    def begin(self, row: str) -> None:
        self.page.locator(".tree-row").filter(
            has=self.page.get_by_label(f"Study counts for {row}", exact=True)
        ).click(button="right")
        with self.page.expect_response(
            lambda response: (
                response.url.endswith("/api/request")
                and response.request.post_data_json["action"] == "study-begin"
            )
        ) as begun:
            self.page.get_by_role("menuitem", name="Study", exact=True).click()
        assert begun.value.ok, begun.value.text()
        if begun.value.json()["next"]["state"] == "Card":
            expect(self.button("Show Answer")).to_be_focused()
        else:
            expect(self.study.get_by_role("heading", level=3)).to_be_visible()

    def grade_by(self, press: Callable[[], None], grade: str) -> None:
        before = len(self.actions("study-answer"))
        with self.page.expect_response(
            lambda response: (
                response.url.endswith("/api/request")
                and response.request.post_data_json["action"] == "study-answer"
            ),
            timeout=5000,
        ) as answered:
            press()
        assert answered.value.ok, answered.value.text()
        sent = [
            response.request.post_data_json["grade"]
            for response in self.actions("study-answer")[before:]
        ]
        assert sent == [grade], sent

    def blur(self) -> None:
        self.page.evaluate("document.activeElement.blur()")
        assert self.page.evaluate("document.activeElement === document.body")

    def screenshot(self, artifacts: Path, name: str) -> None:
        self.page.screenshot(path=str(artifacts / f"{name}.png"))


def key_caps_before_reveal(window: Window) -> None:
    for name, key in (
        ("Show Answer", "Space"),
        ("Undo", "Ctrl Z"),
        ("Edit", "E"),
        ("Return to editor", "Esc"),
    ):
        button = window.button(name)
        expect(button).to_have_text(f"{name} {key}")
        expect(button.locator("kbd")).to_have_text([key])
    no_other_key_caps(window, ("Show Answer", "Undo", "Edit", "Return to editor"))


def no_other_key_caps(window: Window, named: tuple[str, ...]) -> None:
    for button in window.study.get_by_role("button").all():
        if not re.match(rf"^({'|'.join(named)})\b", button.inner_text()):
            expect(button.locator("kbd")).to_have_count(0)


def front(window: Window) -> None:
    shown = window.latest()
    assert shown["state"] == "Card", shown
    expect(window.study).to_contain_text(f"Recall {shown['card_id']}.")
    expect(window.button("Show Answer")).to_be_focused()
    with closing(sqlite3.connect(window.record)) as record:
        identity, kind = record.execute(
            "select card_id, kind from presentation order by id desc limit 1"
        ).fetchone()
    assert identity == shown["card_id"], (identity, shown)
    counts = window.study.get_by_text(re.compile(r"^\d+ \+ \d+ \+ \d+$"))
    remaining = (
        shown["counts"]["new"],
        shown["counts"]["learning"],
        shown["counts"]["review"],
    )
    expect(counts).to_have_text(" + ".join(str(count) for count in remaining))
    counts_box = box(counts)
    show_box = box(window.button("Show Answer"))
    assert counts_box["y"] + counts_box["height"] <= show_box["y"] + 1, (
        counts_box,
        show_box,
    )
    centre = counts_box["x"] + counts_box["width"] / 2
    assert show_box["x"] <= centre <= show_box["x"] + show_box["width"], (
        counts_box,
        show_box,
    )
    dimmed = window.page.evaluate(
        "getComputedStyle(document.documentElement).getPropertyValue('--mantine-color-dimmed').trim()"
    )
    assert re.fullmatch(r"#[0-9a-f]{6}", dimmed), dimmed
    zero = "rgb({}, {}, {})".format(
        *(int(dimmed[index : index + 2], 16) for index in (1, 3, 5))
    )
    numbers = counts.evaluate(COUNT_PROBE)
    assert numbers == [
        {
            "text": str(count),
            "color": COUNT_COLOURS[index] if count else zero,
            "underlined": index == QUEUES[kind],
        }
        for index, count in enumerate(remaining)
    ], (kind, numbers)
    edit_box = box(window.button("Edit"))
    study_box = box(window.study)
    assert edit_box["y"] < show_box["y"] + show_box["height"] and (
        edit_box["y"] + edit_box["height"] > counts_box["y"]
    ), (edit_box, counts_box, show_box)
    assert edit_box["x"] + edit_box["width"] <= show_box["x"], (edit_box, show_box)
    assert edit_box["x"] - study_box["x"] < study_box["width"] / 4, (
        edit_box,
        study_box,
    )


def revealed(window: Window) -> None:
    shown = window.latest()
    expect(window.study).to_contain_text(f"Answer {shown['card_id']}.")
    expect(window.study.get_by_text(re.compile(r"^\d+ \+ \d+ \+ \d+$"))).to_have_count(
        0
    )
    expect(window.button("Good")).to_be_focused()
    widths = []
    styles = []
    for index, name in enumerate(GRADES, 1):
        button = window.button(name)
        expect(button).to_have_text(f"{name} {index}")
        expect(button.locator("kbd")).to_have_text([str(index)])
        button_box = box(button)
        widths.append(round(button_box["width"], 1))
        styles.append(button.evaluate(STYLE_PROBE))
        label = shown["labels"][name.lower()]
        above = [
            box(candidate)
            for candidate in window.study.get_by_text(label, exact=True).all()
            if candidate.is_visible()
        ]
        assert any(
            text["y"] + text["height"] <= button_box["y"] + 1
            and button_box["x"]
            <= text["x"] + text["width"] / 2
            <= button_box["x"] + button_box["width"]
            for text in above
        ), (name, label, button_box, above)
    assert len(set(widths)) == 1, widths
    assert len(set(styles)) == 1, styles
    no_other_key_caps(window, (*GRADES, "Undo", "Edit", "Return to editor"))


def bottom_bar_and_keys(window: Window, artifacts: Path) -> None:
    window.begin("Course")
    assert window.latest()["counts"] == {"new": 2, "learning": 1, "review": 1}
    key_caps_before_reveal(window)
    front(window)
    window.screenshot(artifacts, "front")
    for key in ("1", "2", "3", "4"):
        window.page.keyboard.press(key)
    window.page.keyboard.press("Space")
    revealed(window)
    assert window.actions("study-answer") == []
    window.screenshot(artifacts, "revealed")
    window.grade_by(lambda: window.page.keyboard.press("Enter"), "good")

    front(window)
    window.blur()
    window.page.keyboard.press("Space")
    expect(window.study).to_contain_text(f"Answer {window.latest()['card_id']}.")
    window.blur()
    window.grade_by(lambda: window.page.keyboard.press("Space"), "good")

    front(window)
    window.page.keyboard.press("Space")
    revealed(window)
    window.grade_by(lambda: window.page.keyboard.press("Space"), "good")

    front(window)
    with window.page.expect_response(
        lambda response: (
            response.url.endswith("/api/request")
            and response.request.post_data_json["action"] == "study-undo"
        ),
        timeout=5000,
    ) as undone:
        window.page.keyboard.press("u")
    assert undone.value.ok, undone.value.text()
    front(window)

    window.page.keyboard.press("e")
    returning = window.page.get_by_role("button", name="Return to Study", exact=True)
    expect(returning).to_be_visible()
    returning.click()
    front(window)

    window.page.keyboard.press("o")
    settings = window.page.get_by_role("dialog", name="Study settings")
    expect(settings).to_be_visible()
    window.page.keyboard.press("Escape")
    expect(settings).not_to_be_visible()
    window.button("Return to editor").click()
    expect(window.study).not_to_be_visible()


def png(width: int = 1, height: int = 1) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data))
        )

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress((b"\x00" + bytes(4 * width)) * height))
        + chunk(b"IEND", b"")
    )


PNG = png()
STYLE_TOKENS = """() => {
  const probe = document.createElement("span");
  probe.style.fontSize = "var(--mantine-font-size-sm)";
  probe.style.color = "var(--mantine-color-dimmed)";
  document.body.append(probe);
  const style = getComputedStyle(probe);
  const tokens = [style.fontSize, style.color];
  probe.remove();
  return tokens;
}"""
TEXT_STYLE = (
    "element => [getComputedStyle(element).fontSize, getComputedStyle(element).color]"
)


class Held:
    def __init__(self, page: Page, action: str, passes: int = 0) -> None:
        self.page = page
        self.action = action
        self.passes = passes
        self.routes: list[Route] = []
        page.route("**/api/request", self.handle)

    def handle(self, route: Route) -> None:
        if route.request.post_data_json["action"] != self.action:
            route.continue_()
        elif self.passes:
            self.passes -= 1
            route.continue_()
        else:
            self.routes.append(route)

    def wait(self) -> None:
        deadline = time.monotonic() + 10
        while not self.routes and time.monotonic() < deadline:
            self.page.wait_for_timeout(50)
        assert self.routes, f"The window sent no {self.action}"

    def release(self) -> None:
        for route in self.routes:
            route.continue_()
        self.page.unroute("**/api/request", self.handle)


class UnreadSyncs:
    def __init__(self, page: Page, workspace: Path) -> None:
        self.page = page
        self.workspace = str(workspace)
        self.held: list[tuple[Route, APIResponse]] = []
        page.route("**/api/request", self.handle)

    def handle(self, route: Route) -> None:
        sent = route.request.post_data_json
        if sent["action"] == "study-sync" and sent["workspace"] == self.workspace:
            self.held.append((route, route.fetch()))
        else:
            route.continue_()

    def wait(self, count: int) -> None:
        deadline = time.monotonic() + 10
        while len(self.held) < count and time.monotonic() < deadline:
            self.page.wait_for_timeout(50)
        assert len(self.held) == count, len(self.held)

    def deliver(self) -> None:
        route, response = self.held.pop(0)
        route.fulfill(response=response)

    def end(self) -> None:
        self.page.unroute("**/api/request", self.handle)


def ended(window: Window, session: int) -> list[tuple[str]]:
    with closing(sqlite3.connect(window.record)) as record:
        return record.execute(
            "select cause from session_end where session=?", (session,)
        ).fetchall()


def returning(window: Window) -> Locator:
    return window.page.get_by_role("button", name="Return to Study", exact=True)


def tree_row(window: Window, path: str) -> Locator:
    return window.page.locator(".tree-row").filter(
        has=window.page.get_by_label(f"Study counts for {path}", exact=True)
    )


def top_bar_and_card_area(window: Window, artifacts: Path) -> None:
    window.begin("Faces.md")
    heading = window.study.get_by_role("heading", name="Study", exact=True)
    heading_box = box(heading)
    placed = [
        box(window.button(name))
        for name in ("Study settings", "Undo", "Return to editor")
    ]
    assert heading_box["x"] < placed[0]["x"] < placed[1]["x"] < placed[2]["x"], (
        heading_box,
        placed,
    )
    middle = heading_box["y"] + heading_box["height"] / 2
    assert all(
        rectangle["y"] < middle < rectangle["y"] + rectangle["height"]
        for rectangle in placed
    ), (heading_box, placed)
    path = window.study.get_by_text("Faces.md", exact=True)
    expect(path).to_be_visible()
    assert path.evaluate(TEXT_STYLE) == window.page.evaluate(STYLE_TOKENS)
    front_face = window.study.locator(".side-editor.front")
    assert box(path)["y"] + box(path)["height"] <= box(front_face)["y"] + 1
    assert box(front_face)["height"] < 160, box(front_face)
    show = window.button("Show Answer")
    assert box(front_face)["y"] + box(front_face)["height"] < box(show)["y"]
    expect(window.study).not_to_contain_text(re.compile(r"\d+:\d\d"))
    window.page.keyboard.press("Space")
    back_face = window.study.locator(".side-editor.back")
    expect(back_face).to_be_visible()
    rule = box(window.study.get_by_role("separator"))
    assert (
        box(front_face)["y"] + box(front_face)["height"]
        <= rule["y"]
        <= rule["y"] + rule["height"]
        <= box(back_face)["y"]
    ), (box(front_face), rule, box(back_face))
    assert box(back_face)["height"] < 160, box(back_face)
    window.screenshot(artifacts, "faces")
    window.button("Return to editor").click()
    expect(window.study).not_to_be_visible()


def loading_diagram(window: Window, artifacts: Path) -> None:
    (window.workspace / "Diagram.md").write_text(
        card_markdown("diagram", f"Name the map.\n\n{DIAGRAM}", "The map f.")
    )
    expect(tree_row(window, "Diagram.md")).to_be_visible(timeout=10000)
    expect(window.page.get_by_role("status", name="Study")).to_have_text(
        "Study cards ready", timeout=30000
    )
    held = Held(window.page, "render-diagram")
    window.begin("Diagram.md")
    held.wait()
    expect(window.study.get_by_text("Loading diagram…", exact=True)).to_be_visible()
    window.screenshot(artifacts, "loading-diagram")
    with window.page.expect_response(
        lambda response: (
            response.url.endswith("/api/request")
            and response.request.post_data_json["action"] == "render-diagram"
        ),
        timeout=0,
    ):
        held.release()
    expect(window.study.get_by_text("Loading diagram…", exact=True)).to_have_count(0)
    window.button("Return to editor").click()
    expect(window.study).not_to_be_visible()


def diagram_states(window: Window, artifacts: Path) -> None:
    damaged = base64.b64encode(b"not a diagram").decode()
    (window.workspace / "States.md").write_text(
        card_markdown(
            "states",
            f"Two maps.\n\n{DIAGRAM}\n\n<https://q.uiver.app/?q={damaged}>",
            "The map f.",
        )
    )
    expect(tree_row(window, "States.md")).to_be_visible(timeout=10000)
    expect(study_status(window)).to_have_text("Study cards ready", timeout=30000)
    run_command(window, "Compile diagrams")
    expect(diagram_status(window)).to_have_text("Diagrams compiled", timeout=60000)

    def shown(region: Locator) -> None:
        picture = region.get_by_role("img", name="Rendered commutative diagram")
        expect(picture).to_have_count(1)
        expect(picture).to_be_visible()
        expect(region.get_by_role("alert")).to_have_text(re.compile("Error"))
        larger = region.get_by_role("button", name="View larger", exact=True)
        larger.click()
        dialog = window.page.get_by_role("dialog", name="Commutative diagram")
        expect(
            dialog.get_by_role("img", name="Rendered commutative diagram")
        ).to_be_visible()
        window.page.keyboard.press("Escape")
        expect(dialog).to_have_count(0)
        expect(larger).to_be_focused()
        expect(region.get_by_text("Two maps.", exact=True)).to_be_visible()

    window.begin("States.md")
    shown(window.study)
    window.screenshot(artifacts, "diagram-states-study")
    window.button("Return to editor").click()
    expect(window.study).to_have_count(0)
    window.page.locator(".tree-label").get_by_text("States", exact=True).click()
    window.page.locator(".card-row-label").first.click()
    shown(window.page.locator(".side-editor.front"))
    window.screenshot(artifacts, "diagram-states-editor")


def image_forms(window: Window, artifacts: Path) -> None:
    forms = {
        "inline": "![inline](form-1.png)",
        "angle": "![angle](<form 2.png>)",
        "full": "![full][Full  Label]",
        "Collapsed": "![Collapsed][]",
        "Shorthand": "![Shorthand]",
        "A * B": "![A \\* B]",
        "C & D": "![C &amp; D]",
    }
    files = ["form-1.png", "form 2.png", *(f"form-{n}.png" for n in range(3, 8))]
    widths = range(11, 11 + len(files))
    for name, width in zip(files, widths, strict=True):
        (window.workspace / name).write_bytes(png(width, 5))
    definitions = (
        "[full label]: form-3.png\n[collapsed]: form-4.png\n"
        "[shorthand]: form-5.png\n[A \\* B]: form-6.png\n[C &amp; D]: form-7.png"
    )
    deck = window.workspace / "Forms.md"
    deck.write_text(
        card_markdown(
            "forms",
            "\n\n".join(forms.values()),
            f"Forms answer.\n\n{definitions}",
        )
    )
    expect(tree_row(window, "Forms.md")).to_be_visible(timeout=10000)
    expect(study_status(window)).to_have_text("Study cards ready", timeout=30000)

    def shown(region: Locator) -> None:
        for name, width in zip(forms, widths, strict=True):
            picture = region.get_by_role("img", name=name, exact=True)
            expect(picture).to_have_js_property("naturalWidth", width)

    window.begin("Forms.md")
    shown(window.study)
    window.screenshot(artifacts, "image-forms-study")
    window.button("Return to editor").click()
    expect(window.study).to_have_count(0)
    window.page.locator(".tree-label").get_by_text("Forms", exact=True).click()
    window.page.locator(".card-row-label").first.click()
    shown(window.page.locator(".side-editor.front"))
    window.screenshot(artifacts, "image-forms-editor")
    authored = deck.read_text()
    deck.write_text(
        authored.replace(forms["inline"], f"{forms['inline']}\n\n![Absent][nowhere]")
    )
    expect(
        window.page.get_by_role("alert", name="Image preview unavailable")
    ).to_contain_text("Error: Unresolved image reference: NOWHERE", timeout=30000)
    expect(study_alert(window)).to_contain_text(
        "Forms.md: Error: Unresolved image reference: NOWHERE", timeout=30000
    )
    deck.write_text(authored)
    expect(study_status(window)).to_have_text("Study cards ready", timeout=30000)


def opening(window: Window, artifacts: Path) -> None:
    held = Held(window.page, "study-begin")
    tree_row(window, "Faces.md").click(button="right")
    window.page.get_by_role("menuitem", name="Study", exact=True).click()
    held.wait()
    progress = window.page.get_by_text("Opening Study", exact=True)
    expect(progress).to_be_visible()
    expect(window.page.get_by_role("heading", name="Study", exact=True)).to_have_count(
        0
    )
    expect(window.page.get_by_role("button", name="Show Answer")).to_have_count(0)
    window.screenshot(artifacts, "opening")
    for key in ("Escape", "o", "Space"):
        window.page.keyboard.press(key)
    expect(window.page.get_by_role("dialog", name="Study settings")).to_have_count(0)
    with window.page.expect_response(
        lambda response: (
            response.url.endswith("/api/request")
            and response.request.post_data_json["action"] == "study-begin"
        )
    ):
        held.release()
    expect(progress).to_have_count(0)
    expect(window.button("Show Answer")).to_be_focused()
    window.button("Return to editor").click()
    expect(window.study).not_to_be_visible()


def editing_from_study(window: Window, artifacts: Path) -> None:
    window.begin("Edit.md")
    session = window.session()
    shown = window.latest()["card_id"]
    window.page.keyboard.press("e")
    expect(returning(window)).to_be_visible()
    content = window.page.locator(".content")
    assert (
        box(returning(window))["x"] + box(returning(window))["width"]
        > box(content)["x"] + box(content)["width"] - 80
    ), (box(returning(window)), box(content))
    window.page.keyboard.press("Escape")
    expect(returning(window)).to_be_visible()
    expect(window.study).to_have_count(0)
    window.page.locator(".card-row-label").filter(has_text="Recall e3.").click()
    expect(returning(window)).to_be_visible()
    window.screenshot(artifacts, "editing-from-study")
    with window.page.expect_response(
        lambda response: (
            response.url.endswith("/api/request")
            and response.request.post_data_json["action"] == "study-next"
        )
    ):
        returning(window).click()
    expect(window.button("Show Answer")).to_be_focused()
    assert window.latest()["card_id"] == shown
    with closing(sqlite3.connect(window.record)) as record:
        viewed = record.execute(
            "select card_id, deck_path from editor_view order by id"
        ).fetchall()
    assert viewed[-2:] == [(shown, "Edit.md"), ("e3", "Edit.md")], viewed

    window.page.keyboard.press("e")
    expect(returning(window)).to_be_visible()
    window.page.get_by_role("button", name="Delete card", exact=True).click()
    window.page.get_by_role("button", name="Delete", exact=True).click()
    with window.page.expect_response(
        lambda response: (
            response.url.endswith("/api/request")
            and response.request.post_data_json["action"] == "study-next"
        )
    ):
        returning(window).click()
    expect(window.button("Show Answer")).to_be_focused()
    following = window.latest()
    assert following["state"] == "Card" and following["card_id"] != shown, following
    assert ended(window, session) == []

    renamed = following["card_id"]
    window.page.keyboard.press("e")
    expect(returning(window)).to_be_visible()
    deck = window.workspace / "Edit.md"
    with window.page.expect_response(
        lambda response: (
            response.url.endswith("/api/request")
            and response.request.post_data_json["action"] == "study-sync"
        ),
        timeout=10000,
    ):
        deck.write_text(
            deck.read_text().replace(f'"{renamed}"', f'"{renamed}-renamed"')
        )
    with window.page.expect_response(
        lambda response: (
            response.url.endswith("/api/request")
            and response.request.post_data_json["action"] == "study-next"
        )
    ):
        returning(window).click()
    expect(window.button("Show Answer")).to_be_focused()
    after = window.latest()
    assert after["state"] == "Card" and after["card_id"] != renamed, after
    assert ended(window, session) == []

    window.page.keyboard.press("e")
    expect(returning(window)).to_be_visible()
    tree_row(window, "Other.md").click()
    expect(returning(window)).to_have_count(0)
    expect(
        window.page.locator(".card-row-label").filter(has_text="Recall o1.")
    ).to_be_visible()
    assert ended(window, session) == [("left",)]


def selection_leaves(window: Window) -> None:
    window.begin("Faces.md")
    session = window.session()
    tree_row(window, "Other.md").click()
    expect(window.study).to_have_count(0)
    expect(
        window.page.locator(".card-row-label").filter(has_text="Recall o1.")
    ).to_be_visible()
    assert ended(window, session) == [("left",)]

    window.begin("Faces.md")
    session = window.session()
    window.page.keyboard.press("Space")
    expect(window.button("Good")).to_be_focused()
    window.page.keyboard.press("Control+K")
    expect(
        window.page.get_by_placeholder("Search decks, cards, and commands")
    ).to_be_focused()
    window.page.keyboard.type("Other")
    window.page.locator("[data-action]").filter(has_text=re.compile(r"^Other$")).click()
    expect(window.study).to_have_count(0)
    assert ended(window, session) == [("left",)]

    with window.page.expect_response(
        lambda response: (
            response.url.endswith("/api/request")
            and response.request.post_data_json["action"] == "study-end"
        )
    ):
        window.begin("Done.md")
    session = window.session()
    assert window.latest()["state"] == "Finished"
    expect(window.study.get_by_role("heading", level=3)).to_be_visible()
    assert ended(window, session) == [("finished",)]
    tree_row(window, "Other.md").click()
    expect(window.study).to_have_count(0)
    assert ended(window, session) == [("finished",)]


def grade_in_flight(window: Window) -> None:
    window.begin("Faces.md")
    held = Held(window.page, "study-answer")
    window.page.keyboard.press("Space")
    expect(window.button("Good")).to_be_focused()
    window.page.keyboard.press("3")
    held.wait()
    for name in ("Undo", "Edit", "Study settings", "Return to editor"):
        expect(window.button(name)).to_be_disabled()
    for key in ("1", "Escape", "e", "u", "o"):
        window.page.keyboard.press(key)
    with window.page.expect_response(
        lambda response: (
            response.url.endswith("/api/request")
            and response.request.post_data_json["action"] == "study-answer"
        )
    ):
        held.release()
    assert len(held.routes) == 1, held.routes
    expect(window.button("Show Answer")).to_be_focused()
    expect(returning(window)).to_have_count(0)
    expect(window.page.get_by_role("dialog", name="Study settings")).to_have_count(0)

    before = len(window.actions("study-answer"))
    window.blur()
    window.page.keyboard.down("Space")
    window.page.keyboard.down("Space")
    window.page.keyboard.up("Space")
    expect(window.button("Good")).to_be_visible()
    for key in ("Alt+3", "Control+3", "Meta+3", "Alt+u", "Alt+o"):
        window.page.keyboard.press(key)
    window.page.keyboard.press("o")
    settings = window.page.get_by_role("dialog", name="Study settings")
    expect(settings).to_be_visible()
    window.page.keyboard.press("3")
    window.page.keyboard.press("Escape")
    expect(settings).to_have_count(0)
    window.page.wait_for_timeout(300)
    assert len(window.actions("study-answer")) == before, window.actions("study-answer")
    expect(window.button("Good")).to_be_visible()
    window.grade_by(lambda: window.page.keyboard.press("3"), "good")
    window.button("Return to editor").click()
    expect(window.study).not_to_be_visible()


def action_failed(window: Window, artifacts: Path) -> None:
    window.begin("Faces.md")

    def refuse(route: Route) -> None:
        if route.request.post_data_json["action"] == "study-answer":
            route.fulfill(status=500, body="Injected refusal")
        else:
            route.continue_()

    window.page.route("**/api/request", refuse)
    window.page.keyboard.press("Space")
    expect(window.button("Good")).to_be_focused()
    window.page.keyboard.press("3")
    message = window.study.get_by_text("Study could not continue", exact=True)
    expect(message).to_be_visible()
    expect(window.study).to_contain_text("Injected refusal")
    assert box(message)["y"] < box(window.study.locator(".side-editor.front"))["y"]
    for name in (*GRADES, "Study settings", "Edit", "Return to editor"):
        expect(window.button(name)).to_be_enabled()
    window.screenshot(artifacts, "action-failed")
    window.page.unroute("**/api/request", refuse)
    window.grade_by(lambda: window.button("Good").click(), "good")
    expect(message).to_have_count(0)
    window.button("Return to editor").click()
    expect(window.study).to_have_count(0)


def notification(window: Window, text: str) -> Locator:
    return window.page.locator(".mantine-Notification-root").filter(has_text=text)


def closes_after_three_seconds(
    window: Window, shown: Locator, artifacts: Path, name: str
) -> None:
    expect(shown).to_be_visible()
    shown.hover()
    window.page.wait_for_timeout(2000)
    expect(shown).to_be_visible()
    window.screenshot(artifacts, name)
    expect(shown).to_have_count(0, timeout=3000)


def undo_messages(window: Window, artifacts: Path) -> None:
    undo = window.button("Undo")
    window.begin("Undo.md")
    expect(undo).to_be_disabled()
    expect(undo).to_have_attribute("title", "Grade a card to enable Undo.")
    window.page.keyboard.press("Space")
    graded = window.latest()["card_id"]
    window.grade_by(lambda: window.page.keyboard.press("3"), "good")
    expect(undo).to_be_enabled()
    expect(undo).to_have_attribute("title", "Undo the last grade")
    window.button("Return to editor").click()
    expect(window.study).to_have_count(0)

    window.begin("Undo.md")
    expect(undo).to_be_enabled()
    with window.page.expect_response(
        lambda response: (
            response.url.endswith("/api/request")
            and response.request.post_data_json["action"] == "study-undo"
        )
    ) as undone:
        window.page.keyboard.press("u")
    assert undone.value.ok, undone.value.text()
    expect(window.button("Show Answer")).to_be_visible()
    assert window.latest()["card_id"] == graded, window.latest()
    expect(window.study.get_by_text(f"Recall {graded}.", exact=True)).to_be_visible()
    closes_after_three_seconds(
        window, notification(window, "Answer Card undone"), artifacts, "undone"
    )
    expect(undo).to_be_disabled()
    expect(undo).to_have_attribute("title", "Grade a card to enable Undo.")

    window.page.keyboard.press("Space")
    window.grade_by(lambda: window.page.keyboard.press("3"), "good")
    expect(undo).to_be_enabled()
    window.button("Return to editor").click()
    window.begin("Other.md")
    expect(undo).to_be_disabled()
    expect(undo).to_have_attribute("title", "Grade a card to enable Undo.")
    window.button("Return to editor").click()

    window.begin("Undo.md")
    window.page.keyboard.press("Space")
    window.grade_by(lambda: window.page.keyboard.press("3"), "good")
    expect(undo).to_be_enabled()
    deck = window.workspace / "Undo.md"
    with window.page.expect_response(
        lambda response: (
            response.url.endswith("/api/request")
            and response.request.post_data_json["action"] == "study-sync"
        ),
        timeout=10000,
    ):
        deck.write_text(deck.read_text().replace("Answer u4.", "Answer u4, revised."))
    expect(undo).to_have_attribute(
        "title", "A card changed. Grade a card to enable Undo."
    )
    window.button("Study settings").click()
    dialog = window.page.get_by_role("dialog", name="Study settings")
    limit = dialog.get_by_label("New cards per day", exact=True)
    expect(limit).not_to_have_value("")
    limit.fill(limit.input_value())
    dialog.get_by_role("button", name="Save settings", exact=True).click()
    expect(dialog).to_have_count(0)
    expect(undo).to_be_disabled()
    expect(undo).to_have_attribute(
        "title", "Settings changed. Grade a card to enable Undo."
    )
    window.button("Return to editor").click()
    expect(window.study).to_have_count(0)


def leech_message(window: Window, artifacts: Path) -> None:
    window.begin("Leech.md")
    window.page.keyboard.press("Space")
    window.grade_by(lambda: window.page.keyboard.press("1"), "again")
    closes_after_three_seconds(
        window, notification(window, "Card was a leech."), artifacts, "leech"
    )
    window.button("Return to editor").click()
    expect(window.study).to_have_count(0)


def finished_lines(window: Window) -> list[str]:
    expect(
        window.study.get_by_role("heading", name=FINISHED, exact=True)
    ).to_be_visible()
    text = window.study.locator(".study-card-area").inner_text()
    return [line.strip() for line in text.split("\n") if line.strip()]


def studied(line: str) -> bool:
    shown = line.replace("\u2068", "").replace("\u2069", "")
    return (
        re.fullmatch(
            r"Studied \d+ cards? in [\d.]+ (seconds?|minutes?) today \([\d.]+s/card\)",
            shown,
        )
        is not None
    )


def loaded(field: Locator) -> str:
    expect(field).not_to_have_value("")
    return field.input_value()


def limits(window: Window, new: str, reviews: str) -> None:
    window.button("Study settings").click()
    dialog = window.page.get_by_role("dialog", name="Study settings")
    dialog.get_by_label("New cards per day", exact=True).fill(new)
    dialog.get_by_label("Reviews per day", exact=True).fill(reviews)
    dialog.get_by_role("button", name="Save settings", exact=True).click()
    expect(dialog).to_have_count(0)


def finished_content(window: Window, store: Path, artifacts: Path) -> None:
    window.begin("Empty.md")
    lines = finished_lines(window)
    assert lines[0] == FINISHED and studied(lines[1]) and len(lines) == 2, lines
    window.button("Return to editor").click()

    window.begin("Later.md")
    lines = finished_lines(window)
    assert lines[2:] == [
        (
            "The next learning card will be ready in 1 hour. "
            "There are 2 learning cards due later today."
        )
    ], lines
    window.screenshot(artifacts, "finished")
    stop_host()
    collection = Collection(str(store / "collection.anki2"))
    (ready,) = collection.db.list(
        "select cards.id from cards join notes on notes.id = cards.nid where notes.guid = 'later1'"
    )
    card = collection.get_card(ready)
    card.due = int(time.time()) - 1
    collection.update_card(card)
    collection.close()
    with window.page.expect_response(
        lambda response: (
            response.url.endswith("/api/request")
            and response.request.post_data_json["action"] == "study-finished"
        )
    ):
        window.page.clock.fast_forward("01:00")
    expect(window.study.get_by_text("Recall later1.", exact=True)).to_be_visible()
    expect(window.button("Show Answer")).to_be_focused()
    window.page.keyboard.press("Space")
    window.grade_by(lambda: window.page.keyboard.press("4"), "easy")
    lines = finished_lines(window)
    assert lines[2:] == [
        (
            "The next learning card will be ready in 2 hours. "
            "There is one remaining learning card due later today."
        )
    ], lines
    window.button("Return to editor").click()

    window.begin("Limits.md")
    dialog = window.page.get_by_role("dialog", name="Study settings")
    window.button("Study settings").click()
    new = loaded(dialog.get_by_label("New cards per day", exact=True))
    reviews = loaded(dialog.get_by_label("Reviews per day", exact=True))
    window.page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    limits(window, "0", "0")
    lines = finished_lines(window)
    assert lines[0] == FINISHED and studied(lines[1]), lines
    assert lines[2:] == [REVIEW_LIMIT, NEW_LIMIT], lines
    window.screenshot(artifacts, "finished-limits")
    limits(window, new, reviews)
    expect(window.button("Show Answer")).to_be_visible()
    window.button("Return to editor").click()
    expect(window.study).to_have_count(0)


def tree_counts(window: Window, path: str) -> Locator:
    return window.page.get_by_label(f"Study counts for {path}", exact=True)


def colour(locator: Locator) -> str:
    return locator.evaluate("element => getComputedStyle(element).color")


def dimmed(window: Window) -> str:
    return window.page.evaluate(
        """() => {
            const probe = document.createElement("span");
            probe.style.color = "var(--mantine-color-dimmed)";
            document.body.append(probe);
            const value = getComputedStyle(probe).color;
            probe.remove();
            return value;
        }"""
    )


def deck_tree_counts(window: Window, store: Path, artifacts: Path) -> None:
    legend = window.page.get_by_text("New · Learn · Due", exact=True)
    expect(legend).to_be_visible()
    total = tree_counts(window, "workspace")
    assert box(legend)["y"] + box(legend)["height"] <= box(total)["y"], (
        box(legend),
        box(total),
    )
    stop_host()
    collection = Collection(str(store / "collection.anki2"))
    day, introduced = collection.decks.by_name("Workspace")["newToday"]
    assert day == collection.sched.today, (day, collection.sched.today)
    collection.close()
    window.begin("Tree")
    window.button("Study settings").click()
    dialog = window.page.get_by_role("dialog", name="Study settings")
    new = loaded(dialog.get_by_label("New cards per day", exact=True))
    reviews = loaded(dialog.get_by_label("Reviews per day", exact=True))
    window.page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    limits(window, str(introduced + 1), reviews)
    window.button("Return to editor").click()
    expect(window.study).to_have_count(0)
    tree_row(window, "Tree").click()
    tree_row(window, "Course").click()
    for path in ("Tree/A.md", "Tree/B.md", "Tree"):
        expect(tree_counts(window, path)).to_have_text("New: 1 Learn: 0 Due: 0")
    expect(tree_counts(window, "Course/Learning.md")).to_have_text(
        "New: 0 Learn: 1 Due: 0"
    )
    expect(tree_counts(window, "Course/Review.md")).to_have_text(
        "New: 0 Learn: 0 Due: 1"
    )
    expect(total.locator(":scope > span").first).to_have_text("New: 1 ")
    window.screenshot(artifacts, "deck-tree-counts")
    for scheme, colours in SCHEME_COLOURS.items():
        window.page.evaluate(
            "scheme => document.documentElement.setAttribute('data-mantine-color-scheme', scheme)",
            scheme,
        )
        for name, expected in zip(("New", "Learn", "Due"), colours, strict=True):
            assert colour(legend.get_by_text(name, exact=True)) == expected, (
                scheme,
                name,
            )
        shown = (
            tree_counts(window, "Tree").locator(":scope > span").nth(0),
            tree_counts(window, "Course/Learning.md").locator(":scope > span").nth(1),
            tree_counts(window, "Course/Review.md").locator(":scope > span").nth(2),
        )
        for count, expected in zip(shown, colours, strict=True):
            assert colour(count) == expected, (scheme, count)
        zero = tree_counts(window, "Tree").locator(":scope > span").nth(1)
        assert colour(zero) == dimmed(window), (scheme, colour(zero), dimmed(window))
    window.page.evaluate(
        "() => document.documentElement.setAttribute('data-mantine-color-scheme', 'light')"
    )
    tree_row(window, "Tree").click()
    tree_row(window, "Course").click()
    expect(tree_counts(window, "Tree/A.md")).to_have_count(0)
    window.begin("Tree")
    limits(window, new, reviews)
    window.button("Return to editor").click()
    expect(window.study).to_have_count(0)


def context_menu_keys(window: Window) -> None:
    row = tree_row(window, "Faces.md").locator("xpath=..")
    row.focus()
    expect(row).to_be_focused()
    window.page.keyboard.press("Shift+F10")
    items = window.page.get_by_role("menuitem")
    expect(items.first).to_have_text("Study")
    window.page.keyboard.press("Escape")
    expect(items).to_have_count(0)


def entry_controls(window: Window, workspace: Path) -> None:
    window.page.get_by_role("button", name="Workspace", exact=True).click()
    menu = window.page.locator(".mantine-Popover-dropdown")
    entries = menu.get_by_role("button")
    expect(entries.nth(0)).to_have_text("Study")
    expect(entries.nth(1)).to_have_text("Statistics")
    window.page.keyboard.press("Escape")
    window.page.keyboard.press("Control+K")
    for name in ("Study", "Statistics", "Compile diagrams"):
        expect(
            window.page.locator("[data-action]").filter(
                has_text=re.compile(rf"^{name}$")
            )
        ).to_have_count(1)
    window.page.keyboard.press("Escape")
    tree_row(window, "Faces.md").click(button="right")
    expect(window.page.get_by_role("menuitem").first).to_have_text("Study")
    window.page.keyboard.press("Escape")

    held = Held(window.page, "study-sync")
    source = (workspace / "Other.md").read_text()
    (workspace / "Other.md").write_text(
        source.replace("Answer o1.", "Answer o1, revised.")
    )
    held.wait()
    expect(window.page.get_by_role("status", name="Study")).to_contain_text(
        "Preparing study cards"
    )
    window.page.get_by_role("button", name="Workspace", exact=True).click()
    expect(menu.get_by_role("button", name="Study", exact=True)).to_be_disabled()
    window.page.keyboard.press("Escape")
    window.page.keyboard.press("Control+K")
    expect(
        window.page.locator("[data-action]").filter(has_text=re.compile(r"^Study$"))
    ).to_be_disabled()
    window.page.keyboard.press("Escape")
    tree_row(window, "Faces.md").click(button="right")
    expect(
        window.page.get_by_role("menuitem", name="Study", exact=True)
    ).to_be_disabled()
    window.page.keyboard.press("Escape")
    held.release()
    expect(window.page.get_by_role("status", name="Study")).to_have_text(
        "Study cards ready", timeout=30000
    )


def session_controls(window: Window) -> None:
    window.begin("Faces.md")
    tree_row(window, "Other.md").click(button="right")
    expect(
        window.page.get_by_role("menuitem", name="Study", exact=True)
    ).to_be_disabled()
    window.page.keyboard.press("Escape")
    window.page.get_by_role("button", name="Workspace", exact=True).click()
    before = len(window.responses)
    window.page.locator(".mantine-Popover-dropdown").get_by_role(
        "button", name="Study", exact=True
    ).click()
    window.page.wait_for_timeout(300)
    sent = [
        response.request.post_data_json["action"]
        for response in window.responses[before:]
    ]
    assert not {*NEXT_ACTIONS, "study-end"} & {*sent}, sent
    expect(window.button("Show Answer")).to_be_visible()
    window.page.keyboard.press("e")
    expect(returning(window)).to_be_visible()
    window.page.get_by_role("button", name="Workspace", exact=True).click()
    window.page.locator(".mantine-Popover-dropdown").get_by_role(
        "button", name="Study", exact=True
    ).click()
    expect(returning(window)).to_have_count(0)
    expect(window.button("Show Answer")).to_be_focused()


def run_command(window: Window, name: str) -> None:
    window.page.keyboard.press("Control+K")
    window.page.locator("[data-action]").filter(
        has_text=re.compile(rf"^{name}$")
    ).click()


def study_status(window: Window) -> Locator:
    return window.page.get_by_role("status", name="Study")


def diagram_status(window: Window) -> Locator:
    return window.page.get_by_role("status", name="Diagrams")


def study_alert(window: Window) -> Locator:
    return window.page.get_by_role("alert").filter(
        has=window.page.get_by_text(
            re.compile("^(Study needs attention|Study preparation failed)$")
        )
    )


def alert_lines(alert: Locator) -> list[str]:
    return [line for line in alert.inner_text().split("\n") if line.strip()]


def sidebar_status(window: Window, prepared: Path, artifacts: Path) -> None:
    workspace = window.workspace
    checks = window.page.locator(".workspace-progress")
    expect(checks).to_have_text("Workspace checks complete", timeout=30000)
    expect(diagram_status(window)).to_have_text("Diagrams compiled")
    lines = [
        tree_counts(window, "workspace"),
        study_status(window),
        diagram_status(window),
        checks,
    ]
    tops = [box(line)["y"] for line in lines]
    assert tops == sorted(tops) and len(set(tops)) == len(tops), tops
    assert box(window.page.get_by_text("New · Learn · Due", exact=True))["y"] < tops[0]

    held = Held(window.page, "compile-diagrams")
    run_command(window, "Compile diagrams")
    held.wait()
    expect(diagram_status(window)).to_have_text("Compiling diagrams")
    held.release()
    expect(diagram_status(window)).to_have_text("Diagrams compiled", timeout=60000)
    (workspace / "Broken.md").write_text(
        card_markdown(
            "broken",
            "Name the arrow.\n\n\\begin{tikzcd}\nA \\arrow[r, undefinedkey] & B\n\\end{tikzcd}",
            "None.",
        )
    )
    expect(tree_row(window, "Broken.md")).to_be_visible(timeout=30000)
    run_command(window, "Compile diagrams")
    expect(diagram_status(window)).to_have_text(
        "Diagrams that did not compile: Broken.md", timeout=60000
    )
    (workspace / "Broken.md").unlink()
    expect(tree_row(window, "Broken.md")).to_have_count(0, timeout=30000)
    run_command(window, "Compile diagrams")
    expect(diagram_status(window)).to_have_text("Diagrams compiled", timeout=60000)

    (workspace / "Twice.md").write_text(
        card_markdown("f1", "Recall f1 again.", "Answer f1.")
        + card_markdown("o1", "Recall o1 again.", "Answer o1.")
    )
    expect(study_status(window)).to_have_text("Study needs attention", timeout=30000)
    alert = study_alert(window)
    expect(alert).to_be_visible()
    assert alert_lines(alert) == [
        "Study needs attention",
        "Duplicate card f1: Faces.md, Twice.md",
        "Duplicate card o1: Other.md, Twice.md",
    ], alert_lines(alert)
    expect(alert.get_by_role("button")).to_have_count(0)
    window.screenshot(artifacts, "study-needs-attention")
    window.page.get_by_role("button", name="Workspace", exact=True).click()
    menu = window.page.locator(".mantine-Popover-dropdown")
    expect(menu.get_by_role("button", name="Study", exact=True)).to_be_enabled()
    window.page.keyboard.press("Escape")
    expect(menu).to_have_count(0)
    (workspace / "Twice.md").write_text(
        card_markdown("o1", "Recall o1 again.", "Answer o1.")
    )
    expect(alert).to_contain_text("Duplicate card o1", timeout=30000)
    expect(alert).not_to_contain_text("Duplicate card f1")
    (workspace / "Twice.md").unlink()
    expect(alert).to_have_count(0, timeout=30000)
    expect(study_status(window)).to_have_text("Study cards ready")

    for number in range(1, 11):
        (prepared / f"P{number:02}.md").write_text(
            card_markdown(f"p{number}", f"Recall p{number}.", f"Answer p{number}.")
        )
    window.page.get_by_role("button", name="Workspace", exact=True).click()
    window.page.get_by_label("Workspace folder").fill(str(prepared))
    window.page.get_by_role("button", name="Open workspace", exact=True).click()
    stores = window.page.get_by_role("dialog", name="Choose a study store")
    expect(stores).to_be_visible(timeout=30000)
    window.page.keyboard.press("Escape")
    expect(study_status(window)).to_have_text("Choose a study store")
    syncs = Held(window.page, "study-sync", passes=1)
    run_command(window, "Study")
    stores.get_by_role("button", name="Start new", exact=True).click()
    syncs.wait()
    expect(study_status(window)).to_have_text("Preparing study cards (8 of 10 decks)")
    expect(tree_counts(window, "P08.md")).to_have_text("New: 1 Learn: 0 Due: 0")
    for name in ("P09", "P10"):
        expect(
            window.page.locator(".tree-row").filter(has_text=re.compile(rf"^{name}$"))
        ).to_be_visible()
        expect(tree_counts(window, f"{name}.md")).to_have_count(0)
    window.screenshot(artifacts, "preparing")
    syncs.release()
    expect(study_status(window)).to_have_text("Study cards ready", timeout=30000)
    expect(tree_counts(window, "P10.md")).to_have_text("New: 1 Learn: 0 Due: 0")

    unread = UnreadSyncs(window.page, prepared)
    (prepared / "P01.md").write_text(
        card_markdown("p1", "Recall p1.", "Answer p1.")
        + card_markdown("p1b", "Recall p1b.", "Answer p1b.")
    )
    unread.wait(1)
    (prepared / "P02.md").write_text(
        card_markdown("p2", "Recall p2.", "Answer p2, revised.")
    )
    unread.wait(2)
    expect(tree_counts(window, "P01.md")).to_have_text("New: 1 Learn: 0 Due: 0")
    unread.deliver()
    expect(tree_counts(window, "P01.md")).to_have_text("New: 2 Learn: 0 Due: 0")
    window.page.wait_for_timeout(1000)
    assert len(unread.held) == 1, len(unread.held)
    unread.deliver()
    unread.wait(1)
    unread.deliver()
    expect(study_status(window)).to_have_text("Study cards ready", timeout=30000)
    (prepared / "P03.md").write_text(
        card_markdown("p3", "Recall p3.", "Answer p3, revised.")
    )
    unread.wait(1)
    window.page.get_by_role("button", name="Workspace", exact=True).click()
    window.page.get_by_label("Workspace folder").fill(str(workspace))
    window.page.get_by_role("button", name="Open workspace", exact=True).click()
    expect(study_status(window)).to_have_text("Study cards ready", timeout=30000)
    window.begin("Faces.md")
    session = window.session()
    card = window.latest()["card_id"]
    unread.deliver()
    window.page.wait_for_timeout(1000)
    assert unread.held == [], len(unread.held)
    unread.end()
    expect(study_status(window)).to_have_text("Study cards ready")
    expect(window.button("Show Answer")).to_be_focused()
    assert (window.session(), window.latest()["card_id"]) == (session, card)
    window.button("Return to editor").click()
    expect(window.study).to_have_count(0)
    window.page.get_by_role("button", name="Workspace", exact=True).click()
    window.page.get_by_label("Workspace folder").fill(str(prepared))
    window.page.get_by_role("button", name="Open workspace", exact=True).click()
    expect(study_status(window)).to_have_text("Study cards ready", timeout=30000)

    (prepared / "P11.md").write_text(
        card_markdown("p1", "Recall p1 again.", "Answer p1.")
    )
    expect(study_status(window)).to_have_text("Study needs attention", timeout=30000)
    assert alert_lines(study_alert(window)) == [
        "Study needs attention",
        "Duplicate card p1: P01.md, P11.md",
    ], alert_lines(study_alert(window))
    failure = window.page.get_by_role("alert").filter(has_text="Action failed")
    for batches in (1, 0):
        syncs = Held(window.page, "study-sync", passes=batches)
        run_command(window, "Study")
        syncs.wait()
        (prepared / "P02.md").write_text(
            card_markdown("p2", f"Recall p2, saved at batch {batches}.", "Answer p2.")
        )
        syncs.release()
        expect(failure).to_contain_text(
            "The workspace changed while preparing Study.", timeout=30000
        )
        expect(window.study).to_have_count(0)
        window.screenshot(artifacts, f"changed-while-preparing-{batches}")
        window.page.get_by_role("button", name="Dismiss error", exact=True).click()
        expect(failure).to_have_count(0)
        expect(study_status(window)).to_have_text(
            "Study needs attention", timeout=30000
        )
        assert alert_lines(study_alert(window)) == [
            "Study needs attention",
            "Duplicate card p1: P01.md, P11.md",
        ], alert_lines(study_alert(window))
        run_command(window, "Study")
        expect(window.study).to_be_visible(timeout=30000)
        window.button("Return to editor").click()
        expect(window.study).to_have_count(0)
    (prepared / "P11.md").unlink()
    expect(study_status(window)).to_have_text("Study cards ready", timeout=30000)
    window.page.get_by_role("button", name="Workspace", exact=True).click()
    window.page.get_by_label("Workspace folder").fill(str(workspace))
    window.page.get_by_role("button", name="Open workspace", exact=True).click()
    expect(study_status(window)).to_have_text("Study cards ready", timeout=30000)


def another_workspace(window: Window, other: Path) -> None:
    session = window.session()
    window.page.get_by_role("button", name="Workspace", exact=True).click()
    window.page.get_by_label("Workspace folder").fill(str(other))
    window.page.get_by_role("button", name="Open workspace", exact=True).click()
    expect(window.study).to_have_count(0)
    assert ended(window, session) == [("left",)]
    stores = window.page.get_by_role("dialog", name="Choose a study store")
    expect(stores).to_be_visible(timeout=30000)
    window.page.keyboard.press("Escape")
    expect(stores).to_have_count(0)
    window.page.get_by_role("button", name="Workspace", exact=True).click()
    window.page.get_by_label("Workspace folder").fill(str(window.workspace))
    window.page.get_by_role("button", name="Open workspace", exact=True).click()
    expect(window.page.get_by_role("status", name="Study")).to_have_text(
        "Study cards ready", timeout=30000
    )


def unreadable_store(window: Window, artifacts: Path) -> None:
    window.button("Return to editor").click()
    expect(window.study).to_have_count(0)
    window.page.wait_for_load_state("networkidle")
    stop_host()
    Path(window.record).rename(window.record + ".moved")
    window.page.get_by_role("button", name="Workspace", exact=True).click()
    study = window.page.locator(".mantine-Popover-dropdown").get_by_role(
        "button", name="Study", exact=True
    )
    expect(study).to_be_enabled()
    study.click()
    expect(
        window.page.get_by_role("alert").filter(has_text="Action failed")
    ).to_be_visible()
    expect(window.study).to_have_count(0)
    expect(window.page.locator(".editor-column")).to_be_visible()
    window.screenshot(artifacts, "opening-failed")
    source = (window.workspace / "Other.md").read_text()
    (window.workspace / "Other.md").write_text(source + "\n")
    expect(study_status(window)).to_have_text("Study preparation failed", timeout=30000)
    alert = study_alert(window)
    assert alert_lines(alert) == [
        "Study preparation failed",
        f"Cannot open {window.record}: file is missing",
    ], alert_lines(alert)
    expect(alert.get_by_role("button")).to_have_count(0)
    window.screenshot(artifacts, "preparation-failed")


def core_stops_during_edit(window: Window, workspace: Path, artifacts: Path) -> None:
    window.begin("Faces.md")
    window.page.keyboard.press("e")
    expect(returning(window)).to_be_visible()
    stop_host()
    back = window.page.locator(".editor-column .side-editor.back .cm-content")
    back.click()
    window.page.keyboard.press("End")
    with window.page.expect_response(
        lambda response: (
            response.url.endswith("/api/request")
            and response.request.post_data_json["action"] == "save"
            and "Edited after the core stopped."
            in response.request.post_data_json["source"]
        )
    ):
        window.page.keyboard.type(" Edited after the core stopped.")
    assert "Edited after the core stopped." in (workspace / "Faces.md").read_text()
    with window.page.expect_response(
        lambda response: (
            response.url.endswith("/api/request")
            and response.request.post_data_json["action"] == "study-next"
        )
    ):
        returning(window).click()
    expect(
        window.study.get_by_text("Study could not continue", exact=True)
    ).to_be_visible()
    expect(window.study.locator(".side-editor")).to_have_count(0)
    expect(window.study.get_by_text(re.compile(r"^Learning record: "))).to_have_count(0)
    expect(
        window.study.get_by_role("heading", name="Study", exact=True)
    ).to_be_visible()
    for button in window.study.get_by_role("button").all():
        if button.inner_text().startswith("Return to editor"):
            expect(button).to_be_enabled()
        else:
            expect(button).to_be_disabled()
    window.screenshot(artifacts, "core-stopped-during-edit")
    window.button("Return to editor").click()
    expect(window.study).to_have_count(0)


def remote_images(region: Locator) -> None:
    for name in ("HTTP inline", "HTTPS reference"):
        picture = region.get_by_role("img", name=name, exact=True)
        expect(picture).to_be_visible()
        expect(picture).to_have_js_property("naturalWidth", WIDTH)


def image_texts(window: Window, store: Path, artifacts: Path) -> None:
    gone = store / "record-media" / hashlib.sha256(PNG).hexdigest()
    gone.unlink()
    window.begin("Images.md")
    for text in (
        "Cannot load image: Error: Image request failed: 404",
        "Cannot decode image: undecodable",
        "Unknown image type: figure.xyz",
        "Image preview unavailable: URIError: URI malformed",
    ):
        expect(window.study.get_by_text(text, exact=True)).to_be_visible()
    remote_images(window.study)
    window.screenshot(artifacts, "image-texts")
    window.button("Return to editor").click()
    expect(window.study).to_have_count(0)
    window.page.locator(".tree-label").get_by_text("Images", exact=True).click()
    window.page.locator(".card-row-label").first.click()
    remote_images(window.page.locator(".side-editor.front"))
    window.screenshot(artifacts, "remote-images-editor")


def answer_images_arrive_late(window: Window, artifacts: Path) -> None:
    held: list[Route] = []
    window.begin("Slow.md")
    expect(window.button("Show Answer")).to_be_visible()
    window.page.route("**/api/study-media?**", held.append)
    window.page.keyboard.press("Space")
    expect(window.study.get_by_text("Slow answer.", exact=True)).to_be_visible()
    pictures = window.study.get_by_role("img", name="tall", exact=True)
    expect(pictures).to_have_count(TALL_IMAGES)
    deadline = time.monotonic() + 10
    while len(held) <= TALL_IMAGES and time.monotonic() < deadline:
        window.page.wait_for_timeout(50)
    assert len(held) == TALL_IMAGES + 1, [route.request.url for route in held]
    window.screenshot(artifacts, "answer-images-awaited")
    for route in held:
        route.continue_()
    window.page.unroute("**/api/study-media?**", held.append)
    for picture in pictures.all():
        expect(picture).to_have_js_property("naturalWidth", TALL_WIDTH)
    expect(
        window.study.get_by_text(
            "Cannot load image: Error: Image request failed: 404", exact=True
        )
    ).to_be_visible()
    answer_at_top(window)
    window.screenshot(artifacts, "answer-images-arrived")
    window.button("Return to editor").click()
    expect(window.study).to_have_count(0)


def answer_at_top(window: Window) -> None:
    rule = window.study.get_by_role("separator")
    expect(rule).to_be_visible()
    placed = poll(
        lambda: rule.evaluate(CARD_AREA_PROBE),
        lambda observed: (
            observed["area"] is not None
            and abs(observed["rule"] - observed["area"]) <= 2
        ),
    )
    assert placed["area"] is not None and abs(placed["rule"] - placed["area"]) <= 2, (
        placed
    )


def long_card(window: Window, artifacts: Path) -> None:
    window.begin("Long.md")
    heading = window.study.get_by_role("heading", name="Study", exact=True)
    show = window.button("Show Answer")
    expect(heading).to_be_in_viewport(ratio=1)
    expect(show).to_be_in_viewport(ratio=1)
    heading_box = box(heading)
    show_box = box(show)
    first = window.study.get_by_text("Long front line 1.", exact=True)
    start = box(first)
    window.page.mouse.move(start["x"] + 5, start["y"] + 5)
    window.page.mouse.wheel(0, 800)
    moved = poll(
        lambda: {"top": box(first)["y"]},
        lambda observed: observed["top"] < start["y"] - 100,
    )
    assert moved["top"] < start["y"] - 100, (start, moved)
    assert (box(heading), box(show)) == (heading_box, show_box), (
        heading_box,
        show_box,
        box(heading),
        box(show),
    )
    window.screenshot(artifacts, "long-front-scrolled")
    window.page.keyboard.press("Space")
    expect(window.study.get_by_text("Long back line 1.", exact=True)).to_be_visible()
    answer_at_top(window)
    window.screenshot(artifacts, "long-revealed")


def stopped_core(window: Window, api: APIRequestContext, artifacts: Path) -> None:
    session = window.session()
    stop_host()
    window.page.keyboard.press("3")
    expect(
        window.study.get_by_text("Study could not continue", exact=True)
    ).to_be_visible()
    expect(window.study).to_contain_text("Long front line 1.")
    for button in window.study.get_by_role("button").all():
        if button.inner_text().startswith("Return to editor"):
            expect(button).to_be_enabled()
        else:
            expect(button).to_be_disabled()
    window.screenshot(artifacts, "core-stopped")
    reopened = api.post(
        "/api/request",
        data={"action": "study-open", "workspace": str(window.workspace)},
    )
    assert reopened.ok, reopened.text()
    with closing(sqlite3.connect(window.record)) as record:
        assert record.execute(
            "select cause from session_end where session=?", (session,)
        ).fetchall() == [("recovered",)]


def main(artifacts: Path) -> None:
    with (
        tempfile.TemporaryDirectory(prefix="flashcards-study-interface-") as directory,
        tempfile.TemporaryDirectory(
            prefix="flashcards-study-interface-other-"
        ) as elsewhere,
        tempfile.TemporaryDirectory(
            prefix="flashcards-study-interface-prepared-"
        ) as prepared,
        tempfile.TemporaryDirectory(
            prefix="flashcards-study-interface-certificate-"
        ) as certificate,
        image_server() as http,
        image_server(Path(certificate) / "server.key") as https,
    ):
        workspace = Path(directory)
        other = Path(elsewhere)
        (other / "Elsewhere.md").write_text(
            card_markdown("x1", "Recall x1.", "Answer x1.")
        )
        for path, identities in DECKS.items():
            target = workspace / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                "".join(
                    card_markdown(
                        identity, f"Recall {identity}.", f"Answer {identity}."
                    )
                    for identity in identities
                )
            )
        (workspace / "gone.png").write_bytes(PNG)
        (workspace / "undecodable.png").write_bytes(b"not an image")
        (workspace / "figure.xyz").write_bytes(b"unknown bytes")
        (workspace / "bad%zz.png").write_bytes(b"malformed name")
        (workspace / "Images.md").write_text(
            card_markdown(
                "images",
                f"{IMAGES}\n\n![HTTP inline]({http})\n\n![HTTPS reference][remote]",
                f"Images answer.\n\n[remote]: {https}",
            )
        )
        (workspace / "tall.png").write_bytes(png(TALL_WIDTH, 400))
        (workspace / "Slow.md").write_text(
            card_markdown(
                "slow",
                "\n\n".join(
                    f"Slow front line {line}." for line in range(1, LONG_LINES)
                ),
                "Slow answer.\n\n![gone](gone.png)\n\n"
                + "\n\n".join(["![tall](tall.png)"] * TALL_IMAGES),
            )
        )
        (workspace / "Long.md").write_text(
            card_markdown(
                "long",
                "\n\n".join(
                    f"Long front line {line}." for line in range(1, LONG_LINES)
                ),
                "\n\n".join(f"Long back line {line}." for line in range(1, LONG_LINES)),
            )
        )
        with sync_playwright() as playwright:
            api = playwright.request.new_context(
                base_url="http://127.0.0.1:1420",
                extra_http_headers={"x-flashcards": "1"},
            )

            def request(action: str, **values: str | int | dict[str, str | int]):
                response = api.post(
                    "/api/request",
                    data={"action": action, "workspace": str(workspace), **values},
                )
                assert response.ok, response.text()
                return response.json()

            setup, _ = open_workspace(playwright, workspace)
            opened = request("study-open")
            for path, grade in (
                ("Course/Review.md", "easy"),
                ("Course/Learning.md", "again"),
                ("Done.md", "easy"),
                ("Leech.md", "easy"),
                ("Later.md", "again"),
                ("Later.md", "again"),
                ("Limits.md", "easy"),
            ):
                begun = request("study-begin", scope={"kind": "deck", "path": path})
                request(
                    "study-answer",
                    session=begun["session"],
                    presentation=begun["next"]["presentation"],
                    grade=grade,
                    timing={"reveal_ms": 2000, "grade_ms": 1000, "unfocused_ms": 0},
                )
                request("study-end", session=begun["session"])
            setup.close()
            stop_host()
            collection = Collection(str(Path(opened["store"]) / "collection.anki2"))
            reviews = collection.db.list(
                "select cards.id from cards join notes on notes.id = cards.nid where notes.guid = 'rev'"
            )
            assert len(reviews) == 1, reviews
            collection.sched.set_due_date(reviews, "0")
            (leech,) = collection.db.list(
                "select cards.id from cards join notes on notes.id = cards.nid where notes.guid = 'leech'"
            )
            card = collection.get_card(leech)
            card.lapses = 7
            collection.update_card(card)
            collection.sched.set_due_date([leech], "0")
            for guid, seconds in (("later1", 5700), ("later2", 9300)):
                (later,) = collection.db.list(
                    f"select cards.id from cards join notes on notes.id = cards.nid where notes.guid = '{guid}'"
                )
                card = collection.get_card(later)
                assert card.queue == 1, (guid, card.queue)
                card.due = int(time.time()) + seconds
                collection.update_card(card)
            reviewed = collection.db.list(
                "select cards.id from cards join notes on notes.id = cards.nid where notes.guid in ('limnew', 'limrev') and cards.type = 2"
            )
            assert len(reviewed) == 1, reviewed
            collection.sched.set_due_date(reviewed, "0")
            collection.close()

            window = Window(playwright, workspace, opened["record"])
            try:
                deck_tree_counts(window, Path(opened["store"]), artifacts)
                bottom_bar_and_keys(window, artifacts)
                top_bar_and_card_area(window, artifacts)
                loading_diagram(window, artifacts)
                diagram_states(window, artifacts)
                image_forms(window, artifacts)
                opening(window, artifacts)
                editing_from_study(window, artifacts)
                selection_leaves(window)
                grade_in_flight(window)
                action_failed(window, artifacts)
                undo_messages(window, artifacts)
                leech_message(window, artifacts)
                finished_content(window, Path(opened["store"]), artifacts)
                context_menu_keys(window)
                entry_controls(window, workspace)
                session_controls(window)
                another_workspace(window, other)
                sidebar_status(window, Path(prepared), artifacts)
                image_texts(window, Path(opened["store"]), artifacts)
                answer_images_arrive_late(window, artifacts)
                core_stops_during_edit(window, workspace, artifacts)
                long_card(window, artifacts)
                stopped_core(window, api, artifacts)
                unreadable_store(window, artifacts)
            finally:
                window.screenshot(artifacts, "final")
                (artifacts / "window.txt").write_text(
                    window.page.locator("body").inner_text()
                )
                window.browser.close()
                api.dispose()


if __name__ == "__main__":
    with evidence(
        "study-interface", Path(__file__).parent / "fixtures/study"
    ) as artifacts:
        main(artifacts)
