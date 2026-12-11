from django.contrib import admin

from .models import Booking, Workout


@admin.register(Workout)
class WorkoutAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "direction",
        "trainer_name",
        "start_datetime",
        "free_places",
    )
    list_filter = ("direction", "start_datetime")
    search_fields = ("title", "trainer_name", "direction")
    date_hierarchy = "start_datetime"
    ordering = ("start_datetime",)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "workout",
        "client_name",
        "comment",
        "status",
        "created_at",
    )
    list_filter = ("workout", "status", "workout__direction")
    search_fields = (
        "user__username",
        "user__first_name",
        "user__last_name",
        "comment",
        "workout__title",
    )
    list_select_related = ("workout", "user")
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"

    @admin.display(description="Клиент", ordering="user__username")
    def client_name(self, obj):
        return obj.user.get_full_name() or obj.user.get_username()
