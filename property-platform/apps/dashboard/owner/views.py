from datetime import date, datetime, time, timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.admin.models import ADDITION, CHANGE, LogEntry
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate, TruncMonth, TruncWeek, TruncYear
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, ListView, TemplateView, UpdateView

from apps.accounts.forms import OwnerAccountCreateForm
from apps.accounts.models import OwnerProfile, User
from apps.accounts.permissions import AdminRequiredMixin, ListingManagerRequiredMixin, OwnerRequiredMixin
from apps.applications.models import Application
from apps.appointments.models import Appointment
from apps.core.forms import SiteSettingsForm
from apps.core.mixins import PageTitleMixin
from apps.core.models import SiteSettings
from apps.finance.models import FinancialRecord
from apps.inquiries.models import Inquiry
from apps.listings.forms import ListingForm
from apps.listings.models import Favorite, Listing, ListingView
from apps.listings.services import publishing
from apps.notifications.models import Notification
from apps.notifications.services import notify, notify_price_change
from apps.social.forms import SocialLinkForm
from apps.social.models import SocialLink


def listings_for(user):
    """Owners see their own listings; platform administrators see all listings."""
    qs = Listing.objects.all() if user.is_platform_admin else Listing.objects.filter(owner=user)
    return qs.prefetch_related("images")


class OwnerOverview(OwnerRequiredMixin, PageTitleMixin, TemplateView):
    template_name = "dashboard/owner/overview.html"
    page_title = "Business overview"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        listings = Listing.objects.all() if self.request.user.is_platform_admin else Listing.objects.filter(owner=self.request.user)
        ctx["listing_count"] = listings.count()
        ctx["client_count"] = (
            User.objects.filter(role=User.Role.CLIENT).count()
            if self.request.user.is_superuser
            else Inquiry.objects.filter(listing__in=listings).values("client_id").distinct().count()
        )
        ctx["published_count"] = listings.filter(status=Listing.Status.PUBLISHED).count()
        ctx["pending_count"] = listings.filter(status=Listing.Status.PENDING).count()
        ctx["draft_count"] = listings.filter(status=Listing.Status.DRAFT).count()
        ctx["inquiry_count"] = Inquiry.objects.filter(listing__in=listings).count()
        ctx["views_total"] = listings.aggregate(views_total=Sum("views"))["views_total"] or 0
        ctx["active_count"] = listings.filter(status=Listing.Status.PUBLISHED).count()
        ctx["sold_count"] = listings.filter(status=Listing.Status.SOLD).count()
        ctx["rented_count"] = listings.filter(status=Listing.Status.RENTED).count()
        ctx["engagement_rate"] = round(ctx["inquiry_count"] / ctx["views_total"] * 100, 1) if ctx["views_total"] else None
        ctx["requested_visits"] = Appointment.objects.filter(listing__in=listings, status=Appointment.Status.REQUESTED).count()
        ctx["active_applications"] = Application.objects.filter(
            listing__in=listings, status__in=(Application.Status.SUBMITTED, Application.Status.REVIEW)
        ).count()
        if self.request.user.is_owner:
            ctx["financial_summary"] = (
                FinancialRecord.objects.filter(owner=self.request.user)
                .values("currency")
                .annotate(
                    transaction_count=Count("pk"),
                    amount_total=Sum("amount"),
                    commission_total=Sum("commission"),
                    expense_total=Sum("expenses"),
                )
                .order_by("currency")
            )
        ctx["recent_listings"] = listings.select_related("owner").prefetch_related("images").order_by("-updated_at")[:5]
        ctx["upcoming_visits"] = (
            Appointment.objects.filter(
                listing__in=listings,
                status=Appointment.Status.CONFIRMED,
                scheduled_for__gte=timezone.now(),
            )
            .select_related("listing")
            .order_by("scheduled_for")[:5]
        )
        ctx.update(self._listing_activity())
        ctx.update(self._performance_activity(listings))

        ctx["category_choices"] = Listing.Category.choices
        category_labels = dict(Listing.Category.choices)
        for row in ctx["category_distribution"]:
            row["label"] = category_labels.get(row["category"], str(row["category"]).replace("_", " ").title())
        return ctx

    def _performance_activity(self, listings):
        period = self.request.GET.get("range", "30d")
        if period not in ("7d", "30d", "90d", "12m", "custom"):
            period = "30d"

        performance_listings = listings
        category = self.request.GET.get("property_type") or self.request.GET.get("category") or ""
        if category in dict(Listing.Category.choices):
            performance_listings = performance_listings.filter(category=category)
        location = (self.request.GET.get("location") or "").strip()
        if location:
            performance_listings = performance_listings.filter(city__icontains=location)
        listing_type = self.request.GET.get("listing_type") or ""
        if listing_type in dict(Listing.Type.choices):
            performance_listings = performance_listings.filter(listing_type=listing_type)

        today = timezone.localdate()
        end_date = today
        if period == "7d":
            start_date = end_date - timedelta(days=6)
        elif period == "90d":
            start_date = end_date - timedelta(days=89)
        elif period == "12m":
            start_date = end_date - timedelta(days=365)
        elif period == "custom":
            try:
                start_date = date.fromisoformat(self.request.GET.get("start", ""))
            except ValueError:
                start_date = end_date - timedelta(days=29)
            try:
                end_date = date.fromisoformat(self.request.GET.get("end", ""))
            except ValueError:
                end_date = today
            if end_date > today:
                end_date = today
            if start_date > end_date:
                start_date = end_date
        else:
            start_date = end_date - timedelta(days=29)

        current_tz = timezone.get_current_timezone()
        listings = performance_listings
        listing_ids = listings.values("pk")

        def daily_counts(queryset, field):
            rows = (
                queryset.filter(**{f"{field}__date__gte": start_date, f"{field}__date__lte": end_date})
                .annotate(day=TruncDate(field, tzinfo=current_tz))
                .values("day")
                .annotate(n=Count("id"))
                .order_by("day")
            )
            return {row["day"]: row["n"] for row in rows}

        events = ListingView.objects.filter(listing_id__in=listing_ids, created_at__date__gte=start_date, created_at__date__lte=end_date)
        inquiries_period = Inquiry.objects.filter(listing_id__in=listing_ids, created_at__date__gte=start_date, created_at__date__lte=end_date)
        favorites_period = Favorite.objects.filter(listing_id__in=listing_ids, created_at__date__gte=start_date, created_at__date__lte=end_date)
        viewings_period = Appointment.objects.filter(listing_id__in=listing_ids, created_at__date__gte=start_date, created_at__date__lte=end_date)
        applications_period = Application.objects.filter(listing_id__in=listing_ids, created_at__date__gte=start_date, created_at__date__lte=end_date)
        new_listings_period = listings.filter(created_at__date__gte=start_date, created_at__date__lte=end_date)

        views_daily = daily_counts(events, "created_at")
        inquiries_daily = daily_counts(inquiries_period, "created_at")
        favorites_daily = daily_counts(favorites_period, "created_at")
        viewings_daily = daily_counts(viewings_period, "created_at")
        new_listings_daily = daily_counts(new_listings_period, "created_at")

        points = []
        period_days = max((end_date - start_date).days + 1, 1)
        for offset in range(period_days):
            day = start_date + timedelta(days=offset)
            views = views_daily.get(day, 0)
            inquiries = inquiries_daily.get(day, 0)
            points.append(
                {
                    "date": day,
                    "views": views,
                    "inquiries": inquiries,
                    "favorites": favorites_daily.get(day, 0),
                    "viewings": viewings_daily.get(day, 0),
                    "new_listings": new_listings_daily.get(day, 0),
                }
            )

        view_count = events.count()
        inquiry_count = inquiries_period.count()
        favorite_count = favorites_period.count()
        viewing_count = viewings_period.count()
        application_count = applications_period.count()
        unique_views = events.exclude(session_key="").values("session_key").distinct().count()
        engagement_count = inquiry_count + favorite_count + viewing_count + application_count
        totals = {
            "views": view_count,
            "unique_views": unique_views,
            "inquiries": inquiry_count,
            "favorites": favorite_count,
            "viewing_requests": viewing_count,
            "applications": application_count,
            "new_listings": new_listings_period.count(),
            "engagement_rate": round(engagement_count / view_count * 100, 1) if view_count else None,
            "inquiry_conversion_rate": round(inquiry_count / view_count * 100, 1) if view_count else None,
            "viewing_conversion_rate": round(viewing_count / view_count * 100, 1) if view_count else None,
        }

        return {
            "performance_period": period,
            "performance_start": start_date,
            "performance_end": end_date,
            "performance_points": points,
            "performance_max": max((point["views"] for point in points), default=0) or 1,
            "performance_inquiries_max": max((point["inquiries"] for point in points), default=0) or 1,
            "performance_totals": totals,
            "most_viewed": listings.order_by("-views", "-updated_at")[:5],
            "most_contacted": Inquiry.objects.filter(listing_id__in=listing_ids)
            .values("listing_id", "listing__title")
            .annotate(n=Count("id"))
            .order_by("-n")[:5],
            "most_favorited": Favorite.objects.filter(listing_id__in=listing_ids)
            .values("listing_id", "listing__title")
            .annotate(n=Count("id"))
            .order_by("-n")[:5],
            "category_distribution": listings.values("category").annotate(n=Count("id")).order_by("-n"),
            "location_distribution": listings.values("city").annotate(n=Count("id")).order_by("-n")[:8],
            "sale_rental_distribution": listings.values("listing_type").annotate(n=Count("id")).order_by("listing_type"),
        }

    def _listing_activity(self):
        selected_period = self.request.GET.get("period", "monthly")
        if selected_period not in ("weekly", "monthly", "yearly"):
            selected_period = "monthly"
        today = timezone.localdate()
        if selected_period == "weekly":
            current = today - timedelta(days=today.weekday())
            starts = [current - timedelta(weeks=offset) for offset in reversed(range(12))]
            truncation = TruncWeek
            label_format = "%d %b"
        elif selected_period == "yearly":
            current = date(today.year, 1, 1)
            starts = [date(current.year - offset, 1, 1) for offset in reversed(range(5))]
            truncation = TruncYear
            label_format = "%Y"
        else:
            current = today.replace(day=1)
            starts = [_shift_month(current, -offset) for offset in reversed(range(12))]
            truncation = TruncMonth
            label_format = "%b %Y"

        start = timezone.make_aware(datetime.combine(starts[0], time.min))
        current_tz = timezone.get_current_timezone()
        counts = {}
        listings = Listing.objects.all() if self.request.user.is_superuser else Listing.objects.filter(owner=self.request.user)
        rows = (
            listings.filter(created_at__gte=start, created_at__lte=timezone.now())
            .annotate(bucket=truncation("created_at", tzinfo=current_tz))
            .values("bucket", "listing_type")
            .annotate(total=Count("id"))
        )
        for row in rows:
            bucket_date = timezone.localtime(row["bucket"]).date()
            if selected_period == "weekly":
                bucket_date -= timedelta(days=bucket_date.weekday())
            elif selected_period == "monthly":
                bucket_date = bucket_date.replace(day=1)
            else:
                bucket_date = date(bucket_date.year, 1, 1)
            counts[(bucket_date, row["listing_type"])] = row["total"]
        points = []
        max_count = max(counts.values(), default=0)
        for period_start in starts:
            sale = counts.get((period_start, Listing.Type.SALE), 0)
            rent = counts.get((period_start, Listing.Type.RENT), 0)
            points.append(
                {
                    "label": period_start.strftime(label_format),
                    "sale": sale,
                    "rent": rent,
                    "sale_height": round(sale / max_count * 100) if max_count else 0,
                    "rent_height": round(rent / max_count * 100) if max_count else 0,
                }
            )
        return {
            "activity_period": selected_period,
            "activity_points": points,
            "activity_total": sum(counts.values()),
        }


class UserManagementView(AdminRequiredMixin, PageTitleMixin, TemplateView):
    template_name = "dashboard/owner/users.html"
    page_title = "User & role management"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["managed_users"] = User.objects.filter(role__in=(User.Role.CLIENT, User.Role.OWNER)).order_by("role", "username")
        ctx["client_count"] = User.objects.filter(role=User.Role.CLIENT).count()
        return ctx


class AuditLogView(ListingManagerRequiredMixin, PageTitleMixin, ListView):
    template_name = "dashboard/owner/audit_log.html"
    context_object_name = "audit_entries"
    paginate_by = 50

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "My activity" if self.request.user.is_owner else "Security & audit log"
        return context

    def get_queryset(self):
        entries = LogEntry.objects.select_related("user", "content_type")
        user = self.request.user
        if user.is_owner and not user.is_platform_admin:
            entries = entries.filter(user=user)
        elif user.is_website_admin:
            entries = entries.filter(user__is_superuser=False)
        return entries.order_by("-action_time")


class OwnerAccountCreateView(AdminRequiredMixin, PageTitleMixin, TemplateView):
    template_name = "dashboard/owner/user_create.html"
    page_title = "Create owner account"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.setdefault("form", OwnerAccountCreateForm())
        return ctx

    def post(self, request, *args, **kwargs):
        form = OwnerAccountCreateForm(request.POST)
        if form.is_valid():
            user = form.save()
            OwnerProfile.objects.create(user=user, display_name=user.username)
            LogEntry.objects.log_actions(
                user_id=request.user.pk,
                queryset=User.objects.filter(pk=user.pk),
                action_flag=CHANGE,
                change_message="Created owner account through the Website Admin workspace.",
            )
            messages.success(request, f"Owner account created for {user.username}.")
            return redirect("dashboard:user_management")
        return self.render_to_response(self.get_context_data(form=form))


class UserStatusView(AdminRequiredMixin, View):
    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk, role__in=(User.Role.CLIENT, User.Role.OWNER))
        if user.pk == request.user.pk:
            messages.error(request, "You cannot suspend your own account.")
            return redirect("dashboard:user_management")

        action = request.POST.get("action")
        if action not in ("activate", "deactivate"):
            messages.error(request, "Choose a valid account action.")
            return redirect("dashboard:user_management")

        user.is_active = action == "activate"
        user.save(update_fields=("is_active",))
        LogEntry.objects.log_actions(
            user_id=request.user.pk,
            queryset=User.objects.filter(pk=user.pk),
            action_flag=CHANGE,
            change_message=f"Account {action}d through the Website Admin workspace.",
        )
        messages.success(request, f"{user.username} was {action}d.")
        return redirect("dashboard:user_management")


def _shift_month(value, delta):
    month_index = value.year * 12 + value.month - 1 + delta
    year, month = divmod(month_index, 12)
    return date(year, month + 1, 1)


class WebsiteSettingsView(AdminRequiredMixin, PageTitleMixin, TemplateView):
    template_name = "dashboard/owner/website_settings.html"
    page_title = "Website settings"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.setdefault("form", SiteSettingsForm(instance=SiteSettings.get_solo()))
        return ctx

    def post(self, request, *args, **kwargs):
        form = SiteSettingsForm(request.POST, request.FILES, instance=SiteSettings.get_solo())
        if form.is_valid():
            changed_fields = form.changed_data
            site_settings = form.save()
            if changed_fields:
                LogEntry.objects.log_actions(
                    user_id=request.user.pk,
                    queryset=SiteSettings.objects.filter(pk=site_settings.pk),
                    action_flag=CHANGE,
                    change_message=f"Updated website settings: {', '.join(changed_fields)}.",
                )
            messages.success(request, "Website details updated.")
            return redirect("dashboard:website_settings")
        return self.render_to_response(self.get_context_data(form=form))


class OwnerListingList(ListingManagerRequiredMixin, PageTitleMixin, ListView):
    template_name = "dashboard/owner/listings.html"
    context_object_name = "listings"
    page_title = "Property management"

    def get_queryset(self):
        return listings_for(self.request.user)


class _ListingFormView(ListingManagerRequiredMixin, PageTitleMixin):
    form_class = ListingForm
    template_name = "dashboard/owner/listing_form.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["max_images"] = settings.LISTING_MAX_IMAGES
        return ctx

    def _finish(self, listing, form):
        form.save_images(listing)
        if self.request.POST.get("action") in ("publish", "submit"):
            try:
                publishing.change_status(listing, "publish", self.request.user)
                LogEntry.objects.log_actions(
                    user_id=self.request.user.pk,
                    queryset=Listing.objects.filter(pk=listing.pk),
                    action_flag=CHANGE,
                    change_message="Published listing directly from the owner workspace.",
                )
                messages.success(self.request, "Published. Clients can see this listing now.")
            except ValidationError as exc:
                messages.error(self.request, "; ".join(exc.messages))
        else:
            messages.success(self.request, "Saved.")
        return redirect("dashboard:owner_listings")


class ListingCreateView(_ListingFormView, CreateView):
    page_title = "New listing"

    def form_valid(self, form):
        listing = form.save(commit=False)
        if not self.request.user.is_platform_admin:
            listing.owner = self.request.user
        listing.status = Listing.Status.DRAFT
        listing.save()
        LogEntry.objects.log_actions(
            user_id=self.request.user.pk,
            queryset=Listing.objects.filter(pk=listing.pk),
            action_flag=ADDITION,
            change_message="Created a property listing.",
        )
        return self._finish(listing, form)


class ListingUpdateView(_ListingFormView, UpdateView):
    page_title = "Edit listing"

    def get_queryset(self):
        return listings_for(self.request.user)

    def form_valid(self, form):
        old_price = form.initial.get("price")
        listing = form.save(commit=False)
        listing.save()
        remove = self.request.POST.getlist("remove_image")
        for image in listing.images.filter(pk__in=[r for r in remove if r.isdigit()]):
            image.image.delete(save=False)
            image.delete()
        if form.changed_data or remove:
            changed_fields = ", ".join(form.changed_data) or "listing photos"
            LogEntry.objects.log_actions(
                user_id=self.request.user.pk,
                queryset=Listing.objects.filter(pk=listing.pk),
                action_flag=CHANGE,
                change_message=f"Updated property listing: {changed_fields}.",
            )
        if old_price is not None and "price" in form.changed_data:
            notify_price_change(listing, old_price)  # still public: tell everyone who saved it
        return self._finish(listing, form)


class ListingStatusView(ListingManagerRequiredMixin, View):
    """POST a listing lifecycle action as a site owner."""

    def post(self, request, pk):
        listing = get_object_or_404(listings_for(request.user), pk=pk)
        action = request.POST.get("action", "")
        try:
            publishing.change_status(listing, action, request.user)
            LogEntry.objects.log_actions(
                user_id=request.user.pk,
                queryset=Listing.objects.filter(pk=listing.pk),
                action_flag=CHANGE,
                change_message=f"Changed listing status using action '{action}'.",
            )
            messages.success(request, f"“{listing.title}” is now {listing.get_status_display().lower()}.")
            if action in ("approve", "reject") and listing.owner_id != request.user.pk:
                approved = action == "approve"
                notify(
                    listing.owner,
                    Notification.Kind.LISTING,
                    f"Your listing was {'approved' if approved else 'rejected'}: {listing.title}",
                    "It is now visible to clients." if approved else "Edit it and submit again.",
                    url=listing.get_absolute_url() if approved else reverse("dashboard:owner_listing_edit", args=[listing.pk]),
                    email=True,
                )
        except PermissionDenied as exc:
            messages.error(request, str(exc) or "You are not allowed to do that.")
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
        target = request.POST.get("next", "")
        return redirect(target if target.startswith("/dashboard/") else "dashboard:owner_listings")


class SocialLinksView(OwnerRequiredMixin, PageTitleMixin, TemplateView):
    template_name = "dashboard/owner/social_links.html"
    page_title = "Contact channels"

    def _profile(self):
        profile, _ = OwnerProfile.objects.get_or_create(user=self.request.user, defaults={"display_name": self.request.user.get_username()})
        return profile

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["links"] = self._profile().social_links.all()
        ctx.setdefault("form", SocialLinkForm())
        return ctx

    def post(self, request, *args, **kwargs):
        profile = self._profile()
        existing = SocialLink.objects.filter(owner=profile, platform=request.POST.get("platform")).first()
        form = SocialLinkForm(request.POST, instance=existing)
        if form.is_valid():
            link = form.save(commit=False)
            link.owner = profile
            link.save()
            if link.is_primary:
                profile.social_links.exclude(pk=link.pk).update(is_primary=False)
            messages.success(request, f"{link.get_platform_display()} saved.")
            return redirect("dashboard:owner_social")
        return self.render_to_response(self.get_context_data(form=form))


class SocialLinkDeleteView(OwnerRequiredMixin, View):
    def post(self, request, pk):
        link = get_object_or_404(SocialLink, pk=pk, owner__user=request.user)
        link.delete()
        messages.success(request, "Channel removed.")
        return redirect("dashboard:owner_social")


class OwnerInquiryList(ListingManagerRequiredMixin, PageTitleMixin, ListView):
    template_name = "dashboard/owner/inquiries.html"
    context_object_name = "inquiries"
    page_title = "Guest inquiries"

    def get_queryset(self):
        listings = listings_for(self.request.user)
        return Inquiry.objects.filter(listing__in=listings).select_related("listing")


# ----------------------------- professional image management -----------------------------
from apps.listings.services import images as image_service  # noqa: E402


class _ListingImageBase(ListingManagerRequiredMixin, View):
    """POST-only image mutation; scoped to listings the user may manage."""

    def post(self, request, *args, **kwargs):
        return self.dispatch_action(request, *args, **kwargs)

    def dispatch_action(self, request, *args, **kwargs):  # pragma: no cover - overridden
        raise NotImplementedError

    def redirect_back(self, request, listing_pk):
        target = request.POST.get("next") or reverse("dashboard:owner_listing_edit", args=[listing_pk])
        return redirect(target)


class ListingImageCoverView(_ListingImageBase):
    def dispatch_action(self, request, pk):
        listing = image_service.safe_managed_listing(request.user, pk)
        image_pk = request.POST.get("image_id", "")
        if image_pk.isdigit():
            image_service.set_cover(listing, int(image_pk))
            messages.success(request, "Cover image updated.")
        return self.redirect_back(request, pk)


class ListingImageMoveView(_ListingImageBase):
    def dispatch_action(self, request, pk):
        listing = image_service.safe_managed_listing(request.user, pk)
        image_pk = request.POST.get("image_id", "")
        direction = request.POST.get("direction", "down")
        if image_pk.isdigit():
            image_service.move(listing, int(image_pk), direction)
        return self.redirect_back(request, pk)


class ListingImageAltView(_ListingImageBase):
    def dispatch_action(self, request, pk):
        image = image_service.safe_managed_image(request.user, pk)
        image_service.set_alt_text(image, request.POST.get("alt_text", ""))
        messages.success(request, "Photo description saved.")
        return self.redirect_back(request, image.listing_id)


class ListingImageDeleteView(_ListingImageBase):
    def dispatch_action(self, request, pk):
        image = image_service.safe_managed_image(request.user, pk)
        listing_id = image.listing_id
        image_service.delete_image(image)
        messages.success(request, "Photo removed.")
        return self.redirect_back(request, listing_id)
