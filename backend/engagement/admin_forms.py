from django.core.exceptions import ValidationError
from wagtail.admin.forms.models import WagtailAdminModelForm

from .models import Challenge


class ChallengeAdminForm(WagtailAdminModelForm):
    class Meta:
        model = Challenge
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and self.instance.participations.exists():
            for field_name in ("start_at", "end_at", "goal_kind", "goal_value"):
                if field_name in self.fields:
                    self.fields[field_name].disabled = True

    def clean(self):
        cleaned = super().clean()
        if self.instance.pk and self.instance.participations.exists():
            immutable = ("start_at", "end_at", "goal_kind", "goal_value")
            for field_name in immutable:
                if field_name not in self.fields:
                    continue
                prefix = self.add_prefix(field_name)
                submitted = any(
                    key == prefix or key.startswith(f"{prefix}_") for key in self.data
                )
                if not submitted:
                    continue
                field = self.fields[field_name]
                raw_value = field.widget.value_from_datadict(
                    self.data, self.files, prefix
                )
                try:
                    submitted_value = field.clean(raw_value)
                except ValidationError:
                    submitted_value = object()
                if submitted_value != self.initial.get(field_name):
                    self.add_error(
                        field_name,
                        "Поле не можна змінювати після появи учасників.",
                    )
        return cleaned
