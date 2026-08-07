
from django.db import models

class Etudiant(models.Model):
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    matricule = models.CharField(max_length=20, unique=True)
    classe = models.CharField(max_length=50)

    def __str__(self):
        return f"{self.nom} {self.prenom} ({self.classe})"

class FactureScolaire(models.Model):
    STATUT_CHOICES = [
        ('EN_ATTENTE', 'En attente de paiement'),
        ('PAYE', 'Payé avec succès'),
        ('EXPIRE', 'Facture expirée'),
    ]

    etudiant = models.ForeignKey(Etudiant, on_delete=models.CASCADE, related_name='factures')
    description = models.CharField(max_length=200, help_text="Ex: Frais scolaires 1er Trimestre")
    montant_sats = models.IntegerField(help_text="Montant en Satoshis")
    
    # Données spécifiques à LND (gérées par votre fichier de protocole)
    lightning_invoice = models.TextField(help_text="La chaîne lnbc... générée par le nœud")
    payment_hash = models.CharField(max_length=64, unique=True)
    
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='EN_ATTENTE')
    date_creation = models.DateTimeField(auto_now_add=True)
    date_paiement = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Facture {self.description} - {self.etudiant.nom} ({self.statut})"
