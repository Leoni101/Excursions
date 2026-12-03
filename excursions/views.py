import re
from datetime import date

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Avg, Count, Q
from django.shortcuts import redirect, render
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from bookings.models import Booking
from excursion_web.utils import DataMixin
from users.models import User
from .forms import ExcursionForm
from .models import Category, Excursion

ALLOWED_SORTS = {
    "title": "title",
    "-title": "-title",
    "price": "price",
    "-price": "-price",
    "duration": "duration",
    "-duration": "-duration",
    "popular": "-active_bookings_count",
}


class ExcursionListView(DataMixin, ListView):
    model = Excursion
    template_name = "excursions/excursion_list.html"
    context_object_name = "excursions"
    paginate_by = 4
    title_page = "Каталог экскурсий"

    def get_queryset(self):
        queryset = (
            Excursion.objects.select_related("category")
            .filter(is_active=True)
            .annotate(
                active_bookings_count=Count(
                    "bookings", filter=Q(bookings__status=Booking.Status.ACTIVE)
                )
            )
        )

        self.category_slug = self.request.GET.get("category", "").strip()
        if self.category_slug:
            queryset = queryset.filter(category__slug=self.category_slug)

        self.max_price = self.request.GET.get("max_price", "").strip()
        if self.max_price.isdigit():
            queryset = queryset.filter(price__lte=int(self.max_price))

        self.sort_param = self.request.GET.get("sort", "title")
        queryset = queryset.order_by(ALLOWED_SORTS.get(self.sort_param, "title"), "id")

        self.search_query = self.request.GET.get("q", "").strip()
        if self.search_query:
            q_lower = self.search_query.lower()
            matching_ids = [
                exc.id
                for exc in queryset
                if q_lower in exc.title.lower() or q_lower in exc.description.lower()
            ]
            queryset = queryset.filter(id__in=matching_ids)

        self.filtered_summary = queryset.aggregate(
            found_count=Count("id"),
            avg_price=Avg("price"),
        )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            categories=Category.objects.all(),
            search_query=self.search_query,
            selected_category=self.category_slug,
            max_price=self.max_price,
            sort_param=self.sort_param,
            filtered_summary=self.filtered_summary,
        )


class ExcursionCreateView(DataMixin, CreateView):
    model = Excursion
    form_class = ExcursionForm
    template_name = "excursions/excursion_form.html"
    title_page = "Добавление экскурсии"

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Экскурсия «{self.object.title}» добавлена.")
        return response


class ExcursionUpdateView(DataMixin, UpdateView):
    model = Excursion
    form_class = ExcursionForm
    template_name = "excursions/excursion_form.html"
    context_object_name = "excursion"
    slug_field = "slug"
    slug_url_kwarg = "slug"
    title_page = "Редактирование экскурсии"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            title=f"Редактирование: {self.object.title}",
        )

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Экскурсия «{self.object.title}» обновлена.")
        return response


class ExcursionDetailView(DataMixin, DetailView):
    model = Excursion
    template_name = "excursions/excursion_detail.html"
    context_object_name = "excursion"
    slug_field = "slug"
    slug_url_kwarg = "slug"

    def get_queryset(self):
        return Excursion.objects.select_related("category")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        upcoming_bookings = (
            self.object.bookings.active()
            .select_related("user")
            .exclude(date__lt=date.today())
            .order_by("date")
        )
        form_data = kwargs.get(
            "form_data",
            {
                "full_name": "",
                "email": "",
                "phone": "",
                "date": "",
                "participants": "1",
            },
        )
        return self.get_mixin_context(
            context,
            title=f"Экскурсия: {self.object.title}",
            upcoming_bookings=upcoming_bookings,
            today_iso=date.today().isoformat(),
            form_data=form_data,
        )

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        full_name = request.POST.get("full_name", "").strip()
        email = request.POST.get("email", "").strip()
        phone = request.POST.get("phone", "").strip()
        booking_date_str = request.POST.get("date", "").strip()
        participants_str = request.POST.get("participants", "1").strip()

        form_data = {
            "full_name": full_name,
            "email": email,
            "phone": phone,
            "date": booking_date_str,
            "participants": participants_str,
        }

        digits_only = re.sub(r"\D", "", phone)

        if not full_name or len(full_name) < 2 or any(ch.isdigit() for ch in full_name):
            messages.error(
                request,
                "Укажите корректное ФИО (без цифр, минимум 2 символа).",
            )
        elif not phone or not (10 <= len(digits_only) <= 15):
            messages.error(
                request,
                "Укажите корректный номер телефона (от 10 до 15 цифр).",
            )
        else:
            try:
                booking_date = date.fromisoformat(booking_date_str)
                participants = int(participants_str)

                already_booked = (
                    Booking.objects.active()
                    .filter(excursion=self.object, date=booking_date)
                    .exists()
                )

                if already_booked:
                    messages.error(
                        request,
                        "На эту дату экскурсия уже забронирована. Выберите другой день.",
                    )
                else:
                    user, created = User.objects.get_or_create(
                        email=email,
                        defaults={"full_name": full_name, "phone": phone},
                    )
                    if not created:
                        user.full_name = full_name
                        user.phone = phone
                        user.save(update_fields=["full_name", "phone"])

                    booking = Booking(
                        excursion=self.object,
                        user=user,
                        date=booking_date,
                        participants=participants,
                    )
                    booking.full_clean()
                    booking.save()
                    messages.success(request, f"Бронирование №{booking.id} успешно создано!")
                    return redirect("bookings:booking_detail", booking_id=booking.id)
            except (ValueError, ValidationError) as exc:
                messages.error(request, f"Ошибка при бронировании: {exc}")

        context = self.get_context_data(form_data=form_data)
        return self.render_to_response(context)


def available_excursions(request):
    selected_date_str = request.GET.get("date", date.today().isoformat()).strip()
    try:
        target_date = date.fromisoformat(selected_date_str)
    except ValueError:
        target_date = date.today()
        selected_date_str = target_date.isoformat()

    free_excursions = (
        Excursion.objects.select_related("category")
        .filter(is_active=True)
        .exclude(
            bookings__date=target_date,
            bookings__status=Booking.Status.ACTIVE,
        )
        .order_by("price")
    )

    context = {
        "title": "Свободные даты",
        "free_excursions": free_excursions,
        "selected_date": selected_date_str,
        "today_iso": date.today().isoformat(),
    }
    return render(request, "excursions/available.html", context)
