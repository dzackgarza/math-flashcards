# /// script
# requires-python = ">=3.12"
# dependencies = ["playwright"]
# ///
"""Requests that wait for their queue leave a connection free for a foreground request."""

import tempfile
from pathlib import Path

from evidence import evidence
from playwright.sync_api import sync_playwright

WAITING = 12
SEND = """async ({workspace, count, payload, schema}) => {
  const bridge = await import("/src/bridge.ts");
  const finished = [];
  const send = (payload, schema) =>
    bridge.request(payload, schema).then(() => finished.push(payload.action));
  const work = Array.from({length: count}, () => send(payload, bridge[schema]));
  work.push(send({action: "manifest", workspace, generation: 1}, bridge.manifestSchema));
  await Promise.all(work);
  return finished;
}"""


def main(artifacts: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="flashcards-connections-") as directory:
        workspace = Path(directory)
        (workspace / "One.md").write_text(
            '::: {.front card-id="one"}\nRecall.\n:::\n\n'
            '::: {.back card-id="one"}\nAnswer.\n:::\n'
        )
        queued = {
            "assetVersionSchema": {"action": "asset-version"},
            "diagramsCompiledSchema": {
                "action": "compile-diagrams",
                "workspace": directory,
                "shown": [],
            },
        }
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()
            page.goto("http://127.0.0.1:1420")
            page.get_by_role("button", name="Workspace", exact=True).wait_for()
            finished = [
                page.evaluate(
                    SEND,
                    {
                        "workspace": directory,
                        "count": WAITING,
                        "payload": payload,
                        "schema": schema,
                    },
                )
                for schema, payload in queued.items()
            ]
            page.screenshot(path=str(artifacts / "connections.png"))
            browser.close()
        for order in finished:
            assert len(order) == WAITING + 1, finished
            assert order.index("manifest") < WAITING // 2, finished


if __name__ == "__main__":
    with evidence("connections", Path(__file__).parent / "fixtures/study") as artifacts:
        main(artifacts)
