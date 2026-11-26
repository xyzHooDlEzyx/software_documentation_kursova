import logging
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol

from django.contrib.auth import get_user_model
from django.db import connection, transaction

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class WorkoutCompleted:
    session_id: int
    user_id: int
    completed_at: datetime
    duration_min: Decimal
    scheduled_at: datetime | None = None
    user_program_id: int | None = None
    program_completed: bool = False


class WorkoutCompletedHandler(Protocol):
    def handle(self, event: WorkoutCompleted) -> None: ...


class HandlerDecorator:
    """Decorator: delegate workout-completed handling to an inner handler."""

    def __init__(self, inner: WorkoutCompletedHandler):
        self.inner = inner

    def handle(self, event: WorkoutCompleted) -> None:
        self.inner.handle(event)


class AfterCommitHandler(HandlerDecorator):
    """Decorator: defer a handler until the surrounding transaction commits."""

    def handle(self, event: WorkoutCompleted) -> None:
        transaction.on_commit(lambda: self.inner.handle(event))


class ErrorIsolatingHandler(HandlerDecorator):
    """Decorator: log handler failures without propagating them."""

    def handle(self, event: WorkoutCompleted) -> None:
        try:
            self.inner.handle(event)
        except Exception:
            logger.exception(
                "Optional workout-completed handler failed",
                extra={"session_id": event.session_id},
            )


class WorkoutCompletedDispatcher:
    def __init__(self):
        self.handlers: list[WorkoutCompletedHandler] = []

    def register(
        self, handler: WorkoutCompletedHandler, *, required: bool = True
    ) -> None:
        if not required:
            handler = AfterCommitHandler(ErrorIsolatingHandler(handler))
        self.handlers.append(handler)

    def dispatch(self, event: WorkoutCompleted) -> None:
        if not connection.in_atomic_block:
            raise RuntimeError("Required workout handlers need transaction.atomic().")
        User = get_user_model()
        User.objects.select_for_update(no_key=True).only("pk").get(pk=event.user_id)
        for handler in self.handlers:
            handler.handle(event)
