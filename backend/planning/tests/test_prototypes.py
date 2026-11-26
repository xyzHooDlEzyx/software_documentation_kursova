from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from catalog.models import (
    Exercise,
    ProgramTemplate,
    ProgramTemplateWorkout,
    Workout,
    WorkoutExercise,
)
from planning.prototypes import ProgramTemplatePrototype

User = get_user_model()


@pytest.fixture
def prototype_data(db):
    user = User.objects.create_user("prototype@example.test", "SecurePass2026!")
    template = ProgramTemplate.objects.create(
        name="Prototype template",
        description="Original description",
        fitness_goal="muscle_gain",
        experience_level="intermediate",
        workouts_per_week=4,
    )
    workout = Workout.objects.create(name="Original workout", category="strength")
    exercise = Exercise.objects.create(name="Squat", category="strength")
    ProgramTemplateWorkout.objects.create(
        program_template=template,
        workout=workout,
        position=1,
    )
    source_exercise = WorkoutExercise.objects.create(
        workout=workout,
        exercise=exercise,
        position=1,
        recommended_sets=4,
        recommended_reps=8,
        recommended_load_kg=Decimal("40.0"),
    )
    return user, template, workout, source_exercise


@pytest.mark.django_db
def test_clone_is_an_independent_deep_copy(prototype_data):
    user, template, workout, source_exercise = prototype_data
    clone = ProgramTemplatePrototype(template).clone(user=user)
    copied_workout = clone.workouts.get()
    copied_exercise = copied_workout.exercises.get()

    assert clone.name == template.name
    assert clone.description == template.description
    assert clone.fitness_goal == template.fitness_goal
    assert clone.source_program_template_name_snapshot == template.name
    assert (copied_workout.name, copied_workout.category, copied_workout.position) == (
        workout.name,
        workout.category,
        1,
    )
    assert (
        copied_exercise.exercise_id,
        copied_exercise.position,
        copied_exercise.recommended_sets,
        copied_exercise.recommended_reps,
        copied_exercise.recommended_load_kg,
    ) == (source_exercise.exercise_id, 1, 4, 8, Decimal("40.0"))

    template.name = "Changed template"
    template.save(update_fields=["name"])
    workout.name = "Changed workout"
    workout.save(update_fields=["name"])
    source_exercise.recommended_load_kg = Decimal("60.0")
    source_exercise.save(update_fields=["recommended_load_kg"])
    clone.refresh_from_db()
    copied_workout.refresh_from_db()
    copied_exercise.refresh_from_db()
    assert clone.name == "Prototype template"
    assert copied_workout.name == "Original workout"
    assert copied_exercise.recommended_load_kg == Decimal("40.0")

    clone.name = "Changed copy"
    clone.save(update_fields=["name"])
    template.refresh_from_db()
    assert template.name == "Changed template"


@pytest.mark.django_db
def test_two_clones_are_independent(prototype_data):
    user, template, _, _ = prototype_data
    first = ProgramTemplatePrototype(template).clone(user=user)
    second = ProgramTemplatePrototype(template).clone(user=user)
    first_workout = first.workouts.get()
    second_workout = second.workouts.get()
    first_workout.name = "Only first"
    first_workout.save(update_fields=["name"])

    second_workout.refresh_from_db()
    assert first.pk != second.pk
    assert first_workout.pk != second_workout.pk
    assert second_workout.name == "Original workout"
    assert first_workout.exercises.get().pk != second_workout.exercises.get().pk
