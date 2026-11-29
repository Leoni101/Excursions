from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from excursions.models import Excursion
from users.models import User


class BookingQuerySet(models.QuerySet):
    def active(self):
        return self.filter(status=self.model.Status.ACTIVE)

    def cancelled(self):
        return self.filter(status=self.model.Status.CANCELLED)

    def completed(self):
        return self.filter(status=self.model.Status.COMPLETED)

    def for_date(self, selected_date):
        return self.filter(date=selected_date)


class BookingManager(models.Manager.from_queryset(BookingQuerySet)):
    pass


class Booking(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Активно"
        CANCELLED = "cancelled", "Отменено"
        COMPLETED = "completed", "Завершено"

    excursion = models.ForeignKey(
        Excursion,
        on_delete=models.CASCADE,
        related_name="bookings",
        verbose_name="Экскурсия",
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="bookings",
        verbose_name="Пользователь",
    )
    date = models.DateField("Дата экскурсии")
    participants = models.PositiveIntegerField(
        "Количество участников",
        default=1,
        validators=[MinValueValidator(1)],
    )
    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.ACTIVE,
        verbose_name="Статус бронирования",
    )
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)

    objects = BookingManager()

    class Meta:
        verbose_name = "Бронирование"
        verbose_name_plural = "Бронирования"
        ordering = ["-date", "-id"]
        indexes = [
            models.Index(fields=["date", "status"]),
        ]

    def clean(self) -> None:
        if self.excursion_id and not self.excursion.is_active:
            raise ValidationError("Нельзя забронировать неактивную экскурсию.")
        if self.date and self.date < timezone.localdate() and not self.pk:
            raise ValidationError("Дата бронирования не может быть в прошлом.")

    def cancel(self) -> None:
        self.status = self.Status.CANCELLED
        self.save(update_fields=["status"])

    def __str__(self) -> str:
        return f"Бронь №{self.id}: {self.excursion.title} ({self.user.full_name}, {self.date})"
