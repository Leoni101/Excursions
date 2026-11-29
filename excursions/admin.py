from django.contrib import admin
from django.db.models import Count, Q
from django.utils.html import format_html

from bookings.models import Booking
from .models import Category, Excursion


class BookingInline(admin.TabularInline):
    model = Booking
    fields = ("user", "date", "participants", "status")
    extra = 0
    can_delete = False


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "slug")
    list_display_links = ("name",)
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("id",)

    def get_action_choices(self, request, default_choices=None):
        if default_choices is None:
            default_choices = [("", "Выберите действие...")]
        return super().get_action_choices(request, default_choices)

    def get_search_results(self, request, queryset, search_term):
        queryset, may_have_duplicates = super().get_search_results(
            request, queryset, search_term
        )
        if search_term:
            q_lower = search_term.lower()
            base_qs = self.model.objects.all()
            matching_ids = [
                obj.id for obj in base_qs if q_lower in obj.name.lower()
            ]
            queryset = queryset | base_qs.filter(id__in=matching_ids)
        return queryset, may_have_duplicates


@admin.register(Excursion)
class ExcursionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "category",
        "price",
        "duration",
        "is_long_display",
        "is_active",
        "active_bookings_count",
        "site_link",
    )
    list_display_links = ("title",)
    list_editable = ("price", "is_active")
    list_select_related = ("category",)
    list_filter = ("category", "is_active", "is_long")
    search_fields = ("title", "description")
    ordering = ("title",)
    list_per_page = 20
    readonly_fields = ("id", "slug", "is_long", "created_at")
    inlines = (BookingInline,)
    view_on_site = True

    def get_action_choices(self, request, default_choices=None):
        if default_choices is None:
            default_choices = [("", "Выберите действие...")]
        return super().get_action_choices(request, default_choices)

    def get_search_results(self, request, queryset, search_term):
        queryset, may_have_duplicates = super().get_search_results(
            request, queryset, search_term
        )
        if search_term:
            q_lower = search_term.lower()
            base_qs = self.get_queryset(request)
            matching_ids = [
                obj.id
                for obj in base_qs
                if q_lower in obj.title.lower() or q_lower in obj.description.lower()
            ]
            queryset = queryset | base_qs.filter(id__in=matching_ids)
        return queryset, may_have_duplicates

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(
            active_bookings=Count(
                "bookings",
                filter=Q(bookings__status=Booking.Status.ACTIVE),
            ),
        )

    @admin.display(
        boolean=True,
        description="Длительная экскурсия (от 4 ч.)",
        ordering="is_long",
    )
    def is_long_display(self, obj):
        return bool(obj.is_long)

    @admin.display(description="Активных бронирований", ordering="active_bookings")
    def active_bookings_count(self, obj):
        return obj.active_bookings

    @admin.display(description="Страница на сайте")
    def site_link(self, obj):
        return format_html(
            '<a href="{}" target="_blank">Открыть</a>',
            obj.get_absolute_url(),
        )
