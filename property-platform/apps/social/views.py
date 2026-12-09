from django import forms
from django.contrib import messages
from django.contrib.admin.models import ADDITION, CHANGE, LogEntry
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from django.views.generic import ListView

from apps.accounts.models import User
from apps.accounts.permissions import AdminRequiredMixin
from apps.core.mixins import PageTitleMixin

from .forms import ReviewForm
from .models import Review


@login_required
def client_reviews(request):
    if request.user.role != User.Role.CLIENT:
        raise PermissionDenied
    reviews = Review.objects.filter(user=request.user)
    if request.method == "POST":
        form = ReviewForm(request.POST)
        if form.is_valid():
            Review.objects.update_or_create(
                user=request.user,
                category=form.cleaned_data["category"],
                defaults={
                    "rating": form.cleaned_data["rating"],
                    "body": form.cleaned_data["body"],
                    "status": Review.Status.PENDING,
                },
            )
            messages.success(request, "Review submitted. It will appear after a Website Admin reviews it.")
            return redirect("social:client_reviews")
    else:
        form = ReviewForm()
    return render(
        request,
        "social/client_reviews.html",
        {
            "page_title": "Website and service reviews",
            "form": form,
            "reviews": reviews,
        },
    )


class OwnerReviewList(AdminRequiredMixin, PageTitleMixin, ListView):
    template_name = "social/owner_reviews.html"
    context_object_name = "reviews"
    page_title = "Client reviews"
    paginate_by = 25

    def get_queryset(self):
        return Review.objects.select_related("user").order_by("status", "-created_at")


class ReviewStatusView(AdminRequiredMixin, View):
    def post(self, request, pk):
        review = get_object_or_404(Review, pk=pk)
        status = request.POST.get("status", "")
        if status not in (Review.Status.APPROVED, Review.Status.REJECTED):
            messages.error(request, "Choose a valid review status.")
            return redirect("social:owner_reviews")
        review.status = status
        review.save(update_fields=["status", "updated_at"])
        LogEntry.objects.log_actions(
            user_id=request.user.pk,
            queryset=Review.objects.filter(pk=review.pk),
            action_flag=CHANGE,
            change_message=f"Marked client review {status.lower()}.",
        )
        messages.success(request, f"Review marked {review.get_status_display().lower()}.")
        return redirect("social:owner_reviews")


class AdminReviewCreateForm(forms.Form):
    """Allows the platform owner / administrator to author reviews (e.g. owner testimonials)."""

    user = forms.ModelChoiceField(queryset=User.objects.order_by("username"), label="Attribute review to user")
    category = forms.ChoiceField(choices=Review.Category.choices)
    rating = forms.TypedChoiceField(choices=[(value, f"{value} / 5") for value in range(5, 0, -1)], coerce=int)
    body = forms.CharField(widget=forms.Textarea(attrs={"rows": 4, "maxlength": 1200}), max_length=1200)
    status = forms.ChoiceField(choices=Review.Status.choices, initial=Review.Status.APPROVED)


class AdminReviewCreateView(AdminRequiredMixin, View):
    """Owner / Website Admin / Superadmin can give reviews on behalf of the platform."""

    def get(self, request):
        return render(request, "social/admin_review_form.html", {"form": AdminReviewCreateForm(), "page_title": "Give a review"})

    def post(self, request):
        form = AdminReviewCreateForm(request.POST)
        if form.is_valid():
            review = Review.objects.create(
                user=form.cleaned_data["user"],
                category=form.cleaned_data["category"],
                rating=form.cleaned_data["rating"],
                body=form.cleaned_data["body"],
                status=form.cleaned_data["status"],
            )
            LogEntry.objects.log_actions(
                user_id=request.user.pk,
                queryset=Review.objects.filter(pk=review.pk),
                action_flag=ADDITION,
                change_message="Created review through the admin workspace.",
            )
            messages.success(request, "Review created.")
            return redirect("social:owner_reviews")
        return render(request, "social/admin_review_form.html", {"form": form, "page_title": "Give a review"})
