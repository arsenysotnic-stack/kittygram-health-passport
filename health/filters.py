import django_filters
from .models import Diagnosis, HealthRecord, Reminder, Vaccination


class HealthRecordFilter(django_filters.FilterSet):
    date_from = django_filters.DateFilter(field_name='date', lookup_expr='gte')
    date_to = django_filters.DateFilter(field_name='date', lookup_expr='lte')

    class Meta:
        model = HealthRecord
        fields = ['record_type', 'cat', 'is_completed']


class VaccinationFilter(django_filters.FilterSet):
    valid_until_from = django_filters.DateFilter(
        field_name='valid_until', lookup_expr='gte'
    )
    valid_until_to = django_filters.DateFilter(
        field_name='valid_until', lookup_expr='lte'
    )

    class Meta:
        model = Vaccination
        fields = ['cat', 'vaccine_name', 'clinic']


class DiagnosisFilter(django_filters.FilterSet):
    diagnosed_from = django_filters.DateFilter(
        field_name='diagnosed_at', lookup_expr='gte'
    )
    diagnosed_to = django_filters.DateFilter(
        field_name='diagnosed_at', lookup_expr='lte'
    )

    class Meta:
        model = Diagnosis
        fields = ['cat', 'status', 'clinic']


class ReminderFilter(django_filters.FilterSet):
    remind_from = django_filters.DateFilter(
        field_name='remind_at', lookup_expr='gte'
    )
    remind_to = django_filters.DateFilter(
        field_name='remind_at', lookup_expr='lte'
    )

    class Meta:
        model = Reminder
        fields = ['cat', 'is_sent']
