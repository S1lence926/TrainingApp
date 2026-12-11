from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Avg, Count, F, Max, Min, Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.generic import DetailView, ListView

from .forms import BookingForm, RegistrationForm, WorkoutFilterForm
from .models import Booking, Workout


def register(request):
    if request.user.is_authenticated:
        return redirect("workout_list")

    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Аккаунт создан. Добро пожаловать!")
        return redirect("workout_list")

    return render(request, "registration/register.html", {"form": form})


class WorkoutListView(ListView):
    model = Workout
    template_name = "gym/workout_list.html"
    context_object_name = "workouts"

    def get_queryset(self):
        queryset = Workout.objects.filter(
            start_datetime__gt=timezone.now()
        ).order_by("start_datetime")
        self.filter_form = WorkoutFilterForm(self.request.GET or None)
        if self.filter_form.is_valid():
            query = self.filter_form.cleaned_data["q"].strip()
            direction = self.filter_form.cleaned_data["direction"]
            if query:
                queryset = queryset.filter(title__icontains=query)
            if direction:
                queryset = queryset.filter(direction=direction)

        self.summary = queryset.aggregate(
            workout_count=Count("id"),
            places_sum=Sum("free_places"),
            places_average=Avg("free_places"),
            places_min=Min("free_places"),
            places_max=Max("free_places"),
        )
        return queryset.annotate(
            active_count=Count(
                "bookings",
                filter=Q(bookings__status=Booking.Status.ACTIVE),
            )
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filter_form"] = self.filter_form
        context["summary"] = self.summary
        if self.summary["workout_count"]:
            context["summary"]["places_average"] = round(
                self.summary["places_average"], 2
            )
        return context


class WorkoutDetailView(DetailView):
    model = Workout
    template_name = "gym/workout_detail.html"
    context_object_name = "workout"

    def get_queryset(self):
        return Workout.objects.annotate(
            active_count=Count(
                "bookings",
                filter=Q(bookings__status=Booking.Status.ACTIVE),
            )
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["booking_form"] = BookingForm()
        return context


@login_required
def book_workout(request, pk):
    if request.method != "POST":
        return redirect("workout_detail", pk=pk)

    form = BookingForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Проверьте данные формы.")
        return redirect("workout_detail", pk=pk)

    with transaction.atomic():
        workout = get_object_or_404(
            Workout.objects.select_for_update(),
            pk=pk,
        )

        if workout.is_past():
            messages.error(request, "Тренировка уже началась")
            return redirect("workout_detail", pk=workout.pk)

        if workout.free_places <= 0:
            messages.error(request, "Свободных мест больше нет")
            return redirect("workout_detail", pk=workout.pk)

        already_booked = Booking.objects.filter(
            workout=workout,
            user=request.user,
            status=Booking.Status.ACTIVE,
        ).exists()
        if already_booked:
            messages.error(request, "Вы уже записаны на эту тренировку")
            return redirect("workout_detail", pk=workout.pk)

        Booking.objects.create(
            workout=workout,
            user=request.user,
            comment=form.cleaned_data["comment"],
            status=Booking.Status.ACTIVE,
        )
        Workout.objects.filter(pk=workout.pk).update(
            free_places=F("free_places") - 1
        )

    messages.success(request, "Вы успешно записались на тренировку")
    return redirect("my_bookings")


@login_required
def my_bookings(request):
    bookings = (
        Booking.objects.filter(user=request.user)
        .select_related("workout")
        .order_by("-created_at")
    )
    return render(
        request,
        "gym/my_bookings.html",
        {"bookings": bookings, "now": timezone.now()},
    )


@login_required
def cancel_booking(request, pk):
    if request.method != "POST":
        return redirect("my_bookings")

    with transaction.atomic():
        booking = get_object_or_404(
            Booking.objects.select_for_update(),
            pk=pk,
            user=request.user,
        )

        if booking.status == Booking.Status.CANCELLED:
            messages.info(request, "Запись уже отменена")
            return redirect("my_bookings")

        workout = get_object_or_404(
            Workout.objects.select_for_update(),
            pk=booking.workout_id,
        )
        if workout.is_past():
            messages.error(
                request,
                "Нельзя отменить запись: тренировка уже прошла",
            )
            return redirect("my_bookings")

        booking.status = Booking.Status.CANCELLED
        booking.save(update_fields=["status"])
        Workout.objects.filter(pk=workout.pk).update(
            free_places=F("free_places") + 1
        )

    messages.success(request, "Запись отменена")
    return redirect("my_bookings")
