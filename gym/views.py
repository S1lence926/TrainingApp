from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, connection, transaction
from django.db.models import Avg, Count, F, Max, Min, Q, Sum
from django.http import JsonResponse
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
        messages.success(request, "Аккаунт создан. Добро пожаловать в клуб!")
        return redirect("workout_list")

    return render(request, "registration/register.html", {"form": form})


def health(request):
    """Диагностика деплоя: доступность БД и наличие миграций."""
    mode = "demo-sqlite" if settings.DEMO_SQLITE else "postgresql"
    try:
        connection.ensure_connection()
    except Exception as exc:
        return JsonResponse(
            {
                "status": "error",
                "database": "unavailable",
                "mode": mode,
                "reason": type(exc).__name__,
                "source": getattr(settings, "DB_URL_SOURCE", None),
                "hint": "Проверьте DATABASE_URL (или POSTGRES_*) и доступность PostgreSQL.",
            },
            status=503,
        )

    try:
        tables = set(connection.introspection.table_names())
    except Exception as exc:
        return JsonResponse(
            {
                "status": "error",
                "database": "error",
                "mode": mode,
                "reason": type(exc).__name__,
                "hint": "Не удалось прочитать список таблиц.",
            },
            status=503,
        )

    required = {"gym_workout", "gym_booking", "auth_user"}
    if not settings.DEMO_SQLITE:
        # В демо-режиме сессии хранятся в подписанных куках,
        # поэтому таблицы django_session нет.
        required.add("django_session")
    missing = sorted(required - tables)
    if missing:
        return JsonResponse(
            {
                "status": "error",
                "database": "ok",
                "mode": mode,
                "migrations": "missing",
                "missing_tables": missing,
                "hint": "Примените миграции: python manage.py migrate",
            },
            status=503,
        )

    return JsonResponse(
        {
            "status": "ok",
            "database": "ok",
            "mode": mode,
            "migrations": "ok",
            "workouts": Workout.objects.count(),
        }
    )


class WorkoutListView(ListView):
    model = Workout
    template_name = "gym/workout_list.html"
    context_object_name = "workouts"

    def get_queryset(self):
        # Расписание показывает только предстоящие тренировки —
        # от ближайшей к самой поздней.
        queryset = Workout.objects.filter(
            start_datetime__gt=timezone.now()
        ).order_by("start_datetime")

        self.filter_form = WorkoutFilterForm(self.request.GET or None)
        self.has_filters = False
        if self.filter_form.is_valid():
            query = self.filter_form.cleaned_data["q"].strip()
            direction = self.filter_form.cleaned_data["direction"]
            self.has_filters = bool(query or direction)
            if query:
                queryset = queryset.filter(title__icontains=query)
            if direction:
                queryset = queryset.filter(direction=direction)

        # Сводка считается до annotate(), иначе JOIN с записями
        # продублировал бы строки и завысил Sum().
        self.summary = queryset.aggregate(
            workout_count=Count("id"),
            places_sum=Sum("free_places"),
            places_average=Avg("free_places"),
            places_min=Min("free_places"),
            places_max=Max("free_places"),
        )
        if self.summary["places_average"] is not None:
            self.summary["places_average"] = round(
                self.summary["places_average"], 1
            )

        # Число активных записей рядом с каждой тренировкой.
        # Отменённые записи не учитываются, тренировки без записей
        # остаются в расписании со счётчиком 0.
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
        context["has_filters"] = self.has_filters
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
        context["is_past"] = self.object.is_past()
        context["is_full"] = self.object.is_full
        if self.request.user.is_authenticated:
            context["user_booking"] = (
                Booking.objects.filter(
                    workout=self.object,
                    user=self.request.user,
                    status=Booking.Status.ACTIVE,
                )
                .select_related("workout")
                .first()
            )
        return context


@login_required
def book_workout(request, pk):
    if request.method != "POST":
        return redirect("workout_detail", pk=pk)

    form = BookingForm(request.POST)
    if not form.is_valid():
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
        return redirect("workout_detail", pk=pk)

    try:
        with transaction.atomic():
            # Блокируем строку тренировки: два клиента, одновременно
            # отправляющие форму на последнее место, обрабатываются
            # по очереди, второй увидит «Свободных мест больше нет».
            workout = get_object_or_404(
                Workout.objects.select_for_update(),
                pk=pk,
            )

            if workout.start_datetime <= timezone.now():
                messages.error(
                    request, "Тренировка уже началась — записаться нельзя."
                )
                return redirect("workout_detail", pk=workout.pk)

            already_booked = Booking.objects.filter(
                workout=workout,
                user=request.user,
                status=Booking.Status.ACTIVE,
            ).exists()
            if already_booked:
                messages.error(
                    request, "Вы уже записаны на эту тренировку."
                )
                return redirect("workout_detail", pk=workout.pk)

            if workout.free_places <= 0:
                messages.error(request, "Свободных мест больше нет.")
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
    except IntegrityError:
        # Защита от гонки на уровне БД (partial unique index).
        messages.error(request, "Вы уже записаны на эту тренировку.")
        return redirect("workout_detail", pk=pk)

    messages.success(
        request,
        f"Вы записаны на «{workout.title}». Ждём вас!",
    )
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
            messages.info(request, "Запись уже отменена.")
            return redirect("my_bookings")

        workout = get_object_or_404(
            Workout.objects.select_for_update(),
            pk=booking.workout_id,
        )
        if workout.start_datetime <= timezone.now():
            messages.error(
                request,
                "Нельзя отменить запись: тренировка уже прошла.",
            )
            return redirect("my_bookings")

        booking.status = Booking.Status.CANCELLED
        booking.save(update_fields=["status"])
        # Место возвращается ровно один раз: повторная отмена
        # отсекается проверкой статуса выше.
        Workout.objects.filter(pk=workout.pk).update(
            free_places=F("free_places") + 1
        )

    messages.success(
        request,
        f"Запись на «{workout.title}» отменена. Место снова свободно.",
    )
    return redirect("my_bookings")
