"""Print the JSON Schema of the Study bridge contract from the models of the host."""

import json

from pydantic import TypeAdapter
from pydantic.json_schema import GenerateJsonSchema

from study import values


requests = {"Request": values.Request, "Settings": values.Settings}
results = {
    "StudyOpen": values.StudyOpen,
    "StudyNext": values.StudyNext,
    "StudyReread": values.StudyReread,
    "Begun": values.Begun,
    "DeckCounts": values.DeckCounts,
    "SyncResult": values.SyncResult,
    "ViewStarted": values.ViewStarted,
    "Fit": values.Fit,
    "StoreCopy": values.StoreCopy,
    "StudyError": values.StudyError,
    "Value": values.Value,
    "DeckPath": values.DeckPath,
}
references, definitions = TypeAdapter.json_schemas(
    [
        *((name, "validation", TypeAdapter(value)) for name, value in requests.items()),
        *(
            (name, "serialization", TypeAdapter(value))
            for name, value in results.items()
        ),
    ]
)
properties = {name: reference for (name, _), reference in references.items()}
print(
    json.dumps(
        {
            "$schema": GenerateJsonSchema.schema_dialect,
            "type": "object",
            "additionalProperties": False,
            "required": list(properties),
            "properties": properties,
            **definitions,
        },
        indent=2,
    )
)
