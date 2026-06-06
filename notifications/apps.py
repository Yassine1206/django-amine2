from django.apps import AppConfig


class NotificationsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "notifications"
    verbose_name = "Notifications"

    def ready(self):
        # Wire signal handlers (alert_created, session_missed, etc.)
        from notifications import signals  # noqa: F401
