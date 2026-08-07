
# Register your models here.
from django.contrib import admin
from .models import Etudiant, FactureScolaire

@admin.register(Etudiant)
class EtudiantAdmin(admin.ModelAdmin):
    list_display = ('matricule', 'nom', 'prenom', 'classe')
    search_fields = ('nom', 'matricule')

@admin.register(FactureScolaire)
class FactureScolaireAdmin(admin.ModelAdmin):
    list_display = ('etudiant', 'description', 'montant_sats', 'statut', 'date_creation')
    list_filter = ('statut', 'date_creation')
