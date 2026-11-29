from django.urls import path
from . import views

app_name = "bookings"

urlpatterns = [
    path("", views.booking_list, name="booking_list"),
    path("create/", views.booking_create, name="booking_create"),
    path("<int:booking_id>/", views.booking_detail, name="booking_detail"),
    path("<int:booking_id>/edit/", views.booking_update, name="booking_update"),
    path("<int:booking_id>/cancel/", views.cancel_booking, name="cancel_booking"),
    path("statistics/", views.statistics, name="statistics"),
]