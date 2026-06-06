from django.apps import AppConfig


class EducationConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "education"
    verbose_name = "Décrochage scolaire"
    
    def ready(self):
        """Import des signaux lors du démarrage de l'application"""
        import education.signals  # noqa
