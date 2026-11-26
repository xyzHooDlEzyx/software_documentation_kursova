from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from catalog.models import ProgramTemplate
from planning.errors import InvalidProgramState, PlannedSessionsExist
from planning.models import UserProgram, UserProgramStatus
from planning.program_states import ProgramLifecycle

User = get_user_model()


@pytest.fixture
def state_program(db):
    user = User.objects.create_user("states@example.test", "SecurePass2026!")
    template = ProgramTemplate.objects.create(
        name="State template",
        fitness_goal="maintenance",
        experience_level="beginner",
        workouts_per_week=3,
    )

    def create(state: str) -> UserProgram:
        values = {
            "user": user,
            "source_program_template": template,
            "name": f"State {state}",
            "fitness_goal": "maintenance",
            "source_program_template_name_snapshot": template.name,
        }
        if state == "active":
            values.update(
                status=UserProgramStatus.ACTIVE,
                activated_at=timezone.now(),
                bonus_target_sessions=3,
            )
        elif state == "completed":
            values.update(
                status=UserProgramStatus.COMPLETED,
                activated_at=timezone.now(),
                bonus_target_sessions=3,
                completed_at=timezone.now(),
                total_planned_at_completion=1,
                completed_planned_at_completion=1,
                progress_percent_at_completion=Decimal("100.0"),
            )
        elif state == "archived":
            values["is_archived"] = True
        return UserProgram.objects.create(**values)

    return create


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("state", "operation", "error", "result"),
    [
        ("draft", "ensure_editable", None, None),
        ("draft", "ensure_can_schedule", None, None),
        ("draft", "accepts_workouts", None, False),
        ("draft", "activate", None, (UserProgramStatus.ACTIVE, False)),
        ("draft", "complete", None, False),
        ("draft", "archive", None, (UserProgramStatus.DRAFT, True)),
        ("active", "ensure_editable", None, None),
        ("active", "ensure_can_schedule", None, None),
        ("active", "accepts_workouts", None, True),
        ("active", "activate", InvalidProgramState, None),
        ("active", "complete", None, (UserProgramStatus.COMPLETED, False)),
        ("active", "archive", InvalidProgramState, None),
        ("completed", "ensure_editable", InvalidProgramState, None),
        ("completed", "ensure_can_schedule", InvalidProgramState, None),
        ("completed", "accepts_workouts", None, False),
        ("completed", "activate", InvalidProgramState, None),
        ("completed", "complete", None, False),
        ("completed", "archive", None, (UserProgramStatus.COMPLETED, True)),
        ("archived", "ensure_editable", InvalidProgramState, None),
        ("archived", "ensure_can_schedule", InvalidProgramState, None),
        ("archived", "accepts_workouts", None, False),
        ("archived", "activate", InvalidProgramState, None),
        ("archived", "complete", None, False),
        ("archived", "archive", None, (UserProgramStatus.DRAFT, True)),
    ],
)
def test_program_state_operation_matrix(state_program, state, operation, error, result):
    program = state_program(state)
    lifecycle = ProgramLifecycle(program)
    if operation == "archive":

        def call():
            return lifecycle.archive(has_planned_sessions=False)

    elif operation == "activate":

        def call():
            return lifecycle.activate(initial_count=1, now=timezone.now())

    elif operation == "complete":

        def call():
            return lifecycle.complete(
                completed_at=timezone.now(),
                total=1,
                completed=1,
            )

    else:
        call = getattr(lifecycle, operation)

    if error is not None:
        with pytest.raises(error):
            call()
    elif isinstance(result, bool):
        assert call() == result
    else:
        call()

    program.refresh_from_db()
    if isinstance(result, tuple):
        assert (program.status, program.is_archived) == result


@pytest.mark.django_db
def test_draft_archive_rejects_planned_sessions(state_program):
    lifecycle = ProgramLifecycle(state_program("draft"))
    with pytest.raises(PlannedSessionsExist):
        lifecycle.archive(has_planned_sessions=True)


@pytest.mark.django_db
def test_activate_validates_count_and_transitions(state_program):
    program = state_program("draft")
    lifecycle = ProgramLifecycle(program)
    now = timezone.now()
    with pytest.raises(ValidationError) as exc_info:
        lifecycle.activate(initial_count=0, now=now)
    assert exc_info.value.detail == {
        "non_field_errors": ["Для активації потрібен хоча б один слот."]
    }

    lifecycle.activate(initial_count=2, now=now)
    program.refresh_from_db()
    assert program.status == UserProgramStatus.ACTIVE
    assert program.activated_at == now
    assert program.bonus_target_sessions == 3
    assert lifecycle.accepts_workouts()


@pytest.mark.django_db
def test_complete_only_transitions_when_every_slot_is_complete(state_program):
    program = state_program("active")
    lifecycle = ProgramLifecycle(program)
    completed_at = timezone.now()
    assert not lifecycle.complete(
        completed_at=completed_at,
        total=3,
        completed=2,
    )
    assert lifecycle.complete(
        completed_at=completed_at,
        total=3,
        completed=3,
    )
    program.refresh_from_db()
    assert program.status == UserProgramStatus.COMPLETED
    assert program.completed_at == completed_at
    assert program.total_planned_at_completion == 3
    assert program.completed_planned_at_completion == 3
    assert program.progress_percent_at_completion == Decimal("100.0")
    assert not lifecycle.accepts_workouts()
