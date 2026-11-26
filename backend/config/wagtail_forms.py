from decimal import Decimal

from django import forms
from django.db import models
from django.utils.formats import number_format
from wagtail.admin.forms.auth import LoginForm
from wagtail.admin.forms.models import register_form_field_override


class FitnessLoginForm(LoginForm):
    """Wagtail login form with a Ukrainian password label.

    Wagtail 8.1 leaves the password field without a label, so Django falls back
    to the untranslated field name "Password".
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password"].label = "Пароль"


def format_decimal(value: Decimal | None) -> str:
    """Localized decimal without insignificant zeros for listings ("8,5", "5")."""
    if value is None:
        return ""
    return number_format(value.normalize())


class TrimmedDecimalInput(forms.NumberInput):
    """Number input that drops insignificant zeros ("3.50" -> "3.5", "70.0" -> "70").

    Model fields use different decimal places, so without this the admin shows
    the same kind of value in different formats.
    """

    def format_value(self, value):
        if isinstance(value, Decimal):
            return format(value.normalize(), "f")
        return super().format_value(value)


class TrimmedDecimalFormMixin:
    """Use TrimmedDecimalInput for every decimal field of a top-level admin form."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field, forms.DecimalField):
                field.widget = TrimmedDecimalInput(attrs=field.widget.attrs)


def register_decimal_input() -> None:
    register_form_field_override(
        models.DecimalField, override={"widget": TrimmedDecimalInput}
    )


# Register at import time: model forms declared at module level (e.g. the catalog
# admin forms) build their fields when their module is imported.
register_decimal_input()
