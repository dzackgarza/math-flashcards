"""Study actions that append to the learning record (research.md R12 and R13)."""

import json
from pathlib import PurePosixPath

import anki.collection
from anki.cards import CardId as AnkiCardId
from anki.scheduler.v3 import CardAnswer, QueuedCards, SchedulingState
from pydantic import TypeAdapter

from study.record import Presentation, Response
from study.store import Store, deck_name
from study.sync import DeckState
from study.values import (
    AnswerRequest,
    Begun,
    Counts,
    GradeLabels,
    PresentationEndRequest,
    Queue,
    RevealRequest,
    Scope,
    StudyCard,
    StudyError,
    StudyFailure,
    StudyFinished,
    StudyNext,
    StudyReady,
    Value,
    ViewedRequest,
    ViewStarted,
    ViewStartRequest,
)

QUEUES: dict[int, Queue] = {
    QueuedCards.NEW: "new",
    QueuedCards.LEARNING: "learning",
    QueuedCards.REVIEW: "review",
}


def stale() -> StudyFailure:
    return StudyFailure(
        StudyError(
            kind="StaleCard",
            message="This presentation is no longer current. Fetch the current card.",
        )
    )


def select_scope(store: Store, kind: str, path: str | None) -> None:
    name = deck_name(path or "")
    paths = store.collection.get_config("native_decks", {})
    known = kind == "workspace" or (
        path in paths
        if kind == "deck"
        else any(p.startswith(path + "/") for p in paths)
    )
    deck = store.collection.decks.by_name(name)
    if deck is None or not known:
        raise StudyFailure(
            StudyError(
                kind="UnknownScope",
                message=f"No study cards in {path or 'this workspace'}.",
            )
        )
    store.collection.decks.select(deck["id"])


def select_session(store: Store, session: int) -> None:
    scope = store.record.connection.execute(
        "select scope_kind, scope_path from session where id=? and id not in (select session from session_end)",
        (session,),
    ).fetchone()
    if scope is None:
        raise stale()
    select_scope(store, *scope)


def interval(state: SchedulingState) -> int:
    normal = state.normal
    match normal.WhichOneof("kind"):
        case "learning":
            return normal.learning.scheduled_secs
        case "relearning":
            return normal.relearning.learning.scheduled_secs
        case "review":
            return normal.review.scheduled_days * 86400
        case _:
            raise ValueError("Anki offered a state without a review interval.")


def begin(store: Store, scope: Scope) -> Begun:
    path = None if scope.kind == "workspace" else scope.path
    select_scope(store, scope.kind, path)
    session = store.record.session(scope.kind, path)
    return Begun(session=session, next=next_card(store, session))


def record_scheduler_tags(store: Store, card_id: str, note_tags: list[str]) -> None:
    """Write a tags change when Anki's scheduler adds or removes `leech` (FR-045)."""
    deck, content, recorded = store.record.connection.execute(
        "select to_deck, content, tags from card_change where card_id=? order by id desc limit 1",
        (card_id,),
    ).fetchone()
    before = json.loads(recorded)
    tags = sorted(
        {tag for tag in before if tag != "leech"}
        | ({"leech"} if "leech" in note_tags else set())
    )
    if tags != before:
        store.record.card_change(card_id, "tags", deck, deck, content, tags)


def undoable(store: Store) -> bool:
    return (
        bool(store.grade_responses)
        and store.collection.undo_status().undo
        == store.collection.tr.actions_answer_card()
    )


def undo(store: Store, session: int) -> StudyNext:
    select_session(store, session)
    if not undoable(store):
        raise stale()
    restored = store.collection.undo()
    response = store.grade_responses.pop(restored.counter)
    store.record.undo(response)
    (card_id, revlog_cid) = store.record.connection.execute(
        "select card_id, revlog_cid from response where id=?", (response,)
    ).fetchone()
    record_scheduler_tags(
        store, card_id, store.collection.get_card(AnkiCardId(revlog_cid)).note().tags
    )
    return next_card(store, session)


def finished_content(store: Store, counts: Counts, leech: bool) -> StudyFinished:
    collection = store.collection
    info = collection.sched.congratulations_info()
    return StudyFinished(
        studied_today=collection.studied_today(),
        next_learning_seconds=info.secs_until_next_learn
        if info.learn_remaining
        else None,
        learning_later=info.learn_remaining,
        review_limit_reached=info.review_remaining,
        new_limit_reached=info.new_remaining,
        leech=leech,
        counts=counts,
        undoable=undoable(store),
    )


def finished(store: Store, scope: Scope) -> StudyFinished | StudyReady:
    select_scope(store, scope.kind, None if scope.kind == "workspace" else scope.path)
    queue = store.collection.sched.get_queued_cards(fetch_limit=1)
    if queue.cards:
        return StudyReady()
    counts = Counts(
        new=queue.new_count, learning=queue.learning_count, review=queue.review_count
    )
    return finished_content(store, counts, False)


def next_card(store: Store, session: int, leech: bool = False) -> StudyNext:
    select_session(store, session)
    collection: anki.collection.Collection = store.collection
    queue = collection.sched.get_queued_cards(fetch_limit=1)
    counts = Counts(
        new=queue.new_count, learning=queue.learning_count, review=queue.review_count
    )
    if not queue.cards:
        return finished_content(store, counts, leech)
    queued = queue.cards[0]
    card = collection.get_card(AnkiCardId(queued.card.id))
    card_id = card.note().guid
    decks = TypeAdapter(dict[str, DeckState]).validate_python(
        collection.get_config("native_decks", {})
    )
    path, deck = next(
        (path, deck) for path, deck in decks.items() if card_id in deck.cards
    )
    content, tags = store.record.connection.execute(
        "select content, tags from card_change where card_id=? order by id desc limit 1",
        (card_id,),
    ).fetchone()
    front, back, assets = store.record.connection.execute(
        "select front, back, assets from content where id=?", (content,)
    ).fetchone()
    media = {
        name: str(store.directory / "record-media" / digest)
        for name, digest in store.record.connection.execute(
            "select name, digest from media where content=?", (content,)
        )
    }
    labels = GradeLabels(
        **dict(
            zip(
                ("again", "hard", "good", "easy"),
                collection.sched.describe_next_states(queued.states),
                strict=True,
            )
        )
    )
    position = store.record.connection.execute(
        "select count(*) + 1 from presentation where session=?", (session,)
    ).fetchone()[0]
    kind = queued.states.current.normal.WhichOneof("kind")
    assert kind is not None
    memory = card.memory_state
    stats = collection.card_stats_data(card.id)
    settings = store.opened().settings
    parameters = store.record.connection.execute(
        "select max(id) from parameter_set"
    ).fetchone()[0]
    facts = Presentation(
        session=session,
        position=position,
        card_id=card_id,
        content=content,
        deck_path=path,
        folder=str(PurePosixPath(path).parent) if "/" in path else "",
        deck_title=deck.title,
        tags=tags,
        kind=kind,
        scheduler_day=collection.sched.today,
        before_interval_days=card.ivl,
        before_due=card.due,
        before_reps=card.reps,
        before_lapses=card.lapses,
        before_stability=memory.stability if memory else None,
        before_difficulty=memory.difficulty if memory else None,
        before_retrievability=stats.fsrs_retrievability
        if stats.HasField("fsrs_retrievability")
        else None,
        offer_again_s=interval(queued.states.again),
        offer_hard_s=interval(queued.states.hard),
        offer_good_s=interval(queued.states.good),
        offer_easy_s=interval(queued.states.easy),
        labels=labels.model_dump_json(),
        desired_retention=settings.desired_retention,
        parameter_set=parameters,
        new_per_day=settings.new_per_day,
        reviews_per_day=settings.reviews_per_day,
    )
    presentation = store.record.presentation(facts)
    return StudyCard(
        presentation=presentation,
        card_id=card_id,
        deck=path,
        front=front,
        back=back,
        assets=assets,
        media=media,
        references=dict(
            store.record.connection.execute(
                "select label, name from image_reference where content=?", (content,)
            )
        ),
        labels=labels,
        counts=counts,
        queue=QUEUES[queued.queue],
        leech=leech,
        undoable=undoable(store),
    )


def answer(store: Store, request: AnswerRequest) -> StudyNext:
    select_session(store, request.session)
    collection = store.collection
    latest = store.record.connection.execute(
        "select id, card_id, content from presentation where session=? order by id desc limit 1",
        (request.session,),
    ).fetchone()
    queue = collection.sched.get_queued_cards(fetch_limit=1)
    if latest is None or latest[0] != request.presentation or not queue.cards:
        raise stale()
    (content,) = store.record.connection.execute(
        "select content from card_change where card_id=? order by id desc limit 1",
        (latest[1],),
    ).fetchone()
    if content != latest[2]:
        raise stale()
    queued = queue.cards[0]
    card = collection.get_card(AnkiCardId(queued.card.id))
    if card.note().guid != latest[1] or store.record.outcome(request.presentation):
        raise stale()
    ratings = {
        "again": CardAnswer.AGAIN,
        "hard": CardAnswer.HARD,
        "good": CardAnswer.GOOD,
        "easy": CardAnswer.EASY,
    }
    card.start_timer()
    answer = collection.sched.build_answer(
        card=card, states=queued.states, rating=ratings[request.grade]
    )
    answer.milliseconds_taken = min(
        request.timing.reveal_ms + request.timing.grade_ms, card.time_limit()
    )
    store.record.grade_intent(
        request.presentation,
        request.grade,
        request.timing.reveal_ms,
        request.timing.grade_ms,
        request.timing.unfocused_ms,
        answer.answered_at_millis,
    )
    collection.sched.answer_card(answer)
    leech = collection.sched.state_is_leech(answer.new_state)
    after = collection.get_card(card.id)
    row = collection.db.first(
        "select id,cid,usn,ease,ivl,lastIvl,factor,time,type from revlog where cid=? order by id desc limit 1",
        card.id,
    )
    assert row is not None
    memory = after.memory_state
    response = store.record.response(
        Response(
            presentation=request.presentation,
            card_id=latest[1],
            grade=request.grade,
            reveal_ms=request.timing.reveal_ms,
            grade_ms=request.timing.grade_ms,
            unfocused_ms=request.timing.unfocused_ms,
            after_interval_days=after.ivl,
            after_due=after.due,
            after_stability=memory.stability if memory else None,
            after_difficulty=memory.difficulty if memory else None,
            recovered=False,
            revlog_id=row[0],
            revlog_cid=row[1],
            revlog_usn=row[2],
            revlog_ease=row[3],
            revlog_ivl=row[4],
            revlog_last_ivl=row[5],
            revlog_factor=row[6],
            revlog_time_ms=row[7],
            revlog_type=row[8],
        )
    )
    store.grade_responses[collection.undo_status().last_step] = response
    record_scheduler_tags(store, latest[1], after.note().tags)
    return next_card(store, request.session, leech)


def end(store: Store, session: int) -> Value:
    select_session(store, session)
    finished = not store.collection.sched.get_queued_cards(fetch_limit=1).cards
    store.record.session_end(session, "finished" if finished else "left")
    return Value()


def reveal(store: Store, request: RevealRequest) -> Value:
    if (
        store.record.connection.execute(
            "select 1 from reveal where presentation=?", (request.presentation,)
        ).fetchone()
        is None
    ):
        store.record.reveal(request.presentation, request.reveal_ms)
    return Value()


def presentation_end(store: Store, request: PresentationEndRequest) -> Value:
    if not store.record.outcome(request.presentation):
        store.record.presentation_end(
            request.presentation, request.reveal_ms, request.unfocused_ms
        )
    return Value()


def view_start(store: Store, request: ViewStartRequest) -> ViewStarted:
    return ViewStarted(
        view=store.record.editor_view_start(request.card_id, request.deck)
    )


def viewed(store: Store, request: ViewedRequest) -> Value:
    connection = store.record.connection
    started = connection.execute(
        "select card_id, deck_path from editor_view_start where id=?", (request.view,)
    ).fetchone()
    if started is None:
        raise stale()
    if (
        connection.execute(
            "select 1 from editor_view where view_start=?", (request.view,)
        ).fetchone()
        is None
    ):
        store.record.editor_view(
            *started, request.shown_ms, request.unfocused_ms, request.view
        )
    return Value()
