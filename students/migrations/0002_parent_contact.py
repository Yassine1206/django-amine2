from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('students', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='student',
            name='parent_full_name',
            field=models.CharField(blank=True, max_length=160, verbose_name='Nom du parent / tuteur'),
        ),
        migrations.AddField(
            model_name='student',
            name='parent_phone',
            field=models.CharField(blank=True, max_length=32, verbose_name='Téléphone parent'),
        ),
        migrations.AddField(
            model_name='student',
            name='parent_email',
            field=models.EmailField(
                blank=True,
                help_text="Utilisé pour le lien d'accès au portail famille.",
                max_length=254,
                verbose_name='Email parent',
            ),
        ),
        migrations.AddField(
            model_name='student',
            name='parent_preferred_language',
            field=models.CharField(
                choices=[('fr', 'Français'), ('ar', 'العربية')],
                default='fr',
                max_length=2,
                verbose_name='Langue préférée',
            ),
        ),
    ]
