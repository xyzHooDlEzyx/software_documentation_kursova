"""State objects for the personal program lifecycle."""

from abc import ABC
from datetime import datetime
from decimal import Decimal

from rest_framework.exceptions import ValidationError

from .errors import InvalidProgramState, PlannedSessionsExist
from .models import UserProgram, UserProgramStatus


class ProgramState(ABC):
    """State: default forbidden behaviour of a personal program."""

    def ensure_editable(self) -> None:
        raise InvalidProgramState()

    def ensure_can_schedule(self) -> None:
        raise InvalidProgramState()

    def activate(
        self,
        lifecycle: "ProgramLifecycle",
        *,
        initial_count: int,
        now: datetime,
    ) -> None:
        raise InvalidProgramState()

    def archive(
        self, lifecycle: "ProgramLifecycle", *, has_planned_sessions: bool
    ) -> None:
        raise InvalidProgramState()

    def accepts_workouts(self) -> bool:
        return False

    def complete(
        self,
        lifecycle: "ProgramLifecycle",
        *,
        completed_at: datetime,
        total: int,
        completed: int,
    ) -> bool:
        return False


class DraftProgramState(ProgramState):
    """State: behaviour of a draft program."""

    def ensure_editable(self) -> None:
        return None

    def ensure_can_schedule(self) -> None:
        return None

    def activate(
        self,
        lifecycle: "ProgramLifecycle",
        *,
        initial_count: int,
        now: datetime,
    ) -> None:
        if initial_count < 1:
            raise ValidationError(
                {"non_field_errors": ["Для активації потрібен хоча б один слот."]}
            )
        program = lifecycle.program
        program.status = UserProgramStatus.ACTIVE
        program.activated_at = now
        program.bonus_target_sessions = max(3, initial_count)
        program.save(update_fields=["status", "activated_at", "bonus_target_sessions"])
        lifecycle.transition_to(ActiveProgramState())

    def archive(
        self, lifecycle: "ProgramLifecycle", *, has_planned_sessions: bool
    ) -> None:
        if has_planned_sessions:
            raise PlannedSessionsExist()
        program = lifecycle.program
        program.is_archived = True
        program.save(update_fields=["is_archived"])
        lifecycle.transition_to(ArchivedProgramState())


class ActiveProgramState(ProgramState):
    """State: behaviour of an active program."""

    def ensure_editable(self) -> None:
        return None

    def ensure_can_schedule(self) -> None:
        return None

    def accepts_workouts(self) -> bool:
        return True

    def complete(
        self,
        lifecycle: "ProgramLifecycle",
        *,
        completed_at: datetime,
        total: int,
        completed: int,
    ) -> bool:
        if total == 0 or completed != total:
            return False
        program = lifecycle.program
        program.status = UserProgramStatus.COMPLETED
        program.completed_at = completed_at
        program.total_planned_at_completion = total
        program.completed_planned_at_completion = completed
        program.progress_percent_at_completion = Decimal("100.0")
        program.save(
            update_fields=[
                "status",
                "completed_at",
                "total_planned_at_completion",
                "completed_planned_at_completion",
                "progress_percent_at_completion",
            ]
        )
        lifecycle.transition_to(CompletedProgramState())
        return True


class CompletedProgramState(ProgramState):
    """State: behaviour of a completed program."""

    def archive(
        self, lifecycle: "ProgramLifecycle", *, has_planned_sessions: bool
    ) -> None:
        program = lifecycle.program
        program.is_archived = True
        program.save(update_fields=["is_archived"])
        lifecycle.transition_to(ArchivedProgramState())


class ArchivedProgramState(ProgramState):
    """State: behaviour of an archived program."""

    def archive(
        self, lifecycle: "ProgramLifecycle", *, has_planned_sessions: bool
    ) -> None:
        return None


def program_state_for(program: UserProgram) -> ProgramState:
    """Return the State matching persisted lifecycle fields."""
    if program.is_archived:
        return ArchivedProgramState()
    if program.status == UserProgramStatus.DRAFT:
        return DraftProgramState()
    if program.status == UserProgramStatus.ACTIVE:
        return ActiveProgramState()
    return CompletedProgramState()


class ProgramLifecycle:
    """Context: delegate lifecycle operations to the current State."""

    def __init__(self, program: UserProgram):
        self.program = program
        self.state = program_state_for(program)

    def transition_to(self, state: ProgramState) -> None:
        self.state = state

    def ensure_editable(self) -> None:
        self.state.ensure_editable()

    def ensure_can_schedule(self) -> None:
        self.state.ensure_can_schedule()

    def activate(self, *, initial_count: int, now: datetime) -> None:
        self.state.activate(self, initial_count=initial_count, now=now)

    def archive(self, *, has_planned_sessions: bool) -> None:
        self.state.archive(self, has_planned_sessions=has_planned_sessions)

    def accepts_workouts(self) -> bool:
        return self.state.accepts_workouts()

    def complete(self, *, completed_at: datetime, total: int, completed: int) -> bool:
        return self.state.complete(
            self,
            completed_at=completed_at,
            total=total,
            completed=completed,
        )
