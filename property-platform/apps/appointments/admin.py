from django.contrib import admin

from .models import Appointment


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("listing", "client", "scheduled_for", "status")
    list_filter = ("status",)
