from datetime import date

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Max, Min, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from excursions.models import Excursion
from users.models import User
from .models import Booking


def booking_list(request):
    status_filter = request.GET.get("status", "all")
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

    selected_date_str = request.GET.get("date", "").strip()
    if selected_date_str:
        try:
            selected_date = date.fromisoformat(selected_date_str)
            bookings_qs = bookings_qs.for_date(selected_date)
        except ValueError:
            selected_date_str = ""

    q = request.GET.get("q", "").strip()
    if q:
        q_lower = q.lower()
        matching_ids = [
            b.id
            for b in bookings_qs
            if q_lower in b.excursion.title.lower() or q_lower in b.user.full_name.lower()
        ]
        bookings_qs = bookings_qs.filter(id__in=matching_ids)

    paginator = Paginator(bookings_qs, 6)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "page_obj": page_obj,
        "bookings": page_obj.object_list,
        "status_filter": status_filter,
        "selected_date": selected_date_str,
        "q": q,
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


@require_POST
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id)
    if booking.status == Booking.Status.ACTIVE:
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
