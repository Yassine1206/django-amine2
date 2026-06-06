"""
Système de notifications email automatiques
"""
from django.core.mail import send_mail, EmailMessage
from django.template.loader import render_to_string
from django.conf import settings
from django.utils.html import strip_tags

from accounts.models import User, Role
from education.models import Alert


def get_counselor_emails():
    """Récupère les emails de tous les conseillers"""
    counselors = User.objects.filter(role=Role.SUPERVISOR)
    return [user.email for user in counselors if user.email]


def get_admin_emails():
    """Récupère les emails de tous les administrateurs (direction)"""
    admins = User.objects.filter(role=Role.ADMIN)
    return [user.email for user in admins if user.email]


def send_alert_notification(alert: Alert):
    """
    Envoie une notification email quand une alerte critique est créée
    """
    # Notification uniquement pour les alertes critiques
    if alert.level != Alert.Level.CRITICAL:
        return
    
    # Récupérer les emails des conseillers
    recipients = get_counselor_emails()
    
    if not recipients:
        print("⚠️  Aucun email de conseiller configuré")
        return
    
    # Préparer le contenu de l'email
    subject = f"🚨 Alerte Critique : {alert.student.first_name} {alert.student.last_name}"
    
    # Contexte pour le template
    context = {
        'alert': alert,
        'student': alert.student,
        'entry': alert.weekly_entry,
        'alert_url': f"{settings.SITE_URL}/education/alertes/{alert.pk}/"
    }
    
    # Générer le HTML et le texte brut
    html_message = render_to_string('emails/alert_notification.html', context)
    plain_message = strip_tags(html_message)
    
    # Envoyer l'email
    try:
        email = EmailMessage(
            subject=subject,
            body=html_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=recipients,
        )
        email.content_subtype = "html"  # Pour envoyer en HTML
        email.send(fail_silently=False)
        
        print(f"✅ Email d'alerte critique envoyé à {len(recipients)} conseiller(s)")
        return True
    except Exception as e:
        print(f"❌ Erreur lors de l'envoi d'email : {e}")
        return False


def send_intervention_reminder(intervention):
    """
    Envoie un rappel 3 jours avant une intervention planifiée
    """
    counselor = intervention.planned_by
    
    if not counselor or not counselor.email:
        return
    
    subject = f"📅 Rappel : Intervention prévue le {intervention.planned_date}"
    
    context = {
        'intervention': intervention,
        'alert': intervention.alert,
        'student': intervention.alert.student,
    }
    
    html_message = render_to_string('emails/intervention_reminder.html', context)
    plain_message = strip_tags(html_message)
    
    try:
        email = EmailMessage(
            subject=subject,
            body=html_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[counselor.email],
        )
        email.content_subtype = "html"
        email.send(fail_silently=False)
        
        print(f"✅ Rappel d'intervention envoyé à {counselor.email}")
        return True
    except Exception as e:
        print(f"❌ Erreur lors de l'envoi du rappel : {e}")
        return False


def send_unresolved_alert_reminder(alert: Alert):
    """
    Envoie un rappel pour les alertes validées mais non résolues après 7 jours
    """
    if alert.status != Alert.Status.VALIDATED:
        return
    
    counselor_emails = get_counselor_emails()
    
    if not counselor_emails:
        return
    
    subject = f"⏰ Rappel : Alerte non résolue depuis 7 jours - {alert.student}"
    
    context = {
        'alert': alert,
        'student': alert.student,
        'alert_url': f"{settings.SITE_URL}/education/alertes/{alert.pk}/"
    }
    
    html_message = render_to_string('emails/unresolved_alert_reminder.html', context)
    plain_message = strip_tags(html_message)
    
    try:
        email = EmailMessage(
            subject=subject,
            body=html_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=counselor_emails,
        )
        email.content_subtype = "html"
        email.send(fail_silently=False)
        
        print(f"✅ Rappel d'alerte non résolue envoyé")
        return True
    except Exception as e:
        print(f"❌ Erreur lors de l'envoi du rappel : {e}")
        return False
