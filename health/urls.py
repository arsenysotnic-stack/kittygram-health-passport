from rest_framework.routers import DefaultRouter
from .views import (
    ClinicViewSet, DiagnosisViewSet, HealthRecordViewSet,
    ReminderViewSet, VaccinationViewSet,
)

router = DefaultRouter()
router.register('records', HealthRecordViewSet, basename='healthrecord')
router.register('clinics', ClinicViewSet, basename='clinic')
router.register('vaccinations', VaccinationViewSet, basename='vaccination')
router.register('diagnoses', DiagnosisViewSet, basename='diagnosis')
router.register('reminders', ReminderViewSet, basename='reminder')

urlpatterns = router.urls
