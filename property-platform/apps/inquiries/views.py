from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.listings.models import Listing
from apps.notifications.services import notify_new_inquiry

from .forms import ContactMessageForm, InquiryForm
from .models import Inquiry


@require_POST
def send_inquiry(request, listing_id):
    listing = get_object_or_404(Listing.objects.published(), pk=listing_id)
    form = InquiryForm(request.POST)
    if form.is_valid():
        inquiry = form.save(commit=False)
        inquiry.listing = listing
        inquiry.client = request.user if request.user.is_authenticated else None
        inquiry.save()
        notify_new_inquiry(inquiry)
        messages.success(request, "Your message was sent to the owner.")
    else:
        messages.error(request, "Please fill in your name, a contact and a message.")
    return redirect(listing.get_absolute_url())


@login_required
def mine(request):
    inquiries = Inquiry.objects.filter(client=request.user).select_related("listing", "listing__owner").order_by("-created_at")
    return render(
        request,
        "inquiries/mine.html",
        {
            "page_title": "My sent inquiries",
            "inquiries": inquiries,
        },
    )


def contact(request):
    form = ContactMessageForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        contact_message = form.save(commit=False)
        if request.user.is_authenticated:
            contact_message.user = request.user
        contact_message.save()
        messages.success(request, "Thanks for reaching out. Your message has been sent to our support team.")
        return redirect("contact")
    return render(request, "pages/contact.html", {"form": form})
