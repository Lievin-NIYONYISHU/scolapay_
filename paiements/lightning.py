import os
import grpc
import codecs



# Importation des fichiers compilés par grpc_tools
from . import lightning_pb2 as ln
from . import lightning_pb2_grpc as lnrpc


class LightningService:
    def __init__(self):
        # Configuration pointant vers Polar (LND gRPC)
        self.host = os.getenv('LND_HOST', '127.0.0.1:10004')
        tls_hex = os.getenv('LND_TLS_HEX')
        macaroon_hex = os.getenv('LND_MACAROON_HEX')

        # 1. Décodage du certificat TLS directement depuis le texte HEX
        tls_cert = codecs.decode(tls_hex, 'hex')
        ssl_creds = grpc.ssl_channel_credentials(tls_cert)

        # 2. Décodage du Macaroon d'administration depuis le format HEX
        self.macaroon = codecs.decode(macaroon_hex, 'hex')

        # 3. Initialisation du canal gRPC sécurisé
        channel = grpc.secure_channel(self.host, ssl_creds)
        self.stub = lnrpc.LightningStub(channel)

    def _get_metadata(self):
     """Injecte le jeton Macaroon en HEX dans l'en-tête gRPC"""
     return [('macaroon', codecs.encode(self.macaroon, 'hex').decode('ascii'))]

    def creer_facture(self, montant_sats, description):
        """Génère une facture de frais scolaires auprès de Polar"""
        # 1. Conversion propre en entier
        montant_entier = int(montant_sats)
        
        # 2. Préparation de la requête gRPC pour LND (uniquement avec le champ value)
        request = ln.Invoice(
            memo=description,
            value=montant_entier,
            expiry=3600  # Valable pendant 1 heure
        )
        
        # 3. Envoi au nœud Polar Alice
        response = self.stub.AddInvoice(request, metadata=self._get_metadata())
        
        # 4. Renvoie le code lnbc... et le hash hexadécimal
        return response.payment_request, response.r_hash.hex()




    def verifier_paiement(self, payment_hash_hex):
        """Vérifie si la facture a été payée par les pairs."""
        # Sécurité : Si le hash est absent ou invalide, on arrête tout de suite
        if not payment_hash_hex or not isinstance(payment_hash_hex, str):
            print("⚠️ Erreur : Le payment_hash fourni est vide ou invalide.")
            return False

        try:
            payment_hash_hex = payment_hash_hex.strip()
            if payment_hash_hex.startswith('0x'):
                payment_hash_hex = payment_hash_hex[2:]
                
            import codecs
            r_hash_bytes = codecs.decode(payment_hash_hex, 'hex')
            
        except (ValueError, TypeError) as e:
            print(f"Erreur de format hexadécimal pour le hash : {payment_hash_hex}")
            return False
            
        request = ln.PaymentHash(r_hash=r_hash_bytes)
        response = self.stub.LookupInvoice(request, metadata=self._get_metadata())
        
        # LND retourne l'état 'SETTLED' (valeur 1) si la facture est payée
        return response.state == 1
