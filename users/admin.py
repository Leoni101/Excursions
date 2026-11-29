from django.contrib import admin

from bookings.models import Booking
from .models import User


class UserBookingInline(admin.TabularInline):
    model = Booking
    fields = ("excursion", "date", "participants", "status")
    extra = 0
    can_delete = False


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("id", "full_name", "email", "phone", "created_at")
    list_display_links = ("full_name",)
    search_fields = ("full_name", "email", "phone")
    ordering = ("full_name",)
    list_per_page = 20
    readonly_fields = ("id", "created_at")
    inlines = (UserBookingInline,)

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
                obj.id
                for obj in base_qs
                if q_lower in obj.full_name.lower()
                or q_lower in obj.email.lower()
                or q_lower in obj.phone.lower()
            ]
            queryset = queryset | base_qs.filter(id__in=matching_ids)
        return queryset, may_have_duplicates
