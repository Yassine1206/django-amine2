from django.contrib import admin

from education.models import Alert, Intervention, RiskThreshold, WeeklyEntry


@admin.register(RiskThreshold)
class RiskThresholdAdmin(admin.ModelAdmin):
    list_display = ("name", "max_absences", "critical_score", "is_active")


@admin.register(WeeklyEntry)
class WeeklyEntryAdmin(admin.ModelAdmin):
    list_display = ("student", "week_start", "absences", "risk_score", "risk_level")
    list_filter = ("risk_level",)


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ("student", "level", "risk_score", "status", "created_at")
    list_filter = ("status", "level")


@admin.register(Intervention)
class InterventionAdmin(admin.ModelAdmin):
    list_display = ("alert", "intervention_type", "planned_date", "completed")
