from django.conf import settings
from django.db import models

from students.models import Student


class RiskThreshold(models.Model):
    """Seuils configurables par l'administration."""

    name = models.CharField(max_length=80, default="Configuration par défaut")
    max_absences = models.PositiveSmallIntegerField(
        default=3,
        help_text="Au-delà de ce nombre d'absences → contribution au risque.",
    )
    grade_drop_percent = models.PositiveSmallIntegerField(
        default=30,
        help_text="Baisse de notes (%) considérée comme significative.",
    )
    critical_grade_threshold = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=5.0,
        help_text="Note absolue en dessous de laquelle un risque est signalé (sur 20)",
    )
    critical_score = models.PositiveSmallIntegerField(
        default=75,
        help_text="Score ≥ seuil critique → suggestion dossier psychologique.",
    )
    high_risk_score = models.PositiveSmallIntegerField(default=50)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Seuil de risque"
        verbose_name_plural = "Seuils de risque"

    def __str__(self):
        return self.name

    @classmethod
    def get_active(cls):
        return cls.objects.filter(is_active=True).first() or cls.objects.create()


class WeeklyEntry(models.Model):
    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, related_name="weekly_entries"
    )
    week_start = models.DateField()
    absences = models.PositiveSmallIntegerField(default=0)
    control_grade = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )
    previous_grade = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )
    behavioral_incident = models.BooleanField(default=False)
    observation = models.TextField(blank=True)
    risk_score = models.PositiveSmallIntegerField(default=0)
    risk_level = models.CharField(max_length=20, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="recorded_entries",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-week_start"]
        unique_together = [("student", "week_start")]
        verbose_name = "Saisie hebdomadaire"
        verbose_name_plural = "Saisies hebdomadaires"

    def __str__(self):
        return f"{self.student} — semaine du {self.week_start}"


class Alert(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "En attente"
        VALIDATED = "validated", "Validée"
        RESOLVED = "resolved", "Résolue"
        DISMISSED = "dismissed", "Écartée"

    class Level(models.TextChoices):
        MEDIUM = "medium", "Risque modéré"
        HIGH = "high", "Risque élevé"
        CRITICAL = "critical", "Risque critique"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="alerts")
    weekly_entry = models.ForeignKey(
        WeeklyEntry, on_delete=models.CASCADE, related_name="alerts"
    )
    level = models.CharField(max_length=20, choices=Level.choices)
    risk_score = models.PositiveSmallIntegerField()
    summary = models.TextField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    suggests_psych_dossier = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    validated_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    validated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="validated_alerts",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Alerte {self.student} ({self.get_level_display()})"


class Intervention(models.Model):
    class Type(models.TextChoices):
        INTERVIEW = "interview", "Entretien individuel"
        FAMILY_CONTACT = "family", "Contact famille"
        REFERRAL = "referral", "Orientation spécialisée"
        OTHER = "other", "Autre"

    alert = models.ForeignKey(
        Alert, on_delete=models.CASCADE, related_name="interventions"
    )
    intervention_type = models.CharField(max_length=20, choices=Type.choices)
    planned_date = models.DateField()
    notes = models.TextField(blank=True)
    planned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["planned_date"]

    def __str__(self):
        return f"{self.get_intervention_type_display()} — {self.planned_date}"


class TeacherRequest(models.Model):
    """Demandes d'aide envoyées par les enseignants aux conseillers"""
    
    class Status(models.TextChoices):
        PENDING = "pending", "En attente"
        IN_PROGRESS = "in_progress", "En cours"
        RESOLVED = "resolved", "Résolue"
    
    class Priority(models.TextChoices):
        LOW = "low", "Basse"
        MEDIUM = "medium", "Moyenne"
        HIGH = "high", "Élevée"
        URGENT = "urgent", "Urgente"
    
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="teacher_requests"
    )
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_requests"
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_requests"
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM
    )
    subject = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    response = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Demande enseignant"
        verbose_name_plural = "Demandes enseignants"
    
    def __str__(self):
        return f"{self.subject} - {self.student} ({self.get_status_display()})"
