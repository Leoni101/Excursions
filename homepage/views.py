from django.db.models import Avg, Count, Q
from django.views.generic import TemplateView

from bookings.models import Booking
from excursion_web.utils import DataMixin
from excursions.models import Category, Excursion


class HomePageView(DataMixin, TemplateView):
    template_name = "homepage/index.html"
    title_page = "Главная"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        stats = Excursion.objects.filter(is_active=True).aggregate(
            total=Count("id"),
            avg_price=Avg("price"),
        )
        active_bookings = Booking.objects.active().count()

        popular_excursions = (
            Excursion.objects.select_related("category")
            .filter(is_active=True)
            .annotate(
                active_bookings_count=Count(
                    "bookings", filter=Q(bookings__status=Booking.Status.ACTIVE)
                )
            )
            .order_by("-active_bookings_count", "price")[:3]
        )

        categories = Category.objects.annotate(
            excursions_count=Count("excursions", filter=Q(excursions__is_active=True))
        )

        return self.get_mixin_context(
            context,
            stats=stats,
            active_bookings=active_bookings,
            popular_excursions=popular_excursions,
            categories=categories,
        )
