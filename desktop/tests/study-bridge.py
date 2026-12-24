# /// script
# requires-python = ">=3.12"
# dependencies = ["psutil"]
# ///
"""The development bridge answers after the study core stops during a request."""

import json
import os
import subprocess
import tempfile
from concurrent.futures import Future, ThreadPoolExecutor
from http.client import HTTPConnection
from pathlib import Path

from app_processes import app_processes, wait_for_app
from evidence import evidence

DESKTOP = Path(__file__).resolve().parents[1]
PORT = 1422
MORE_THAN_THE_PIPE_HOLDS = 4_000_000


def post(**payload: str) -> int:
    connection = HTTPConnection("127.0.0.1", PORT)
    connection.request(
        "POST", "/api/request", json.dumps(payload), {"x-flashcards": "1"}
    )
    response = connection.getresponse()
    response.read()
    connection.close()
    return response.status


def answered(request: Future[int]) -> int:
    failure = request.exception()
    assert failure is None, f"The bridge gave no answer: {failure!r}"
    return request.result()


def core_stops_during_write(root: Path, workspace: Path) -> None:
    assert post(action="study-open", workspace=str(workspace)) == 200
    (core,) = [
        process
        for process in app_processes(root / "state")
        if "study-host" in process.cmdline()
    ]
    core.suspend()
    with ThreadPoolExecutor() as requests:
        unread = requests.submit(
            post, action="study-open", workspace="w" * MORE_THAN_THE_PIPE_HOLDS
        )
        assert post(action="asset-version") == 200
        assert not unread.done()
        core.kill()
        assert answered(unread) == 500
        reopened = requests.submit(post, action="study-open", workspace=str(workspace))
        assert answered(reopened) == 200


def main(artifacts: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="flashcards-study-bridge-") as directory:
        root = Path(directory)
        workspace = root / "workspace"
        workspace.mkdir()
        with (artifacts / "server.log").open("w") as log:
            bridge = subprocess.Popen(
                [
                    "bunx",
                    "vite",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(PORT),
                    "--strictPort",
                    "--bypass-lock",
                ],
                cwd=DESKTOP,
                env=os.environ
                | {
                    "XDG_DATA_HOME": str(root / "data"),
                    "XDG_STATE_HOME": str(root / "state"),
                    "XDG_CACHE_HOME": str(root / "cache"),
                    "FLASHCARDS_WORKSPACE": "",
                },
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        try:
            subprocess.run(
                ["bunx", "wait-on", "-t", "30000", f"http-get://127.0.0.1:{PORT}"],
                cwd=DESKTOP,
                check=True,
            )
            core_stops_during_write(root, workspace)
        finally:
            bridge.terminate()
            bridge.wait(timeout=10)
            wait_for_app(root / "state")


if __name__ == "__main__":
    with evidence(
        "study-bridge", Path(__file__).parent / "fixtures" / "study"
    ) as artifacts:
        main(artifacts)
