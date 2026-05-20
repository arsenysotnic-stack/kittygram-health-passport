from django.contrib import admin
from .models import Clinic, Diagnosis, HealthRecord, Reminder, Vaccination


@admin.register(Clinic)
class ClinicAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'phone', 'created_at')
    search_fields = ('name', 'address')
    ordering = ('name',)


@admin.register(HealthRecord)
class HealthRecordAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'cat', 'record_type', 'title', 'date',
        'next_date', 'is_completed', 'created_by'
    )
    list_filter = ('record_type', 'is_completed', 'date')
    search_fields = ('title', 'description', 'cat__name', 'doctor_name')
    raw_id_fields = ('cat', 'clinic', 'created_by')


@admin.register(Vaccination)
class VaccinationAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'cat', 'vaccine_name', 'vaccination_date',
        'valid_until', 'clinic', 'created_by',
    )
    list_filter = ('vaccine_name', 'vaccination_date')
    search_fields = ('vaccine_name', 'manufacturer', 'serial_number', 'cat__name')
    raw_id_fields = ('cat', 'clinic', 'created_by')


@admin.register(Diagnosis)
class DiagnosisAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'cat', 'title', 'status', 'diagnosed_at',
        'doctor_name', 'created_by',
    )
    list_filter = ('status', 'diagnosed_at')
    search_fields = ('title', 'description', 'cat__name', 'doctor_name')
    raw_id_fields = ('cat', 'clinic', 'created_by')


@admin.register(Reminder)
class ReminderAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'cat', 'remind_at', 'message', 'is_sent', 'created_by',
    )
    list_filter = ('is_sent', 'remind_at')
    search_fields = ('message', 'cat__name')
    raw_id_fields = ('cat', 'record', 'vaccination', 'created_by')
