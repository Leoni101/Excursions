from django import forms
from django.utils import timezone

from excursions.models import Excursion
from users.models import User
from .models import Booking


class BookingFilterForm(forms.Form):
    q = forms.CharField(
        required=False,
        label="Поиск",
        widget=forms.TextInput(
            attrs={"placeholder": "Поиск по экскурсии или клиенту..."}
        ),
    )
    status = forms.ChoiceField(
        required=False,
        label="Статус",
        choices=[
            ("all", "Все статусы"),
            ("active", "Только активные"),
            ("cancelled", "Только отменённые"),
            ("completed", "Только завершённые"),
        ],
    )
    date = forms.DateField(
        required=False,
        label="Дата",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    excursion = forms.ModelChoiceField(
        queryset=Excursion.objects.order_by("title"),
        required=False,
        label="Экскурсия",
        empty_label="Все экскурсии",
    )
    user = forms.ModelChoiceField(
        queryset=User.objects.order_by("full_name"),
        required=False,
        label="Клиент",
        empty_label="Все клиенты",
    )
    sort = forms.ChoiceField(
        required=False,
        label="Сортировка",
        choices=[
            ("-date", "По дате (сначала новые)"),
            ("date", "По дате (сначала старые)"),
            ("excursion", "По экскурсии"),
            ("user", "По клиенту"),
        ],
    )


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ["excursion", "date", "participants", "user"]
        labels = {
            "excursion": "Экскурсия",
            "date": "Дата экскурсии",
            "participants": "Количество участников",
            "user": "Клиент",
        }
        help_texts = {
            "excursion": "Выберите доступную экскурсию из каталога.",
            "date": "Укажите дату проведения (не раньше сегодняшнего дня).",
            "participants": "Укажите количество человек в группе.",
            "user": "Выберите клиента из списка зарегистрированных пользователей.",
        }
        widgets = {
            "date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "participants": forms.NumberInput(
                attrs={"min": 1, "class": "form-control"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["excursion"].queryset = Excursion.objects.filter(
            is_active=True
        ).order_by("title")
        self.fields["user"].queryset = User.objects.order_by("full_name")

    def clean_date(self):
        booking_date = self.cleaned_data["date"]
        if booking_date < timezone.localdate():
            raise forms.ValidationError(
                "Нельзя оформить бронирование на прошедшую дату."
            )
        return booking_date