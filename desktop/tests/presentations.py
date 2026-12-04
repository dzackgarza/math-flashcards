"""Read the latest presentation of the learning record during a session."""

import sqlite3
from contextlib import closing
from pathlib import Path

from playwright.sync_api import Page


def latest(record: Path) -> tuple[int, str]:
    with closing(sqlite3.connect(f"file:{record}?mode=ro", uri=True)) as connection:
        return connection.execute(
            "select id, card_id from presentation order by id desc limit 1"
        ).fetchone()


def presented_again(page: Page, record: Path, before: tuple[int, str]) -> None:
    for _ in range(100):
        if latest(record)[0] != before[0]:
            break
        page.wait_for_timeout(100)
    after = latest(record)
    assert after[0] > before[0] and after[1] == before[1], (before, after)
