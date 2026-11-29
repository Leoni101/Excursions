from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Max, Min, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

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


def booking_list(request):
    form = BookingFilterForm(request.GET or None)
    form_valid = form.is_bound and form.is_valid()
    error = None

    status_filter = "all"
    selected_date = None
    selected_excursion = None
    selected_user = None
    q = ""
    sort = "-date"

    if form.is_bound:
        if form_valid:
            status_filter = form.cleaned_data.get("status") or "all"
            selected_date = form.cleaned_data.get("date")
            selected_excursion = form.cleaned_data.get("excursion")
            selected_user = form.cleaned_data.get("user")
            q = (form.cleaned_data.get("q") or "").strip()
            sort = form.cleaned_data.get("sort") or "-date"
        else:
            error = "Проверьте корректность параметров фильтрации."

    if status_filter == "active":
        bookings_qs = Booking.objects.active()
    elif status_filter == "cancelled":
        bookings_qs = Booking.objects.cancelled()
    elif status_filter == "completed":
        bookings_qs = Booking.objects.completed()
    else:
        bookings_qs = Booking.objects.all()

    bookings_qs = bookings_qs.select_related(
        "excursion", "excursion__category", "user"
    )

    if form_valid:
        if selected_date:
            bookings_qs = bookings_qs.for_date(selected_date)
        if selected_excursion:
            bookings_qs = bookings_qs.filter(excursion=selected_excursion)
        if selected_user:
            bookings_qs = bookings_qs.filter(user=selected_user)
        if q:
            q_lower = q.lower()
            matching_ids = [
                b.id
                for b in bookings_qs
                if q_lower in b.excursion.title.lower()
                or q_lower in b.user.full_name.lower()
            ]
            bookings_qs = bookings_qs.filter(id__in=matching_ids)

    bookings_qs = bookings_qs.order_by(SORT_FIELDS.get(sort, "-date"), "-id")

    paginator = Paginator(bookings_qs, 6)
    page_obj = paginator.get_page(request.GET.get("page"))

    query_params = request.GET.copy()
    query_params.pop("page", None)

    context = {
        "page_obj": page_obj,
        "bookings": page_obj.object_list,
        "form": form,
        "error": error,
        "query_string": query_params.urlencode(),
    }
    return render(request, "bookings/booking_list.html", context)


def booking_detail(request, booking_id):
    booking = get_object_or_404(
        Booking.objects.select_related("excursion", "excursion__category", "user"),
        pk=booking_id,
    )
    total_cost = booking.excursion.price * booking.participants
    return render(
        request,
        "bookings/booking_detail.html",
        {"booking": booking, "total_cost": total_cost},
    )


def booking_create(request):
    if request.method == "POST":
        form = BookingForm(request.POST)
        if form.is_valid():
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
            else:
                booking = form.save()
                messages.success(
                    request, f"Бронирование №{booking.id} успешно создано."
                )
                return redirect("bookings:booking_list")
    else:
        form = BookingForm(initial={"date": timezone.localdate()})

    return render(
        request,
        "bookings/booking_form.html",
        {"form": form},
    )


def booking_update(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id)
    if request.method == "POST":
        form = BookingForm(request.POST, instance=booking)
        if form.is_valid():
            excursion = form.cleaned_data["excursion"]
            booking_date = form.cleaned_data["date"]
            is_booked = (
                Booking.objects.active()
                .filter(excursion=excursion, date=booking_date)
                .exclude(pk=booking.pk)
                .exists()
            )
            if is_booked:
                form.add_error(
                    None,
                    "Выбранная экскурсия уже забронирована на эту дату.",
                )
            else:
                form.save()
                messages.success(
                    request, f"Бронирование №{booking.id} обновлено."
                )
                return redirect("bookings:booking_list")
    else:
        form = BookingForm(instance=booking)

    return render(
        request,
        "bookings/booking_form.html",
        {"form": form, "booking": booking},
    )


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
        "booking_summary": booking_summary,
        "excursion_summary": excursion_summary,
        "by_excursion": by_excursion,
        "top_users": top_users,
    }
    return render(request, "bookings/statistics.html", context)
