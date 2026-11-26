"""Prototypes for independent personal program copies."""

from typing import Any, Protocol

from catalog.models import ProgramTemplate, ProgramTemplateWorkout, WorkoutExercise

from .models import (
    UserProgram,
    UserProgramExercise,
    UserProgramStatus,
    UserProgramWorkout,
)


class ProgramPrototype(Protocol):
    """Prototype: contract for cloning a personal program."""

    def clone(self, *, user: Any) -> UserProgram: ...


class WorkoutExercisePrototype:
    """Prototype: clone one shared exercise into personal composition."""

    def __init__(self, exercise: WorkoutExercise):
        self.exercise = exercise

    def clone_into(self, workout: UserProgramWorkout) -> UserProgramExercise:
        source = self.exercise
        return UserProgramExercise.objects.create(
            user_program_workout=workout,
            exercise=source.exercise,
            position=source.position,
            recommended_sets=source.recommended_sets,
            recommended_reps=source.recommended_reps,
            recommended_load_kg=source.recommended_load_kg,
            recommended_duration_min=source.recommended_duration_min,
            recommended_distance_km=source.recommended_distance_km,
        )


class TemplateWorkoutPrototype:
    """Prototype: clone one template workout and its exercises."""

    def __init__(self, workout: ProgramTemplateWorkout):
        self.workout = workout

    def clone_into(self, program: UserProgram) -> UserProgramWorkout:
        source = self.workout
        workout = UserProgramWorkout.objects.create(
            user_program=program,
            source_workout=source.workout,
            position=source.position,
            name=source.workout.name,
            category=source.workout.category,
        )
        exercises = sorted(
            source.workout.workout_exercises.all(),
            key=lambda item: (item.position, item.id),
        )
        for exercise in exercises:
            WorkoutExercisePrototype(exercise).clone_into(workout)
        return workout


class ProgramTemplatePrototype:
    """Prototype: deep-clone a catalog template into a personal draft."""

    def __init__(self, template: ProgramTemplate):
        self.template = template

    def clone(self, *, user: Any) -> UserProgram:
        source = self.template
        program = UserProgram.objects.create(
            user=user,
            source_program_template=source,
            fitness_goal=source.fitness_goal,
            name=source.name,
            description=source.description,
            status=UserProgramStatus.DRAFT,
            is_archived=False,
            source_program_template_name_snapshot=source.name,
            bonus_target_sessions=None,
        )
        workouts = sorted(
            source.program_template_workouts.all(),
            key=lambda item: (item.position, item.id),
        )
        for workout in workouts:
            TemplateWorkoutPrototype(workout).clone_into(program)
        return program
