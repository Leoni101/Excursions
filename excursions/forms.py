from django import forms
from .models import Excursion


class ExcursionForm(forms.ModelForm):
    class Meta:
        model = Excursion
        fields = ["category", "title", "description", "price", "duration", "image", "is_active"]
        labels = {
            "category": "Категория",
            "title": "Название экскурсии",
            "description": "Описание программы",
            "price": "Цена (руб.)",
            "duration": "Длительность (ч.)",
            "image": "Изображение экскурсии",
            "is_active": "Доступна для записи",
        }
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"rows": 4, "class": "form-control"}),
            "price": forms.NumberInput(attrs={"min": 0, "step": "0.01", "class": "form-control"}),
            "duration": forms.NumberInput(attrs={"min": 1, "class": "form-control"}),
        }