from django.apps import AppConfig


class ConfigConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "config"

    def ready(self):
        from .admin import restrict_default_admin_to_superusers

        restrict_default_admin_to_superusers()
