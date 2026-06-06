"""
Génération automatique de rapports hebdomadaires pour la direction
"""
from datetime import datetime, timedelta
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from django.db.models import Count, Q

from education.models import Alert, Intervention, WeeklyEntry
from education.notifications import get_admin_emails
from students.models import Student


def generate_weekly_statistics():
    """
    Génère les statistiques de la semaine écoulée
    """
    today = datetime.now().date()
    week_start = today - timedelta(days=7)
    
    stats = {
        # Alertes
        'total_alerts': Alert.objects.filter(created_at__gte=week_start).count(),
        'critical_alerts': Alert.objects.filter(
            created_at__gte=week_start,
            level=Alert.Level.CRITICAL
        ).count(),
        'high_alerts': Alert.objects.filter(
            created_at__gte=week_start,
            level=Alert.Level.HIGH
        ).count(),
        'pending_alerts': Alert.objects.filter(
            status=Alert.Status.PENDING
        ).count(),
        'validated_alerts': Alert.objects.filter(
            created_at__gte=week_start,
            status=Alert.Status.VALIDATED
        ).count(),
        'resolved_alerts': Alert.objects.filter(
            created_at__gte=week_start,
            status=Alert.Status.RESOLVED
        ).count(),
        
        # Interventions
        'planned_interventions': Intervention.objects.filter(
            created_at__gte=week_start
        ).count(),
        'completed_interventions': Intervention.objects.filter(
            completed=True,
            completed_at__gte=week_start
        ).count(),
        
        # Entrées hebdomadaires
        'weekly_entries': WeeklyEntry.objects.filter(
            created_at__gte=week_start
        ).count(),
        'high_risk_entries': WeeklyEntry.objects.filter(
            created_at__gte=week_start,
            risk_score__gte=50
        ).count(),
        
        # Élèves
        'total_students': Student.objects.count(),
        'students_with_alerts': Alert.objects.filter(
            created_at__gte=week_start
        ).values('student').distinct().count(),
        
        # Dates
        'period_start': week_start,
        'period_end': today,
    }
    
    # Top 5 élèves à risque cette semaine
    stats['top_risk_students'] = WeeklyEntry.objects.filter(
        created_at__gte=week_start,
        risk_score__gte=50
    ).select_related('student').order_by('-risk_score')[:5]
    
    # Alertes non résolues de plus de 7 jours
    old_date = today - timedelta(days=7)
    stats['old_unresolved_alerts'] = Alert.objects.filter(
        created_at__lte=old_date,
        status__in=[Alert.Status.PENDING, Alert.Status.VALIDATED]
    ).select_related('student').count()
    
    return stats


def send_weekly_report():
    """
    Envoie le rapport hebdomadaire automatique à la direction
    """
    admin_emails = get_admin_emails()
    
    if not admin_emails:
        print("⚠️  Aucun email de direction configuré")
        return False
    
    # Générer les statistiques
    stats = generate_weekly_statistics()
    
    # Préparer l'email
    subject = f"📊 Rapport Hebdomadaire - Semaine du {stats['period_start'].strftime('%d/%m/%Y')}"
    
    context = {
        'stats': stats,
        'site_url': settings.SITE_URL,
    }
    
    # Générer le HTML et le texte brut
    html_message = render_to_string('emails/weekly_report.html', context)
    plain_message = strip_tags(html_message)
    
    # Envoyer l'email
    try:
        email = EmailMessage(
            subject=subject,
            body=html_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=admin_emails,
        )
        email.content_subtype = "html"
        email.send(fail_silently=False)
        
        print(f"✅ Rapport hebdomadaire envoyé à {len(admin_emails)} administrateur(s)")
        return True
    except Exception as e:
        print(f"❌ Erreur lors de l'envoi du rapport : {e}")
        return False


def generate_monthly_report():
    """
    Génère un rapport mensuel détaillé avec tendances
    """
    today = datetime.now().date()
    month_start = today.replace(day=1)
    
    stats = {
        'month': month_start.strftime('%B %Y'),
        'total_alerts': Alert.objects.filter(created_at__gte=month_start).count(),
        'resolved_rate': 0,
        'avg_resolution_time': 0,
        'total_interventions': Intervention.objects.filter(created_at__gte=month_start).count(),
        'students_at_risk': Alert.objects.filter(
            created_at__gte=month_start,
            risk_score__gte=50
        ).values('student').distinct().count(),
    }
    
    # Taux de résolution
    total = stats['total_alerts']
    if total > 0:
        resolved = Alert.objects.filter(
            created_at__gte=month_start,
            status=Alert.Status.RESOLVED
        ).count()
        stats['resolved_rate'] = (resolved / total) * 100
    
    return stats
