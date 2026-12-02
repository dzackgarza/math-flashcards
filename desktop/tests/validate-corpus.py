import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main() -> None:
    from backend import Request, TypeAdapter, dispatch

    inputs = json.load(sys.stdin)
    adapter = TypeAdapter(Request)
    for path in inputs["paths"]:
        request = adapter.validate_python(
            {
                "action": "validate",
                "workspace": inputs["workspace"],
                "path": path,
                "generation": 0,
            }
        )
        try:
            print(dispatch(request).model_dump_json(), flush=True)
        except Exception as error:
            raise RuntimeError(path) from error


if __name__ == "__main__":
    main()
