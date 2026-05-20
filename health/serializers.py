from rest_framework import serializers
from .models import Clinic, Diagnosis, HealthRecord, Reminder, Vaccination


class ClinicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Clinic
        fields = ('id', 'name', 'address', 'phone', 'website', 'created_at')
        read_only_fields = ('created_at',)


class HealthRecordSerializer(serializers.ModelSerializer):
    cat_name = serializers.CharField(source='cat.name', read_only=True)
    record_type_display = serializers.CharField(
        source='get_record_type_display', read_only=True
    )
    clinic_name = serializers.CharField(
        source='clinic.name', read_only=True, allow_null=True, default=None
    )
    created_by_username = serializers.CharField(
        source='created_by.username', read_only=True
    )

    class Meta:
        model = HealthRecord
        fields = (
            'id', 'cat', 'cat_name', 'record_type', 'record_type_display',
            'title', 'description', 'date', 'next_date',
            'clinic', 'clinic_name', 'doctor_name',
            'is_completed', 'created_by', 'created_by_username', 'created_at'
        )
        read_only_fields = ('created_by', 'created_at', 'is_completed')


class HealthRecordCreateSerializer(HealthRecordSerializer):
    def validate_cat(self, cat):
        request = self.context.get('request')
        if request and cat.owner != request.user:
            raise serializers.ValidationError(
                'Вы можете добавлять записи только для своих котиков.'
            )
        return cat

    def validate(self, data):
        date = data.get('date')
        next_date = data.get('next_date')
        if date and next_date and next_date <= date:
            raise serializers.ValidationError({
                'next_date': 'Дата следующей процедуры должна быть позже даты текущей.'
            })
        return data


class VaccinationSerializer(serializers.ModelSerializer):
    cat_name = serializers.CharField(source='cat.name', read_only=True)
    clinic_name = serializers.CharField(
        source='clinic.name', read_only=True, allow_null=True, default=None
    )
    created_by_username = serializers.CharField(
        source='created_by.username', read_only=True
    )
    is_expired = serializers.SerializerMethodField()

    class Meta:
        model = Vaccination
        fields = (
            'id', 'cat', 'cat_name',
            'vaccine_name', 'manufacturer', 'serial_number',
            'vaccination_date', 'valid_until',
            'clinic', 'clinic_name', 'doctor_name', 'notes',
            'is_expired',
            'created_by', 'created_by_username', 'created_at',
        )
        read_only_fields = ('created_by', 'created_at')

    def get_is_expired(self, obj):
        from datetime import date
        return obj.valid_until < date.today()

    def validate_cat(self, cat):
        request = self.context.get('request')
        if request and cat.owner != request.user:
            raise serializers.ValidationError(
                'Прививку можно добавить только своему коту.'
            )
        return cat

    def validate(self, data):
        vd = data.get('vaccination_date')
        vu = data.get('valid_until')
        if vd and vu and vu <= vd:
            raise serializers.ValidationError({
                'valid_until': 'Срок действия должен быть позже даты прививки.'
            })
        return data


class DiagnosisSerializer(serializers.ModelSerializer):
    cat_name = serializers.CharField(source='cat.name', read_only=True)
    clinic_name = serializers.CharField(
        source='clinic.name', read_only=True, allow_null=True, default=None
    )
    status_display = serializers.CharField(
        source='get_status_display', read_only=True
    )
    created_by_username = serializers.CharField(
        source='created_by.username', read_only=True
    )

    class Meta:
        model = Diagnosis
        fields = (
            'id', 'cat', 'cat_name', 'title', 'description',
            'diagnosed_at', 'status', 'status_display',
            'doctor_name', 'clinic', 'clinic_name',
            'created_by', 'created_by_username', 'created_at',
        )
        read_only_fields = ('created_by', 'created_at')

    def validate_cat(self, cat):
        request = self.context.get('request')
        if request and cat.owner != request.user:
            raise serializers.ValidationError(
                'Диагноз можно добавить только своему коту.'
            )
        return cat


class ReminderSerializer(serializers.ModelSerializer):
    cat_name = serializers.CharField(source='cat.name', read_only=True)
    created_by_username = serializers.CharField(
        source='created_by.username', read_only=True
    )

    class Meta:
        model = Reminder
        fields = (
            'id', 'cat', 'cat_name', 'record', 'vaccination',
            'remind_at', 'message', 'is_sent',
            'created_by', 'created_by_username', 'created_at',
        )
        read_only_fields = ('created_by', 'created_at', 'is_sent')

    def validate_cat(self, cat):
        request = self.context.get('request')
        if request and cat.owner != request.user:
            raise serializers.ValidationError(
                'Напоминание можно создать только для своего кота.'
            )
        return cat

    def validate(self, data):
        from datetime import date
        remind_at = data.get('remind_at')
        if remind_at and remind_at < date.today():
            raise serializers.ValidationError({
                'remind_at': 'Дата напоминания не может быть в прошлом.'
            })
        record = data.get('record')
        vaccination = data.get('vaccination')
        if record and vaccination:
            raise serializers.ValidationError(
                'Напоминание может быть связано либо с записью здоровья, либо с прививкой, но не с обеими сразу.'
            )
        return data
