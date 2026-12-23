"""One request per line; one writer of each workspace's learning data."""

import sys
from contextlib import closing
from pathlib import Path

from diagnostics import Diagnostics
from pydantic import TypeAdapter, ValidationError

from study.session import (
    answer,
    begin,
    end,
    finished,
    next_card,
    presentation_end,
    reveal,
    undo,
    view_start,
    viewed,
)
from study.settings import apply_fit, fit, set_settings
from study.store import Stores
from study.sync import sync
from study.values import (
    AnswerRequest,
    ApplyFitRequest,
    AttachRequest,
    BeginRequest,
    CopyRequest,
    Existing,
    New,
    PresentationEndRequest,
    Request,
    RevealRequest,
    SessionRequest,
    SettingsRequest,
    StudyError,
    StudyFailure,
    SyncRequest,
    Value,
    ViewedRequest,
    ViewStartRequest,
    WorkspaceRequest,
)


def main(*, release: str) -> None:
    with closing(Diagnostics("study-host", release)) as diagnostics:
        with diagnostics.operation("startup"):
            stores = Stores(release)
            requests = TypeAdapter(Request)
        try:
            for line in sys.stdin:
                try:
                    with diagnostics.operation("request", line) as details:
                        request = requests.validate_json(line)
                        workspace = str(Path(request.workspace).resolve(strict=True))
                        details["action"] = request.action
                        details["workspace"] = workspace
                        match request:
                            case WorkspaceRequest(action="study-open"):
                                result = stores.open(workspace)
                            case AttachRequest(choice=Existing(store=identity)):
                                result = stores.attach(workspace, identity)
                            case AttachRequest(choice=New()):
                                result = stores.create(workspace).opened()
                            case (
                                SyncRequest()
                                | BeginRequest()
                                | AnswerRequest()
                                | PresentationEndRequest()
                                | RevealRequest()
                                | ViewStartRequest()
                                | ViewedRequest()
                                | SessionRequest()
                                | SettingsRequest()
                                | ApplyFitRequest()
                                | CopyRequest()
                                | WorkspaceRequest(action="study-counts")
                                | WorkspaceRequest(action="study-fit")
                                | WorkspaceRequest(action="study-close-fit")
                            ):
                                store = stores.attached(workspace)
                                if store is None:
                                    raise StudyFailure(
                                        StudyError(
                                            kind="UnknownStore",
                                            message="Attach a study store before synchronizing cards.",
                                        )
                                    )
                                match request:
                                    case SyncRequest():
                                        result = sync(store, Path(workspace), request)
                                    case WorkspaceRequest(action="study-counts"):
                                        result = store.counts()
                                    case BeginRequest(action="study-finished"):
                                        result = finished(store, request.scope)
                                    case BeginRequest():
                                        result = begin(store, request.scope)
                                    case SettingsRequest():
                                        result = set_settings(store, request.settings)
                                    case WorkspaceRequest(action="study-fit"):
                                        result = fit(store)
                                    case WorkspaceRequest(action="study-close-fit"):
                                        store.pending_fit = None
                                        result = Value()
                                    case ApplyFitRequest():
                                        result = apply_fit(store, request.parameters)
                                    case CopyRequest():
                                        result = store.copy(request.directory)
                                    case AnswerRequest():
                                        result = answer(store, request)
                                    case PresentationEndRequest():
                                        result = presentation_end(store, request)
                                    case RevealRequest():
                                        result = reveal(store, request)
                                    case ViewStartRequest():
                                        result = view_start(store, request)
                                    case ViewedRequest():
                                        result = viewed(store, request)
                                    case SessionRequest(action="study-next"):
                                        result = next_card(store, request.session)
                                    case SessionRequest(action="study-undo"):
                                        result = undo(store, request.session)
                                    case SessionRequest(action="study-end"):
                                        result = end(store, request.session)
                                    case _:
                                        raise NotImplementedError(request.action)
                            case _:
                                raise NotImplementedError(
                                    f"Study action is not implemented: {request.action}"
                                )
                except ValidationError as error:
                    if not all(
                        item["loc"][:2] == ("study-set-settings", "settings")
                        for item in error.errors()
                    ):
                        raise
                    invalid = StudyError(kind="InvalidSettings", message=str(error))
                    print(
                        '{"ok":false,"error":' + invalid.model_dump_json() + "}",
                        flush=True,
                    )
                except StudyFailure as error:
                    print(
                        '{"ok":false,"error":' + error.error.model_dump_json() + "}",
                        flush=True,
                    )
                else:
                    print(
                        '{"ok":true,"result":' + result.model_dump_json() + "}",
                        flush=True,
                    )
        finally:
            with diagnostics.operation("shutdown"):
                stores.close()
