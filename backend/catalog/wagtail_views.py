import django_filters
from wagtail.admin.filters import WagtailFilterSet
from wagtail.admin.panels import FieldPanel, InlinePanel, ObjectList
from wagtail.admin.ui.tables import Column
from wagtail.admin.viewsets.model import ModelViewSetGroup

from config.wagtail_admin import (
    AggregateCreateView,
    AggregateEditView,
    BusinessBulkAction,
    BusinessModelViewSet,
    ObjectAction,
    YesNoFieldPanel,
)
from config.wagtail_forms import format_decimal

from .admin_forms import (
    EXPERIENCE_LEVEL_CHOICES_UK,
    FITNESS_GOAL_CHOICES_UK,
    PROGRAM_STATUS_CHOICES_UK,
    ExerciseAdminForm,
    ProgramTemplateAdminForm,
    WorkoutAdminForm,
)
from .models import Exercise, ProgramTemplate, Workout
from .services import CatalogPublicationService


class ExerciseFilterSet(WagtailFilterSet):
    is_archived = django_filters.BooleanFilter(label="В архіві")
    category = django_filters.ChoiceFilter(
        label="Категорія", choices=Exercise._meta.get_field("category").choices
    )
    tracks_distance = django_filters.BooleanFilter(label="Вимірюється дистанцією")

    class Meta:
        model = Exercise
        fields = ("is_archived", "category", "tracks_distance")


class WorkoutFilterSet(WagtailFilterSet):
    is_archived = django_filters.BooleanFilter(label="В архіві")
    category = django_filters.ChoiceFilter(
        label="Категорія", choices=Workout._meta.get_field("category").choices
    )

    class Meta:
        model = Workout
        fields = ("is_archived", "category")


class ProgramTemplateFilterSet(WagtailFilterSet):
    status = django_filters.ChoiceFilter(
        label="Статус", choices=PROGRAM_STATUS_CHOICES_UK
    )
    fitness_goal = django_filters.ChoiceFilter(
        label="Фітнес-ціль",
        choices=FITNESS_GOAL_CHOICES_UK,
    )
    experience_level = django_filters.ChoiceFilter(
        label="Рівень досвіду",
        choices=EXPERIENCE_LEVEL_CHOICES_UK,
    )
    workouts_per_week = django_filters.NumberFilter(label="Тренувань на тиждень")

    class Meta:
        model = ProgramTemplate
        fields = (
            "status",
            "fitness_goal",
            "experience_level",
            "workouts_per_week",
        )


def archive_exercise(request, instance):
    CatalogPublicationService.archive_exercise(exercise=instance)


def archive_workout(request, instance):
    CatalogPublicationService.archive_workout(workout=instance)


def archive_program_template(request, instance):
    CatalogPublicationService.archive_program_template(template=instance)


class ExerciseViewSet(BusinessModelViewSet):
    add_label = "Додати вправу"
    model = Exercise
    icon = "list-ul"
    menu_label = "Вправи"
    url_prefix = "catalog/exercises"
    url_namespace = "catalog_exercises"
    list_display = (
        "name",
        "category",
        Column(
            "met_value",
            label="MET",
            sort_key="met_value",
            accessor=lambda obj: format_decimal(obj.met_value),
        ),
        "met_activity_code",
        "met_reference_version",
        "tracks_distance",
        "is_archived",
    )
    list_filter = ("is_archived", "category", "tracks_distance")
    filterset_class = ExerciseFilterSet
    search_fields = ("name", "met_activity_code")
    column_labels = {
        "name": "Назва",
        "category": "Категорія",
        "met_value": "MET",
        "met_activity_code": "Код активності MET",
        "met_reference_version": "Версія довідника MET",
        "tracks_distance": "Вимірюється дистанцією",
        "is_archived": "В архіві",
    }
    edit_handler = ObjectList(
        [
            FieldPanel("name", heading="Назва"),
            FieldPanel("description", heading="Опис"),
            FieldPanel("category", heading="Категорія"),
            FieldPanel("met_value", heading="Значення MET"),
            FieldPanel("met_activity_code", heading="Код активності MET"),
            FieldPanel("met_reference_version", heading="Версія довідника MET"),
            FieldPanel("met_activity_description", heading="Опис активності MET"),
            FieldPanel("tracks_distance", heading="Вимірюється дистанцією"),
            YesNoFieldPanel("is_archived", heading="В архіві", read_only=True),
        ],
        base_form_class=ExerciseAdminForm,
    )
    action_definitions = (
        ObjectAction(
            name="archive",
            label="Архівувати",
            success_message="Успішно архівовано вправ: 1.",
            error_message="Не вдалося архівувати '{object}': {error}",
            callback=archive_exercise,
            icon_name="archive",
        ),
    )


workout_panels = [
    FieldPanel("name", heading="Назва"),
    FieldPanel("description", heading="Опис"),
    FieldPanel("category", heading="Категорія"),
    FieldPanel("met_value", heading="Значення MET"),
    FieldPanel("met_activity_code", heading="Код активності MET"),
    FieldPanel("met_reference_version", heading="Версія довідника MET"),
    FieldPanel("met_activity_description", heading="Опис активності MET"),
    YesNoFieldPanel("is_archived", heading="В архіві", read_only=True),
    InlinePanel(
        "workout_exercises",
        heading="Вправи тренування",
        label="рядок складу",
        min_num=1,
        panels=[
            FieldPanel("position", heading="Позиція"),
            FieldPanel("exercise", heading="Вправа"),
            FieldPanel("recommended_sets", heading="Рекомендовані підходи"),
            FieldPanel("recommended_reps", heading="Рекомендовані повторення"),
            FieldPanel("recommended_load_kg", heading="Рекомендоване навантаження, кг"),
            FieldPanel(
                "recommended_duration_min", heading="Рекомендована тривалість, хв"
            ),
            FieldPanel(
                "recommended_distance_km", heading="Рекомендована дистанція, км"
            ),
        ],
    ),
]


class WorkoutCreateView(AggregateCreateView):
    aggregate_validator = staticmethod(
        CatalogPublicationService.validate_persisted_workout
    )


class WorkoutEditView(AggregateEditView):
    aggregate_validator = staticmethod(
        CatalogPublicationService.validate_persisted_workout
    )


class WorkoutViewSet(BusinessModelViewSet):
    add_label = "Додати тренування"
    model = Workout
    icon = "form"
    menu_label = "Тренування"
    url_prefix = "catalog/workouts"
    url_namespace = "catalog_workouts"
    list_display = ("name", "category", "is_archived")
    list_filter = ("is_archived", "category")
    filterset_class = WorkoutFilterSet
    search_fields = ("name",)
    column_labels = {
        "name": "Назва",
        "category": "Категорія",
        "is_archived": "В архіві",
    }
    edit_handler = ObjectList(workout_panels, base_form_class=WorkoutAdminForm)
    add_view_class = WorkoutCreateView
    edit_view_class = WorkoutEditView
    action_definitions = (
        ObjectAction(
            name="archive",
            label="Архівувати",
            success_message="Успішно архівовано тренувань: 1.",
            error_message="Не вдалося архівувати '{object}': {error}",
            callback=archive_workout,
            icon_name="archive",
        ),
    )


program_template_panels = [
    FieldPanel("name", heading="Назва"),
    FieldPanel("description", heading="Опис"),
    FieldPanel("fitness_goal", heading="Фітнес-ціль"),
    FieldPanel("experience_level", heading="Рівень досвіду"),
    FieldPanel("workouts_per_week", heading="Тренувань на тиждень"),
    FieldPanel("status", heading="Статус"),
    InlinePanel(
        "program_template_workouts",
        heading="Тренування програми",
        label="рядок складу",
        min_num=1,
        panels=[
            FieldPanel("position", heading="Позиція"),
            FieldPanel("workout", heading="Тренування"),
            FieldPanel("suggested_weekday", heading="Рекомендований день тижня"),
        ],
    ),
]


class ProgramTemplateCreateView(AggregateCreateView):
    aggregate_validator = staticmethod(
        CatalogPublicationService.validate_persisted_program_template
    )


class ProgramTemplateEditView(AggregateEditView):
    aggregate_validator = staticmethod(
        CatalogPublicationService.validate_persisted_program_template
    )


class ProgramTemplateViewSet(BusinessModelViewSet):
    add_label = "Додати шаблон програми"
    model = ProgramTemplate
    icon = "tasks"
    menu_label = "Шаблони програм"
    url_prefix = "catalog/program-templates"
    url_namespace = "catalog_program_templates"
    list_display = (
        "name",
        Column(
            "fitness_goal",
            sort_key="fitness_goal",
            label="Фітнес-ціль",
            accessor=lambda obj: dict(FITNESS_GOAL_CHOICES_UK)[obj.fitness_goal],
        ),
        Column(
            "experience_level",
            sort_key="experience_level",
            label="Рівень досвіду",
            accessor=lambda obj: dict(EXPERIENCE_LEVEL_CHOICES_UK)[
                obj.experience_level
            ],
        ),
        "workouts_per_week",
        Column(
            "status",
            sort_key="status",
            label="Статус",
            accessor=lambda obj: dict(PROGRAM_STATUS_CHOICES_UK)[obj.status],
        ),
    )
    list_filter = (
        "status",
        "fitness_goal",
        "experience_level",
        "workouts_per_week",
    )
    filterset_class = ProgramTemplateFilterSet
    search_fields = ("name",)
    column_labels = {
        "name": "Назва",
        "fitness_goal": "Фітнес-ціль",
        "experience_level": "Рівень досвіду",
        "workouts_per_week": "Тренувань на тиждень",
        "status": "Статус",
    }
    edit_handler = ObjectList(
        program_template_panels,
        base_form_class=ProgramTemplateAdminForm,
    )
    add_view_class = ProgramTemplateCreateView
    edit_view_class = ProgramTemplateEditView
    action_definitions = (
        ObjectAction(
            name="archive",
            label="Архівувати",
            success_message="Успішно архівовано шаблонів програм: 1.",
            error_message="Не вдалося архівувати '{object}': {error}",
            callback=archive_program_template,
            icon_name="archive",
        ),
    )


class CatalogViewSetGroup(ModelViewSetGroup):
    menu_label = "Каталог"
    menu_icon = "folder-open-inverse"
    menu_order = 100
    items = (ExerciseViewSet, WorkoutViewSet, ProgramTemplateViewSet)


class ArchiveCatalogBulkAction(BusinessBulkAction):
    models = [Exercise, Workout, ProgramTemplate]
    display_name = "Архівувати"
    action_type = "archive"
    action_name = "archive"
    aria_label = "Архівувати вибрані записи"
    action_priority = 20

    def get_success_message(self, num_parent_objects, num_child_objects):
        labels = {
            Exercise: "вправ",
            Workout: "тренувань",
            ProgramTemplate: "шаблонів програм",
        }
        return f"Успішно архівовано {labels[self.model]}: {num_parent_objects}."
