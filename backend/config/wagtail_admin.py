from dataclasses import dataclass

from django.contrib.admin.utils import quote
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import models as db_models
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path, reverse
from django.utils.functional import cached_property
from wagtail.admin import messages
from wagtail.admin.forms.search import SearchForm
from wagtail.admin.paginator import WagtailPaginator
from wagtail.admin.panels import FieldPanel
from wagtail.admin.ui.menus import MenuItem
from wagtail.admin.ui.tables import BooleanColumn, BulkActionsCheckboxColumn
from wagtail.admin.views.bulk_action import BulkAction
from wagtail.admin.views.generic import CreateView as GenericCreateView
from wagtail.admin.views.generic import EditView as GenericEditView
from wagtail.admin.views.generic import IndexView as GenericIndexView
from wagtail.admin.views.generic import InspectView as GenericInspectView
from wagtail.admin.viewsets.model import ModelViewSet
from wagtail.admin.widgets.button import Button
from wagtail.models import Collection, Locale, Site, Task, Workflow
from wagtail.permission_policies import ModelPermissionPolicy
from wagtail.permissions import register_permission_policy

User = get_user_model()


class NoDeleteModelPermissionPolicy(ModelPermissionPolicy):
    """Use Django model permissions while denying physical deletion."""

    def user_has_permission(self, user, action):
        if action == "delete":
            return False
        return super().user_has_permission(user, action)

    def users_with_any_permission(self, actions):
        allowed_actions = set(actions) - {"delete"}
        if not allowed_actions:
            return User.objects.none()
        return super().users_with_any_permission(allowed_actions)


class ReadOnlyModelPermissionPolicy(NoDeleteModelPermissionPolicy):
    """Allow inspection through the Django view permission only."""

    def user_has_permission(self, user, action):
        if action not in {"view", "change"}:
            return False
        return super().user_has_permission(user, action)

    def users_with_any_permission(self, actions):
        if not ({"view", "change"} & set(actions)):
            return User.objects.none()
        return super().users_with_any_permission({"view"})


class BusinessUserPermissionPolicy(NoDeleteModelPermissionPolicy):
    """Expose account status and deactivation ("change") to deactivation holders."""

    def user_has_permission(self, user, action):
        if action not in {"view", "change"}:
            return False
        return bool(
            user.is_active
            and (user.is_superuser or user.has_perm("accounts.deactivate_user"))
        )

    def users_with_any_permission(self, actions):
        if not {"view", "change"} & set(actions):
            return User.objects.none()
        return User.objects.filter(
            Q(is_superuser=True)
            | Q(user_permissions__codename="deactivate_user")
            | Q(groups__permissions__codename="deactivate_user"),
            is_active=True,
        ).distinct()


business_user_permission_policy = BusinessUserPermissionPolicy(User)


class UkrainianPaginator(WagtailPaginator):
    """Count label without Ukrainian plural forms ("Записів: 7")."""

    @cached_property
    def items_count_label(self):
        return f"записів: {self.count}"


class UkrainianIndexView(GenericIndexView):
    column_labels = {}
    business_viewset = None
    paginator_class = UkrainianPaginator
    add_label = None

    @cached_property
    def add_item_label(self):
        return self.add_label or super().add_item_label

    def get_search_form(self):
        # Wagtail 8.1 has no Ukrainian translation for its "Search…" placeholder.
        if not self.is_searchable:
            return None
        data = self.request.GET if self.search_kwarg in self.request.GET else None
        return SearchForm(data, placeholder="Пошук…")

    bulk_actions_enabled = True

    @cached_property
    def columns(self):
        columns = super().columns
        if self.bulk_actions_enabled:
            columns.insert(
                0,
                BulkActionsCheckboxColumn(
                    "bulk_actions",
                    obj_type=self.model._meta.model_name,
                    label="Масові дії",
                ),
            )
        return columns

    def _get_title_column(self, field_name, *args, **kwargs):
        kwargs.setdefault(
            "get_title_id",
            lambda instance: (
                f"{self.model._meta.model_name}_{quote(instance.pk)}_title"
            ),
        )
        column = super()._get_title_column(field_name, *args, **kwargs)
        if label := self.column_labels.get(field_name):
            column.label = label
        return column

    def _get_custom_column(self, field_name, *args, **kwargs):
        try:
            field = self.model._meta.get_field(field_name)
        except Exception:
            field = None
        if isinstance(field, db_models.BooleanField) and not args:
            # Show booleans as tick/cross icons instead of "True"/"False".
            kwargs.setdefault("column_class", BooleanColumn)
        column = super()._get_custom_column(field_name, *args, **kwargs)
        if label := self.column_labels.get(field_name):
            column.label = label
        return column

    def get_list_more_buttons(self, instance):
        buttons = super().get_list_more_buttons(instance)
        if self.business_viewset:
            for action in self.business_viewset.available_actions(
                self.request.user, instance
            ):
                buttons.append(
                    MenuItem(
                        action.label,
                        url=self.business_viewset.action_url(action, instance),
                        icon_name=action.icon_name,
                        priority=25,
                    )
                )
        return buttons


class YesNoFieldPanel(FieldPanel):
    """Read-only boolean field shown as "так"/"ні" instead of True/False."""

    def format_value_for_display(self, value):
        if isinstance(value, bool):
            return "так" if value else "ні"
        return super().format_value_for_display(value)


class UkrainianCreateView(GenericCreateView):
    success_message = "Запис «%(object)s» створено."
    error_message = "Запис не вдалося зберегти через помилки."


class UkrainianEditView(GenericEditView):
    success_message = "Запис «%(object)s» оновлено."
    error_message = "Запис не вдалося зберегти через помилки."
    business_viewset = None

    @cached_property
    def header_more_buttons(self):
        buttons = super().header_more_buttons
        if self.business_viewset:
            for action in self.business_viewset.available_actions(
                self.request.user, self.object
            ):
                buttons.append(
                    Button(
                        action.label,
                        url=self.business_viewset.action_url(action, self.object),
                        icon_name=action.icon_name,
                    )
                )
        return buttons


class UkrainianInspectView(GenericInspectView):
    field_labels = {}

    def get_field_label(self, field_name, field):
        return self.field_labels.get(
            field_name, super().get_field_label(field_name, field)
        )


def register_no_delete_policy(model) -> None:
    register_permission_policy(
        model,
        NoDeleteModelPermissionPolicy(model),
        exact_class=True,
    )


def register_builtin_no_delete_policies() -> None:
    for model in (User, Group, Collection, Locale, Site, Task, Workflow):
        register_no_delete_policy(model)


def add_validation_errors(form, exc: ValidationError) -> None:
    if hasattr(exc, "message_dict"):
        for field_name, errors in exc.message_dict.items():
            target = field_name if field_name in form.fields else None
            for error in errors:
                form.add_error(target, error)
    else:
        for error in exc.messages:
            form.add_error(None, error)


class AggregateValidationMixin:
    aggregate_validator = None

    def save_instance(self):
        instance = super().save_instance()
        self.aggregate_validator(instance)
        return instance

    def form_valid(self, form):
        try:
            return super().form_valid(form)
        except ValidationError as exc:
            if getattr(self, "object", None) is None:
                form.instance.pk = None
                form.instance._state.adding = True
            add_validation_errors(form, exc)
            self.produced_error_code = "validation_error"
            self.produced_error_message = self.get_error_message()
            return self.form_invalid(form)


class AggregateCreateView(AggregateValidationMixin, UkrainianCreateView):
    pass


class AggregateEditView(AggregateValidationMixin, UkrainianEditView):
    pass


@dataclass(frozen=True)
class ObjectAction:
    name: str
    label: str
    success_message: str
    error_message: str
    callback: object
    icon_name: str = "warning"
    condition: object | None = None


class ModelActionView:
    model = None
    action = None
    index_url_name = None
    permission_policy = None
    template_name = "wagtailadmin/fitness/confirm_action.html"

    def __init__(self, **kwargs):
        for name, value in kwargs.items():
            setattr(self, name, value)

    @classmethod
    def as_view(cls, **initkwargs):
        def view(request, pk):
            return cls(**initkwargs).dispatch(request, pk)

        return view

    def dispatch(self, request, pk):
        instance = get_object_or_404(self.model, pk=pk)
        if not self.permission_policy.user_has_permission_for_instance(
            request.user, "change", instance
        ):
            raise PermissionDenied
        if self.action.condition and not self.action.condition(instance):
            raise PermissionDenied
        if request.method == "POST":
            try:
                self.action.callback(request, instance)
            except ValidationError as exc:
                error = (
                    exc.message if hasattr(exc, "message") else "; ".join(exc.messages)
                )
                messages.error(
                    request,
                    self.action.error_message.format(object=instance, error=error),
                )
            else:
                messages.success(
                    request,
                    self.action.success_message.format(object=instance),
                )
            return redirect(self.index_url_name)
        if request.method != "GET":
            raise PermissionDenied
        return render(
            request,
            self.template_name,
            {
                "title": self.action.label,
                "action_label": self.action.label,
                "object": instance,
                "index_url": reverse(self.index_url_name),
                "header_icon": self.action.icon_name,
            },
        )


class BusinessModelViewSet(ModelViewSet):
    index_view_class = UkrainianIndexView
    add_view_class = UkrainianCreateView
    edit_view_class = UkrainianEditView
    copy_view_enabled = False
    action_definitions = ()
    column_labels = {}
    bulk_actions_enabled = True
    form_fields = ()
    index_template_name = "wagtailadmin/fitness/model_index.html"

    add_label = None

    def get_index_view_kwargs(self, **kwargs):
        return super().get_index_view_kwargs(
            column_labels=self.column_labels,
            add_label=self.add_label,
            business_viewset=self,
            bulk_actions_enabled=self.bulk_actions_enabled,
            **kwargs,
        )

    def get_edit_view_kwargs(self, **kwargs):
        return super().get_edit_view_kwargs(business_viewset=self, **kwargs)

    def get_urlpatterns(self):
        patterns = [
            pattern for pattern in super().get_urlpatterns() if pattern.name != "delete"
        ]
        for action in self.action_definitions:
            patterns.append(
                path(
                    f"{action.name}/<int:pk>/",
                    ModelActionView.as_view(
                        model=self.model,
                        action=action,
                        index_url_name=self.get_url_name("index"),
                        permission_policy=self.permission_policy,
                    ),
                    name=action.name,
                )
            )
        return patterns

    def get_action(self, name):
        return next(
            (action for action in self.action_definitions if action.name == name),
            None,
        )

    def available_actions(self, user, instance):
        if not self.permission_policy.user_has_permission_for_instance(
            user, "change", instance
        ):
            return []
        return [
            action
            for action in self.action_definitions
            if action.condition is None or action.condition(instance)
        ]

    def action_url(self, action, instance):
        return reverse(self.get_url_name(action.name), args=(instance.pk,))

    def on_register(self):
        super().on_register()
        self.model.business_viewset = self


class BusinessUserModelViewSet(BusinessModelViewSet):
    @cached_property
    def permission_policy(self):
        return business_user_permission_policy

    @cached_property
    def menu_item_class(self):
        parent = super().menu_item_class

        class BusinessUsersMenuItem(parent):
            def is_shown(self, request):
                return business_user_permission_policy.user_has_permission(
                    request.user, "view"
                )

        return BusinessUsersMenuItem

    def register_permissions(self):
        return None


class ReadOnlyModelViewSet(BusinessModelViewSet):
    inspect_view_enabled = True
    inspect_view_class = UkrainianInspectView
    bulk_actions_enabled = False

    def get_inspect_view_kwargs(self, **kwargs):
        return super().get_inspect_view_kwargs(
            field_labels=self.column_labels,
            **kwargs,
        )

    def get_urlpatterns(self):
        allowed = {"index", "index_results", "inspect"}
        return [
            pattern for pattern in super().get_urlpatterns() if pattern.name in allowed
        ]


class BusinessUserIndexViewMixin:
    @cached_property
    def permission_policy(self):
        return business_user_permission_policy


class BusinessBulkAction(BulkAction):
    template_name = "wagtailadmin/fitness/confirm_bulk_action.html"
    action_name = None
    classes = set()

    def get_action_definition(self, instance):
        return instance.business_viewset.get_action(self.action_name)

    def check_perm(self, instance):
        action = self.get_action_definition(instance)
        return action in instance.business_viewset.available_actions(
            self.request.user, instance
        )

    def object_context(self, instance):
        return {"item": instance}

    def get_execution_context(self):
        return {"self": self}

    @classmethod
    def execute_action(cls, objects, **kwargs):
        action_view = kwargs["self"]
        completed = 0
        for instance in objects:
            action = action_view.get_action_definition(instance)
            try:
                action.callback(action_view.request, instance)
            except ValidationError as exc:
                error = (
                    exc.message if hasattr(exc, "message") else "; ".join(exc.messages)
                )
                messages.error(
                    action_view.request,
                    action.error_message.format(object=instance, error=error),
                )
            else:
                completed += 1
        return completed, 0

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["action_label"] = self.display_name
        context["header_icon"] = self.model.business_viewset.icon
        return context
