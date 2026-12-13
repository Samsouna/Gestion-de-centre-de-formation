from django.contrib.auth.forms import PasswordChangeForm

from core.mixins import BootstrapFormMixin
from utilisateurs.forms import ConnexionForm  # noqa: F401  (formulaire partagé)


class ChangerMotDePasseForm(BootstrapFormMixin, PasswordChangeForm):
    pass
