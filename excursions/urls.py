from django.urls import path
from . import views

app_name = "excursions"

urlpatterns = [
    path("", views.excursion_list, name="excursion_list"),
    path("create/", views.excursion_create, name="excursion_create"),
    path("available/", views.available_excursions, name="available"),
    path("<slug:slug>/", views.excursion_detail, name="excursion_detail"),
    path("<slug:slug>/edit/", views.excursion_update, name="excursion_update"),
]