"""
Détection proactive des risques et analyse de tendances
"""
from datetime import datetime, timedelta
from django.core.mail import EmailMessage
from django.db.models import Avg
from typing import List, Tuple

from education.models import WeeklyEntry, Alert
from students.models import Student
from education.notifications import get_counselor_emails
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings


def analyze_student_trend(student: Student, weeks: int = 4) -> dict:
    """
    Analyse la tendance d'un élève sur les N dernières semaines
    
    Retourne:
    - trend: 'declining', 'stable', 'improving'
    - risk_level: 'low', 'medium', 'high'
    - indicators: liste des indicateurs de risque
    """
    entries = WeeklyEntry.objects.filter(
        student=student
    ).order_by('-week_start')[:weeks]
    
    if len(entries) < 2:
        return {'trend': 'insufficient_data', 'risk_level': 'unknown', 'indicators': []}
    
    indicators = []
    risk_scores = [entry.risk_score for entry in entries]
    
    # Analyse de la tendance du score de risque
    if len(risk_scores) >= 3:
        recent_avg = sum(risk_scores[:2]) / 2
        older_avg = sum(risk_scores[2:]) / len(risk_scores[2:])
        
        if recent_avg > older_avg + 15:
            trend = 'declining'
            indicators.append(f"Score de risque en hausse (+{recent_avg - older_avg:.0f} points)")
        elif recent_avg < older_avg - 15:
            trend = 'improving'
        else:
            trend = 'stable'
    else:
        trend = 'stable'
    
    # Analyse des absences
    absences = [entry.absences for entry in entries]
    if len(absences) >= 2:
        if absences[0] > absences[1] + 2:
            indicators.append(f"Absences en augmentation ({absences[0]} cette semaine)")
    
    # Analyse des notes
    grades = [(entry.control_grade, entry.previous_grade) for entry in entries 
              if entry.control_grade and entry.previous_grade]
    
    if len(grades) >= 2:
        recent_grade = float(grades[0][0])
        older_grade = float(grades[1][0])
        
        if recent_grade < older_grade - 3:
            indicators.append(f"Baisse notable des notes ({recent_grade:.1f} vs {older_grade:.1f})")
    
    # Incidents comportementaux répétés
    incidents = [entry.behavioral_incident for entry in entries]
    if sum(incidents) >= 2:
        indicators.append(f"Incidents comportementaux répétés ({sum(incidents)} sur {len(incidents)} semaines)")
    
    # Déterminer le niveau de risque global
    current_score = risk_scores[0]
    if current_score >= 70 or (current_score >= 50 and trend == 'declining'):
        risk_level = 'high'
    elif current_score >= 40 or (current_score >= 30 and trend == 'declining'):
        risk_level = 'medium'
    else:
        risk_level = 'low'
    
    return {
        'trend': trend,
        'risk_level': risk_level,
        'indicators': indicators,
        'current_score': current_score,
        'score_evolution': risk_scores,
    }


def detect_at_risk_students() -> List[Tuple[Student, dict]]:
    """
    Détecte les élèves à risque avec tendance négative
    même s'ils n'ont pas encore d'alerte
    """
    at_risk_students = []
    
    # Récupérer tous les élèves avec au moins 3 entrées récentes
    students_with_data = Student.objects.filter(
        weekly_entries__isnull=False
    ).distinct()
    
    for student in students_with_data:
        # Analyser la tendance
        analysis = analyze_student_trend(student, weeks=4)
        
        # Critères pour pré-alerte :
        # 1. Tendance déclinante
        # 2. Score actuel >= 35 (proche du seuil)
        # 3. Pas d'alerte active récente
        if (analysis['trend'] == 'declining' and 
            analysis['current_score'] >= 35 and
            analysis['current_score'] < 50):
            
            # Vérifier qu'il n'y a pas d'alerte récente (< 14 jours)
            recent_alerts = Alert.objects.filter(
                student=student,
                created_at__gte=datetime.now() - timedelta(days=14)
            )
            
            if not recent_alerts.exists():
                at_risk_students.append((student, analysis))
    
    return at_risk_students


def send_proactive_alert_notification(at_risk_students: List[Tuple[Student, dict]]):
    """
    Envoie une notification préventive aux conseillers
    pour les élèves à risque détectés de manière proactive
    """
    if not at_risk_students:
        print("✅ Aucun élève à risque proactif détecté")
        return False
    
    counselor_emails = get_counselor_emails()
    
    if not counselor_emails:
        print("⚠️  Aucun email de conseiller configuré")
        return False
    
    subject = f"🔍 Détection Proactive : {len(at_risk_students)} élève(s) à surveiller"
    
    context = {
        'at_risk_students': at_risk_students,
        'site_url': settings.SITE_URL,
    }
    
    html_message = render_to_string('emails/proactive_alert.html', context)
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
        
        print(f"✅ Notification proactive envoyée pour {len(at_risk_students)} élève(s)")
        return True
    except Exception as e:
        print(f"❌ Erreur lors de l'envoi de la notification proactive : {e}")
        return False


def run_proactive_detection():
    """
    Lance la détection proactive (à exécuter quotidiennement)
    """
    print("🔍 Lancement de la détection proactive des risques...")
    
    at_risk_students = detect_at_risk_students()
    
    if at_risk_students:
        print(f"⚠️  {len(at_risk_students)} élève(s) à risque détecté(s) :")
        for student, analysis in at_risk_students:
            print(f"   - {student.first_name} {student.last_name} : Score {analysis['current_score']}/100, Tendance: {analysis['trend']}")
            for indicator in analysis['indicators']:
                print(f"     • {indicator}")
        
        # Envoyer notification
        send_proactive_alert_notification(at_risk_students)
    else:
        print("✅ Aucun élève à risque proactif détecté")
    
    return at_risk_students


def generate_risk_prediction_report(student: Student) -> dict:
    """
    Génère un rapport de prédiction de risque pour un élève
    """
    analysis = analyze_student_trend(student, weeks=8)
    
    # Prédiction simple basée sur la tendance
    current_score = analysis['current_score']
    
    if analysis['trend'] == 'declining':
        predicted_score_2weeks = min(100, current_score + 15)
        predicted_score_4weeks = min(100, current_score + 25)
    elif analysis['trend'] == 'improving':
        predicted_score_2weeks = max(0, current_score - 10)
        predicted_score_4weeks = max(0, current_score - 20)
    else:
        predicted_score_2weeks = current_score
        predicted_score_4weeks = current_score
    
    return {
        'current': current_score,
        'trend': analysis['trend'],
        'predicted_2_weeks': predicted_score_2weeks,
        'predicted_4_weeks': predicted_score_4weeks,
        'indicators': analysis['indicators'],
        'recommendation': generate_recommendation(analysis)
    }


def generate_recommendation(analysis: dict) -> str:
    """
    Génère une recommandation basée sur l'analyse
    """
    if analysis['risk_level'] == 'high' and analysis['trend'] == 'declining':
        return "Intervention immédiate recommandée. Contact avec la famille et mise en place d'un suivi rapproché."
    elif analysis['risk_level'] == 'high':
        return "Surveillance renforcée nécessaire. Planifier un entretien dans les 7 jours."
    elif analysis['risk_level'] == 'medium' and analysis['trend'] == 'declining':
        return "Attention requise. Surveiller l'évolution et planifier un entretien préventif."
    elif analysis['risk_level'] == 'medium':
        return "Surveillance régulière. Maintenir le contact avec l'élève."
    else:
        return "Situation stable. Continuer le suivi habituel."
