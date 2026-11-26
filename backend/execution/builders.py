"""Builders for immutable workout completion facts."""

from datetime import datetime
from decimal import Decimal
from typing import Any

from accounts.models import WeightEntry
from catalog.models import Workout
from planning.models import ScheduledSession, UserProgram

from .models import CompletedSession, ExerciseResult
from .policies import CalorieEstimate
from .processors import ValidatedExerciseResult


class CompletedSessionBuilder:
    """Builder: assemble a completion fact and ordered result snapshots."""

    def __init__(
        self, *, user: Any, completed_at: datetime, duration_min: Decimal
    ) -> None:
        self.user = user
        self.completed_at = completed_at
        self.duration_min = duration_min
        self._source: dict[str, Any] | None = None
        self._weight: WeightEntry | None = None
        self._estimate: CalorieEstimate | None = None
        self._idempotency: tuple[str, str] | None = None
        self._results: list[ValidatedExerciseResult] = []
        self._built = False

    def from_source(
        self,
        *,
        workout: Workout,
        slot: ScheduledSession | None,
        program: UserProgram | None,
        performed_name: str,
        performed_category: str,
    ) -> "CompletedSessionBuilder":
        self._source = {
            "workout": workout,
            "slot": slot,
            "program": program,
            "performed_name": performed_name,
            "performed_category": performed_category,
        }
        return self

    def with_weight(self, weight: WeightEntry | None) -> "CompletedSessionBuilder":
        self._weight = weight
        return self

    def with_calories(self, estimate: CalorieEstimate) -> "CompletedSessionBuilder":
        self._estimate = estimate
        return self

    def with_idempotency(
        self, *, key: str, fingerprint: str
    ) -> "CompletedSessionBuilder":
        self._idempotency = (key, fingerprint)
        return self

    def add_results(
        self, results: list[ValidatedExerciseResult]
    ) -> "CompletedSessionBuilder":
        self._results.extend(results)
        return self

    def build(self) -> CompletedSession:
        if self._built:
            raise RuntimeError("CompletedSessionBuilder cannot build twice.")
        if self._source is None:
            raise RuntimeError("CompletedSessionBuilder needs from_source().")
        if self._estimate is None:
            raise RuntimeError("CompletedSessionBuilder needs with_calories().")
        if self._idempotency is None:
            raise RuntimeError("CompletedSessionBuilder needs with_idempotency().")
        if not self._results:
            raise RuntimeError("CompletedSessionBuilder needs exercise results.")
        self._built = True

        workout: Workout = self._source["workout"]
        slot: ScheduledSession | None = self._source["slot"]
        program: UserProgram | None = self._source["program"]
        key, fingerprint = self._idempotency
        fact = CompletedSession.objects.create(
            user=self.user,
            scheduled_session=slot,
            source_workout=workout,
            source_workout_id_snapshot=workout.pk,
            source_workout_name_snapshot=workout.name,
            performed_workout_name_snapshot=self._source["performed_name"],
            performed_workout_category_snapshot=self._source["performed_category"],
            source_program_template_id_snapshot=(
                program.source_program_template_id if program else None
            ),
            source_program_template_name_snapshot=(
                program.source_program_template_name_snapshot if program else None
            ),
            user_program_id_snapshot=program.pk if program else None,
            user_program_name_snapshot=program.name if program else None,
            completed_at=self.completed_at,
            duration_min=self.duration_min,
            weight_kg_snapshot=self._weight.weight_kg if self._weight else None,
            weight_entry_id_snapshot=self._weight.pk if self._weight else None,
            workout_met_value_snapshot=workout.met_value,
            workout_met_activity_code_snapshot=workout.met_activity_code,
            workout_met_reference_version_snapshot=workout.met_reference_version,
            workout_met_description_snapshot=workout.met_activity_description,
            estimated_calories=self._estimate.value,
            missing_calorie_reason=self._estimate.reason,
            idempotency_key=key,
            request_payload_sha256=fingerprint,
        )
        for item in self._results:
            exercise = item.exercise
            ExerciseResult.objects.create(
                completed_session=fact,
                source_exercise=exercise,
                source_exercise_id_snapshot=exercise.pk,
                exercise_name_snapshot=exercise.name,
                exercise_category_snapshot=exercise.category,
                position=item.position,
                actual_sets=item.actual_sets,
                actual_reps=item.actual_reps,
                actual_load_kg=item.actual_load_kg,
                actual_duration_min=item.actual_duration_min,
                actual_distance_km=item.actual_distance_km,
                met_value_snapshot=exercise.met_value,
                met_activity_code_snapshot=exercise.met_activity_code,
                met_reference_version_snapshot=exercise.met_reference_version,
                met_activity_description_snapshot=exercise.met_activity_description,
            )
        return fact
