from typing import Any

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        CLIENT = "CLIENT", "Client"
        OWNER = "OWNER", "Owner"
        WEBSITE_ADMIN = "WEBSITE_ADMIN", "Website Admin"
        SUPERADMIN = "SUPERADMIN", "Superadmin"

    role = models.CharField(max_length=13, choices=Role.choices, default=Role.CLIENT)
    phone = models.CharField(max_length=30, blank=True)
    avatar = models.ImageField(upload_to="profiles/", blank=True)

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.is_superuser:
            self.role = self.Role.SUPERADMIN
            self.is_staff = True
        elif self.role == self.Role.SUPERADMIN:
            self.role = self.Role.CLIENT
            self.is_staff = False
        elif self.role == self.Role.WEBSITE_ADMIN:
            self.is_staff = True
        else:
            self.is_staff = False
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {"role", "is_staff"}
        super().save(*args, **kwargs)

    @property
    def is_owner(self):
        return self.role == self.Role.OWNER

    @property
    def is_website_admin(self):
        return self.role == self.Role.WEBSITE_ADMIN and not self.is_superuser

    @property
    def is_superadmin(self):
        return self.is_superuser

    @property
    def is_platform_admin(self):
        return self.is_website_admin or self.is_superuser

    @property
    def is_platform_owner(self):
        return self.is_superuser

    @property
    def can_publish(self):
        return self.is_owner or self.is_website_admin or self.is_superuser


class OwnerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="owner_profile")
    display_name = models.CharField(max_length=120)
    bio = models.TextField(blank=True)
    logo = models.ImageField(upload_to="owners/", blank=True)
    verified = models.BooleanField(default=False)

    def __str__(self):
        return self.display_name
