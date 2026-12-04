"""The processes of the app that use one XDG state directory."""

from pathlib import Path

import psutil


def app_processes(state: Path) -> list[psutil.Process]:
    found = []
    for process in psutil.process_iter():
        try:
            if process.environ().get("XDG_STATE_HOME") == str(state):
                found.append(process)
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    return found


def wait_for_app(state: Path) -> None:
    _, alive = psutil.wait_procs(app_processes(state), timeout=30)
    assert alive == [], [process.cmdline() for process in alive]
