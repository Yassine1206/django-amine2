# 🤖 Guide d'Automatisation des Emails

## 📧 Rapport Hebdomadaire Automatique

### Option 1 : Envoi Manuel (Simple)
```bash
python send_weekly_report.py
```

### Option 2 : Planificateur Windows (Automatique)

#### Étape 1 : Créer un fichier batch
Créez `send_weekly_report.bat` :
```batch
@echo off
cd /d C:\Users\USER\Desktop\projet
python send_weekly_report.py
```

#### Étape 2 : Configurer le Planificateur Windows
1. Ouvrir **Planificateur de tâches** (chercher "Task Scheduler")
2. Cliquer **"Créer une tâche..."**
3. **Onglet Général** :
   - Nom : `Rapport Hebdomadaire EduWell`
   - Exécuter même si l'utilisateur n'est pas connecté : ☑

4. **Onglet Déclencheurs** → Nouveau :
   - Début : Une fois
   - Date : Lundi prochain
   - Répéter : Chaque semaine, le lundi
   - Heure : 08:00
   - ☑ Activé

5. **Onglet Actions** → Nouveau :
   - Action : Démarrer un programme
   - Programme : `C:\Users\USER\Desktop\projet\send_weekly_report.bat`

6. **Onglet Conditions** :
   - ☐ Démarrer uniquement si sur secteur (décocher)

7. Cliquer **OK**

---

## 🔍 Détection Proactive Hebdomadaire

Pour automatiser la détection proactive des élèves à risque :

### Créer `send_proactive_analysis.bat` :
```batch
@echo off
cd /d C:\Users\USER\Desktop\projet
python -c "import os, django; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'concept_central.settings'); django.setup(); from education.analytics import detect_at_risk_students; detect_at_risk_students()"
```

### Planifier :
- Répéter : Chaque semaine, le vendredi
- Heure : 16:00

---

## ⚠️ Rappels d'Alertes Non Résolues

Pour envoyer des rappels pour les alertes en attente depuis > 7 jours :

### Créer `send_alert_reminders.bat` :
```batch
@echo off
cd /d C:\Users\USER\Desktop\projet
python -c "import os, django; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'concept_central.settings'); django.setup(); from education.notifications import send_unresolved_alert_reminder; send_unresolved_alert_reminder()"
```

### Planifier :
- Répéter : Chaque jour
- Heure : 09:00

---

## 📊 Calendrier Recommandé

| Jour | Heure | Action | But |
|------|-------|--------|-----|
| **Lundi** | 08:00 | Rapport hebdomadaire | Bilan de la semaine écoulée |
| **Vendredi** | 16:00 | Détection proactive | Anticiper les problèmes |
| **Tous les jours** | 09:00 | Rappels alertes | Suivre les alertes non résolues |

---

## ✅ Vérification

Pour tester manuellement :
```bash
# Rapport hebdo
python send_weekly_report.py

# Détection proactive
python -c "import os, django; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'concept_central.settings'); django.setup(); from education.analytics import detect_at_risk_students; detect_at_risk_students()"
```

---

## 🔧 Configuration Email

Assurez-vous que `.env` contient :
```
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=aminehasnaoui28@gmail.com
EMAIL_HOST_PASSWORD=qitr cnfi gzid hfym
```

---

## ❓ Dépannage

### Le mail ne s'envoie pas
1. Vérifier les identifiants dans `.env`
2. Vérifier que le serveur Django tourne (pas nécessaire)
3. Vérifier les logs : `python send_weekly_report.py`

### La tâche planifiée ne s'exécute pas
1. Vérifier l'historique dans le Planificateur de tâches
2. Tester le .bat manuellement
3. Vérifier les chemins absolus dans le .bat
