from django.contrib.auth.mixins import UserPassesTestMixin


class OwnerRequiredMixin(UserPassesTestMixin):
    """Owner-only workspace; platform administrators use the Admin workspace."""

    def test_func(self):
        user = self.request.user
        return user.is_authenticated and (user.is_owner or user.is_superuser)


class AdminRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        user = self.request.user
        return user.is_authenticated and (user.is_website_admin or user.is_superuser)


class ListingManagerRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        user = self.request.user
        return user.is_authenticated and (
            user.is_owner or user.is_website_admin or user.is_superuser
        )


class PlatformOwnerRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.is_superuser
