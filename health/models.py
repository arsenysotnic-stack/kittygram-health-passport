from django.db import models
from django.contrib.auth import get_user_model
from cats.models import Cat

User = get_user_model()


class Clinic(models.Model):
    name = models.CharField('Название', max_length=200)
    address = models.CharField('Адрес', max_length=500, blank=True)
    phone = models.CharField('Телефон', max_length=50, blank=True)
    website = models.URLField('Сайт', blank=True)
    created_at = models.DateTimeField('Дата добавления', auto_now_add=True)

    class Meta:
        verbose_name = 'Клиника'
        verbose_name_plural = 'Клиники'
        ordering = ['name']

    def __str__(self):
        return self.name


class HealthRecord(models.Model):
    VISIT = 'visit'
    PROCEDURE = 'procedure'
    MEDICATION = 'medication'
    VACCINATION = 'vaccination'
    ANALYSIS = 'analysis'

    RECORD_TYPE_CHOICES = [
        (VISIT, 'Визит к врачу'),
        (PROCEDURE, 'Процедура'),
        (MEDICATION, 'Лекарство'),
        (VACCINATION, 'Вакцинация'),
        (ANALYSIS, 'Анализы'),
    ]

    cat = models.ForeignKey(
        Cat,
        on_delete=models.CASCADE,
        related_name='health_records',
        verbose_name='Кот'
    )
    record_type = models.CharField(
        'Тип записи',
        max_length=20,
        choices=RECORD_TYPE_CHOICES
    )
    title = models.CharField('Название', max_length=200)
    description = models.TextField('Описание', blank=True)
    date = models.DateField('Дата')
    next_date = models.DateField('Дата следующей процедуры', null=True, blank=True)
    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='records',
        verbose_name='Клиника'
    )
    doctor_name = models.CharField('Врач', max_length=200, blank=True)
    is_completed = models.BooleanField('Выполнено', default=False)
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='health_records',
        verbose_name='Создал'
    )
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    class Meta:
        verbose_name = 'Запись здоровья'
        verbose_name_plural = 'Записи здоровья'
        ordering = ['-date']

    def __str__(self):
        return f'{self.cat.name} — {self.get_record_type_display()} ({self.date})'


class Vaccination(models.Model):
    """Запись о прививке кота с серийным номером и сроком действия."""

    cat = models.ForeignKey(
        Cat,
        on_delete=models.CASCADE,
        related_name='vaccinations',
        verbose_name='Кот'
    )
    vaccine_name = models.CharField('Название вакцины', max_length=200)
    manufacturer = models.CharField('Производитель', max_length=200, blank=True)
    serial_number = models.CharField('Серия / № партии', max_length=100, blank=True)
    vaccination_date = models.DateField('Дата прививки')
    valid_until = models.DateField('Действует до')
    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='vaccinations',
        verbose_name='Клиника'
    )
    doctor_name = models.CharField('Врач', max_length=200, blank=True)
    notes = models.TextField('Примечания', blank=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='vaccinations',
        verbose_name='Создал'
    )
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    class Meta:
        verbose_name = 'Прививка'
        verbose_name_plural = 'Прививки'
        ordering = ['-vaccination_date']
        constraints = [
            models.UniqueConstraint(
                fields=['cat', 'vaccine_name', 'vaccination_date'],
                name='unique_vaccination_per_cat_and_date',
            )
        ]

    def __str__(self):
        return f'{self.cat.name} — {self.vaccine_name} ({self.vaccination_date})'


class Diagnosis(models.Model):
    """Диагноз кота (хроническое заболевание или поставленный врачом)."""

    ACTIVE = 'active'
    REMISSION = 'remission'
    CURED = 'cured'

    STATUS_CHOICES = [
        (ACTIVE, 'Активный'),
        (REMISSION, 'Ремиссия'),
        (CURED, 'Излечен'),
    ]

    cat = models.ForeignKey(
        Cat,
        on_delete=models.CASCADE,
        related_name='diagnoses',
        verbose_name='Кот'
    )
    title = models.CharField('Диагноз', max_length=200)
    description = models.TextField('Описание', blank=True)
    diagnosed_at = models.DateField('Дата установки диагноза')
    status = models.CharField(
        'Статус',
        max_length=20,
        choices=STATUS_CHOICES,
        default=ACTIVE,
    )
    doctor_name = models.CharField('Лечащий врач', max_length=200, blank=True)
    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='diagnoses',
        verbose_name='Клиника'
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='diagnoses',
        verbose_name='Создал'
    )
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    class Meta:
        verbose_name = 'Диагноз'
        verbose_name_plural = 'Диагнозы'
        ordering = ['-diagnosed_at']

    def __str__(self):
        return f'{self.cat.name} — {self.title} ({self.get_status_display()})'


class Reminder(models.Model):
    """Напоминание о предстоящей процедуре, прививке или визите к врачу."""

    record = models.ForeignKey(
        HealthRecord,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='reminders',
        verbose_name='Связанная запись',
    )
    vaccination = models.ForeignKey(
        Vaccination,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='reminders',
        verbose_name='Связанная прививка',
    )
    cat = models.ForeignKey(
        Cat,
        on_delete=models.CASCADE,
        related_name='reminders',
        verbose_name='Кот',
    )
    remind_at = models.DateField('Дата напоминания')
    message = models.CharField('Текст напоминания', max_length=300)
    is_sent = models.BooleanField('Отправлено', default=False)
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reminders',
        verbose_name='Создал',
    )
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    class Meta:
        verbose_name = 'Напоминание'
        verbose_name_plural = 'Напоминания'
        ordering = ['remind_at']

    def __str__(self):
        return f'{self.cat.name} — {self.remind_at}: {self.message[:40]}'
