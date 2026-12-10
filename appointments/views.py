
from datetime import datetime, timedelta

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import ServiceSchedule, Appointment
from .serializers import (
    ServiceScheduleSerializer,
    AppointmentBookingSerializer,
    MyAppointmentSerializer,
    WalkInAppointmentSerializer,
)
from services.models import Service
from django.shortcuts import get_object_or_404
from django.db.models import Count, Q
from organizations.models import OrganizationMembership


# ==================================================
# SERVICE SCHEDULE LIST AND CREATE
# ==================================================

class ServiceScheduleListCreateView(generics.ListCreateAPIView):

    serializer_class = ServiceScheduleSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if user.is_platform_admin:
            return ServiceSchedule.objects.select_related(
                'service',
                'service__branch',
                'service__branch__organization'
            ).all()

        return ServiceSchedule.objects.filter(
            service__branch__organization__memberships__user=user,
            service__branch__organization__memberships__role='organization_admin',
            service__branch__organization__memberships__is_active=True
        ).select_related(
            'service',
            'service__branch',
            'service__branch__organization'
        ).distinct()


# ==================================================
# SERVICE SCHEDULE DETAIL
# ==================================================

class ServiceScheduleDetailView(generics.RetrieveUpdateDestroyAPIView):

    serializer_class = ServiceScheduleSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if user.is_platform_admin:
            return ServiceSchedule.objects.all()

        return ServiceSchedule.objects.filter(
            service__branch__organization__memberships__user=user,
            service__branch__organization__memberships__role='organization_admin',
            service__branch__organization__memberships__is_active=True
        ).distinct()


# ==================================================
# AVAILABLE APPOINTMENT SLOTS
# ==================================================

class AvailableSlotsView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        service_id = request.query_params.get('service_id')
        date_value = request.query_params.get('date')

        if not service_id or not date_value:
            return Response(
                {"error": "service_id and date are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            appointment_date = datetime.strptime(
                date_value, '%Y-%m-%d'
            ).date()
        except ValueError:
            return Response(
                {"error": "Invalid date format. Use YYYY-MM-DD."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            service = Service.objects.get(
                id=service_id,
                is_active=True,
                branch__is_active=True,
                branch__organization__status='approved'
            )
        except Service.DoesNotExist:
            return Response(
                {"error": "Service not found or unavailable."},
                status=status.HTTP_404_NOT_FOUND
            )

        if appointment_date < timezone.localdate():
            return Response(
                {"error": "Cannot view slots for a past date."},
                status=status.HTTP_400_BAD_REQUEST
            )

        weekday = appointment_date.weekday()

        schedule = ServiceSchedule.objects.filter(
            service=service,
            weekday=weekday,
            is_active=True
        ).first()

        if not schedule:
            return Response(
                {
                    "service": service.id,
                    "date": str(appointment_date),
                    "available_slots": []
                },
                status=status.HTTP_200_OK
            )

        duration = service.average_duration

        opening = datetime.combine(
            appointment_date,
            schedule.opening_time
        )

        closing = datetime.combine(
            appointment_date,
            schedule.closing_time
        )

        booked_times = set(
            Appointment.objects.filter(
                service=service,
                appointment_date=appointment_date,
                booking_type='scheduled'
            ).exclude(
                status='cancelled'
            ).values_list(
                'appointment_time',
                flat=True
            )
        )

        available_slots = []
        current_slot = opening

        while current_slot + timedelta(minutes=duration) <= closing:

            slot_time = current_slot.time()

            # Hide past slots for today
            if (
                appointment_date == timezone.localdate()
                and current_slot.time() <= timezone.localtime().time()
            ):
                current_slot += timedelta(minutes=duration)
                continue

            if slot_time not in booked_times:
                available_slots.append(
                    slot_time.strftime('%H:%M')
                )

            current_slot += timedelta(minutes=duration)

        return Response(
            {
                "service": service.id,
                "service_name": service.service_name,
                "duration_minutes": duration,
                "date": str(appointment_date),
                "available_slots": available_slots
            },
            status=status.HTTP_200_OK
        )


# ==================================================
# SCHEDULED APPOINTMENT BOOKING
# ==================================================

class ScheduledAppointmentBookingView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = AppointmentBookingSerializer(
            data=request.data,
            context={'request': request}
        )

        serializer.is_valid(raise_exception=True)

        service = serializer.validated_data['service']

        try:
            with transaction.atomic():

                # Lock service row while booking
                locked_service = Service.objects.select_for_update().get(
                    id=service.id
                )

                # Recheck the slot inside the transaction
                appointment_exists = Appointment.objects.filter(
                    service=locked_service,
                    appointment_date=serializer.validated_data['appointment_date'],
                    appointment_time=serializer.validated_data['appointment_time'],
                    booking_type='scheduled'
                ).exclude(
                    status='cancelled'
                ).exists()

                if appointment_exists:
                    return Response(
                        {
                            'error': 'This appointment slot is already booked.'
                        },
                        status=status.HTTP_409_CONFLICT
                    )

                # Create appointment
                appointment = serializer.save(
                    customer=request.user,
                    service=locked_service,
                    booking_type='scheduled',
                    status='booked',
                    token_number=None
                )

            return Response(
                {
                    'message': 'Appointment booked successfully.',
                    'appointment': {
                        'id': appointment.id,
                        'customer': appointment.customer.email,
                        'service': appointment.service.service_name,
                        'appointment_date': appointment.appointment_date,
                        'appointment_time': appointment.appointment_time,
                        'booking_type': appointment.booking_type,
                        'status': appointment.status
                    }
                },
                status=status.HTTP_201_CREATED
            )

        except Service.DoesNotExist:
            return Response(
                {'error': 'Service not found.'},
                status=status.HTTP_404_NOT_FOUND
            )


# ==================================================
# CUSTOMER APPOINTMENT HISTORY
# ==================================================

class MyAppointmentsView(generics.ListAPIView):

    serializer_class = MyAppointmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Appointment.objects.filter(
            customer=self.request.user
        ).select_related(
            'service',
            'service__branch',
            'service__branch__organization'
        ).order_by('-created_at')


# ==================================================
# WALK-IN APPOINTMENT BOOKING
# ==================================================

class WalkInAppointmentBookingView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        serializer = WalkInAppointmentSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        service = serializer.validated_data['service']

        with transaction.atomic():

            # Lock service row to prevent duplicate token allocation
            locked_service = Service.objects.select_for_update().get(
                id=service.id
            )

            today = timezone.localdate()

            # Find the last token number for this service today
            last_token = Appointment.objects.filter(
                service=locked_service,
                appointment_date=today,
                booking_type='walk_in'
            ).aggregate(
                max_token=Max('token_number')
            )['max_token']

            # Generate next token
            next_token = (last_token or 0) + 1

            # Create walk-in appointment
            appointment = Appointment.objects.create(
                customer=request.user,
                service=locked_service,
                booking_type='walk_in',
                appointment_date=today,
                appointment_time=None,
                token_number=next_token,
                status='waiting'
            )

        return Response(
            {
                'message': 'Walk-in appointment created successfully.',
                'appointment': {
                    'id': appointment.id,
                    'customer': appointment.customer.email,
                    'service': appointment.service.service_name,
                    'appointment_date': appointment.appointment_date,
                    'appointment_time': appointment.appointment_time,
                    'token_number': appointment.token_number,
                    'booking_type': appointment.booking_type,
                    'status': appointment.status
                }
            },
            status=status.HTTP_201_CREATED
        )


# ==================================================
# TODAY'S QUEUE
# ==================================================

class TodayQueueView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        service_id = request.query_params.get('service_id')

        if not service_id:
            return Response(
                {'error': 'service_id is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            service = Service.objects.get(
                id=service_id,
                is_active=True,
                branch__is_active=True,
                branch__organization__status='approved'
            )
        except Service.DoesNotExist:
            return Response(
                {'error': 'Service not found or unavailable.'},
                status=status.HTTP_404_NOT_FOUND
            )

        today = timezone.localdate()

        queue = Appointment.objects.filter(
            service=service,
            appointment_date=today,
            booking_type='walk_in'
        ).exclude(
            status__in=['cancelled', 'completed', 'no_show']
        ).order_by('token_number')

        queue_data = []

        for appointment in queue:
            queue_data.append({
                'appointment_id': appointment.id,
                'customer': appointment.customer.email,
                'token_number': appointment.token_number,
                'status': appointment.status
            })

        return Response({
            'service': service.service_name,
            'date': today,
            'total_waiting': queue.filter(status='waiting').count(),
            'queue': queue_data
        }, status=status.HTTP_200_OK)


# ==================================================
# CUSTOMER QUEUE POSITION
# ==================================================

class MyQueuePositionView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        service_id = request.query_params.get('service_id')

        if not service_id:
            return Response(
                {'error': 'service_id is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        today = timezone.localdate()

        # Find the customer's active walk-in appointment
        appointment = Appointment.objects.filter(
            customer=request.user,
            service_id=service_id,
            appointment_date=today,
            booking_type='walk_in',
            status__in=['waiting', 'serving']
        ).select_related(
            'service'
        ).order_by('-created_at').first()

        if not appointment:
            return Response(
                {
                    'error': 'No active walk-in appointment found for this service today.'
                },
                status=status.HTTP_404_NOT_FOUND
            )

        # If customer is already being served
        if appointment.status == 'serving':
            return Response({
                'appointment_id': appointment.id,
                'service': appointment.service.service_name,
                'token_number': appointment.token_number,
                'status': appointment.status,
                'position': 0,
                'message': 'You are currently being served.'
            }, status=status.HTTP_200_OK)

        # Count waiting customers with lower token numbers
        people_ahead = Appointment.objects.filter(
            service=appointment.service,
            appointment_date=today,
            booking_type='walk_in',
            status='waiting',
            token_number__lt=appointment.token_number
        ).count()

        position = people_ahead + 1

        return Response({
            'appointment_id': appointment.id,
            'service': appointment.service.service_name,
            'token_number': appointment.token_number,
            'status': appointment.status,
            'position': position,
            'people_ahead': people_ahead
        }, status=status.HTTP_200_OK)


# ==================================================
# CALL NEXT TOKEN
# ==================================================

class CallNextTokenView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        service_id = request.data.get('service_id')

        if not service_id:
            return Response(
                {'error': 'service_id is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        today = timezone.localdate()

        try:
            with transaction.atomic():

                # Lock service row to serialize queue operations
                service = Service.objects.select_for_update().get(
                    id=service_id
                )

                # Check organization admin permission
                user = request.user

                is_authorized = (
                    user.is_platform_admin
                    or service.branch.organization.memberships.filter(
                        user=user,
                        role='organization_admin',
                        is_active=True
                    ).exists()
                )

                if not is_authorized:
                    return Response(
                        {'error': 'You are not authorized to manage this queue.'},
                        status=status.HTTP_403_FORBIDDEN
                    )

                if (
                    not service.is_active
                    or not service.branch.is_active
                    or service.branch.organization.status != 'approved'
                ):
                    return Response(
                        {'error': 'This service is currently unavailable.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Find the next waiting customer
                appointment = Appointment.objects.filter(
                    service=service,
                    appointment_date=today,
                    booking_type='walk_in',
                    status='waiting'
                ).order_by('token_number').first()

                if not appointment:
                    return Response(
                        {'message': 'No customers are waiting in this queue.'},
                        status=status.HTTP_404_NOT_FOUND
                    )

                # Change status and record start time
                appointment.status = 'serving'
                appointment.started_at = timezone.now()

                appointment.save(update_fields=[
                    'status',
                    'started_at'
                ])

            return Response(
                {
                    'message': 'Next token called successfully.',
                    'appointment': {
                        'id': appointment.id,
                        'customer': appointment.customer.email,
                        'service': service.service_name,
                        'token_number': appointment.token_number,
                        'status': appointment.status,
                        'started_at': appointment.started_at,
                        'completed_at': appointment.completed_at
                    }
                },
                status=status.HTTP_200_OK
            )

        except Service.DoesNotExist:
            return Response(
                {'error': 'Service not found.'},
                status=status.HTTP_404_NOT_FOUND
            )


# ==================================================
# COMPLETE APPOINTMENT
# ==================================================

class CompleteAppointmentView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        with transaction.atomic():

            # Get appointment to identify its service
            try:
                appointment = Appointment.objects.get(pk=pk)
            except Appointment.DoesNotExist:
                return Response(
                    {"error": "Appointment not found."},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Lock service row
            service = Service.objects.select_for_update().get(
                pk=appointment.service_id
            )

            # Fetch appointment again after acquiring lock
            appointment = Appointment.objects.get(pk=pk)

            user = request.user

            # Check organization permission
            is_authorized = (
                user.is_platform_admin or
                service.branch.organization.memberships.filter(
                    user=user,
                    role='organization_admin',
                    is_active=True
                ).exists()
            )

            if not is_authorized:
                return Response(
                    {"error": "You do not have permission to complete this appointment."},
                    status=status.HTTP_403_FORBIDDEN
                )

            # Only serving appointments can be completed
            if appointment.status != 'serving':
                return Response(
                    {"error": "Only serving appointments can be completed."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Update status and completion time
            appointment.status = 'completed'
            appointment.completed_at = timezone.now()

            appointment.save(update_fields=[
                'status',
                'completed_at'
            ])

        return Response({
            "message": "Appointment completed successfully.",
            "appointment": {
                "id": appointment.id,
                "token_number": appointment.token_number,
                "status": appointment.status,
                "started_at": appointment.started_at,
                "completed_at": appointment.completed_at
            }
        }, status=status.HTTP_200_OK)


# ==================================================
# MARK APPOINTMENT AS NO-SHOW
# ==================================================

class NoShowAppointmentView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        with transaction.atomic():

            # Find the appointment
            try:
                appointment = Appointment.objects.get(pk=pk)
            except Appointment.DoesNotExist:
                return Response(
                    {"error": "Appointment not found."},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Lock service row
            service = Service.objects.select_for_update().get(
                pk=appointment.service_id
            )

            # Fetch appointment again after locking
            appointment = Appointment.objects.get(pk=pk)

            user = request.user

            # Check permission
            is_authorized = (
                user.is_platform_admin or
                service.branch.organization.memberships.filter(
                    user=user,
                    role='organization_admin',
                    is_active=True
                ).exists()
            )

            if not is_authorized:
                return Response(
                    {"error": "You do not have permission to update this appointment."},
                    status=status.HTTP_403_FORBIDDEN
                )

            # Only waiting appointments can be marked as no-show
            if appointment.status != 'waiting':
                return Response(
                    {"error": "Only waiting appointments can be marked as no-show."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            appointment.status = 'no_show'
            appointment.save(update_fields=['status'])

        return Response({
            "message": "Appointment marked as no-show successfully.",
            "appointment": {
                "id": appointment.id,
                "token_number": appointment.token_number,
                "status": appointment.status
            }
        }, status=status.HTTP_200_OK)


# ==================================================
# QUEUE STATUS DASHBOARD
# ==================================================

class QueueStatusView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        service_id = request.query_params.get('service_id')

        if not service_id:
            return Response(
                {"error": "service_id is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            service = Service.objects.select_related(
                'branch__organization'
            ).get(pk=service_id)
        except Service.DoesNotExist:
            return Response(
                {"error": "Service not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        user = request.user

        # Check organization permission
        is_authorized = (
            user.is_platform_admin or
            service.branch.organization.memberships.filter(
                user=user,
                role='organization_admin',
                is_active=True
            ).exists()
        )

        if not is_authorized:
            return Response(
                {"error": "You do not have permission to view this queue."},
                status=status.HTTP_403_FORBIDDEN
            )

        today = timezone.localdate()

        # Get today's walk-in appointments
        appointments = Appointment.objects.filter(
            service=service,
            appointment_date=today,
            booking_type='walk_in'
        )

        waiting = appointments.filter(
            status='waiting'
        ).order_by('token_number')

        serving = appointments.filter(
            status='serving'
        ).order_by('token_number').first()

        next_token = waiting.first()

        completed_count = appointments.filter(
            status='completed'
        ).count()

        no_show_count = appointments.filter(
            status='no_show'
        ).count()

        return Response({
            "service": service.service_name,
            "date": today,
            "total_waiting": waiting.count(),
            "currently_serving": (
                serving.token_number if serving else None
            ),
            "next_token": (
                next_token.token_number if next_token else None
            ),
            "completed_count": completed_count,
            "no_show_count": no_show_count
        }, status=status.HTTP_200_OK)





class MyQueuePositionView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        service_id = request.query_params.get('service_id')

        if not service_id:
            return Response(
                {'error': 'service_id is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        today = timezone.localdate()

        # 1. Find customer's active walk-in appointment
        appointment = Appointment.objects.filter(
            customer=request.user,
            service_id=service_id,
            appointment_date=today,
            booking_type='walk_in',
            status__in=['waiting', 'serving']
        ).select_related(
            'service'
        ).order_by('-created_at').first()

        if not appointment:
            return Response(
                {
                    'error': 'No active walk-in appointment found for this service today.'
                },
                status=status.HTTP_404_NOT_FOUND
            )

        # 2. If customer is already being served
        if appointment.status == 'serving':
            return Response({
                'appointment_id': appointment.id,
                'service': appointment.service.service_name,
                'token_number': appointment.token_number,
                'status': appointment.status,
                'position': 0,
                'people_ahead': 0,
                'currently_serving': appointment.token_number,
                'average_service_duration_minutes': appointment.service.average_duration,
                'estimated_wait_minutes': 0,
                'duration_source': 'currently_serving',
                'historical_appointments_used': 0,
                'message': 'You are currently being served.'
            }, status=status.HTTP_200_OK)

        # 3. Get completed appointments from the last 30 days
        thirty_days_ago = timezone.now() - timedelta(days=30)

        completed_appointments = Appointment.objects.filter(
            service=appointment.service,
            status='completed',
            started_at__isnull=False,
            completed_at__isnull=False,
            completed_at__gte=thirty_days_ago
        ).values_list(
            'started_at',
            'completed_at'
        )

        # 4. Calculate actual service durations
        durations = [
            (completed_at - started_at).total_seconds() / 60
            for started_at, completed_at in completed_appointments
            if completed_at >= started_at
        ]

        # 5. Use historical average only when at least 5 records exist
        minimum_samples = 5

        if len(durations) >= minimum_samples:
            average_duration = sum(durations) / len(durations)
            duration_source = 'historical_average'
        else:
            average_duration = appointment.service.average_duration
            duration_source = 'configured_service_duration'

        # 6. Count waiting customers ahead
        waiting_ahead = Appointment.objects.filter(
            service=appointment.service,
            appointment_date=today,
            booking_type='walk_in',
            status='waiting',
            token_number__lt=appointment.token_number
        ).count()

        # 7. Find a currently serving token ahead
        serving = Appointment.objects.filter(
            service=appointment.service,
            appointment_date=today,
            booking_type='walk_in',
            status='serving',
            token_number__lt=appointment.token_number
        ).order_by('token_number').first()

        # 8. Calculate remaining service time
        remaining_serving_minutes = 0

        if serving:
            if serving.started_at:
                elapsed_minutes = (
                    timezone.now() - serving.started_at
                ).total_seconds() / 60

                remaining_serving_minutes = max(
                    average_duration - elapsed_minutes,
                    0
                )
            else:
                remaining_serving_minutes = average_duration

        # 9. Calculate estimated waiting time
        estimated_wait = (
            remaining_serving_minutes
            + waiting_ahead * average_duration
        )

        estimated_wait = max(
            0,
            int(estimated_wait + 0.999999)
        )

        # 10. Calculate queue position
        position = waiting_ahead + 1

        # 11. Return queue information
        return Response({

            'appointment_id': appointment.id,

            'service': appointment.service.service_name,

            'token_number': appointment.token_number,

            'status': appointment.status,

            'position': position,

            'people_ahead': waiting_ahead,

            'currently_serving': (
                serving.token_number if serving else None
            ),

            'average_service_duration_minutes': round(
                average_duration, 2
            ),

            'estimated_wait_minutes': estimated_wait,

            'duration_source': duration_source,

            'historical_appointments_used': len(durations)

        }, status=status.HTTP_200_OK)



class CancelScheduledAppointmentView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        with transaction.atomic():

            appointment = get_object_or_404(
                Appointment.objects.select_for_update(),
                pk=pk,
                customer=request.user
            )

            # Only scheduled appointments can be cancelled
            if appointment.booking_type != 'scheduled':
                return Response(
                    {'error': 'Only scheduled appointments can be cancelled.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Only booked appointments can be cancelled
            if appointment.status != 'booked':
                return Response(
                    {'error': 'This appointment cannot be cancelled.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Check whether appointment time has passed
            appointment_datetime = timezone.make_aware(
                datetime.combine(
                    appointment.appointment_date,
                    appointment.appointment_time
                ),
                timezone.get_current_timezone()
            )

            if appointment_datetime <= timezone.now():
                return Response(
                    {'error': 'Past appointments cannot be cancelled.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Cancel appointment
            appointment.status = 'cancelled'
            appointment.save(update_fields=['status'])

        return Response(
            {
                'message': 'Appointment cancelled successfully.',
                'appointment_id': appointment.id,
                'status': appointment.status
            },
            status=status.HTTP_200_OK
        )



class OrganizationDashboardView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        today = timezone.localdate()

        # 1. Find the logged-in user's active organization membership
        membership = OrganizationMembership.objects.filter(
            user=request.user,
            role='organization_admin',
            is_active=True
        ).select_related('organization').first()

        if not membership:
            return Response(
                {'error': 'You are not authorized to access this dashboard.'},
                status=status.HTTP_403_FORBIDDEN
            )

        organization = membership.organization

        # 2. Get all services belonging to this organization
        services = Service.objects.filter(
            branch__organization=organization
        )

        # 3. Optional branch filter
        branch_id = request.query_params.get('branch_id')

        if branch_id:
            if not branch_id.isdigit():
                return Response(
                    {'error': 'Invalid branch_id.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            services = services.filter(branch_id=branch_id)

            if not services.exists():
                return Response(
                    {'error': 'No services found for this branch.'},
                    status=status.HTTP_404_NOT_FOUND
                )

        # 4. Get today's appointments
        appointments = Appointment.objects.filter(
            service__in=services,
            appointment_date=today
        )

        # 5. Calculate dashboard statistics
        statistics = appointments.aggregate(
            total_appointments=Count('id'),

            waiting=Count(
                'id',
                filter=Q(status='waiting')
            ),

            currently_serving=Count(
                'id',
                filter=Q(status='serving')
            ),

            completed=Count(
                'id',
                filter=Q(status='completed')
            ),

            cancelled=Count(
                'id',
                filter=Q(status='cancelled')
            ),

            no_show=Count(
                'id',
                filter=Q(status='no_show')
            ),

            scheduled=Count(
                'id',
                filter=Q(booking_type='scheduled')
            ),

            walk_in=Count(
                'id',
                filter=Q(booking_type='walk_in')
            )
        )

        # 6. Service-wise appointment statistics
        service_statistics = services.annotate(
            total_appointments=Count(
                'appointments',
                filter=Q(appointments__appointment_date=today)
            ),

            waiting=Count(
                'appointments',
                filter=Q(
                    appointments__appointment_date=today,
                    appointments__status='waiting'
                )
            ),

            completed=Count(
                'appointments',
                filter=Q(
                    appointments__appointment_date=today,
                    appointments__status='completed'
                )
            )
        ).values(
            'id',
            'service_name',
            'total_appointments',
            'waiting',
            'completed'
        )

        # 7. Return dashboard response
        return Response(
            {
                'organization': organization.name,
                'date': today,
                'statistics': statistics,
                'service_statistics': list(service_statistics)
            },
            status=status.HTTP_200_OK
        )
