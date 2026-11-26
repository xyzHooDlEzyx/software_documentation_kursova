import django_filters
from django.core.exceptions import ValidationError
from wagtail.admin.filters import WagtailFilterSet

from config.wagtail_admin import (
    BusinessBulkAction,
    BusinessUserIndexViewMixin,
    BusinessUserModelViewSet,
    ObjectAction,
    UkrainianIndexView,
)

from .models import BusinessUser


class BusinessUserFilterSet(WagtailFilterSet):
    is_active = django_filters.BooleanFilter(label="Активний")

    class Meta:
        model = BusinessUser
        fields = ("is_active",)


def deactivate_user(request, instance):
    if instance.pk == request.user.pk:
        raise ValidationError("Неможливо деактивувати власний акаунт.")
    if instance.is_superuser:
        raise ValidationError("Неможливо деактивувати технічного суперкористувача.")
    BusinessUser.objects.filter(pk=instance.pk).update(is_active=False)


class BusinessUserIndexView(BusinessUserIndexViewMixin, UkrainianIndexView):
    def get_base_queryset(self):
        queryset = super().get_base_queryset()
        if self.request.user.is_superuser:
            return queryset
        return queryset.filter(is_superuser=False)

    def get_edit_url(self, instance):
        return None


class BusinessUserViewSet(BusinessUserModelViewSet):
    model = BusinessUser
    icon = "user"
    menu_label = "Користувачі"
    menu_order = 300
    add_to_admin_menu = True
    url_prefix = "accounts/users"
    url_namespace = "business_users"
    index_view_class = BusinessUserIndexView
    list_display = ("id", "email", "is_active")
    list_filter = ("is_active",)
    filterset_class = BusinessUserFilterSet
    search_fields = ("email",)
    ordering = ("id",)
    column_labels = {
        "id": "ID",
        "email": "Електронна пошта",
        "is_active": "Активний",
    }
    action_definitions = (
        ObjectAction(
            name="deactivate",
            label="Деактивувати",
            success_message="Акаунт «{object}» деактивовано.",
            error_message="Не вдалося деактивувати «{object}»: {error}",
            callback=deactivate_user,
            icon_name="user",
            condition=lambda instance: instance.is_active and not instance.is_superuser,
        ),
    )

    def get_queryset(self, request):
        queryset = BusinessUser.objects.order_by("id")
        if request.user.is_superuser:
            return queryset
        return queryset.filter(is_superuser=False)

    def get_urlpatterns(self):
        allowed = {"index", "index_results", "deactivate"}
        return [
            pattern for pattern in super().get_urlpatterns() if pattern.name in allowed
        ]


class DeactivateUserBulkAction(BusinessBulkAction):
    models = [BusinessUser]
    display_name = "Деактивувати"
    action_type = "deactivate"
    action_name = "deactivate"
    aria_label = "Деактивувати вибрані акаунти"
    action_priority = 20

    def get_success_message(self, num_parent_objects, num_child_objects):
        return f"Деактивовано акаунтів: {num_parent_objects}."
