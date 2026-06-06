from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import role_required, ROLE_ADMIN
from education.models import Alert, WeeklyEntry
from students.forms import StudentForm
from students.models import Student
from wellbeing.access import can_view_psych_dossier
from wellbeing.models import PsychDossier


@login_required
def student_list(request):
    students = Student.objects.all()
    return render(request, "students/list.html", {"students": students})


@login_required
def student_detail(request, pk):
    student = get_object_or_404(Student, pk=pk)
    entries = WeeklyEntry.objects.filter(student=student).order_by("-week_start")[:8]
    alerts = Alert.objects.filter(student=student).order_by("-created_at")[:5]
    dossier = PsychDossier.objects.filter(student=student).first()
    show_psych = dossier and can_view_psych_dossier(request.user)
    return render(
        request,
        "students/detail.html",
        {
            "student": student,
            "entries": entries,
            "alerts": alerts,
            "dossier": dossier if show_psych else None,
            "psych_blocked": bool(dossier and not show_psych),
            "hidden_dossier_id": dossier.pk if dossier and not show_psych else None,
        },
    )


@role_required(*ROLE_ADMIN)
def student_create(request):
    """Créer un nouvel élève (admin seulement)"""
    if request.method == 'POST':
        form = StudentForm(request.POST)
        if form.is_valid():
            student = form.save()
            messages.success(
                request,
                f"L'élève {student.first_name} {student.last_name} a été créé avec succès."
            )
            return redirect('students:detail', pk=student.pk)
    else:
        form = StudentForm()
    
    return render(request, 'students/create.html', {'form': form, 'title': 'Créer un élève'})


@role_required(*ROLE_ADMIN)
def student_edit(request, pk):
    """Modifier un élève existant (admin seulement)"""
    student = get_object_or_404(Student, pk=pk)
    
    if request.method == 'POST':
        form = StudentForm(request.POST, instance=student)
        if form.is_valid():
            updated_student = form.save()
            messages.success(
                request,
                f"L'élève {updated_student.first_name} {updated_student.last_name} a été modifié avec succès."
            )
            return redirect('students:detail', pk=updated_student.pk)
    else:
        form = StudentForm(instance=student)
    
    return render(request, 'students/edit.html', {
        'form': form,
        'student': student,
        'title': 'Modifier un élève'
    })


@role_required(*ROLE_ADMIN)
def student_delete(request, pk):
    """Supprimer un élève (admin seulement)"""
    student = get_object_or_404(Student, pk=pk)
    
    if request.method == 'POST':
        student_name = f"{student.first_name} {student.last_name}"
        student.delete()
        messages.success(
            request,
            f"L'élève {student_name} a été supprimé avec succès."
        )
        return redirect('students:list')
    
    return render(request, 'students/delete.html', {
        'student': student,
        'title': 'Supprimer un élève'
    })
