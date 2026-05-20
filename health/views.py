from datetime import date
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend

from cats.models import Cat
from .filters import (
    DiagnosisFilter, HealthRecordFilter, ReminderFilter, VaccinationFilter,
)
from .models import Clinic, Diagnosis, HealthRecord, Reminder, Vaccination
from .permissions import IsCatOwnerOrReadOnly, IsReminderOwner
from .serializers import (
    ClinicSerializer, DiagnosisSerializer, HealthRecordSerializer,
    HealthRecordCreateSerializer, ReminderSerializer, VaccinationSerializer,
)


class ClinicViewSet(viewsets.ModelViewSet):
    queryset = Clinic.objects.all()
    serializer_class = ClinicSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'address']
    ordering_fields = ['name', 'created_at']
    ordering = ['name']


class HealthRecordViewSet(viewsets.ModelViewSet):
    queryset = HealthRecord.objects.select_related(
        'cat', 'cat__owner', 'clinic', 'created_by'
    ).all()
    permission_classes = [IsCatOwnerOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = HealthRecordFilter
    search_fields = ['title', 'description', 'doctor_name', 'cat__name']
    ordering_fields = ['date', 'next_date', 'created_at']
    ordering = ['-date']

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return HealthRecordCreateSerializer
        return HealthRecordSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def complete(self, request, pk=None):
        record = self.get_object()
        if record.cat.owner != request.user:
            return Response(
                {'detail': 'У вас нет прав для этого действия.'},
                status=status.HTTP_403_FORBIDDEN
            )
        if record.is_completed:
            return Response(
                {'detail': 'Запись уже отмечена как выполненная.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        record.is_completed = True
        record.save()
        return Response(
            HealthRecordSerializer(record, context={'request': request}).data
        )

    @action(detail=False, methods=['get'], url_path='cat/(?P<cat_id>[^/.]+)')
    def cat_records(self, request, cat_id=None):
        cat = get_object_or_404(Cat, id=cat_id)
        queryset = self.filter_queryset(self.get_queryset().filter(cat=cat))
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = HealthRecordSerializer(
                page, many=True, context={'request': request}
            )
            return self.get_paginated_response(serializer.data)
        return Response(
            HealthRecordSerializer(queryset, many=True, context={'request': request}).data
        )

    @action(
        detail=False,
        methods=['get'],
        url_path='cat/(?P<cat_id>[^/.]+)/upcoming'
    )
    def upcoming(self, request, cat_id=None):
        cat = get_object_or_404(Cat, id=cat_id)
        queryset = self.get_queryset().filter(
            cat=cat,
            next_date__gte=date.today(),
            is_completed=False
        ).order_by('next_date')
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = HealthRecordSerializer(
                page, many=True, context={'request': request}
            )
            return self.get_paginated_response(serializer.data)
        return Response(
            HealthRecordSerializer(queryset, many=True, context={'request': request}).data
        )

    @action(
        detail=False,
        methods=['get'],
        url_path='cat/(?P<cat_id>[^/.]+)/stats'
    )
    def stats(self, request, cat_id=None):
        cat = get_object_or_404(Cat, id=cat_id)
        records = HealthRecord.objects.filter(cat=cat)
        today = date.today()

        by_type_qs = records.values('record_type').annotate(count=Count('id'))
        type_labels = dict(HealthRecord.RECORD_TYPE_CHOICES)
        by_type = [
            {
                'record_type': row['record_type'],
                'record_type_display': type_labels.get(
                    row['record_type'], row['record_type']
                ),
                'count': row['count'],
            }
            for row in by_type_qs
        ]

        totals = records.aggregate(
            total=Count('id'),
            completed=Count('id', filter=Q(is_completed=True)),
            pending=Count('id', filter=Q(is_completed=False)),
            upcoming=Count(
                'id',
                filter=Q(is_completed=False, next_date__gte=today),
            ),
            overdue=Count(
                'id',
                filter=Q(is_completed=False, next_date__lt=today, next_date__isnull=False),
            ),
        )

        return Response({
            'cat_id': cat.id,
            'cat_name': cat.name,
            'total': totals['total'],
            'completed': totals['completed'],
            'pending': totals['pending'],
            'upcoming': totals['upcoming'],
            'overdue': totals['overdue'],
            'by_type': by_type,
        })


class VaccinationViewSet(viewsets.ModelViewSet):
    """API для прививок (отдельная сущность с серией и сроком годности)."""

    queryset = Vaccination.objects.select_related(
        'cat', 'cat__owner', 'clinic', 'created_by'
    ).all()
    serializer_class = VaccinationSerializer
    permission_classes = [IsCatOwnerOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = VaccinationFilter
    search_fields = ['vaccine_name', 'manufacturer', 'serial_number', 'cat__name']
    ordering_fields = ['vaccination_date', 'valid_until', 'created_at']
    ordering = ['-vaccination_date']

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(
        detail=False,
        methods=['get'],
        url_path='cat/(?P<cat_id>[^/.]+)/active',
    )
    def active(self, request, cat_id=None):
        """Действующие прививки кота (срок годности не истёк)."""
        cat = get_object_or_404(Cat, id=cat_id)
        qs = self.get_queryset().filter(cat=cat, valid_until__gte=date.today())
        page = self.paginate_queryset(qs)
        if page is not None:
            return self.get_paginated_response(
                self.get_serializer(page, many=True).data
            )
        return Response(self.get_serializer(qs, many=True).data)

    @action(
        detail=False,
        methods=['get'],
        url_path='cat/(?P<cat_id>[^/.]+)/expired',
    )
    def expired(self, request, cat_id=None):
        """Просроченные прививки кота."""
        cat = get_object_or_404(Cat, id=cat_id)
        qs = self.get_queryset().filter(cat=cat, valid_until__lt=date.today())
        page = self.paginate_queryset(qs)
        if page is not None:
            return self.get_paginated_response(
                self.get_serializer(page, many=True).data
            )
        return Response(self.get_serializer(qs, many=True).data)


class DiagnosisViewSet(viewsets.ModelViewSet):
    """API для диагнозов кота."""

    queryset = Diagnosis.objects.select_related(
        'cat', 'cat__owner', 'clinic', 'created_by'
    ).all()
    serializer_class = DiagnosisSerializer
    permission_classes = [IsCatOwnerOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = DiagnosisFilter
    search_fields = ['title', 'description', 'doctor_name', 'cat__name']
    ordering_fields = ['diagnosed_at', 'status', 'created_at']
    ordering = ['-diagnosed_at']

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def mark_cured(self, request, pk=None):
        diagnosis = self.get_object()
        if diagnosis.cat.owner != request.user:
            return Response(
                {'detail': 'У вас нет прав для этого действия.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        if diagnosis.status == Diagnosis.CURED:
            return Response(
                {'detail': 'Диагноз уже помечен как излеченный.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        diagnosis.status = Diagnosis.CURED
        diagnosis.save()
        return Response(
            DiagnosisSerializer(diagnosis, context={'request': request}).data
        )


class ReminderViewSet(viewsets.ModelViewSet):
    """API для напоминаний о предстоящих процедурах и прививках."""

    queryset = Reminder.objects.select_related(
        'cat', 'cat__owner', 'record', 'vaccination', 'created_by'
    ).all()
    serializer_class = ReminderSerializer
    permission_classes = [IsReminderOwner]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = ReminderFilter
    search_fields = ['message', 'cat__name']
    ordering_fields = ['remind_at', 'created_at']
    ordering = ['remind_at']

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.is_authenticated:
            return qs.filter(cat__owner=user)
        return qs.none()

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def today(self, request):
        """Напоминания на сегодня для текущего пользователя."""
        qs = self.get_queryset().filter(remind_at=date.today(), is_sent=False)
        return Response(self.get_serializer(qs, many=True).data)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def mark_sent(self, request, pk=None):
        reminder = self.get_object()
        if reminder.is_sent:
            return Response(
                {'detail': 'Напоминание уже отмечено как отправленное.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        reminder.is_sent = True
        reminder.save()
        return Response(
            ReminderSerializer(reminder, context={'request': request}).data
        )
