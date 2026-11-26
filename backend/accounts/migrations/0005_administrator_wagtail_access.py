from django.db import migrations


def grant_wagtail_access(apps, schema_editor):
    group = apps.get_model("auth", "Group").objects.get(name="Administrator")
    permission = apps.get_model("auth", "Permission").objects.get(
        content_type__app_label="wagtailadmin",
        codename="access_admin",
    )
    group.permissions.add(permission)


def revoke_wagtail_access(apps, schema_editor):
    group = apps.get_model("auth", "Group").objects.filter(name="Administrator").first()
    if group is None:
        return
    permission = (
        apps.get_model("auth", "Permission")
        .objects.filter(
            content_type__app_label="wagtailadmin",
            codename="access_admin",
        )
        .first()
    )
    if permission is not None:
        group.permissions.remove(permission)


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0004_administrator_group"),
        ("wagtailadmin", "0001_create_admin_access_permissions"),
    ]

    operations = [migrations.RunPython(grant_wagtail_access, revoke_wagtail_access)]
