from datetime import date
from decimal import Decimal
from io import StringIO
from uuid import uuid4

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import ExperienceLevel, FitnessGoal, Profile, WeightEntry
from catalog.models import (
    Exercise,
    ExerciseCategory,
    ProgramTemplate,
    ProgramTemplateStatus,
    ProgramTemplateWorkout,
    Workout,
    WorkoutExercise,
)

User = get_user_model()
MET_VERSION = "Compendium 2024"

EXERCISE_MET_SPECS = {
    "Присідання зі штангою": (
        "02052",
        Decimal("5.00"),
        "Resistance (weight) training, squats, deadlift, slow or explosive effort",
    ),
    "Станова тяга": (
        "02052",
        Decimal("5.00"),
        "Resistance (weight) training, squats, deadlift, slow or explosive effort",
    ),
    "Жим лежачи": (
        "02054",
        Decimal("3.50"),
        "Resistance (weight) training, multiple exercises, 8-15 reps at varied "
        "resistance",
    ),
    "Підтягування": (
        "02022",
        Decimal("3.80"),
        "Calisthenics (e.g., pushups, sit ups, pull-ups, lunges), moderate effort",
    ),
    "Біг на біговій доріжці": (
        "12030",
        Decimal("8.50"),
        "Running, 5.0 to 5.2 mph (12 min/mile)",
    ),
    "Велотренажер": (
        "01200",
        Decimal("6.80"),
        "Bicycling, stationary, general",
    ),
    "Стрибки на скакалці": (
        "15551",
        Decimal("11.80"),
        "Rope jumping, moderate pace, general, 100 to 120 skips/min, 2 foot skip, "
        "plain bounce",
    ),
    "Хатха-йога": ("02150", Decimal("2.30"), "Yoga, Hatha"),
    "Віньяса-йога": ("02180", Decimal("3.50"), "Yoga, Surya Namaskar"),
    "Розминка та стретчинг": ("02101", Decimal("2.30"), "Stretching, mild"),
}

WORKOUT_MET_SPECS = {
    "Силове тренування А": (
        "02054",
        Decimal("3.50"),
        "Resistance (weight) training, multiple exercises, 8-15 reps at varied "
        "resistance",
    ),
    "Силове тренування Б": (
        "02054",
        Decimal("3.50"),
        "Resistance (weight) training, multiple exercises, 8-15 reps at varied "
        "resistance",
    ),
    "Функціональний мікс": (
        "02035",
        Decimal("5.00"),
        "Circuit training, moderate effort",
    ),
    "Кардіо сесія Інтервальна": (
        "02035",
        Decimal("5.00"),
        "Circuit training, moderate effort",
    ),
    "Кардіо сесія Витривалість": (
        "02060",
        Decimal("5.50"),
        "Health club exercise, general (Taylor Code 160)",
    ),
    "Ранкова Хатха-йога": ("02150", Decimal("2.30"), "Yoga, Hatha"),
}


def assert_met_specs(model, specs):
    # `name` is not a unique field, so in_bulk(field_name="name") is not allowed;
    # the seed keeps names unique, which the length check below asserts.
    rows = list(model.objects.filter(name__in=specs))
    records = {row.name: row for row in rows}
    assert len(rows) == len(records) and set(records) == set(specs)
    for name, (code, value, description) in specs.items():
        record = records[name]
        assert (
            record.met_activity_code,
            record.met_value,
            record.met_reference_version,
            record.met_activity_description,
        ) == (code, value, MET_VERSION, description)


def date_thirty_years_ago():
    today = timezone.localdate()
    try:
        return today.replace(year=today.year - 30)
    except ValueError:
        return date(today.year - 30, 2, 28)


@pytest.mark.django_db
class TestSeedCatalogCommand:
    """Verifies seed_catalog idempotency, data integrity, and paired template rules."""

    def test_seed_catalog_initial_and_repeated_execution(self):
        out = StringIO()
        call_command("seed_catalog", stdout=out)

        assert Exercise.objects.count() == 10
        assert Workout.objects.count() == 6
        assert ProgramTemplate.objects.count() == 6
        assert WorkoutExercise.objects.count() == 14
        assert ProgramTemplateWorkout.objects.count() == 18

        # Run a second time
        out2 = StringIO()
        call_command("seed_catalog", stdout=out2)

        # Idempotency check: exactly the same counts, zero duplicates
        assert Exercise.objects.count() == 10
        assert Workout.objects.count() == 6
        assert ProgramTemplate.objects.count() == 6
        assert WorkoutExercise.objects.count() == 14
        assert ProgramTemplateWorkout.objects.count() == 18

    def test_seed_preserves_custom_admin_records(self):
        # Create an unrelated custom admin exercise and workout before seeding
        custom_ex = Exercise.objects.create(
            name="Індивідуальна вправа тренера",
            category=ExerciseCategory.STRENGTH,
            description="Спеціальна методика",
        )
        custom_workout = Workout.objects.create(
            name="Індивідуальне тренування тренера",
            category=ExerciseCategory.STRENGTH,
        )
        WorkoutExercise.objects.create(
            workout=custom_workout,
            exercise=custom_ex,
            position=1,
            recommended_sets=3,
            recommended_reps=10,
        )

        # Run seed
        call_command("seed_catalog", stdout=StringIO())

        # Counts: 10 seed + 1 custom = 11 exercises, 6 seed + 1 custom = 7 workouts
        assert Exercise.objects.count() == 11
        assert Workout.objects.count() == 7
        assert Exercise.objects.filter(name="Індивідуальна вправа тренера").exists()
        assert Workout.objects.filter(name="Індивідуальне тренування тренера").exists()

    def test_seed_restores_verified_met_packages_for_exercises_and_workouts(self):
        call_command("seed_catalog", stdout=StringIO())

        # Exercise and workout update paths must repair pre-existing seed rows too.
        null_met_package = {
            "met_value": None,
            "met_activity_code": None,
            "met_reference_version": None,
            "met_activity_description": None,
        }
        Exercise.objects.filter(name__in=EXERCISE_MET_SPECS).update(**null_met_package)
        Workout.objects.filter(name__in=WORKOUT_MET_SPECS).update(**null_met_package)
        call_command("seed_catalog", stdout=StringIO())

        assert_met_specs(Exercise, EXERCISE_MET_SPECS)
        assert_met_specs(Workout, WORKOUT_MET_SPECS)

    def test_every_seeded_workout_completes_with_calorie_estimate(self):
        call_command("seed_catalog", stdout=StringIO())
        user = User.objects.create_user(
            "seed-met@example.test", password="SecurePass2026!"
        )
        Profile.objects.create(
            user=user,
            date_of_birth=date_thirty_years_ago(),
            weight_kg=Decimal("70.0"),
            height_cm=Decimal("170.0"),
            gender="other",
            fitness_goal=FitnessGoal.MAINTENANCE,
            experience_level=ExperienceLevel.BEGINNER,
            workouts_per_week=3,
        )
        WeightEntry.objects.create(
            user=user,
            measured_at=timezone.now(),
            weight_kg=Decimal("70.0"),
        )
        api = APIClient()
        api.force_authenticate(user=user)

        for workout in Workout.objects.filter(name__in=WORKOUT_MET_SPECS).order_by(
            "name"
        ):
            composition = list(
                workout.workout_exercises.select_related("exercise").order_by(
                    "position"
                )
            )
            covered_duration = sum(
                (
                    item.recommended_duration_min or Decimal("0.00")
                    for item in composition
                ),
                Decimal("0.00"),
            )
            results = [
                {
                    "position": item.position,
                    "exercise_id": item.exercise_id,
                    "actual_sets": item.recommended_sets,
                    "actual_reps": item.recommended_reps,
                    "actual_load_kg": (
                        str(item.recommended_load_kg)
                        if item.recommended_load_kg is not None
                        else None
                    ),
                    "actual_duration_min": (
                        str(item.recommended_duration_min)
                        if item.recommended_duration_min is not None
                        else None
                    ),
                    "actual_distance_km": (
                        str(item.recommended_distance_km)
                        if item.recommended_distance_km is not None
                        else None
                    ),
                }
                for item in composition
            ]
            response = api.post(
                "/api/v1/completed-sessions/",
                {
                    "scheduled_session_id": None,
                    "source_workout_id": workout.pk,
                    "duration_min": str(covered_duration + Decimal("10.00")),
                    "results": results,
                },
                format="json",
                HTTP_IDEMPOTENCY_KEY=str(uuid4()),
            )

            assert response.status_code == 201, (workout.name, response.json())
            assert response.json()["estimated_calories"] is not None
            assert response.json()["missing_calorie_reason"] is None

    def test_paired_templates_support_phase_4_selection_strategies(self):
        call_command("seed_catalog", stdout=StringIO())

        # All 6 templates must be published, for beginner, with 3 workouts_per_week
        templates = ProgramTemplate.objects.filter(
            experience_level=ExperienceLevel.BEGINNER,
            workouts_per_week=3,
            status=ProgramTemplateStatus.PUBLISHED,
        )
        assert templates.count() == 6

        # Pair 1: Weight Loss
        wl_templates = list(templates.filter(fitness_goal=FitnessGoal.WEIGHT_LOSS))
        assert len(wl_templates) == 2
        # One template must have higher cardio workout ratio than the other
        t1_cardio = (
            wl_templates[0]
            .program_template_workouts.filter(workout__category=ExerciseCategory.CARDIO)
            .count()
        )
        t2_cardio = (
            wl_templates[1]
            .program_template_workouts.filter(workout__category=ExerciseCategory.CARDIO)
            .count()
        )
        assert t1_cardio != t2_cardio, (
            "Weight loss pair must have distinct cardio shares for strategy evaluation"
        )

        # Pair 2: Muscle Gain
        mg_templates = list(templates.filter(fitness_goal=FitnessGoal.MUSCLE_GAIN))
        assert len(mg_templates) == 2
        t1_strength = (
            mg_templates[0]
            .program_template_workouts.filter(
                workout__category=ExerciseCategory.STRENGTH
            )
            .count()
        )
        t2_strength = (
            mg_templates[1]
            .program_template_workouts.filter(
                workout__category=ExerciseCategory.STRENGTH
            )
            .count()
        )
        assert t1_strength != t2_strength, (
            "Muscle gain pair must have distinct strength shares"
        )

        # Pair 3: Maintenance
        maint_templates = list(templates.filter(fitness_goal=FitnessGoal.MAINTENANCE))
        assert len(maint_templates) == 2
        # Check that one is balanced (has all 3 categories)
        cats_t1 = set(
            maint_templates[0].program_template_workouts.values_list(
                "workout__category", flat=True
            )
        )
        cats_t2 = set(
            maint_templates[1].program_template_workouts.values_list(
                "workout__category", flat=True
            )
        )
        assert (len(cats_t1) == 3 or len(cats_t2) == 3) and (cats_t1 != cats_t2), (
            "Maintenance pair must contain balanced template and alternative"
        )
