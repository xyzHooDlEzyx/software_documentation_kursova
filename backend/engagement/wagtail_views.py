import django_filters
from wagtail.admin.filters import WagtailFilterSet
from wagtail.admin.panels import FieldPanel, ObjectList
from wagtail.admin.ui.tables import Column
from wagtail.admin.viewsets.model import ModelViewSetGroup

from config.wagtail_admin import (
    BusinessBulkAction,
    BusinessModelViewSet,
    ObjectAction,
    ReadOnlyModelViewSet,
    YesNoFieldPanel,
)

from .admin_forms import ChallengeAdminForm
from .models import Achievement, Challenge


class ChallengeFilterSet(WagtailFilterSet):
    is_archived = django_filters.BooleanFilter(label="Знято з публікації")
    goal_kind = django_filters.ChoiceFilter(
        label="Тип цілі", choices=Challenge._meta.get_field("goal_kind").choices
    )

    class Meta:
        model = Challenge
        fields = ("is_archived", "goal_kind")


def publish_challenge(request, instance):
    Challenge.objects.filter(pk=instance.pk).update(is_archived=False)


def unpublish_challenge(request, instance):
    Challenge.objects.filter(pk=instance.pk).update(is_archived=True)


class ChallengeViewSet(BusinessModelViewSet):
    add_label = "Додати челендж"
    model = Challenge
    icon = "date"
    menu_label = "Челенджі"
    url_prefix = "engagement/challenges"
    url_namespace = "engagement_challenges"
    list_display = (
        "name",
        "start_at",
        "end_at",
        "goal_kind",
        "goal_value",
        "is_archived",
    )
    list_filter = ("is_archived", "goal_kind")
    filterset_class = ChallengeFilterSet
    search_fields = ("name",)
    column_labels = {
        "name": "Назва",
        "start_at": "Початок",
        "end_at": "Завершення",
        "goal_kind": "Тип цілі",
        "goal_value": "Значення цілі",
        "is_archived": "Знято з публікації",
    }
    edit_handler = ObjectList(
        [
            FieldPanel("name", heading="Назва"),
            FieldPanel("start_at", heading="Початок"),
            FieldPanel("end_at", heading="Завершення"),
            FieldPanel("goal_kind", heading="Тип цілі"),
            FieldPanel("goal_value", heading="Значення цілі"),
            YesNoFieldPanel(
                "is_archived",
                heading="Знято з публікації",
                read_only=True,
            ),
        ],
        base_form_class=ChallengeAdminForm,
    )
    action_definitions = (
        ObjectAction(
            name="publish",
            label="Опублікувати",
            success_message="Челендж «{object}» опубліковано.",
            error_message="Не вдалося опублікувати «{object}»: {error}",
            callback=publish_challenge,
            icon_name="upload",
            condition=lambda instance: instance.is_archived,
        ),
        ObjectAction(
            name="unpublish",
            label="Зняти з публікації",
            success_message="Челендж «{object}» знято з публікації.",
            error_message="Не вдалося зняти з публікації «{object}»: {error}",
            callback=unpublish_challenge,
            icon_name="download",
            condition=lambda instance: not instance.is_archived,
        ),
    )


class AchievementViewSet(ReadOnlyModelViewSet):
    model = Achievement
    icon = "pick"
    menu_label = "Досягнення"
    url_prefix = "engagement/achievements"
    url_namespace = "engagement_achievements"
    list_display = (
        "name",
        # AchievementCode labels are display names; show the raw code here.
        Column(
            "code",
            label="Код",
            sort_key="code",
            accessor=lambda obj: str(obj.code),
        ),
        "rule_code",
        "is_archived",
    )
    search_fields = ("code", "name")
    column_labels = {
        "code": "Код",
        "name": "Назва",
        "rule_code": "Код правила",
        "is_archived": "В архіві",
    }
    inspect_view_fields = ("code", "name", "rule_code", "is_archived")


class EngagementViewSetGroup(ModelViewSetGroup):
    menu_label = "Залучення"
    menu_icon = "group"
    menu_order = 200
    items = (ChallengeViewSet, AchievementViewSet)


class PublishChallengeBulkAction(BusinessBulkAction):
    models = [Challenge]
    display_name = "Опублікувати"
    action_type = "publish"
    action_name = "publish"
    aria_label = "Опублікувати вибрані челенджі"
    action_priority = 20

    def get_success_message(self, num_parent_objects, num_child_objects):
        return f"Опубліковано челенджів: {num_parent_objects}."


class UnpublishChallengeBulkAction(BusinessBulkAction):
    models = [Challenge]
    display_name = "Зняти з публікації"
    action_type = "unpublish"
    action_name = "unpublish"
    aria_label = "Зняти з публікації вибрані челенджі"
    action_priority = 21

    def get_success_message(self, num_parent_objects, num_child_objects):
        return f"Знято з публікації челенджів: {num_parent_objects}."
