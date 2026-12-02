from django.db import migrations, models


def identify_superadmins(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    User.objects.filter(is_superuser=True).update(role="SUPERADMIN", is_staff=True)
    User.objects.filter(role="WEBSITE_ADMIN", is_superuser=False).update(is_staff=True)


def restore_legacy_roles(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    User.objects.filter(role__in=("SUPERADMIN", "WEBSITE_ADMIN")).update(role="OWNER")


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0003_user_avatar_alter_user_role"),
    ]

    operations = [
        migrations.AlterField(
            model_name="user",
            name="role",
            field=models.CharField(
                choices=[
                    ("CLIENT", "Client"),
                    ("OWNER", "Owner"),
                    ("WEBSITE_ADMIN", "Website Admin"),
                    ("SUPERADMIN", "Superadmin"),
                ],
                default="CLIENT",
                max_length=13,
            ),
        ),
        migrations.RunPython(identify_superadmins, restore_legacy_roles),
    ]
