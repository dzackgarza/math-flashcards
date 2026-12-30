# /// script
# requires-python = ">=3.12"
# dependencies = ["anki"]
# ///

import hashlib
import json
import os
import sqlite3
import subprocess
import tempfile
import time
from contextlib import closing
from pathlib import Path

from anki.cards_pb2 import FsrsMemoryState
from anki.collection import Collection
from anki.deck_config_pb2 import DeckConfig
from anki.decks import DeckConfigId, DeckId
from evidence import evidence

PARAMETERS = [
    0.212,
    1.2931,
    2.3065,
    8.2956,
    6.4133,
    0.8334,
    3.0194,
    0.001,
    1.8722,
    0.1666,
    0.796,
    1.4835,
    0.0614,
    0.2629,
    1.6483,
    0.6014,
    1.8729,
    0.5425,
    0.0912,
    0.0658,
    0.1542,
]
Config = DeckConfig.Config
type Json = str | int | float | bool | None | list[Json] | dict[str, Json]


def host(
    desktop: Path, root: Path, artifacts: Path, requests: list[dict[str, Json]]
) -> list[dict[str, Json]]:
    result = subprocess.run(
        [
            (desktop / "runtime.txt").read_text().strip(),
            "-I",
            str(desktop / "backend.py"),
            "study-host",
            "--release",
            "study-core",
        ],
        input="".join(json.dumps(request) + "\n" for request in requests),
        env=os.environ
        | {
            "HOME": str(root),
            "XDG_DATA_HOME": str(root / "data"),
            "XDG_STATE_HOME": str(root / "state"),
            "XDG_CACHE_HOME": str(root / "cache"),
            "XDG_CONFIG_HOME": str(root / "config"),
        },
        text=True,
        capture_output=True,
    )
    (artifacts / "host.log").write_text(result.stderr)
    assert result.returncode == 0, result.stderr
    replies = [json.loads(line) for line in result.stdout.splitlines()]
    assert all(reply["ok"] for reply in replies), replies
    return [reply["result"] for reply in replies]


def new_store(desktop: Path, root: Path, artifacts: Path) -> Path:
    workspace = root / "workspace"
    workspace.mkdir()
    [opened] = host(
        desktop,
        root,
        artifacts,
        [{"action": "study-open", "workspace": str(workspace)}],
    )
    return Path(opened["store"])


def sync_request(
    desktop: Path, workspace: Path, name: str, cards: list[dict[str, Json]]
) -> dict[str, Json]:
    return {
        "action": "study-sync",
        "workspace": str(workspace),
        "assets": json.loads((desktop / "assets.json").read_text())["identity"],
        "paths": [name],
        "decks": [
            {
                "path": name,
                "source_hash": hashlib.sha256(
                    (workspace / name).read_bytes()
                ).hexdigest(),
                "title": Path(name).stem,
                "tags": [],
                "cards": cards,
            }
        ],
    }


def remote_image(desktop: Path, root: Path, artifacts: Path) -> None:
    workspace = root / "workspace"
    image = "https://i.imgur.com/8H2HQKO.png"
    front = f"Recall ![Diagram]({image}) and ![Figure][shape]"
    (workspace / "Remote.md").write_text(f"{front}\n\n[shape]: {image}\n")
    opened, synced = host(
        desktop,
        root,
        artifacts,
        [
            {"action": "study-open", "workspace": str(workspace)},
            sync_request(
                desktop,
                workspace,
                "Remote.md",
                [
                    {
                        "id": "remote-image",
                        "front": front,
                        "back": "Answer",
                        "tags": [],
                        "media": [image],
                        "references": {"SHAPE": image},
                    }
                ],
            ),
        ],
    )
    assert synced["failed"] == [], synced
    assert synced["changed_cards"] == ["remote-image"], synced
    with closing(sqlite3.connect(opened["record"])) as record:
        references = record.execute(
            "select label, name from image_reference"
        ).fetchall()
        retained = record.execute("select name from media").fetchall()
    assert references == [("SHAPE", image)], references
    assert retained == [], retained


def blocked_decks(desktop: Path, root: Path, artifacts: Path) -> None:
    """A deck that waits is told apart from one that a duplicate stops."""
    root.mkdir()
    new_store(desktop, root, artifacts)
    workspace = root / "workspace"
    names = ["Changed.md", "Owner.md", "Second.md"]

    def request(name: str, card: str) -> dict[str, Json]:
        value = sync_request(
            desktop,
            workspace,
            name,
            [
                {
                    "id": card,
                    "front": name,
                    "back": "Answer",
                    "tags": [],
                    "media": [],
                    "references": {},
                }
            ],
        )
        return value | {"paths": names}

    for name in names:
        (workspace / name).write_text(f"{name}\n")
    accepted = [request("Changed.md", "own"), request("Owner.md", "shared")]
    duplicate = request("Second.md", "shared")
    opening = {"action": "study-open", "workspace": str(workspace)}
    _, first, second = host(desktop, root, artifacts, [opening, *accepted])
    assert first["pending"] == ["Owner.md", "Second.md"], first
    assert second["pending"] == ["Second.md"], second
    (workspace / "Changed.md").write_text("Changed.md, saved again\n")
    _, stopped = host(desktop, root, artifacts, [opening, duplicate])
    assert stopped["duplicates"] == [
        {
            "path": "Second.md",
            "card_id": "shared",
            "paths": ["Owner.md", "Second.md"],
        }
    ], stopped
    assert stopped["pending"] == ["Changed.md", "Second.md"], stopped
    late = request("Changed.md", "own")
    (workspace / "Changed.md").write_text("Changed.md, saved after the read\n")
    _, waiting = host(desktop, root, artifacts, [opening, late])
    assert waiting["pending"] == ["Changed.md", "Second.md"], waiting
    assert waiting["failed"] == [], waiting


def leech_event(desktop: Path, root: Path, artifacts: Path) -> None:
    """`leech` is Anki's event for one grade, not the tag that the card keeps."""
    root.mkdir()
    store = new_store(desktop, root, artifacts)
    workspace = root / "workspace"
    (workspace / "Leech.md").write_text("Six cards.\n")
    lapses = {
        "nine": 8,
        "ten": 9,
        "eleven": 10,
        "eight": 7,
        "thirteen": 12,
        "twelve": 11,
    }
    host(
        desktop,
        root,
        artifacts,
        [
            {"action": "study-open", "workspace": str(workspace)},
            sync_request(
                desktop,
                workspace,
                "Leech.md",
                [
                    {
                        "id": name,
                        "front": name,
                        "back": "Answer",
                        "tags": [],
                        "media": [],
                        "references": {},
                    }
                    for name in lapses
                ],
            ),
        ],
    )
    with closing(Collection(str(store / "collection.anki2"))) as collection:
        preset = collection.decks.get_config(DeckConfigId(1))
        preset["lapse"]["delays"] = []
        collection.decks.update_config(preset)
        for card_id in collection.find_cards(""):
            card = collection.get_card(card_id)
            note = card.note()
            elapsed = 60 - 10 * list(lapses).index(note.guid)
            card.type = card.queue = 2
            card.ivl = 10
            card.due = collection.sched.today
            card.reps = 20
            card.lapses = lapses[note.guid]
            card.memory_state = FsrsMemoryState(stability=10, difficulty=5)
            card.last_review_time = int(time.time()) - elapsed * 86400
            collection.update_card(card)
            if card.lapses >= 8:
                note.tags = ["leech"]
                collection.update_note(note)
    _, begun, *following = host(
        desktop,
        root,
        artifacts,
        [
            {"action": "study-open", "workspace": str(workspace)},
            {
                "action": "study-begin",
                "workspace": str(workspace),
                "scope": {"kind": "workspace"},
            },
        ]
        + [
            {
                "action": "study-answer",
                "workspace": str(workspace),
                "session": 1,
                "presentation": presentation,
                "grade": "again",
                "timing": {"reveal_ms": 1000, "grade_ms": 1000, "unfocused_ms": 0},
            }
            for presentation in range(1, len(lapses) + 1)
        ],
    )
    offered = [reply["card_id"] for reply in [begun["next"], *following[:-1]]]
    assert offered == list(lapses), offered
    assert begun["next"]["leech"] is False, begun
    assert following[-1]["state"] == "Finished", following[-1]
    events = dict(zip(offered, [reply["leech"] for reply in following], strict=True))
    assert events == {
        "nine": False,
        "ten": False,
        "eleven": False,
        "eight": True,
        "thirteen": False,
        "twelve": True,
    }, events


def scheduler_settings(collection: Collection) -> None:
    update = collection.decks.get_deck_configs_for_update(DeckId(1))
    config = next(item.config for item in update.all_config if item.config.id == 1)
    settings = config.config
    assert update.fsrs is True
    assert [round(value, 4) for value in settings.fsrs_params_6] == PARAMETERS
    assert list(settings.fsrs_params_6) == list(update.defaults.config.fsrs_params_6)
    assert settings.new_per_day == 20
    assert settings.reviews_per_day == 200
    assert round(settings.desired_retention, 6) == 0.9
    assert list(settings.learn_steps) == [1.0, 10.0]
    assert list(settings.relearn_steps) == [10.0]
    preferences = collection._backend.get_preferences()
    assert preferences.scheduling.learn_ahead_secs == 1200
    assert settings.maximum_review_interval == 36500
    assert settings.review_order == Config.REVIEW_CARD_ORDER_RETRIEVABILITY_ASCENDING
    assert settings.new_mix == Config.REVIEW_MIX_MIX_WITH_REVIEWS
    assert settings.interday_learning_mix == Config.REVIEW_MIX_MIX_WITH_REVIEWS
    assert settings.new_card_gather_priority == Config.NEW_CARD_GATHER_PRIORITY_DECK
    assert settings.new_card_sort_order == Config.NEW_CARD_SORT_ORDER_TEMPLATE
    assert settings.new_card_insert_order == Config.NEW_CARD_INSERT_ORDER_DUE
    assert update.apply_all_parent_limits is True
    assert update.new_cards_ignore_review_limit is False
    assert not (
        settings.bury_new or settings.bury_reviews or settings.bury_interday_learning
    )
    assert preferences.scheduling.rollover == 4
    assert settings.leech_threshold == 8
    assert settings.leech_action == Config.LEECH_ACTION_TAG_ONLY
    assert settings.cap_answer_time_to_secs == 9999
    backups = preferences.backups
    assert (
        backups.minimum_interval_mins,
        backups.daily,
        backups.weekly,
        backups.monthly,
    ) == (30, 12, 10, 9)


def main(artifacts: Path) -> None:
    desktop = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="flashcards-study-core-") as directory:
        store = new_store(desktop, Path(directory), artifacts)
        collection = Collection(str(store / "collection.anki2"))
        try:
            scheduler_settings(collection)
        finally:
            collection.close()
        remote_image(desktop, Path(directory), artifacts)
        blocked_decks(desktop, Path(directory) / "blocked", artifacts)
        leech_event(desktop, Path(directory) / "leech", artifacts)


if __name__ == "__main__":
    with evidence(
        "study-core", Path(__file__).parent / "fixtures" / "study"
    ) as artifacts:
        main(artifacts)
