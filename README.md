# Concept Central

Plateforme Django qui relie la **détection précoce du décrochage scolaire** et le **suivi de la santé mentale** des élèves tunisiens (10–18 ans), entre l'école, le conseiller psychologique et la famille.

## Rôles

| Rôle | Compte démo | Accès |
|------|-------------|--------|
| Opérateur (Enseignant) | `enseignant` | Saisies hebdo, import CSV |
| Superviseur (Conseiller) | `conseiller` | Alertes, interventions, dossiers psych. |
| Admin (Direction) | `direction` | Seuils, tableaux de bord, export CSV |

Mot de passe démo : `demo1234`

## Installation

```bash
cd C:\Users\USER\Desktop\projet
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Ouvrir http://127.0.0.1:8000/

## Scénarios couverts

### 1 — Alerte scolaire précoce

1. Connexion **enseignant** → **Saisie hebdo** ou **Import CSV**
2. Le moteur de règles calcule le score (absences > 3, baisse ~30 % des notes, incident → risque élevé)
3. Alerte générée pour le **conseiller**
4. Validation, intervention planifiée, résolution horodatée
5. **Failure injection CSV** : importer `samples/weekly_invalid.csv` → message d'erreur + entrée journal `csv_import_failed`

### 2 — Suivi psychologique

1. **conseiller** → alerte avec pont psych. → **Ouvrir un dossier**
2. Planifier des séances (stress, anxiété, isolement 0–10)
3. `python manage.py check_missed_sessions` pour séances passées non réalisées → rappel dans la timeline
4. **Failure injection rôle** : **enseignant** clique le lien dossier sur la fiche élève → 403 + log `access_denied`

### Pont éducation ↔ santé mentale

Si le score ≥ seuil critique (configurable par l'admin), l'alerte propose l'ouverture d'un dossier psychologique.

### LLM (niveau 2)

Après chaque alerte, une recommandation est générée à partir d'un **profil anonymisé** (`ELEVE-TN-2024-001`, jamais le nom réel).

- Définir `ANTHROPIC_API_KEY` dans `.env` pour Claude
- Sinon mode **fallback** local
- Affichage systématique : **« Aide à la décision — validation humaine obligatoire »**

## Structure

- `accounts` — rôles utilisateurs
- `students` — élèves et anonymisation LLM
- `education` — saisies, moteur de risque, alertes, CSV
- `wellbeing` — dossiers, séances, timeline
- `audit` — journaux (CSV, accès refusé, etc.)
- `recommendations` — suggestions LLM

## Tests manuels rapides

| Action | Résultat attendu |
|--------|------------------|
| Import `samples/weekly_valid.csv` | Succès, alerte possible |
| Import `samples/weekly_invalid.csv` | Erreur colonnes manquantes + log |
| Enseignant → lien dossier psych. | 403 + audit |
| Admin → **Seuils** | Modifier `critical_score`, etc. |
| Admin → **Export** | CSV des alertes |
