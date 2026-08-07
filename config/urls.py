"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from paiements import views

urlpatterns = [
     path('admin/dashboard/', views.tableau_de_bord_admin, name='tableau_de_bord_admin'),
    path('admin/factures/generer-globale/', views.generer_facture_globale, name='generer_facture_globale'),
    path('admin/', admin.site.urls),
    path('', views.liste_etudiants, name='liste_etudiants'),
    path('demo/creer/', views.demo_creer_facture, name='demo_creer_facture'),
    path('etudiant/<int:etudiant_id>/facture/creer/', views.creer_facture_vue, name='creer_facture'),
    path('facture/<int:facture_id>/', views.afficher_facture, name='afficher_facture'),
    path('facture/<int:facture_id>/statut/', views.verifier_statut, name='verifier_statut'),
]

