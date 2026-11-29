from django.contrib import admin, messages

from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "excursion",
        "user",
        "excursion_duration",
        "date",
        "participants",
        "status",
        "is_active",
    )
    list_display_links = ("id",)
    list_select_related = ("excursion", "user")
    list_filter = ("status", "date")
    search_fields = ("user__full_name", "user__email", "excursion__title")
    ordering = ("-date",)
    list_per_page = 20
    readonly_fields = ("id", "created_at")
    date_hierarchy = "date"
    autocomplete_fields = ("excursion", "user")
    actions = ["cancel_bookings", "restore_bookings", "complete_bookings"]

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
            base_qs = self.model.objects.select_related("excursion", "user").all()
            matching_ids = [
                obj.id
                for obj in base_qs
                if q_lower in obj.user.full_name.lower()
                or q_lower in obj.user.email.lower()
                or q_lower in obj.excursion.title.lower()
            ]
            queryset = queryset | base_qs.filter(id__in=matching_ids)
        return queryset, may_have_duplicates

    @admin.display(boolean=True, description="Активно", ordering="status")
    def is_active(self, obj):
        return obj.status == Booking.Status.ACTIVE

    @admin.display(description="Длительность (ч.)", ordering="excursion__duration")
    def excursion_duration(self, obj):
        return obj.excursion.duration

    @admin.action(description="Отменить выбранные бронирования")
    def cancel_bookings(self, request, queryset):
        updated = queryset.update(status=Booking.Status.CANCELLED)
        self.message_user(
            request,
            f"Отменено бронирований: {updated}.",
            messages.SUCCESS,
        )

    @admin.action(description="Вернуть в активные")
    def restore_bookings(self, request, queryset):
        updated = queryset.update(status=Booking.Status.ACTIVE)
        self.message_user(
            request,
            f"Возвращено бронирований: {updated}.",
            messages.SUCCESS,
        )

    @admin.action(description="Отметить как завершённые")
    def complete_bookings(self, request, queryset):
        updated = queryset.update(status=Booking.Status.COMPLETED)
        self.message_user(
            request,
            f"Завершено бронирований: {updated}.",
            messages.SUCCESS,
        )
