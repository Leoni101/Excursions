from django.contrib import messages
from django.db.models import Avg, Count, Max, Min, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from excursion_web.utils import DataMixin
from excursions.models import Excursion
from users.models import User
from .forms import BookingFilterForm, BookingForm
from .models import Booking

SORT_FIELDS = {
    "-date": "-date",
    "date": "date",
    "excursion": "excursion__title",
    "user": "user__full_name",
}


class BookingListView(DataMixin, ListView):
    model = Booking
    template_name = "bookings/booking_list.html"
    context_object_name = "bookings"
    allow_empty = True
    title_page = "Список бронирований"
    extra_context = {
        "page_description": "Просмотр, фильтрация и управление бронированиями экскурсий",
    }

    def get_queryset(self):
        self.filter_form = BookingFilterForm(self.request.GET or None)
        self.filter_valid = self.filter_form.is_bound and self.filter_form.is_valid()

        self.status_filter = "all"
        self.selected_date = None
        self.selected_excursion = None
        self.selected_user = None
        self.q = ""
        self.sort = "-date"

        if self.filter_valid:
            self.status_filter = self.filter_form.cleaned_data.get("status") or "all"
            self.selected_date = self.filter_form.cleaned_data.get("date")
            self.selected_excursion = self.filter_form.cleaned_data.get("excursion")
            self.selected_user = self.filter_form.cleaned_data.get("user")
            self.q = (self.filter_form.cleaned_data.get("q") or "").strip()
            self.sort = self.filter_form.cleaned_data.get("sort") or "-date"

        if self.status_filter == "active":
            bookings_qs = Booking.objects.active()
        elif self.status_filter == "cancelled":
            bookings_qs = Booking.objects.cancelled()
        elif self.status_filter == "completed":
            bookings_qs = Booking.objects.completed()
        else:
            bookings_qs = Booking.objects.all()

        bookings_qs = bookings_qs.select_related(
            "excursion", "excursion__category", "user"
        )

        if self.filter_valid:
            if self.selected_date:
                bookings_qs = bookings_qs.for_date(self.selected_date)
            if self.selected_excursion:
                bookings_qs = bookings_qs.filter(excursion=self.selected_excursion)
            if self.selected_user:
                bookings_qs = bookings_qs.filter(user=self.selected_user)
            if self.q:
                q_lower = self.q.lower()
                matching_ids = [
                    b.id
                    for b in bookings_qs
                    if q_lower in b.excursion.title.lower()
                    or q_lower in b.user.full_name.lower()
                ]
                bookings_qs = bookings_qs.filter(id__in=matching_ids)

        return bookings_qs.order_by(SORT_FIELDS.get(self.sort, "-date"), "-id")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        error = None
        if self.filter_form.is_bound and not self.filter_valid:
            error = "Проверьте корректность параметров фильтрации."

        return self.get_mixin_context(
            context,
            form=self.filter_form,
            error=error,
            total_bookings=context["paginator"].count,
        )


class BookingDetailView(DataMixin, DetailView):
    model = Booking
    template_name = "bookings/booking_detail.html"
    context_object_name = "booking"
    pk_url_kwarg = "booking_id"

    def get_queryset(self):
        return Booking.objects.select_related(
            "excursion", "excursion__category", "user"
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        total_cost = self.object.excursion.price * self.object.participants
        return self.get_mixin_context(
            context,
            title=f"Бронирование №{self.object.pk}",
            total_cost=total_cost,
        )


class BookingCreateView(DataMixin, CreateView):
    model = Booking
    form_class = BookingForm
    template_name = "bookings/booking_form.html"
    context_object_name = "booking"
    success_url = reverse_lazy("bookings:booking_list")
    title_page = "Создание бронирования"

    def get_initial(self):
        initial = super().get_initial()
        initial["date"] = timezone.localdate()
        if self.request.user.is_authenticated and getattr(self.request.user, "email", None):
            client = User.objects.filter(email=self.request.user.email).first()
            if client:
                initial["user"] = client
        return initial

    def form_valid(self, form):
        excursion = form.cleaned_data["excursion"]
        booking_date = form.cleaned_data["date"]
        is_booked = (
            Booking.objects.active()
            .filter(excursion=excursion, date=booking_date)
            .exists()
        )
        if is_booked:
            form.add_error(
                None,
                "Выбранная экскурсия уже забронирована на эту дату.",
            )
            return self.form_invalid(form)

        response = super().form_valid(form)
        messages.success(
            self.request, f"Бронирование №{self.object.id} успешно создано."
        )
        return response


class BookingUpdateView(DataMixin, UpdateView):
    model = Booking
    form_class = BookingForm
    template_name = "bookings/booking_form.html"
    context_object_name = "booking"
    pk_url_kwarg = "booking_id"
    success_url = reverse_lazy("bookings:booking_list")
    title_page = "Редактирование бронирования"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            title=f"Редактирование бронирования №{self.object.pk}",
        )

    def form_valid(self, form):
        excursion = form.cleaned_data["excursion"]
        booking_date = form.cleaned_data["date"]
        is_booked = (
            Booking.objects.active()
            .filter(excursion=excursion, date=booking_date)
            .exclude(pk=self.object.pk)
            .exists()
        )
        if is_booked:
            form.add_error(
                None,
                "Выбранная экскурсия уже забронирована на эту дату.",
            )
            return self.form_invalid(form)

        response = super().form_valid(form)
        messages.success(
            self.request, f"Бронирование №{self.object.id} обновлено."
        )
        return response


@require_POST
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking.objects.active(), pk=booking_id)
    booking.cancel()
    messages.info(request, f"Бронирование №{booking.id} отменено.")
    return redirect("bookings:booking_list")


def statistics(request):
    booking_summary = Booking.objects.aggregate(
        total=Count("id"),
        active=Count("id", filter=Q(status=Booking.Status.ACTIVE)),
        cancelled=Count("id", filter=Q(status=Booking.Status.CANCELLED)),
        completed=Count("id", filter=Q(status=Booking.Status.COMPLETED)),
        total_participants=Sum(
            "participants", filter=Q(status=Booking.Status.ACTIVE)
        ),
    )

    excursion_summary = Excursion.objects.filter(is_active=True).aggregate(
        total=Count("id"),
        avg_price=Avg("price"),
        min_price=Min("price"),
        max_price=Max("price"),
    )

    by_excursion = (
        Excursion.objects.annotate(
            bookings_count=Count(
                "bookings", filter=Q(bookings__status=Booking.Status.ACTIVE)
            ),
            guests_sum=Sum(
                "bookings__participants",
                filter=Q(bookings__status=Booking.Status.ACTIVE),
            ),
        )
        .order_by("-bookings_count", "title")
    )

    top_users = (
        User.objects.annotate(
            bookings_count=Count(
                "bookings", filter=Q(bookings__status=Booking.Status.ACTIVE)
            )
        )
        .filter(bookings_count__gt=0)
        .order_by("-bookings_count")
    )

    context = {
        "title": "Статистика",
        "booking_summary": booking_summary,
        "excursion_summary": excursion_summary,
        "by_excursion": by_excursion,
        "top_users": top_users,
    }
    return render(request, "bookings/statistics.html", context)
