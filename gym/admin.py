from django.contrib import admin

from .models import Booking, Workout


@admin.register(Workout)
class WorkoutAdmin(admin.ModelAdmin):
    list_display = ("title", "direction", "trainer_name", "start_datetime", "free_places")
    list_filter = ("direction",)
    search_fields = ("title", "trainer_name")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("workout", "user", "comment", "status")
    list_filter = ("workout", "status")
    search_fields = ("user__username", "user__first_name", "user__last_name", "comment")
