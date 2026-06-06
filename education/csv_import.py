import csv
import io
from datetime import datetime

from audit.models import AuditLog, log_event
from education.models import WeeklyEntry
from education.services import process_weekly_entry
from students.models import Student

REQUIRED_COLUMNS = {
    "internal_code",
    "week_start",
    "absences",
    "control_grade",
    "previous_grade",
    "behavioral_incident",
}


def parse_bool(value):
    if isinstance(value, bool):
        return value
    v = str(value).strip().lower()
    return v in ("1", "true", "oui", "yes", "o")


def import_weekly_csv(file_obj, user):
    """
    Import CSV hebdomadaire. Rejette les fichiers malformés avec message clair + log.
    """
    try:
        content = file_obj.read()
        if isinstance(content, bytes):
            content = content.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        msg = "Encodage du fichier invalide. Utilisez UTF-8."
        log_event(
            AuditLog.EventType.CSV_IMPORT_FAILED,
            msg,
            user=user,
            error=str(e),
        )
        return False, msg, []

    # Détecter le délimiteur (virgule ou point-virgule)
    first_line = content.split('\n')[0] if content else ''
    delimiter = ';' if ';' in first_line and ',' not in first_line else ','
    
    reader = csv.DictReader(io.StringIO(content), delimiter=delimiter)
    if not reader.fieldnames:
        msg = "Fichier CSV vide ou sans en-têtes."
        log_event(AuditLog.EventType.CSV_IMPORT_FAILED, msg, user=user)
        return False, msg, []

    # Normaliser les noms de colonnes (enlever espaces et mettre en minuscules)
    headers = {h.strip().lower() for h in reader.fieldnames if h and h.strip()}
    
    # DEBUG: Afficher les colonnes trouvées
    print(f"DEBUG - Colonnes brutes du CSV: {reader.fieldnames}")
    print(f"DEBUG - Colonnes normalisées: {headers}")
    print(f"DEBUG - Colonnes requises: {REQUIRED_COLUMNS}")
    
    missing = REQUIRED_COLUMNS - headers
    if missing:
        msg = (
            f"Colonnes manquantes : {', '.join(sorted(missing))}. "
            f"Colonnes requises : {', '.join(sorted(REQUIRED_COLUMNS))}. "
            f"Colonnes trouvées : {', '.join(sorted(headers)) if headers else 'AUCUNE'}."
        )
        log_event(
            AuditLog.EventType.CSV_IMPORT_FAILED,
            msg,
            user=user,
            found_columns=list(headers),
            missing_columns=list(missing),
        )
        return False, msg, []

    created = []
    errors = []

    for row_num, row in enumerate(reader, start=2):
        # Normaliser les clés du row pour éviter les problèmes de casse/espaces
        row_normalized = {k.strip().lower(): v for k, v in row.items() if k}
        code = row_normalized.get("internal_code", "").strip()
        if not code:
            errors.append(f"Ligne {row_num} : internal_code vide.")
            continue
        try:
            student = Student.objects.get(internal_code=code)
        except Student.DoesNotExist:
            errors.append(f"Ligne {row_num} : élève '{code}' introuvable.")
            continue

        try:
            week_start_str = row_normalized["week_start"].strip()
            # Essayer plusieurs formats de date
            for date_format in ["%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"]:
                try:
                    week_start = datetime.strptime(week_start_str, date_format).date()
                    break
                except ValueError:
                    continue
            else:
                raise ValueError("Format de date non reconnu")
        except (ValueError, KeyError):
            errors.append(
                f"Ligne {row_num} : week_start invalide (formats acceptés : DD/MM/YYYY, YYYY-MM-DD)."
            )
            continue

        from decimal import Decimal

        def _dec(val):
            if val is None or str(val).strip() == "":
                return None
            return Decimal(str(val).strip().replace(",", "."))

        entry, was_created = WeeklyEntry.objects.update_or_create(
            student=student,
            week_start=week_start,
            defaults={
                "absences": int(row_normalized.get("absences") or 0),
                "control_grade": _dec(row_normalized.get("control_grade")),
                "previous_grade": _dec(row_normalized.get("previous_grade")),
                "behavioral_incident": parse_bool(
                    row_normalized.get("behavioral_incident", "false")
                ),
                "observation": row_normalized.get("observation", ""),
                "recorded_by": user,
            },
        )
        process_weekly_entry(entry)
        created.append(entry)

    if errors and not created:
        msg = "Import échoué : " + " | ".join(errors[:5])
        log_event(
            AuditLog.EventType.CSV_IMPORT_FAILED,
            msg,
            user=user,
            errors=errors,
        )
        return False, msg, []

    if errors:
        msg = f"{len(created)} ligne(s) importée(s). Avertissements : " + " | ".join(
            errors[:3]
        )
    else:
        msg = f"{len(created)} saisie(s) importée(s) avec succès."

    return True, msg, created
