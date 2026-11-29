"""Yanıtlara formun kendi içindeki numarasını ekler (#1, #2…).

Var olan yanıtlar her formda gönderim sırasına göre numaralanır. Veri silinmez veya değiştirilmez;
geri alındığında yalnızca yeni alan kalkar.
"""

from django.db import migrations, models


def numarala(apps, schema_editor):
    Yanit = apps.get_model("formlar", "Yanit")
    form_id, sira = None, 0
    for yanit in Yanit.objects.order_by("form_id", "gonderim", "pk").only("pk", "form_id"):
        if yanit.form_id != form_id:
            form_id, sira = yanit.form_id, 0
        sira += 1
        Yanit.objects.filter(pk=yanit.pk).update(sira=sira)


class Migration(migrations.Migration):
    dependencies = [("formlar", "0005_form_turu_ve_acik_riza")]

    operations = [
        migrations.AddField(
            model_name="yanit",
            name="sira",
            field=models.PositiveIntegerField(editable=False, null=True, verbose_name="yanıt no"),
        ),
        migrations.RunPython(numarala, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="yanit",
            name="sira",
            field=models.PositiveIntegerField(editable=False, verbose_name="yanıt no"),
        ),
        migrations.AddConstraint(
            model_name="yanit",
            constraint=models.UniqueConstraint(fields=("form", "sira"), name="yanit_form_sira"),
        ),
    ]
