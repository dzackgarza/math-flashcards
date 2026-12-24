# /// script
# requires-python = ">=3.12"
# dependencies = ["playwright"]
# ///
"""Check the card field's live Markdown presentation and authored source."""

from pathlib import Path

from playwright.sync_api import Page, expect, sync_playwright


def arrow(source: str, target: str) -> str:
    return f"\\begin{{tikzcd}}\n{source} \\arrow[r] & {target}\n\\end{{tikzcd}}"


FIRST = arrow("A", "B")
SECOND = arrow("C", "D")
FACE = f"Before.\n\n{FIRST}\n\n{SECOND}\n\nAfter."


def markdown_face(page: Page, artifacts: Path) -> None:
    face = page.get_by_role("region", name="Plain face")
    editor = face.locator(".cm-content")
    output = face.locator("output")
    expect(editor).to_be_visible()
    original = output.text_content()
    assert original is not None
    face.get_by_role("button", name="Outside the editor").click()
    expect(editor.locator(".cm-list").first).to_be_visible()
    expect(editor.locator(".cm-strong").first).to_have_css("font-weight", "700")
    expect(editor.locator(".cm-emphasis").first).to_have_css("font-style", "italic")
    expect(editor.locator(".blockquote-wrapper")).to_be_visible()
    item = editor.locator(".cm-line").filter(has_text="A group has an identity")
    expect(item).to_have_count(1)
    assert item.evaluate("line => parseFloat(getComputedStyle(line).textIndent) < 0")
    assert item.evaluate("line => line.getBoundingClientRect().height > 40")
    assert output.text_content() == original
    page.screenshot(path=str(artifacts / "markdown-editor.png"))
    editor.click()
    page.keyboard.press("Control+End")
    page.keyboard.type(" Appended.")
    expect(output).to_have_text(original + " Appended.")


def diagram_face(page: Page, artifacts: Path) -> None:
    face = page.get_by_role("region", name="Diagram face")
    editor = face.locator(".cm-content")
    source = face.get_by_label("Source", exact=True)
    pictures = face.get_by_role("img", name="Rendered commutative diagram")
    expect(editor).to_have_count(1)
    expect(pictures).to_have_count(2)
    for number in (1, 2):
        expect(
            editor.get_by_text(f"Commutative diagram {number}", exact=True)
        ).to_be_visible()
    expect(editor).not_to_contain_text("tikzcd")
    page.screenshot(path=str(artifacts / "diagram-editor.png"))

    larger = face.get_by_role("button", name="View larger").last
    larger.click()
    dialog = page.get_by_role("dialog", name="Commutative diagram")
    expect(dialog).to_be_visible()
    page.keyboard.press("Escape")
    expect(dialog).not_to_be_visible()
    expect(larger).to_be_focused()

    editor.get_by_text("Before.", exact=True).click()
    page.keyboard.press("Home")
    page.keyboard.type("Typed. ")
    typed = "Typed. " + FACE
    expect(source).to_have_text(typed, use_inner_text=True)
    expect(pictures).to_have_count(2)
    face.get_by_role("button", name="Edit in Quiver").last.click()
    expect(face.get_by_label("Chosen diagram")).to_have_text(
        SECOND, use_inner_text=True
    )

    face.get_by_role("button", name="Edit source").click()
    expect(pictures).to_have_count(0)
    expect(editor).to_contain_text("tikzcd")
    face.get_by_role("button", name="Visual view").click()
    expect(pictures).to_have_count(2)
    expect(editor).not_to_contain_text("tikzcd")
    expect(source).to_have_text(typed, use_inner_text=True)

    editor.get_by_text("After.", exact=True).click()
    page.keyboard.press("Control+a")
    page.keyboard.press("Control+x")
    expect(source).to_have_text("")
    expect(pictures).to_have_count(0)
    page.keyboard.press("Control+v")
    expect(source).to_have_text(typed, use_inner_text=True)
    expect(pictures).to_have_count(2)
    page.keyboard.press("Control+z")
    expect(source).to_have_text("")
    page.keyboard.press("Control+z")
    expect(source).to_have_text(typed, use_inner_text=True)
    expect(pictures).to_have_count(2)


def late_face(page: Page) -> None:
    face = page.get_by_role("region", name="Late face")
    editor = face.locator(".cm-content")
    received = face.get_by_label("Received")
    deliver = face.get_by_role("button", name="Deliver")
    editor.click()
    page.keyboard.press("Control+End")
    page.keyboard.type("B")
    expect(received).to_have_text("AB")
    page.keyboard.press("Control+z")
    expect(received).to_have_text("AB A")
    face.get_by_role("button", name="Render").click()
    editor.click()
    page.keyboard.press("Control+End")
    page.keyboard.type("C")
    expect(received).to_have_text("AB A AC")
    for _ in range(3):
        deliver.click()
        expect(editor).to_have_text("AC")
    face.get_by_role("button", name="Replace").click()
    expect(editor).to_have_text("AB")
    expect(received).to_have_text("AB A AC")
    editor.click()
    page.keyboard.press("Control+End")
    page.keyboard.type("D")
    expect(received).to_have_text("AB A AC ABD")
    deliver.click()
    expect(editor).to_have_text("ABD")


def main() -> None:
    artifacts = Path(__file__).resolve().parents[1] / "test-artifacts"
    artifacts.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 900, "height": 1400})
        errors: list[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on(
            "console",
            lambda message: (
                errors.append(message.text) if message.type == "error" else None
            ),
        )
        page.goto("http://127.0.0.1:1420/tests/editor.html")
        markdown_face(page, artifacts)
        diagram_face(page, artifacts)
        late_face(page)
        assert errors == [], errors
        browser.close()


main()
