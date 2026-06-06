from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.TextChoices):
    OPERATOR = "operator", "Opérateur (Enseignant)"
    SUPERVISOR = "supervisor", "Superviseur (Conseiller / Psychologue)"
    ADMIN = "admin", "Admin (Direction)"


class User(AbstractUser):
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.OPERATOR,
    )

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"

    def is_operator(self):
        return self.role == Role.OPERATOR

    def is_supervisor(self):
        return self.role == Role.SUPERVISOR

    def is_admin_user(self):
        return self.role == Role.ADMIN
