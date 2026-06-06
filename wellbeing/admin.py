from django.contrib import admin

from wellbeing.models import CaseTimelineEvent, FollowUpSession, PsychDossier


class SessionInline(admin.TabularInline):
    model = FollowUpSession
    extra = 0


@admin.register(PsychDossier)
class PsychDossierAdmin(admin.ModelAdmin):
    list_display = ("student", "status", "opened_by", "created_at")
    inlines = [SessionInline]


@admin.register(CaseTimelineEvent)
class TimelineAdmin(admin.ModelAdmin):
    list_display = ("dossier", "action", "actor", "created_at")
