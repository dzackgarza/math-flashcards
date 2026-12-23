"""A second bridge on port 1421 with its own XDG directories."""

import os
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from app_processes import wait_for_app
from playwright.sync_api import Page, sync_playwright


@contextmanager
def second_bridge(
    root: Path, path: str, name: str, *, headless: bool = True
) -> Iterator[Page]:
    desktop = Path(__file__).resolve().parents[1]
    artifacts = desktop / "test-artifacts"
    artifacts.mkdir(exist_ok=True)
    environment = os.environ | {
        "PATH": path,
        "XDG_DATA_HOME": str(root / "data"),
        "XDG_STATE_HOME": str(root / "state"),
        "XDG_CACHE_HOME": str(root / "cache"),
        "FLASHCARDS_WORKSPACE": "",
    }
    with (artifacts / f"{name}-server.log").open("w") as log:
        bridge = subprocess.Popen(
            [
                "bunx",
                "vite",
                "--host",
                "127.0.0.1",
                "--port",
                "1421",
                "--strictPort",
                "--bypass-lock",
            ],
            cwd=desktop,
            env=environment,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    try:
        subprocess.run(
            ["bunx", "wait-on", "-t", "60000", "http-get://127.0.0.1:1421"],
            check=True,
        )
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=headless)
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            page.goto("http://127.0.0.1:1421")
            try:
                yield page
            finally:
                page.screenshot(path=str(artifacts / f"{name}.png"))
                browser.close()
    finally:
        bridge.terminate()
        bridge.wait(timeout=10)
        wait_for_app(root / "state")


def open_workspace(page: Page, workspace: Path) -> None:
    page.get_by_role("button", name="Workspace", exact=True).click()
    page.get_by_label("Workspace folder").fill(str(workspace))
    page.get_by_role("button", name="Open workspace", exact=True).click()
