from django.conf import settings
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone


class Workout(models.Model):
    title = models.CharField("Название", max_length=150)
    direction = models.CharField("Направление", max_length=100)
    trainer_name = models.CharField("Тренер", max_length=150)
    start_datetime = models.DateTimeField("Дата и время начала")
    free_places = models.PositiveIntegerField("Свободные места")

    class Meta:
        ordering = ["start_datetime"]
        verbose_name = "тренировка"
        verbose_name_plural = "тренировки"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("workout_detail", kwargs={"pk": self.pk})

    def is_past(self):
        return self.start_datetime <= timezone.now()

    @property
    def is_full(self):
        return self.free_places <= 0


class Booking(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Активна"
        CANCELLED = "cancelled", "Отменена"

    workout = models.ForeignKey(
        Workout,
        on_delete=models.CASCADE,
        related_name="bookings",
        verbose_name="Тренировка",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bookings",
        verbose_name="Клиент",
    )
    comment = models.TextField("Комментарий клиента", blank=True)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    status = models.CharField(
        "Статус",
        max_length=10,
        choices=Status.choices,
        default=Status.ACTIVE,
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "запись"
        verbose_name_plural = "записи"
        constraints = [
            models.UniqueConstraint(
                fields=["workout", "user"],
                condition=Q(status="active"),
                name="unique_active_booking_per_user",
            )
        ]

    def __str__(self):
        return f"{self.user} — {self.workout}"

    @property
    def is_active(self):
        return self.status == self.Status.ACTIVE

    @property
    def can_cancel(self):
        return self.is_active and self.workout.start_datetime > timezone.now()
