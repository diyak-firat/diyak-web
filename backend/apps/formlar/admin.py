"""Aydınlatma metinleri şimdilik Admin'den yönetilir (panel ekranı A6). Yanıtlar Admin'de görünmez:
kişisel veriye erişim yalnızca panelden, yetki kurallarıyla ve işlem kaydıyla olur (PANEL.md §9).
"""

from django.contrib import admin

from .models import AydinlatmaMetni


@admin.register(AydinlatmaMetni)
class AydinlatmaMetniAdmin(admin.ModelAdmin):
    list_display = ["surum", "baslik", "yururluk_tarihi", "saklama_gun"]
    ordering = ["-surum"]

    def get_readonly_fields(self, request, obj=None):
        # Yanıt almış metin değiştirilemez; yeni sürüm açılır.
        if obj is not None and obj.kullanildi_mi():
            return ["baslik", "metin", "surum", "yururluk_tarihi", "kaynak_adresi", "saklama_gun"]
        return []

    def has_delete_permission(self, request, obj=None):
        return obj is None or not obj.formlar.exists()
