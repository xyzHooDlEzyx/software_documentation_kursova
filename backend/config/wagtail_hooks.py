from django.core.exceptions import PermissionDenied
from django.urls import path, reverse
from wagtail import hooks
from wagtail.admin.menu import MenuItem
from wagtail.admin.ui.components import Component
from wagtail.permissions import register_permission_policy

from accounts.models import BusinessUser
from accounts.wagtail_views import BusinessUserViewSet, DeactivateUserBulkAction
from catalog.models import Exercise, ProgramTemplate, ProgramTemplateStatus, Workout
from catalog.wagtail_views import ArchiveCatalogBulkAction, CatalogViewSetGroup
from engagement.models import Achievement, Challenge
from engagement.wagtail_views import (
    EngagementViewSetGroup,
    PublishChallengeBulkAction,
    UnpublishChallengeBulkAction,
)
from reporting.wagtail_views import average_activity_report, workout_popularity_report

from .wagtail_admin import (
    BusinessUserPermissionPolicy,
    ReadOnlyModelPermissionPolicy,
    register_builtin_no_delete_policies,
    register_no_delete_policy,
)

register_builtin_no_delete_policies()
for model in (Exercise, Workout, ProgramTemplate, Challenge):
    register_no_delete_policy(model)
register_permission_policy(
    Achievement,
    ReadOnlyModelPermissionPolicy(Achievement),
    exact_class=True,
)
register_permission_policy(
    BusinessUser,
    BusinessUserPermissionPolicy(BusinessUser),
    exact_class=True,
)


@hooks.register("register_admin_viewset")
def register_business_viewsets():
    return [
        CatalogViewSetGroup(),
        EngagementViewSetGroup(),
        BusinessUserViewSet(),
    ]


for bulk_action in (
    ArchiveCatalogBulkAction,
    PublishChallengeBulkAction,
    UnpublishChallengeBulkAction,
    DeactivateUserBulkAction,
):
    hooks.register("register_bulk_action", bulk_action)


@hooks.register("register_admin_urls")
def register_report_urls():
    return [
        path(
            "reports/workout-popularity/",
            workout_popularity_report,
            name="reporting_workout_popularity",
        ),
        path(
            "reports/average-activity/",
            average_activity_report,
            name="reporting_average_activity",
        ),
    ]


class ReportPermissionMenuItem(MenuItem):
    def is_shown(self, request):
        return request.user.has_perm("reporting.view_reports")


@hooks.register("register_reports_menu_item")
def register_workout_popularity_menu_item():
    return ReportPermissionMenuItem(
        "Популярність тренувань",
        reverse("reporting_workout_popularity"),
        name="workout-popularity",
        icon_name="site",
        order=100,
    )


@hooks.register("register_reports_menu_item")
def register_average_activity_menu_item():
    return ReportPermissionMenuItem(
        "Середня активність",
        reverse("reporting_average_activity"),
        name="average-activity",
        icon_name="site",
        order=200,
    )


@hooks.register("construct_main_menu")
def hide_irrelevant_main_menu_items(request, menu_items):
    hidden = {"explorer", "images", "documents", "help"}
    menu_items[:] = [item for item in menu_items if item.name not in hidden]


@hooks.register("construct_reports_menu")
def hide_irrelevant_reports(request, menu_items):
    allowed = {"workout-popularity", "average-activity"}
    menu_items[:] = [item for item in menu_items if item.name in allowed]


@hooks.register("construct_help_menu")
def hide_help_menu(request, menu_items):
    menu_items.clear()


@hooks.register("before_delete_page")
def prevent_page_deletion(request, page):
    raise PermissionDenied


@hooks.register("before_bulk_action")
def prevent_bulk_deletion(request, action_type, objects, action):
    if action_type == "delete":
        raise PermissionDenied


class FitnessSummaryPanel(Component):
    """Dashboard panel with catalog and challenge counts the user may see."""

    name = "fitness_summary"
    order = 50
    template_name = "wagtailadmin/fitness/dashboard_panel.html"

    def __init__(self, request):
        self.request = request

    def get_context_data(self, parent_context=None):
        user = self.request.user
        sections = (
            (Exercise, "Вправи", "exercise", "catalog_exercises"),
            (Workout, "Тренування", "workout", "catalog_workouts"),
            (ProgramTemplate, "Шаблони програм", "programtemplate", None),
            (Challenge, "Челенджі", "challenge", "engagement_challenges"),
        )
        namespaces = {ProgramTemplate: "catalog_program_templates"}
        items = []
        for model, label, model_name, namespace in sections:
            namespace = namespace or namespaces[model]
            app_label = model._meta.app_label
            if not user.has_perm(f"{app_label}.view_{model_name}"):
                continue
            queryset = model.objects.all()
            if model is ProgramTemplate:
                archived = queryset.filter(
                    status=ProgramTemplateStatus.ARCHIVED
                ).count()
                active = queryset.filter(status=ProgramTemplateStatus.PUBLISHED).count()
            elif model is Challenge:
                archived = queryset.filter(is_archived=True).count()
                active = queryset.filter(is_archived=False).count()
            else:
                archived = queryset.filter(is_archived=True).count()
                active = queryset.filter(is_archived=False).count()
            items.append(
                {
                    "label": label,
                    "url": reverse(f"{namespace}:index"),
                    "active": active,
                    "archived": archived,
                }
            )
        reports = []
        if user.has_perm("reporting.view_reports"):
            reports = [
                {
                    "label": "Популярність тренувань",
                    "url": reverse("reporting_workout_popularity"),
                },
                {
                    "label": "Середня активність",
                    "url": reverse("reporting_average_activity"),
                },
            ]
        return {"items": items, "reports": reports}


@hooks.register("construct_homepage_panels")
def show_fitness_summary(request, panels):
    # Page-related panels are irrelevant: the project has no Wagtail pages.
    panels[:] = [FitnessSummaryPanel(request)]
