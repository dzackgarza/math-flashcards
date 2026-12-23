# /// script
# requires-python = ">=3.12"
# dependencies = ["anki"]
# ///
"""Each learning fact survives an interruption at the moment after it occurs."""

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from pathlib import Path

from anki.collection import Collection
from anki.scheduler.v3 import CardAnswer
from evidence import evidence

DESKTOP = Path(__file__).resolve().parents[1]
CARDS = ("first", "second")
TIMING = {"reveal_ms": 1500, "grade_ms": 700, "unfocused_ms": 100}
type Json = str | int | float | bool | None | list[Json] | dict[str, Json]


class Study:
    """One workspace with two new cards, and the host process that serves it."""

    def __init__(self, root: Path, artifacts: Path):
        self.root = root
        self.artifacts = artifacts
        self.workspace = root / "workspace"
        self.workspace.mkdir()
        self.environment = os.environ | {
            "HOME": str(root),
            "XDG_DATA_HOME": str(root / "data"),
            "XDG_STATE_HOME": str(root / "state"),
            "XDG_CACHE_HOME": str(root / "cache"),
            "XDG_CONFIG_HOME": str(root / "config"),
        }
        self.start()
        self.store = Path(self.result("study-open")["store"])
        source = self.workspace / "Cards.md"
        source.write_text("Two cards.\n")
        synced = self.result(
            "study-sync",
            assets=json.loads((DESKTOP / "assets.json").read_text())["identity"],
            paths=[source.name],
            decks=[
                {
                    "path": source.name,
                    "source_hash": hashlib.sha256(source.read_bytes()).hexdigest(),
                    "title": "Cards",
                    "tags": [],
                    "cards": [
                        {
                            "id": card,
                            "front": f"{card} front",
                            "back": f"{card} back",
                            "tags": [],
                            "media": [],
                            "references": {},
                        }
                        for card in CARDS
                    ],
                }
            ],
        )
        assert synced["failed"] == [], synced

    def start(self) -> None:
        with (self.artifacts / "host.log").open("a") as log:
            self.process = subprocess.Popen(
                [
                    (DESKTOP / "runtime.txt").read_text().strip(),
                    "-I",
                    str(DESKTOP / "backend.py"),
                    "study-host",
                    "--release",
                    "study-recording",
                ],
                env=self.environment,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=log,
                text=True,
            )

    def send(self, action: str, **values: Json) -> str:
        """Return the reply line, which is empty when the host stopped."""
        self.process.stdin.write(
            json.dumps({"action": action, "workspace": str(self.workspace), **values})
            + "\n"
        )
        self.process.stdin.flush()
        return self.process.stdout.readline()

    def result(self, action: str, **values: Json) -> dict[str, Json]:
        line = self.send(action, **values)
        assert line, f"The host stopped at {action}."
        reply = json.loads(line)
        assert reply["ok"], reply
        return reply["result"]

    def begin(self) -> tuple[int, dict[str, Json]]:
        begun = self.result("study-begin", scope={"kind": "workspace"})
        assert begun["next"]["state"] == "Card", begun
        return begun["session"], begun["next"]

    def answer(self, session: int, presentation: int) -> str:
        return self.send(
            "study-answer",
            session=session,
            presentation=presentation,
            grade="good",
            timing=TIMING,
        )

    def stop(self) -> None:
        self.process.kill()
        self.process.wait()
        self.process.stdin.close()
        self.process.stdout.close()

    def reopen(self) -> None:
        self.stop()
        self.start()
        self.result("study-open")

    def refuse(self, database: str, table: str) -> None:
        """Make the database refuse each insert into one table."""
        with closing(sqlite3.connect(self.store / database)) as connection:
            connection.execute(
                f'create trigger refused before insert on "{table}" '
                "begin select raise(abort, 'refused by the test'); end"
            )
            connection.commit()

    def permit(self, database: str) -> None:
        with closing(sqlite3.connect(self.store / database)) as connection:
            connection.execute("drop trigger refused")
            connection.commit()

    def rows(self, query: str) -> list[tuple[str | int | float | None, ...]]:
        with closing(
            sqlite3.connect(f"file:{self.store / 'record.sqlite3'}?mode=ro", uri=True)
        ) as connection:
            return connection.execute(query).fetchall()

    def analysis(self, name: str) -> list[list[Json]]:
        """Run one analysis as the app does, and return its rows."""
        completed = subprocess.run(
            [
                (DESKTOP / "runtime.txt").read_text().strip(),
                "-I",
                str(DESKTOP / "backend.py"),
            ],
            input=json.dumps(
                {
                    "action": "analysis-run",
                    "record": str(self.store / "record.sqlite3"),
                    "name": name,
                }
            )
            + "\n",
            env=self.environment,
            stdout=subprocess.PIPE,
            text=True,
            check=True,
        )
        return json.loads(completed.stdout)["rows"]

    def reviews(self) -> int:
        """Count the entries of Anki's review log while no host runs."""
        with closing(
            sqlite3.connect(f"file:{self.store / 'collection.anki2'}?mode=ro", uri=True)
        ) as connection:
            return connection.execute("select count(*) from revlog").fetchone()[0]


def editor_view(study: Study) -> None:
    """A card open in the editor is in the record before it leaves the editor."""
    opened = study.result("study-view-start", card_id="first", deck="Cards.md")
    study.reopen()
    started = study.rows("select id, card_id, deck_path from editor_view_start")
    assert started == [(opened["view"], "first", "Cards.md")], started
    assert study.rows("select * from editor_view") == []
    later = study.result("study-view-start", card_id="second", deck="Cards.md")
    study.result("study-viewed", view=later["view"], shown_ms=4000, unfocused_ms=250)
    ended = study.rows(
        "select view_start, card_id, deck_path, shown_ms, unfocused_ms from editor_view"
    )
    assert ended == [(later["view"], "second", "Cards.md", 4000, 250)], ended


def reveal(study: Study) -> None:
    """A revealed back is in the record before the card gets a grade or an end."""
    _, card = study.begin()
    study.result("study-reveal", presentation=card["presentation"], reveal_ms=1500)
    study.reopen()
    revealed = study.rows("select presentation, reveal_ms from reveal")
    assert revealed == [(card["presentation"], 1500)], revealed
    assert study.rows("select * from presentation_end") == []
    assert study.rows("select * from response") == []
    _, unrevealed = study.begin()
    study.result(
        "study-presentation-end",
        presentation=unrevealed["presentation"],
        reveal_ms=None,
        unfocused_ms=0,
    )
    assert study.rows("select presentation, reveal_ms from reveal") == revealed


def grade_applied(study: Study) -> None:
    """A grade that Anki stored keeps its presentation and its times."""
    session, card = study.begin()
    study.refuse("record.sqlite3", "response")
    assert study.answer(session, card["presentation"]) == ""
    study.permit("record.sqlite3")
    study.reopen()
    responses = study.rows(
        "select presentation, card_id, grade, reveal_ms, grade_ms, unfocused_ms, recovered, "
        "after_interval_days, after_due, after_stability, after_difficulty from response"
    )
    assert responses == [
        (
            card["presentation"],
            card["card_id"],
            "good",
            *TIMING.values(),
            1,
            None,
            None,
            None,
            None,
        )
    ], responses
    reviewed = study.rows("select id from review where grade is not null")
    assert reviewed == [(card["presentation"],)], reviewed
    study.reopen()
    assert study.rows("select count(*) from response") == [(1,)]
    study.stop()
    assert study.reviews() == 1


def recovered_analysis(study: Study) -> None:
    """Each analysis counts a recovered grade of a review card once."""
    study.stop()
    with closing(Collection(str(study.store / "collection.anki2"))) as collection:
        collection.sched.set_due_date(collection.find_cards(""), "0")
    study.start()
    study.result("study-open")
    session, card = study.begin()
    study.refuse("record.sqlite3", "response")
    assert study.answer(session, card["presentation"]) == ""
    study.permit("record.sqlite3")
    study.reopen()
    study.stop()
    assert study.rows("select kind, recovered from review") == [("review", 1)]
    recall = study.analysis("recall_by_folder")
    assert [row[2:] for row in recall] == [[1, 0.0, TIMING["reveal_ms"]]], recall
    calibration = study.analysis("calibration")
    assert [(row[1], row[3]) for row in calibration] == [(1, 1.0)], calibration


def grade_not_applied(study: Study) -> None:
    """A grade that Anki did not store is not a response, and a later one is separate."""
    session, card = study.begin()
    study.stop()
    study.refuse("collection.anki2", "revlog")
    study.start()
    session, card = study.begin()
    assert study.answer(session, card["presentation"]) == ""
    study.stop()
    study.permit("collection.anki2")
    assert study.reviews() == 0
    study.start()
    study.result("study-open")
    intended = study.rows(
        "select presentation, grade, reveal_ms, grade_ms, unfocused_ms from grade_intent"
    )
    assert intended == [(card["presentation"], "good", *TIMING.values())], intended
    assert study.rows("select * from response") == []
    study.stop()
    with closing(Collection(str(study.store / "collection.anki2"))) as collection:
        queued = collection.sched.get_queued_cards(fetch_limit=1).cards[0]
        external = collection.get_card(queued.card.id)
        external.start_timer()
        collection.sched.answer_card(
            collection.sched.build_answer(
                card=external, states=queued.states, rating=CardAnswer.EASY
            )
        )
    study.start()
    study.result("study-open")
    responses = study.rows("select presentation, grade, recovered from response")
    assert responses == [(None, "easy", 1)], responses


def undo(study: Study) -> None:
    """A grade that Anki took back is undone in the record."""
    session, card = study.begin()
    assert json.loads(study.answer(session, card["presentation"]))["ok"]
    study.refuse("record.sqlite3", "undo")
    assert study.send("study-undo", session=session) == ""
    study.permit("record.sqlite3")
    study.reopen()
    undone = study.rows(
        "select r.presentation from undo u join response r on r.id = u.response"
    )
    assert undone == [(card["presentation"],)], undone
    study.reopen()
    assert study.rows("select count(*) from undo") == [(1,)]
    study.stop()
    assert study.reviews() == 0


def presentation_outcome(study: Study) -> None:
    """A presentation has one outcome: a grade, or one end with no grade."""

    def end(presentation: int) -> None:
        study.result(
            "study-presentation-end",
            presentation=presentation,
            reveal_ms=1500,
            unfocused_ms=0,
        )

    session, graded = study.begin()
    reply = json.loads(study.answer(session, graded["presentation"]))
    assert reply["ok"], reply
    ungraded = reply["result"]
    end(graded["presentation"])
    end(ungraded["presentation"])
    end(ungraded["presentation"])
    ended = study.rows("select presentation from presentation_end")
    assert ended == [(ungraded["presentation"],)], ended
    refused = json.loads(study.answer(session, ungraded["presentation"]))
    assert not refused["ok"], refused
    assert refused["error"]["kind"] == "StaleCard", refused
    assert study.rows("select presentation from response") == [
        (graded["presentation"],)
    ]


def lost_reply(study: Study) -> None:
    """A grade whose reply is lost is the only outcome when the user leaves the card."""
    session, card = study.begin()
    study.refuse("record.sqlite3", "presentation")
    assert study.answer(session, card["presentation"]) == ""
    study.permit("record.sqlite3")
    study.stop()
    study.start()
    study.result(
        "study-presentation-end",
        presentation=card["presentation"],
        reveal_ms=TIMING["reveal_ms"],
        unfocused_ms=TIMING["unfocused_ms"],
    )
    responses = study.rows("select presentation, grade, recovered from response")
    assert responses == [(card["presentation"], "good", 0)], responses
    assert study.rows("select * from presentation_end") == []


CASES = {
    case.__name__: case
    for case in (
        editor_view,
        reveal,
        grade_applied,
        recovered_analysis,
        grade_not_applied,
        undo,
        presentation_outcome,
        lost_reply,
    )
}


def main(artifacts: Path, names: list[str]) -> None:
    for name in names:
        directory = artifacts / name
        directory.mkdir()
        with tempfile.TemporaryDirectory(prefix="flashcards-recording-") as root:
            study = Study(Path(root), directory)
            try:
                CASES[name](study)
            finally:
                study.stop()


if __name__ == "__main__":
    with evidence(
        "study-recording", Path(__file__).parent / "fixtures" / "study"
    ) as artifacts:
        main(artifacts, sys.argv[1:] or list(CASES))
