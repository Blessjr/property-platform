import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from apps.accounts.models import VerificationRequest


@pytest.mark.django_db
def test_verification_submit_and_render(client, client_user):
    client.force_login(client_user)
    r = client.post(
        reverse("accounts:verification"),
        {
            "scope": "IDENTITY",
            "doc_type": "EMIRATES_ID",
            "note": "Please check",
        },
    )
    assert r.status_code == 302
    req = VerificationRequest.objects.get(user=client_user)
    assert req.status == VerificationRequest.Status.PENDING
    r = client.get(reverse("accounts:verification"))
    assert b"Pending" in r.content


@pytest.mark.django_db
def test_verification_document_upload(client, client_user):
    client.force_login(client_user)
    doc = SimpleUploadedFile("id.pdf", b"%PDF-1.4 test", content_type="application/pdf")
    r = client.post(reverse("accounts:verification"), {"scope": "IDENTITY", "doc_type": "PASSPORT", "document": doc})
    assert r.status_code == 302
    req = VerificationRequest.objects.get(user=client_user)
    assert req.document
