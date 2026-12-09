from django.contrib import messages as flash
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.listings.models import Listing

from .forms import MessageForm
from .services import conversations_for, mark_read, post_message, start_conversation


@login_required
def inbox(request):
    conversations = list(conversations_for(request.user))
    for c in conversations:
        c.other_name = c.display_name_for(request.user)
    return render(request, "messaging/inbox.html", {"conversations": conversations, "page_title": "Messages"})


@login_required
def thread(request, pk):
    conversation = get_object_or_404(conversations_for(request.user), pk=pk)  # participants only
    form = MessageForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            try:
                post_message(conversation, request.user, form.cleaned_data["body"])
                return redirect("messaging:thread", pk=pk)
            except (ValidationError, PermissionDenied) as exc:
                flash.error(request, "; ".join(getattr(exc, "messages", [str(exc)])))
    mark_read(conversation, request.user)
    return render(
        request,
        "messaging/thread.html",
        {
            "conversation": conversation,
            "chat": conversation.messages.select_related("sender"),
            "other_name": conversation.display_name_for(request.user),
            "form": MessageForm(),
            "page_title": conversation.listing.title,
        },
    )


@login_required
@require_POST
def start(request, listing_id):
    listing = get_object_or_404(Listing.objects.published(), pk=listing_id)
    form = MessageForm(request.POST)
    if not form.is_valid():
        flash.error(request, "Write a message first.")
        return redirect(listing.get_absolute_url())
    try:
        conversation = start_conversation(listing, request.user, form.cleaned_data["body"])
    except ValidationError as exc:
        flash.error(request, "; ".join(exc.messages))
        return redirect(listing.get_absolute_url())
    flash.success(request, "Message sent. You'll be notified when the owner replies.")
    return redirect("messaging:thread", pk=conversation.pk)
