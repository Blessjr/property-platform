import pytest
from django.urls import reverse

from apps.inquiries.models import Lead


@pytest.mark.django_db
def test_crm_create_filter_and_status(client, admin_user):
    client.force_login(admin_user)
    client.post(reverse("dashboard:crm_create"), {"name": "Ahmed", "email": "ahmed@example.com", "phone": "+971501234567"})
    lead = Lead.objects.get(name="Ahmed")
    assert lead.status == Lead.Status.NEW
    r = client.get(reverse("dashboard:crm"), {"q": "Ahmed"})
    assert b"Ahmed" in r.content
    client.post(reverse("dashboard:crm_act", args=[lead.pk]), {"action": "status", "status": "CONTACTED"})
    lead.refresh_from_db()
    assert lead.status == "CONTACTED"
    client.post(reverse("dashboard:crm_act", args=[lead.pk]), {"action": "priority", "priority": "HIGH"})
    lead.refresh_from_db()
    assert lead.priority == "HIGH"
    client.post(reverse("dashboard:crm_act", args=[lead.pk]), {"action": "assign", "assigned_to": admin_user.pk})
    lead.refresh_from_db()
    assert lead.assigned_to == admin_user
    client.post(reverse("dashboard:crm_act", args=[lead.pk]), {"action": "note", "note": "Called."})
    lead.refresh_from_db()
    assert "Called." in lead.notes


@pytest.mark.django_db
def test_crm_export_csv(client, admin_user):
    Lead.objects.create(name="Ahmed", email="a@example.com")
    client.force_login(admin_user)
    r = client.get(reverse("dashboard:crm_export"))
    assert r.status_code == 200
    assert r["Content-Type"].startswith("text/csv")
    assert b"Ahmed" in r.content
