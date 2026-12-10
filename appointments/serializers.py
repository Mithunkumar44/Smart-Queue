
from datetime import datetime, timedelta

from django.utils import timezone

from rest_framework import serializers

from .models import ServiceSchedule, Appointment
from services.models import Service


# ==========================================
# SERVICE SCHEDULE SERIALIZER
# ==========================================

class ServiceScheduleSerializer(serializers.ModelSerializer):

    service = serializers.PrimaryKeyRelatedField(
        queryset=Service.objects.all()
    )

    class Meta:
        model = ServiceSchedule

        fields = [
            'id',
            'service',
            'weekday',
            'opening_time',
            'closing_time',
            'is_active',
        ]

        read_only_fields = ['id']

    def validate_service(self, service):

        user = self.context['request'].user

        # Platform admin can manage any service
        if user.is_platform_admin:
            return service

        # Check organization admin membership
        has_permission = service.branch.organization.memberships.filter(
            user=user,
            role='organization_admin',
            is_active=True
        ).exists()

        if not has_permission:
            raise serializers.ValidationError(
                "You are not authorized to manage this service."
            )

        # Check organization approval
        if service.branch.organization.status != 'approved':
            raise serializers.ValidationError(
                "The organization must be approved."
            )

        # Check branch and service status
        if not service.branch.is_active or not service.is_active:
            raise serializers.ValidationError(
                "The branch and service must be active."
            )

        return service

    def validate(self, attrs):

        opening_time = attrs.get(
            'opening_time',
            getattr(self.instance, 'opening_time', None)
        )

        closing_time = attrs.get(
            'closing_time',
            getattr(self.instance, 'closing_time', None)
        )

        if (
            opening_time
            and closing_time
            and closing_time <= opening_time
        ):
            raise serializers.ValidationError({
                'closing_time': 'Closing time must be later than opening time.'
            })

        return attrs


# ==========================================
# APPOINTMENT BOOKING SERIALIZER
# ==========================================

class AppointmentBookingSerializer(serializers.ModelSerializer):

    service = serializers.PrimaryKeyRelatedField(
        queryset=Service.objects.all()
    )

    class Meta:
        model = Appointment

        fields = [
            'service',
            'appointment_date',
            'appointment_time',
        ]

    def validate(self, attrs):

        service = attrs['service']
        appointment_date = attrs['appointment_date']
        appointment_time = attrs['appointment_time']

        # ----------------------------------
        # 1. Check service availability
        # ----------------------------------

        if not service.is_active:
            raise serializers.ValidationError(
                "This service is currently unavailable."
            )

        if not service.branch.is_active:
            raise serializers.ValidationError(
                "This branch is currently unavailable."
            )

        if service.branch.organization.status != 'approved':
            raise serializers.ValidationError(
                "This organization is not approved."
            )

        # ----------------------------------
        # 2. Check appointment date
        # ----------------------------------

        if appointment_date < timezone.localdate():
            raise serializers.ValidationError({
                'appointment_date': 'Cannot book an appointment for a past date.'
            })

        # ----------------------------------
        # 3. Find service schedule
        # ----------------------------------

        weekday = appointment_date.weekday()

        try:
            schedule = ServiceSchedule.objects.get(
                service=service,
                weekday=weekday,
                is_active=True
            )

        except ServiceSchedule.DoesNotExist:
            raise serializers.ValidationError(
                "The service is not available on this day."
            )

        # ----------------------------------
        # 4. Convert times into datetime
        # ----------------------------------

        opening = datetime.combine(
            appointment_date,
            schedule.opening_time
        )

        closing = datetime.combine(
            appointment_date,
            schedule.closing_time
        )

        requested_slot = datetime.combine(
            appointment_date,
            appointment_time
        )

        duration = service.average_duration

        # ----------------------------------
        # 5. Check opening time
        # ----------------------------------

        if requested_slot < opening:
            raise serializers.ValidationError({
                'appointment_time': 'The requested time is before opening hours.'
            })

        # ----------------------------------
        # 6. Check closing time
        # ----------------------------------

        if (
            requested_slot + timedelta(minutes=duration)
            > closing
        ):
            raise serializers.ValidationError({
                'appointment_time': 'The appointment exceeds closing hours.'
            })

        # ----------------------------------
        # 7. Validate slot interval
        # ----------------------------------

        difference = requested_slot - opening

        if difference.total_seconds() % (duration * 60) != 0:
            raise serializers.ValidationError({
                'appointment_time': 'Please select a valid appointment slot.'
            })

        # ----------------------------------
        # 8. Prevent past time booking
        # ----------------------------------

        if appointment_date == timezone.localdate():

            if appointment_time <= timezone.localtime().time():
                raise serializers.ValidationError({
                    'appointment_time': 'This appointment time has already passed.'
                })

        # ----------------------------------
        # 9. Check duplicate booking
        # ----------------------------------

        already_booked = Appointment.objects.filter(
            service=service,
            appointment_date=appointment_date,
            appointment_time=appointment_time,
            booking_type='scheduled'
        ).exclude(
            status='cancelled'
        ).exists()

        if already_booked:
            raise serializers.ValidationError({
                'appointment_time': 'This appointment slot is already booked.'
            })

        return attrs



class MyAppointmentSerializer(serializers.ModelSerializer):

    service_name = serializers.CharField(
        source='service.service_name',
        read_only=True
    )

    branch_name = serializers.CharField(
        source='service.branch.branch_name',
        read_only=True
    )

    organization_name = serializers.CharField(
        source='service.branch.organization.name',
        read_only=True
    )

    class Meta:
        model = Appointment

        fields = [
            'id',
            'service',
            'service_name',
            'branch_name',
            'organization_name',
            'booking_type',
            'appointment_date',
            'appointment_time',
            'token_number',
            'status',
            'created_at',
        ]




class WalkInAppointmentSerializer(serializers.ModelSerializer):

    service = serializers.PrimaryKeyRelatedField(
        queryset=Service.objects.all()
    )

    class Meta:
        model = Appointment
        fields = ['service']

    def validate_service(self, service):

        if not service.is_active:
            raise serializers.ValidationError(
                "This service is currently unavailable."
            )

        if not service.branch.is_active:
            raise serializers.ValidationError(
                "This branch is currently unavailable."
            )

        if service.branch.organization.status != 'approved':
            raise serializers.ValidationError(
                "This organization is not approved."
            )

        return service
