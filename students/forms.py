from datetime import date

from django import forms

from students.models import Student


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ['internal_code', 'first_name', 'last_name', 'birth_year', 'level', 'class_name']
        widgets = {
            'internal_code': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Ex: TN-2024-001'}),
            'first_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Prénom'}),
            'last_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Nom de famille'}),
            'birth_year': forms.NumberInput(attrs={'class': 'form-input', 'min': 2006, 'max': 2014}),
            'level': forms.Select(attrs={'class': 'form-input'}),
            'class_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Ex: 7ème A'}),
        }
        labels = {
            'internal_code': 'Code interne',
            'first_name': 'Prénom',
            'last_name': 'Nom',
            'birth_year': 'Année de naissance',
            'level': 'Niveau',
            'class_name': 'Classe',
        }

    def clean_internal_code(self):
        """Valider l'unicité du code interne"""
        code = self.cleaned_data.get('internal_code', '').strip()
        
        if not code:
            raise forms.ValidationError("Le code interne est requis.")
        
        # Vérifier l'unicité (exclure l'instance actuelle en mode édition)
        queryset = Student.objects.filter(internal_code=code)
        if self.instance and self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        
        if queryset.exists():
            raise forms.ValidationError(
                f"Le code interne '{code}' est déjà utilisé par un autre élève."
            )
        
        return code

    def clean_birth_year(self):
        """Valider que l'âge est entre 10 et 18 ans"""
        birth_year = self.cleaned_data.get('birth_year')
        
        if birth_year is None:
            raise forms.ValidationError("L'année de naissance est requise.")
        
        current_year = date.today().year
        age = current_year - birth_year
        
        if age < 10 or age > 18:
            raise forms.ValidationError(
                f"L'année de naissance {birth_year} correspond à un âge de {age} ans. "
                "L'âge doit être entre 10 et 18 ans."
            )
        
        return birth_year
