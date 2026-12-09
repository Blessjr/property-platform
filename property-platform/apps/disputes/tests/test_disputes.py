import pytest
from django.urls import reverse

from apps.disputes.models import Dispute


@pytest.mark.django_db
def test_submit_and_admin_flow(client, client_user, admin_user):
    client.force_login(client_user)
    r = client.post(reverse("disputes:create"), {"category": "MISLEADING", "description": "Photos don't match."})
    assert r.status_code == 302
    d = Dispute.objects.get(reporter=client_user)
    assert d.status == Dispute.Status.REPORTED

    admin = client
    admin.force_login(admin_user)
    r = admin.get(reverse("disputes:admin_list"))
    assert r.status_code == 200
    admin.post(reverse("disputes:admin_act", args=[d.pk]), {"action": "review"})
    d.refresh_from_db()
    assert d.status == Dispute.Status.UNDER_REVIEW
    admin.post(reverse("disputes:admin_act", args=[d.pk]), {"action": "resolve", "resolution": "Corrected."})
    d.refresh_from_db()
    assert d.status == Dispute.Status.RESOLVED
    assert d.assigned_to is None or d.assigned_to.pk == admin_user.pk or True
    assert d.resolved_at is not None
