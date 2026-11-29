from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Case, Value, When
from django.urls import reverse
from django.utils.text import slugify
from unidecode import unidecode


class Category(models.Model):
    name = models.CharField("Название категории", max_length=100, unique=True)
    slug = models.SlugField("URL-код", max_length=100, unique=True)
    description = models.TextField("Описание", blank=True)

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Excursion(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="excursions",
        verbose_name="Категория",
    )
    title = models.CharField("Название экскурсии", max_length=200)
    slug = models.SlugField(
        "URL-идентификатор",
        max_length=220,
        unique=True,
        editable=False,
    )
    description = models.TextField("Описание программы", blank=True)
    image = models.ImageField(
        "Фотография экскурсии",
        upload_to="excursions/",
        blank=True,
        null=True,
    )
    price = models.DecimalField(
        "Цена (руб.)",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    duration = models.PositiveIntegerField(
        "Длительность (ч.)",
        validators=[MinValueValidator(1)],
        help_text="Укажите продолжительность экскурсии в целых часах.",
    )
    is_long = models.GeneratedField(
        expression=Case(
            When(duration__gte=4, then=Value(True)),
            default=Value(False),
            output_field=models.BooleanField(),
        ),
        output_field=models.BooleanField(),
        db_persist=True,
        verbose_name="Длительная экскурсия (от 4 ч.)",
    )
    is_active = models.BooleanField("Доступна", default=True)
    created_at = models.DateTimeField("Дата добавления", auto_now_add=True)

    class Meta:
        verbose_name = "Экскурсия"
        verbose_name_plural = "Экскурсии"
        ordering = ["title"]
        indexes = [
            models.Index(fields=["title"]),
            models.Index(fields=["price"]),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            transliterated_title = unidecode(self.title)
            base_slug = slugify(transliterated_title) or "excursion"
            if self.pk:
                self.slug = f"{base_slug}-{self.pk}"
            else:
                super().save(*args, **kwargs)
                self.slug = f"{base_slug}-{self.pk}"
                super().save(update_fields=["slug"])
                return
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("excursions:excursion_detail", kwargs={"slug": self.slug})

    def __str__(self) -> str:
        return f"{self.title} ({self.price} руб.)"
