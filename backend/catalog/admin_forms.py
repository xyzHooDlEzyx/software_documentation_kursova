from wagtail.admin.forms.models import WagtailAdminModelForm

from config.wagtail_forms import TrimmedDecimalFormMixin

from .models import Exercise, ProgramTemplate, Workout
from .services import CatalogPublicationService


class MetNullableFormMixin:
    """Store an empty MET description as NULL."""

    def clean_met_activity_description(self):
        value = self.cleaned_data.get("met_activity_description")
        return value or None


class ExerciseAdminForm(
    TrimmedDecimalFormMixin, MetNullableFormMixin, WagtailAdminModelForm
):
    class Meta:
        model = Exercise
        fields = "__all__"

    def clean(self):
        cleaned = super().clean()
        category = cleaned.get("category")
        if category:
            CatalogPublicationService.validate_exercise_category_change(
                self.instance, new_category=category
            )
        if "tracks_distance" in cleaned:
            CatalogPublicationService.validate_exercise_distance_change(
                self.instance, tracks_distance=cleaned["tracks_distance"]
            )
        return cleaned


class WorkoutAdminForm(
    TrimmedDecimalFormMixin, MetNullableFormMixin, WagtailAdminModelForm
):
    class Meta:
        model = Workout
        fields = "__all__"


FITNESS_GOAL_CHOICES_UK = (
    ("weight_loss", "Схуднення"),
    ("muscle_gain", "Набір м’язової маси"),
    ("maintenance", "Підтримка форми"),
)
EXPERIENCE_LEVEL_CHOICES_UK = (
    ("beginner", "Початківець"),
    ("intermediate", "Середній"),
    ("advanced", "Просунутий"),
)
PROGRAM_STATUS_CHOICES_UK = (
    ("published", "Опубліковано"),
    ("archived", "Архівовано"),
)


class ProgramTemplateAdminForm(WagtailAdminModelForm):
    class Meta:
        model = ProgramTemplate
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["fitness_goal"].choices = FITNESS_GOAL_CHOICES_UK
        self.fields["experience_level"].choices = EXPERIENCE_LEVEL_CHOICES_UK
        self.fields["status"].choices = PROGRAM_STATUS_CHOICES_UK
