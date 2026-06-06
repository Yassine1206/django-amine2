from django import forms

from education.models import Intervention, RiskThreshold, WeeklyEntry, TeacherRequest
from students.models import Student


class WeeklyEntryForm(forms.ModelForm):
    class Meta:
        model = WeeklyEntry
        fields = [
            "student",
            "week_start",
            "absences",
            "control_grade",
            "previous_grade",
            "behavioral_incident",
            "observation",
        ]
        widgets = {
            "week_start": forms.DateInput(attrs={"type": "date", "class": "form-input"}),
            "observation": forms.Textarea(attrs={"rows": 3, "class": "form-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name != "behavioral_incident":
                field.widget.attrs.setdefault("class", "form-input")


class CSVUploadForm(forms.Form):
    file = forms.FileField(
        label="Fichier CSV",
        help_text=(
            "Colonnes requises : internal_code, week_start, absences, "
            "control_grade, previous_grade, behavioral_incident"
        ),
    )


class InterventionForm(forms.ModelForm):
    class Meta:
        model = Intervention
        fields = ["intervention_type", "planned_date", "notes"]
        widgets = {
            "planned_date": forms.DateInput(attrs={"type": "date", "class": "form-input"}),
            "notes": forms.Textarea(attrs={"rows": 3, "class": "form-input"}),
        }


class RiskThresholdForm(forms.ModelForm):
    class Meta:
        model = RiskThreshold
        fields = [
            "name",
            "max_absences",
            "grade_drop_percent",
            "critical_grade_threshold",
            "high_risk_score",
            "critical_score",
            "is_active",
        ]
        widgets = {
            "critical_grade_threshold": forms.NumberInput(
                attrs={"min": "0", "max": "20", "step": "0.5", "class": "form-input"}
            )
        }


class TeacherRequestForm(forms.ModelForm):
    class Meta:
        model = TeacherRequest
        fields = ["student", "priority", "subject", "description"]
        widgets = {
            "student": forms.Select(attrs={"class": "form-input"}),
            "priority": forms.Select(attrs={"class": "form-input"}),
            "subject": forms.TextInput(attrs={"class": "form-input", "placeholder": "Ex: Comportement inquiétant"}),
            "description": forms.Textarea(attrs={"class": "form-input", "rows": 5, "placeholder": "Décrivez la situation et votre demande d'aide..."}),
        }
        labels = {
            "student": "Élève concerné",
            "priority": "Priorité",
            "subject": "Objet de la demande",
            "description": "Description détaillée",
        }