from django.contrib import admin
from .models import ServiceSchedule, Appointment


@admin.register(ServiceSchedule)
class ServiceScheduleAdmin(admin.ModelAdmin):
    list_display = (
        'service',
        'weekday',
        'opening_time',
        'closing_time',
        'is_active'
    )

    list_filter = ('weekday', 'is_active')


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'customer',
        'service',
        'booking_type',
        'appointment_date',
        'appointment_time',
        'token_number',
        'status'
    )

    list_filter = (
        'booking_type',
        'status',
        'appointment_date'
    )

    search_fields = (
        'customer__email',
        'service__service_name'
    )