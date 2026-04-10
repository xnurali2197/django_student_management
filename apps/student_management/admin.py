from django.contrib import admin

from .models import Student
@admin.register(Student)
class StudentManager(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'current_academic_level', 'gender', 'enrollment_status', 'created_at')
    list_filter = ('current_academic_level', 'gender', 'enrollment_status')
    search_fields = ('first_name', 'last_name', 'phone_number')
    ordering = ('-created_at',)



