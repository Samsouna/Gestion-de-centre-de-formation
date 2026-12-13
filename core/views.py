import json
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.db.models import Count, Q, Sum
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from cours.models import Seance
from formations.models import Classe, Formation, Parcours, TypeFormation
from scolarite.models import Inscription, Paiement, StatutInscription
from utilisateurs.models import Role, Utilisateur

from .decorators import role_requis
from .forms import ChangerMotDePasseForm, ConnexionForm
from .models import JournalAction
from .services import journaliser


class ConnexionView(LoginView):
    template_name = "core/connexion.html"
    authentication_form = ConnexionForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        reponse = super().form_valid(form)
        journaliser(self.request, JournalAction.TypeAction.CONNEXION,
                    objet=self.request.user.matricule, detail="Connexion réussie")
        messages.success(self.request, f"Bienvenue {self.request.user.nom_complet} !")
        return reponse

    def form_invalid(self, form):
        journaliser(self.request, JournalAction.TypeAction.CONNEXION,
                    objet="tentative échouée", detail="Identifiants invalides")
        messages.error(self.request, "Identifiant ou mot de passe incorrect.")
        return super().form_invalid(form)


@require_http_methods(["GET", "POST"])
def deconnexion(request):
    if request.user.is_authenticated:
        journaliser(request, JournalAction.TypeAction.DECONNEXION, objet=request.user.matricule)
    logout(request)
    return redirect("connexion")


@login_required
def tableau_de_bord(request):
    aujourd_hui = timezone.localdate()
    debut_semaine = aujourd_hui - timedelta(days=aujourd_hui.weekday())
    fin_semaine = debut_semaine + timedelta(days=6)

    comptes = Utilisateur.objects.aggregate(
        total=Count("id"),
        agents=Count("id", filter=Q(role=Role.AGENT)),
        enseignants=Count("id", filter=Q(role=Role.ENSEIGNANT)),
        etudiants=Count("id", filter=Q(role=Role.ETUDIANT)),
        parents=Count("id", filter=Q(role=Role.PARENT)),
    )

    repartition_roles = [
        ("Agents", comptes["agents"]),
        ("Enseignants", comptes["enseignants"]),
        ("Étudiants", comptes["etudiants"]),
        ("Parents", comptes["parents"]),
    ]

    repartition_types = list(
        TypeFormation.objects.annotate(nombre=Count("parcours__formations"))
        .values_list("nom", "nombre")
    )

    encaisse = Paiement.objects.aggregate(total=Sum("montant"))["total"] or 0
    inscriptions_validees = Inscription.objects.filter(statut=StatutInscription.VALIDEE)
    attendu = sum(
        ins.total_frais for ins in inscriptions_validees.select_related("classe")[:200]
    )

    seances_semaine = (
        Seance.objects.filter(date__range=(debut_semaine, fin_semaine))
        .select_related("enseignement__matiere_classe__matiere", "salle")
        .order_by("date", "heure_debut")[:8]
    )

    contexte = {
        "comptes": comptes,
        "repartition_roles": json.dumps(repartition_roles, ensure_ascii=False),
        "repartition_types": json.dumps(repartition_types, ensure_ascii=False),
        "encaisse": encaisse,
        "attendu": attendu,
        "reste": max(attendu - encaisse, 0),
        "inscriptions_recentes": (
            Inscription.objects.select_related("etudiant__utilisateur", "classe")
            .order_by("-date_inscription")[:6]
        ),
        "paiements_recents": (
            Paiement.objects.select_related("etudiant__utilisateur", "frais")
            .order_by("-date_paiement")[:6]
        ),
        "seances_semaine": seances_semaine,
        "debut_semaine": debut_semaine,
        "fin_semaine": fin_semaine,
    }
    return render(request, "core/tableau_de_bord.html", contexte)


@login_required
def profil(request):
    return render(request, "core/profil.html")


class ChangerMotDePasseView(PasswordChangeView):
    template_name = "core/changer_mot_de_passe.html"
    form_class = ChangerMotDePasseForm
    success_url = reverse_lazy("profil")

    def form_valid(self, form):
        self.request.user.doit_changer_mot_de_passe = False
        self.request.user.save(update_fields=["doit_changer_mot_de_passe"])
        journaliser(self.request, JournalAction.TypeAction.MODIFICATION,
                    objet=self.request.user.matricule, detail="Mot de passe modifié")
        messages.success(self.request, "Votre mot de passe a été mis à jour.")
        return super().form_valid(form)


@role_requis(Role.ADMIN)
def journal(request):
    actions = JournalAction.objects.select_related("utilisateur")[:200]
    return render(request, "core/journal.html", {"actions": actions})


@login_required
def recherche(request):
    terme = (request.GET.get("q") or "").strip()
    utilisateurs = formations = inscriptions = None
    if terme:
        utilisateurs = Utilisateur.objects.filter(
            Q(first_name__icontains=terme)
            | Q(last_name__icontains=terme)
            | Q(matricule__icontains=terme)
            | Q(email__icontains=terme)
        )[:20]
        formations = Formation.objects.filter(
            Q(nom__icontains=terme) | Q(parcours__nom__icontains=terme)
        )[:20]
        inscriptions = Inscription.objects.filter(
            Q(etudiant__utilisateur__first_name__icontains=terme)
            | Q(etudiant__utilisateur__last_name__icontains=terme)
            | Q(etudiant__utilisateur__matricule__icontains=terme)
        ).select_related("etudiant__utilisateur", "classe")[:20]

    return render(
        request,
        "core/recherche.html",
        {
            "terme": terme,
            "utilisateurs": utilisateurs,
            "formations": formations,
            "inscriptions": inscriptions,
            "types": TypeFormation.objects.all(),
            "parcours": Parcours.objects.all(),
            "classes": Classe.objects.all()[:10],
        },
    )
