from dataclasses import dataclass
from datetime import datetime

from django.db.models import Count, Q

from .models import ScheduledSessionStatus, UserProgram
from .program_states import ProgramLifecycle


@dataclass(frozen=True)
class ProgramCompletionEvaluation:
    completed_now: bool
    bonus_eligible: bool
    total_planned: int
    completed_planned: int


def evaluate_program_completion(
    program: UserProgram, *, completed_at: datetime
) -> ProgramCompletionEvaluation:
    """Evaluate BR-007 while the caller holds the UserProgram row lock."""
    counts = program.scheduled_sessions.aggregate(
        total=Count("id", filter=~Q(status=ScheduledSessionStatus.CANCELLED)),
        completed=Count("id", filter=Q(status=ScheduledSessionStatus.COMPLETED)),
    )
    total = counts["total"]
    completed = counts["completed"]
    completed_now = ProgramLifecycle(program).complete(
        completed_at=completed_at,
        total=total,
        completed=completed,
    )
    eligible = (
        completed_now
        and program.bonus_target_sessions is not None
        and completed >= program.bonus_target_sessions
    )
    return ProgramCompletionEvaluation(completed_now, eligible, total, completed)
