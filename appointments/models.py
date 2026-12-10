
from django.db import models
from django.conf import settings
from django.db.models import Q, F
from services.models import Service


class ServiceSchedule(models.Model):

    WEEKDAYS = [
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
        (6, 'Sunday'),
    ]

    service = models.ForeignKey(
        Service,
        on_delete=models.CASCADE,
        related_name='schedules'
    )

    weekday = models.PositiveSmallIntegerField(
        choices=WEEKDAYS
    )

    opening_time = models.TimeField()
    closing_time = models.TimeField()

    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['service', 'weekday'],
                name='unique_service_schedule_per_day'
            ),
            models.CheckConstraint(
                condition=Q(closing_time__gt=F('opening_time')),
                name='schedule_closing_after_opening'
            )
        ]

    def __str__(self):
        return f"{self.service.service_name} - {self.get_weekday_display()}"


class Appointment(models.Model):

    BOOKING_TYPES = [
        ('scheduled', 'Scheduled'),
        ('walk_in', 'Walk In'),
    ]

    STATUS_CHOICES = [
        ('booked', 'Booked'),
        ('confirmed', 'Confirmed'),
        ('waiting', 'Waiting'),
        ('serving', 'Serving'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('no_show', 'No Show'),
    ]

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='appointments'
    )

    service = models.ForeignKey(
        Service,
        on_delete=models.PROTECT,
        related_name='appointments'
    )

    booking_type = models.CharField(
        max_length=20,
        choices=BOOKING_TYPES
    )

    appointment_date = models.DateField()

    appointment_time = models.TimeField(
        null=True,
        blank=True
    )

    token_number = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='booked'
    )

    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:

        constraints = [

            # Prevent duplicate scheduled appointment slots.
            # Cancelled appointments release their slots.
            models.UniqueConstraint(
                fields=[
                    'service',
                    'appointment_date',
                    'appointment_time'
                ],
                condition=(
                    Q(
                        booking_type='scheduled',
                        appointment_time__isnull=False
                    ) & ~Q(status='cancelled')
                ),
                name='unique_scheduled_service_slot'
            ),

            # Prevent duplicate walk-in token numbers
            # for the same service and date.
            models.UniqueConstraint(
                fields=[
                    'service',
                    'appointment_date',
                    'token_number'
                ],
                condition=Q(
                    booking_type='walk_in',
                    token_number__isnull=False
                ),
                name='unique_daily_walkin_token'
            ),

            # Validate booking fields based on booking type.
            models.CheckConstraint(
                condition=(
                    Q(
                        booking_type='scheduled',
                        appointment_time__isnull=False,
                        token_number__isnull=True
                    )
                    |
                    Q(
                        booking_type='walk_in',
                        appointment_time__isnull=True,
                        token_number__isnull=False
                    )
                ),
                name='valid_appointment_booking_fields'
            )
        ]

        ordering = [
            'appointment_date',
            'appointment_time',
            'token_number'
        ]

    def __str__(self):
        return f"Appointment {self.id} - {self.customer.email}"
