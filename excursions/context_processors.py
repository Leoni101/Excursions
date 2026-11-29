from .models import Excursion


def excursion_context(request):
    excursions_count = Excursion.objects.filter(is_active=True).count()
    return {
        "site_name": "Сервис бронирования экскурсий",
        "excursions_count": excursions_count,
    }