from django.urls import path
from . import views

app_name = "excursions"

urlpatterns = [
    path("", views.ExcursionListView.as_view(), name="excursion_list"),
    path("create/", views.ExcursionCreateView.as_view(), name="excursion_create"),
    path("available/", views.available_excursions, name="available"),
    path("<slug:slug>/", views.ExcursionDetailView.as_view(), name="excursion_detail"),
    path("<slug:slug>/edit/", views.ExcursionUpdateView.as_view(), name="excursion_update"),
]