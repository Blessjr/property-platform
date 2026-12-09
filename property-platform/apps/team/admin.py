from django.contrib import admin

from .models import TeamMember


@admin.register(TeamMember)
class TeamMemberAdmin(admin.ModelAdmin):
    list_display = ("organization", "user", "invited_email", "role", "active", "created_at")
    list_filter = ("role", "active")
    search_fields = ("organization__username", "user__username", "invited_email")
