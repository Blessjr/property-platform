from django.contrib import admin

from .models import CalendarEvent, Service, Staff


@admin.register(CalendarEvent)
class CalendarEventAdmin(admin.ModelAdmin):
    list_display = ("title", "starts_at", "ends_at", "assigned_staff", "service", "recurrence")
    list_filter = ("recurrence", "starts_at")


admin.site.register(Staff)
admin.site.register(Service)
