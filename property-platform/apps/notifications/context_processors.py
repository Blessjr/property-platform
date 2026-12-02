def badges(request):
    """Unread counters for the navbar / dashboard sidebar."""
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {}
    from apps.messaging.services import unread_messages_count

    from .services import unread_count

    return {"unread_notifications": unread_count(user), "unread_messages": unread_messages_count(user)}
