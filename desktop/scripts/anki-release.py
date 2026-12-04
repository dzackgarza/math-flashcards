"""Print the installed release of anki beside the release of spec.md, External sources."""

import re
from importlib.metadata import version
from pathlib import Path

SPEC = Path(__file__).resolve().parents[2] / "specs/001-in-app-review/spec.md"

expected = re.search(r"^\| Anki \| Release ([0-9.]+),", SPEC.read_text(), re.M)
assert expected is not None, f"{SPEC} names no Anki release in External sources."
installed = version("anki")
print(f"anki: installed {installed}; spec.md, External sources: {expected[1]}")
if installed != expected[1]:
    print(
        f"anki {installed} differs from the release of spec.md, External sources "
        f"({expected[1]}). A failure of the Interface tests can come from the new release."
    )
