from django.conf import settings
from django.db import models
from django.utils import timezone

from students.models import Student


class PsychDossier(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Ouvert"
        CLOSED = "closed", "Clôturé"

    student = models.OneToOneField(
        Student, on_delete=models.CASCADE, related_name="psych_dossier"
    )
    opened_from_alert = models.ForeignKey(
        "education.Alert",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="psych_dossiers",
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.OPEN
    )
    summary = models.TextField(blank=True)
    opened_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="opened_dossiers",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Dossier psychologique"
        verbose_name_plural = "Dossiers psychologiques"

    def __str__(self):
        return f"Dossier — {self.student.internal_code}"


class FollowUpSession(models.Model):
    class Status(models.TextChoices):
        PLANNED = "planned", "Planifiée"
        COMPLETED = "completed", "Réalisée"
        MISSED = "missed", "Manquée"

    dossier = models.ForeignKey(
        PsychDossier, on_delete=models.CASCADE, related_name="sessions"
    )
    scheduled_at = models.DateTimeField()
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PLANNED
    )
    stress_level = models.PositiveSmallIntegerField(
        default=0, help_text="0-10 (synthétique)"
    )
    anxiety_level = models.PositiveSmallIntegerField(default=0)
    isolation_level = models.PositiveSmallIntegerField(default=0)
    notes = models.TextField(blank=True)
    reminder_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["scheduled_at"]

    def __str__(self):
        return f"Séance {self.scheduled_at:%Y-%m-%d}"


class CaseTimelineEvent(models.Model):
    dossier = models.ForeignKey(
        PsychDossier, on_delete=models.CASCADE, related_name="timeline_events"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    action = models.CharField(max_length=120)
    detail = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Événement timeline"
        verbose_name_plural = "Événements timeline"

    def __str__(self):
        return f"{self.action} — {self.created_at:%Y-%m-%d %H:%M}"


def add_timeline_event(dossier, actor, action, detail=""):
    return CaseTimelineEvent.objects.create(
        dossier=dossier,
        actor=actor,
        action=action,
        detail=detail,
    )
