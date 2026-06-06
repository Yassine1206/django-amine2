"""
Signaux Django pour automatiser la création des alertes
"""
from django.db.models.signals import post_save
from django.dispatch import receiver

from education.models import WeeklyEntry, Alert
from education.risk_engine import apply_risk_to_entry
from recommendations.services import generate_intervention_recommendation
from education.notifications import send_alert_notification


@receiver(post_save, sender=WeeklyEntry)
def create_alert_on_high_risk(sender, instance, created, **kwargs):
    """
    Crée automatiquement une alerte lorsqu'une entrée hebdomadaire
    a un score de risque >= 50 (HIGH ou CRITICAL)
    """
    if not created:
        # Seulement pour les nouvelles entrées
        return
    
    # Calculer le score de risque
    score, level, reasons = apply_risk_to_entry(instance)
    
    # Vérifier si le score dépasse le seuil
    if score < 50:
        # Risque faible ou modéré, pas d'alerte automatique
        return
    
    # Vérifier qu'une alerte n'existe pas déjà pour cette entrée
    if Alert.objects.filter(weekly_entry=instance).exists():
        return
    
    # Déterminer le niveau d'alerte
    if score >= 75:
        alert_level = Alert.Level.CRITICAL
        suggests_psych = True
    elif score >= 50:
        alert_level = Alert.Level.HIGH
        suggests_psych = False
    else:
        alert_level = Alert.Level.MEDIUM
        suggests_psych = False
    
    # Créer l'alerte
    alert = Alert.objects.create(
        student=instance.student,
        weekly_entry=instance,
        level=alert_level,
        risk_score=score,
        summary=f"Score de risque : {score}/100. Raisons : {', '.join(reasons)}",
        suggests_psych_dossier=suggests_psych
    )
    
    print(f"✅ Alerte automatique créée : {alert.pk} pour {instance.student} (score: {score})")
    
    # Générer automatiquement la recommandation IA avec Ollama
    try:
        rec = generate_intervention_recommendation(alert)
        if rec:
            print(f"✅ Recommandation IA générée avec {rec.model_used}")
    except Exception as e:
        print(f"⚠️  Erreur lors de la génération de recommandation : {e}")
    
    # Envoyer notification email si alerte critique
    try:
        send_alert_notification(alert)
    except Exception as e:
        print(f"⚠️  Erreur lors de l'envoi de notification email : {e}")
