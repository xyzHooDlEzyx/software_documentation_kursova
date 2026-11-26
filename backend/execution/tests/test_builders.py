from decimal import Decimal

import pytest

from execution.builders import CompletedSessionBuilder
from execution.policies import CalorieEstimate
from execution.processors import ValidatedExerciseResult


def result_for(data, *, position=1):
    return ValidatedExerciseResult(
        exercise=data["exercise"],
        position=position,
        actual_sets=3,
        actual_reps=8,
        actual_load_kg=Decimal("20.0"),
        actual_duration_min=Decimal("45.00"),
        actual_distance_km=None,
    )


def source_builder(data):
    return CompletedSessionBuilder(
        user=data["user"],
        completed_at=data["slot"].scheduled_at,
        duration_min=Decimal("45.00"),
    ).from_source(
        workout=data["workout"],
        slot=data["slot"],
        program=data["program"],
        performed_name=data["entry"].name,
        performed_category=data["entry"].category,
    )


@pytest.mark.django_db
def test_builder_persists_fact_and_ordered_snapshots(phase7):
    weight = phase7["user"].weight_entries.get()
    builder = (
        source_builder(phase7)
        .with_weight(weight)
        .with_calories(CalorieEstimate(Decimal("123.45"), None))
        .with_idempotency(key="builder-key", fingerprint="b" * 64)
        .add_results([result_for(phase7, position=2), result_for(phase7, position=1)])
    )
    fact = builder.build()
    results = list(fact.exercise_results.order_by("id"))

    assert fact.scheduled_session == phase7["slot"]
    assert fact.source_workout_id_snapshot == phase7["workout"].pk
    assert fact.source_workout_name_snapshot == phase7["workout"].name
    assert fact.performed_workout_name_snapshot == phase7["entry"].name
    assert fact.user_program_id_snapshot == phase7["program"].pk
    assert fact.weight_entry_id_snapshot == weight.pk
    assert fact.weight_kg_snapshot == weight.weight_kg
    assert fact.estimated_calories == Decimal("123.45")
    assert fact.idempotency_key == "builder-key"
    assert [result.position for result in results] == [2, 1]
    assert all(
        result.source_exercise_id_snapshot == phase7["exercise"].pk
        for result in results
    )
    assert all(
        result.exercise_name_snapshot == phase7["exercise"].name for result in results
    )
    assert all(result.actual_load_kg == Decimal("20.0") for result in results)

    with pytest.raises(RuntimeError, match="cannot build twice"):
        builder.build()


@pytest.mark.django_db
def test_builder_refuses_missing_steps(phase7):
    empty = CompletedSessionBuilder(
        user=phase7["user"],
        completed_at=phase7["slot"].scheduled_at,
        duration_min=Decimal("45.00"),
    )
    with pytest.raises(RuntimeError, match="from_source"):
        empty.build()

    source = source_builder(phase7)
    with pytest.raises(RuntimeError, match="with_calories"):
        source.build()

    source.with_calories(CalorieEstimate(None, "missing_met"))
    with pytest.raises(RuntimeError, match="with_idempotency"):
        source.build()

    source.with_idempotency(key="missing-results", fingerprint="c" * 64)
    with pytest.raises(RuntimeError, match="exercise results"):
        source.build()
