# /// script
# requires-python = ">=3.12"
# dependencies = ["playwright"]
# ///
"""Background requests that wait leave the connection free for a foreground request."""

import tempfile
from pathlib import Path

from evidence import evidence
from playwright.sync_api import sync_playwright

BACKGROUND = 12


def main(artifacts: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="flashcards-connections-") as directory:
        workspace = Path(directory)
        (workspace / "One.md").write_text(
            '::: {.front card-id="one"}\nRecall.\n:::\n\n'
            '::: {.back card-id="one"}\nAnswer.\n:::\n'
        )
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()
            page.goto("http://127.0.0.1:1420")
            page.get_by_role("button", name="Workspace", exact=True).wait_for()
            finished = page.evaluate(
                """async ({workspace, count}) => {
                  const {request, assetVersionSchema, manifestSchema} =
                    await import("/src/bridge.ts");
                  const finished = [];
                  const send = (payload, schema) =>
                    request(payload, schema).then(() => finished.push(payload.action));
                  const work = Array.from({length: count}, () =>
                    send({action: "asset-version"}, assetVersionSchema));
                  work.push(send({action: "manifest", workspace, generation: 1}, manifestSchema));
                  await Promise.all(work);
                  return finished;
                }""",
                {"workspace": str(workspace), "count": BACKGROUND},
            )
            page.screenshot(path=str(artifacts / "connections.png"))
            browser.close()
        assert finished.count("asset-version") == BACKGROUND, finished
        assert finished.index("manifest") < BACKGROUND // 2, finished


if __name__ == "__main__":
    with evidence("connections", Path(__file__).parent / "fixtures/study") as artifacts:
        main(artifacts)
