from datetime import datetime
from datetime import timezone as dt_timezone
from decimal import Decimal
from unittest.mock import Mock, patch

from engagement.events import (
    AfterCommitHandler,
    ErrorIsolatingHandler,
    HandlerDecorator,
    WorkoutCompleted,
)


def event():
    return WorkoutCompleted(
        session_id=7,
        user_id=11,
        completed_at=datetime(2026, 11, 26, tzinfo=dt_timezone.utc),
        duration_min=Decimal("30"),
    )


def test_handler_decorator_delegates():
    inner = Mock()
    current = event()
    HandlerDecorator(inner).handle(current)
    inner.handle.assert_called_once_with(current)


def test_after_commit_decorator_defers_handler():
    inner = Mock()
    current = event()
    with patch("engagement.events.transaction.on_commit") as on_commit:
        AfterCommitHandler(inner).handle(current)
    inner.handle.assert_not_called()
    callback = on_commit.call_args.args[0]
    callback()
    inner.handle.assert_called_once_with(current)


def test_error_isolating_decorator_logs_and_swallows(caplog):
    inner = Mock()
    inner.handle.side_effect = RuntimeError("failure")
    ErrorIsolatingHandler(inner).handle(event())
    assert "Optional workout-completed handler failed" in caplog.text


def test_decorators_stack_for_deferred_isolated_execution(caplog):
    inner = Mock()
    inner.handle.side_effect = RuntimeError("failure")
    current = event()
    handler = AfterCommitHandler(ErrorIsolatingHandler(inner))
    with patch("engagement.events.transaction.on_commit") as on_commit:
        handler.handle(current)
    on_commit.call_args.args[0]()
    inner.handle.assert_called_once_with(current)
    assert "Optional workout-completed handler failed" in caplog.text
