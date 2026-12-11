from django.urls import path

from .views import (
    WorkoutDetailView,
    WorkoutListView,
    book_workout,
    cancel_booking,
    health,
    my_bookings,
    register,
)


urlpatterns = [
    path("", WorkoutListView.as_view(), name="workout_list"),
    path("health/", health, name="health"),
    path("register/", register, name="register"),
    path("workouts/<int:pk>/", WorkoutDetailView.as_view(), name="workout_detail"),
    path("workouts/<int:pk>/book/", book_workout, name="book_workout"),
    path("my-bookings/", my_bookings, name="my_bookings"),
    path("my-bookings/<int:pk>/cancel/", cancel_booking, name="cancel_booking"),
]
