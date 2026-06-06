from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import role_required
from accounts.models import Role
from education.csv_import import import_weekly_csv
from education.forms import CSVUploadForm, InterventionForm, RiskThresholdForm, WeeklyEntryForm, TeacherRequestForm
from education.models import Alert, RiskThreshold, WeeklyEntry, TeacherRequest
from education.services import plan_intervention, resolve_alert, validate_alert
from education.services import process_weekly_entry
from recommendations.models import InterventionRecommendation


@login_required
@role_required(Role.OPERATOR, Role.SUPERVISOR, Role.ADMIN)
def weekly_entry_create(request):
    if request.user.role != Role.OPERATOR:
        messages.error(request, "Seuls les enseignants peuvent saisir les données hebdomadaires.")
        return redirect("dashboard")

    form = WeeklyEntryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        entry = form.save(commit=False)
        entry.recorded_by = request.user
        entry.save()
        process_weekly_entry(entry)
        messages.success(
            request,
            f"Saisie enregistrée. Score de risque : {entry.risk_score}/100 ({entry.risk_level}).",
        )
        return redirect("students:detail", pk=entry.student_id)

    return render(request, "education/weekly_form.html", {"form": form})


@login_required
@role_required(Role.OPERATOR)
def csv_upload(request):
    form = CSVUploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        ok, msg, _ = import_weekly_csv(form.cleaned_data["file"], request.user)
        if ok:
            messages.success(request, msg)
        else:
            messages.error(request, msg)
        return redirect("education:csv_upload")
    return render(request, "education/csv_upload.html", {"form": form})


@login_required
@role_required(Role.SUPERVISOR, Role.ADMIN)
def alert_list(request):
    alerts = Alert.objects.select_related("student", "weekly_entry").order_by(
        "-created_at"
    )
    return render(request, "education/alert_list.html", {"alerts": alerts})


@login_required
@role_required(Role.SUPERVISOR, Role.ADMIN)
def alert_detail(request, pk):
    alert = get_object_or_404(
        Alert.objects.select_related("student", "weekly_entry"), pk=pk
    )
    recommendation = InterventionRecommendation.objects.filter(alert=alert).first()
    intervention_form = InterventionForm(request.POST or None)
    
    # Déterminer les permissions selon le rôle
    is_counselor = request.user.role == Role.SUPERVISOR
    is_admin = request.user.role == Role.ADMIN

    if request.method == "POST":
        action = request.POST.get("action")
        
        # VALIDATION - Seulement le conseiller
        if action == "validate" and is_counselor:
            validate_alert(alert, request.user)
            messages.success(request, "Alerte validée par le conseiller.")
        
        # RÉSOLUTION - Seulement la direction
        elif action == "resolve" and is_admin:
            resolve_alert(alert, request.user)
            messages.success(request, "Alerte résolue par la direction.")
        
        # PLANIFIER INTERVENTION - Seulement le conseiller
        elif action == "intervention" and is_counselor and intervention_form.is_valid():
            plan_intervention(
                alert,
                intervention_form.cleaned_data["intervention_type"],
                intervention_form.cleaned_data["planned_date"],
                intervention_form.cleaned_data["notes"],
                request.user,
            )
            messages.success(request, "Intervention planifiée.")
        
        # OUVRIR DOSSIER PSYCHO - Seulement le conseiller
        elif action == "open_psych" and is_counselor and alert.suggests_psych_dossier:
            return redirect("wellbeing:create_dossier", student_id=alert.student_id)
        
        else:
            messages.error(request, "Action non autorisée pour votre rôle.")
        
        return redirect("education:alert_detail", pk=pk)

    return render(
        request,
        "education/alert_detail.html",
        {
            "alert": alert,
            "intervention_form": intervention_form,
            "recommendation": recommendation,
            "interventions": alert.interventions.all(),
            "is_counselor": is_counselor,
            "is_admin": is_admin,
        },
    )


@login_required
@role_required(Role.ADMIN)
def risk_config(request):
    threshold = RiskThreshold.get_active()
    form = RiskThresholdForm(request.POST or None, instance=threshold)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Seuils de risque mis à jour.")
        return redirect("education:risk_config")
    return render(request, "education/risk_config.html", {"form": form})


@login_required
@role_required(Role.ADMIN)
def export_report(request):
    import csv

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="rapport_alertes.csv"'
    writer = csv.writer(response)
    writer.writerow(
        [
            "id",
            "eleve_code",
            "niveau",
            "score",
            "statut",
            "cree_le",
            "resolu_le",
        ]
    )
    for a in Alert.objects.select_related("student").order_by("-created_at"):
        writer.writerow(
            [
                a.pk,
                a.student.internal_code,
                a.level,
                a.risk_score,
                a.status,
                a.created_at.isoformat(),
                a.resolved_at.isoformat() if a.resolved_at else "",
            ]
        )
    return response


# === NOUVELLES VUES POUR LES DEMANDES ENSEIGNANT ===

@login_required
@role_required(Role.OPERATOR)
def teacher_request_create(request):
    """Enseignant crée une demande d'aide pour un élève"""
    form = TeacherRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        teacher_request = form.save(commit=False)
        teacher_request.teacher = request.user
        teacher_request.save()
        messages.success(
            request,
            f"Demande envoyée au conseiller pour {teacher_request.student}."
        )
        return redirect("education:teacher_request_list")
    
    return render(request, "education/teacher_request_create.html", {"form": form})


@login_required
@role_required(Role.OPERATOR)
def teacher_request_list(request):
    """Liste des demandes créées par l'enseignant"""
    requests = TeacherRequest.objects.filter(
        teacher=request.user
    ).select_related("student", "assigned_to").order_by("-created_at")
    
    return render(request, "education/teacher_request_list.html", {"requests": requests})


@login_required
@role_required(Role.SUPERVISOR, Role.ADMIN)
def counselor_request_list(request):
    """Liste des demandes reçues par les conseillers"""
    requests = TeacherRequest.objects.select_related(
        "student", "teacher", "assigned_to"
    ).order_by("-created_at")
    
    pending = requests.filter(status=TeacherRequest.Status.PENDING)
    in_progress = requests.filter(status=TeacherRequest.Status.IN_PROGRESS)
    resolved = requests.filter(status=TeacherRequest.Status.RESOLVED)
    
    return render(request, "education/counselor_request_list.html", {
        "pending": pending,
        "in_progress": in_progress,
        "resolved": resolved,
    })


@login_required
def teacher_request_detail(request, pk):
    """Détail d'une demande (enseignant ou conseiller)"""
    teacher_request = get_object_or_404(
        TeacherRequest.objects.select_related("student", "teacher", "assigned_to"),
        pk=pk
    )
    
    # Vérifier les permissions
    is_teacher = request.user == teacher_request.teacher
    is_counselor = request.user.role in [Role.SUPERVISOR, Role.ADMIN]
    
    if not (is_teacher or is_counselor):
        messages.error(request, "Accès non autorisé.")
        return redirect("dashboard")
    
    # Traitement des actions du conseiller
    if request.method == "POST" and is_counselor:
        action = request.POST.get("action")
        
        if action == "take":
            teacher_request.assigned_to = request.user
            teacher_request.status = TeacherRequest.Status.IN_PROGRESS
            teacher_request.save()
            messages.success(request, "Demande prise en charge.")
        
        elif action == "respond":
            response = request.POST.get("response", "").strip()
            if response:
                teacher_request.response = response
                teacher_request.save()
                messages.success(request, "Réponse enregistrée.")
        
        elif action == "resolve":
            teacher_request.status = TeacherRequest.Status.RESOLVED
            teacher_request.resolved_at = timezone.now()
            teacher_request.save()
            messages.success(request, "Demande résolue.")
        
        return redirect("education:teacher_request_detail", pk=pk)
    
    return render(request, "education/teacher_request_detail.html", {
        "request_obj": teacher_request,
        "is_teacher": is_teacher,
        "is_counselor": is_counselor,
    })
