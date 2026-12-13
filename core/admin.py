from django.contrib import admin

from .models import JournalAction


@admin.register(JournalAction)
class JournalActionAdmin(admin.ModelAdmin):
    list_display = ("date_action", "utilisateur", "type_action", "objet", "adresse_ip")
    list_filter = ("type_action", "date_action")
    search_fields = ("objet", "detail", "utilisateur__matricule")
    readonly_fields = ("date_action",)
