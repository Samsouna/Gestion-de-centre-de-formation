"""Services transverses : journalisation des actions (exigence de traçabilité)."""

from .models import JournalAction


def _ip(request):
    if request is None:
        return None
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def journaliser(request, type_action, objet="", detail=""):
    utilisateur = getattr(request, "user", None)
    if utilisateur is not None and not getattr(utilisateur, "is_authenticated", False):
        utilisateur = None
    return JournalAction.objects.create(
        utilisateur=utilisateur,
        type_action=type_action,
        objet=str(objet)[:200],
        detail=detail,
        adresse_ip=_ip(request),
    )
