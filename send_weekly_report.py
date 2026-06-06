#!/usr/bin/env python
"""
Script pour envoyer manuellement le rapport hebdomadaire
"""
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "concept_central.settings")
django.setup()

from education.reports import send_weekly_report, generate_weekly_statistics

print("=" * 80)
print("📊 ENVOI DU RAPPORT HEBDOMADAIRE")
print("=" * 80)
print()

# Afficher les statistiques
stats = generate_weekly_statistics()

print(f"📅 Période : {stats['period_start']} → {stats['period_end']}")
print()
print(f"📊 Statistiques de la semaine :")
print(f"   - Alertes créées : {stats['total_alerts']} (dont {stats['critical_alerts']} critiques)")
print(f"   - Alertes résolues : {stats['resolved_alerts']}")
print(f"   - Interventions planifiées : {stats['planned_interventions']}")
print(f"   - Entrées à risque : {stats['high_risk_entries']}/{stats['weekly_entries']}")
print()

# Envoyer le rapport
print("📧 Envoi du rapport par email...")
success = send_weekly_report()

if success:
    print()
    print("=" * 80)
    print("✅ RAPPORT ENVOYÉ AVEC SUCCÈS")
    print("=" * 80)
else:
    print()
    print("=" * 80)
    print("❌ ÉCHEC DE L'ENVOI")
    print("=" * 80)
