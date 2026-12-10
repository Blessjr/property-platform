import pytest
from django.urls import reverse

from apps.monitoring import services
from apps.monitoring.models import Backup, FailedLogin


@pytest.mark.django_db
def test_system_health_and_backup(tmp_path):
    health = services.system_health()
    assert "database" in health and "migrations" in health and "disk" in health
    assert health["database"]["ok"] is True

    backup = services.backup_database(dest=tmp_path / "test_backup.sqlite3", note="test")
    print("BACKUP_NOTE", backup.note)
    assert backup.status == Backup.Status.OK, backup.note
    assert backup.size_bytes >= 0
    assert backup.name == "test_backup.sqlite3"


@pytest.mark.django_db
def test_retention_cleanup():
    FailedLogin.objects.create(username="x")
    result = services.cleanup_retention(days=1)
    assert isinstance(result, dict)


@pytest.mark.django_db
def test_failed_login_recorded(client):
    client.post(reverse("accounts:login"), {"username": "nobody", "password": "wrong"})
    assert FailedLogin.objects.filter(username="nobody").exists()


@pytest.mark.django_db
def test_health_dashboard_admin(client, admin_user):
    client.force_login(admin_user)
    r = client.get(reverse("monitoring:health"))
    assert r.status_code == 200
