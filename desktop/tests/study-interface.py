# /// script
# requires-python = ">=3.12"
# dependencies = ["anki", "playwright", "psutil"]
# ///
"""Assert the Interface section of spec.md against the Study screen in the real window."""

import os
import re
import sqlite3
import tempfile
import time
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

import psutil
from anki.collection import Collection
from evidence import evidence
from playwright.sync_api import (
    APIRequestContext,
    Browser,
    FloatRect,
    Locator,
    Page,
    Playwright,
    Response,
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
}
LONG_LINES = 60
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


def poll(read: Callable[[], dict[str, float | None]], holds: Callable[[dict[str, float | None]], bool]) -> dict[str, float | None]:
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
        viewport={"width": 1280, "height": 720}, color_scheme="light"
    )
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
            lambda response: response.url.endswith("/api/request")
            and response.request.post_data_json["action"] == "study-begin"
        ) as begun:
            self.page.get_by_role("menuitem", name="Study", exact=True).click()
        assert begun.value.ok, begun.value.text()

    def grade_by(self, press: Callable[[], None], grade: str) -> None:
        before = len(self.actions("study-answer"))
        with self.page.expect_response(
            lambda response: response.url.endswith("/api/request")
            and response.request.post_data_json["action"] == "study-answer",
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
    expect(window.study.get_by_text(re.compile(r"^\d+ \+ \d+ \+ \d+$"))).to_have_count(0)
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
        lambda response: response.url.endswith("/api/request")
        and response.request.post_data_json["action"] == "study-undo",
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
    rule = window.study.get_by_role("separator")
    expect(rule).to_be_visible()
    placed = poll(
        lambda: rule.evaluate(CARD_AREA_PROBE),
        lambda observed: observed["area"] is not None
        and abs(observed["rule"] - observed["area"]) <= 2,
    )
    assert placed["area"] is not None and abs(placed["rule"] - placed["area"]) <= 2, (
        placed
    )
    window.screenshot(artifacts, "long-revealed")


def stopped_core(window: Window, api: APIRequestContext, artifacts: Path) -> None:
    session = window.session()
    stop_host()
    window.page.keyboard.press("3")
    expect(
        window.study.get_by_text("Study could not continue", exact=True)
    ).to_be_visible()
    expect(window.study).to_contain_text("Long front line 1.")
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
    with tempfile.TemporaryDirectory(prefix="flashcards-study-interface-") as directory:
        workspace = Path(directory)
        for path, identities in DECKS.items():
            target = workspace / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                "".join(
                    card_markdown(identity, f"Recall {identity}.", f"Answer {identity}.")
                    for identity in identities
                )
            )
        (workspace / "Long.md").write_text(
            card_markdown(
                "long",
                "\n\n".join(f"Long front line {line}." for line in range(1, LONG_LINES)),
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
            reviews = collection.find_cards("is:review")
            assert len(reviews) == 1, reviews
            collection.sched.set_due_date(reviews, "0")
            collection.close()

            window = Window(playwright, workspace, opened["record"])
            try:
                bottom_bar_and_keys(window, artifacts)
                long_card(window, artifacts)
                stopped_core(window, api, artifacts)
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
