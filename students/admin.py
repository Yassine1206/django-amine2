from django.contrib import admin

from students.models import Student


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("internal_code", "last_name", "first_name", "class_name", "level")
    search_fields = ("internal_code", "last_name", "first_name")
