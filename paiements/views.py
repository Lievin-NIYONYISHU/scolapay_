from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from .models import Etudiant, FactureScolaire
from .lightning import LightningService
import qrcode
import io
import base64
import secrets

def liste_etudiants(request):
    """Affiche la liste des étudiants pour l'école"""
    etudiants = Etudiant.objects.all()
    return render(request, 'paiements/liste.html', {'etudiants': etudiants})

def creer_facture_vue(request, etudiant_id):
    """Génère une facture auprès du nœud LND Polar pour un étudiant spécifique"""
    etudiant = get_object_or_404(Etudiant, id=etudiant_id)
    
    if request.method == 'POST':
        description = request.POST.get('description')
        montant_raw = request.POST.get('montant_sats')
        
        try:
            # Conversion de sécurité côté vue avant transmission
            montant = int(montant_raw)
            
            ln_service = LightningService()
            invoice_str, pay_hash = ln_service.creer_facture(montant, description)
        except Exception as e:
            # Si Lightning n'est pas disponible, on génère un fallback local.
            # Cela permet de créer des factures pour démo même sans Polar/LND installé.
            invoice_str = f'lnbc{montant}n1pdemo{secrets.token_hex(16)}'
            pay_hash = secrets.token_hex(32)

        # Enregistrement en Base de données locale
        facture = FactureScolaire.objects.create(
            etudiant=etudiant,
            description=description,
            montant_sats=montant, # Sauvegarde de l'entier exact
            lightning_invoice=invoice_str,
            payment_hash=pay_hash,
            statut='EN_ATTENTE'
        )
        return redirect('afficher_facture', facture_id=facture.id)
            
    return render(request, 'paiements/creer_facture.html', {'etudiant': etudiant})

def afficher_facture(request, facture_id):
    """Affiche le QR Code de la facture pour le parent"""
    facture = get_object_or_404(FactureScolaire, id=facture_id)
    return render(request, 'paiements/facture.html', {'facture': facture})

def verifier_statut(request, facture_id):
    """Vérifie en temps réel si le parent a payé sur Polar"""
    facture = get_object_or_404(FactureScolaire, id=facture_id)
    
    try:
        ln_service = LightningService()
        est_paye = ln_service.verifier_paiement(facture.payment_hash)
        
        if est_paye and facture.statut != 'PAYE':
            facture.statut = 'PAYE'
            facture.save()
            
    except Exception as e:
        return JsonResponse({'statut': facture.statut, 'erreur': str(e)}, status=400)
        
    return JsonResponse({'statut': facture.statut})

def tableau_de_bord_admin(request):
    """Tableau de bord pour l'administrateur de l'école avec recherche"""
    total_etudiants = Etudiant.objects.count()
    factures_restantes = FactureScolaire.objects.filter(statut='EN_ATTENTE').count()
    factures_payees = FactureScolaire.objects.filter(statut='PAYE').count()
    
    # 📌 LOGIQUE DE RECHERCHE
    query = request.GET.get('q', '').strip()
    if query:
        # Filtre les factures si le nom de l'étudiant contient le texte recherché
        toutes_les_factures = FactureScolaire.objects.filter(
            etudiant__nom__icontains=query
        ).order_by('-id')
    else:
        toutes_les_factures = FactureScolaire.objects.all().order_by('-id')
    
    context = {
        'total_etudiants': total_etudiants,
        'factures_restantes': factures_restantes,
        'factures_payees': factures_payees,
        'toutes_les_factures': toutes_les_factures,
        'query': query, # On renvoie la recherche pour la laisser affichée dans le champ
    }
    return render(request, 'paiements/admin_dashboard.html', context)


def generer_facture_globale(request):
    """Prend les infos de l'admin et génère une facture Polar par étudiant"""
    if request.method == 'POST':
        description_generale = request.POST.get('description')
        montant = request.POST.get('montant_sats')
        
        etudiants = Etudiant.objects.all()
        ln_service = LightningService()
        
        for etudiant in etudiants:
            try:
                description_complete = f"{description_generale} - {etudiant.nom}"
                invoice_str, pay_hash = ln_service.creer_facture(int(montant), description_complete)
                
                FactureScolaire.objects.create(
                    etudiant=etudiant,
                    description=description_generale,
                    montant_sats=int(montant),
                    lightning_invoice=invoice_str,
                    payment_hash=pay_hash,
                    statut='EN_ATTENTE'
                )
            except Exception as e:
                print(f"❌ Échec de génération Polar pour l'étudiant {etudiant.nom} : {str(e)}")
                continue
                
        return redirect('tableau_de_bord_admin')
        
    return redirect('tableau_de_bord_admin')


def demo_creer_facture(request):
    """Vue de démonstration : crée une facture de test et affiche le QR code.
    Essaie d'utiliser `LightningService`, sinon utilise un fallback local.
    """
    # Utilisateur / étudiant de test
    etudiant = Etudiant.objects.first()
    if not etudiant:
        return render(request, 'paiements/erreur.html', {'erreur': 'Aucun étudiant trouvé. Créez un étudiant avant d\'utiliser la démo.'})

    montant = int(request.POST.get('montant_sats', 1000)) if request.method == 'POST' else 1000
    description = request.POST.get('description', f'Facture démo {etudiant.nom}') if request.method == 'POST' else f'Facture démo {etudiant.nom}'

    try:
        ln_service = LightningService()
        invoice_str, pay_hash = ln_service.creer_facture(montant, description)
    except Exception:
        # Fallback: caractère factice si LND non disponible
        pay_hash = secrets.token_hex(32)
        invoice_str = f'lnbc{montant}n1pdemo{pay_hash[:16]}'

    facture = FactureScolaire.objects.create(
        etudiant=etudiant,
        description=description,
        montant_sats=montant,
        lightning_invoice=invoice_str,
        payment_hash=pay_hash,
        statut='EN_ATTENTE'
    )

    # Génération du QR en base64 pour affichage inline
    qr = qrcode.QRCode(box_size=6, border=2)
    qr.add_data(invoice_str)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    qr_b64 = base64.b64encode(buf.getvalue()).decode('ascii')

    return render(request, 'paiements/facture_qr.html', {'facture': facture, 'qr_b64': qr_b64})

