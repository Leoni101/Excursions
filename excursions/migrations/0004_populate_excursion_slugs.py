from django.db import migrations
from django.utils.text import slugify
from unidecode import unidecode


def populate_excursion_slugs(apps, schema_editor):
    Excursion = apps.get_model("excursions", "Excursion")
    for excursion in Excursion.objects.all().order_by("pk"):
        transliterated_title = unidecode(excursion.title)
        base_slug = slugify(transliterated_title) or "excursion"
        excursion.slug = f"{base_slug}-{excursion.pk}"
        excursion.save(update_fields=["slug"])


class Migration(migrations.Migration):
    dependencies = [
        ('excursions', '0003_excursion_is_long_excursion_slug'),
    ]

    operations = [
        migrations.RunPython(populate_excursion_slugs, migrations.RunPython.noop),
    ]
