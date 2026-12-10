
from django.urls import path

from .views import (
    ServiceScheduleListCreateView,
    ServiceScheduleDetailView,
    AvailableSlotsView,
    ScheduledAppointmentBookingView,
    MyAppointmentsView,
    WalkInAppointmentBookingView,
    TodayQueueView,
    MyQueuePositionView,CallNextTokenView,
    CompleteAppointmentView,NoShowAppointmentView,QueueStatusView,CancelScheduledAppointmentView,OrganizationDashboardView
)

urlpatterns = [
    path('schedules/', ServiceScheduleListCreateView.as_view(), name='schedule-list-create'),
    path('schedules/<int:pk>/', ServiceScheduleDetailView.as_view(), name='schedule-detail'),
    path('available-slots/', AvailableSlotsView.as_view(), name='available-slots'),
    path('book/', ScheduledAppointmentBookingView.as_view(), name='scheduled-appointment-book'),
    path('my-appointments/', MyAppointmentsView.as_view(), name='my-appointments'),
    path('walk-in/', WalkInAppointmentBookingView.as_view(), name='walk-in-booking'),
    path('queue/', TodayQueueView.as_view(), name='today-queue'),
    path('queue/my-position/',MyQueuePositionView.as_view(),name='my-queue-position'),
    path('queue/call-next/',CallNextTokenView.as_view(),name='call-next-token'),
    path('<int:pk>/complete/', CompleteAppointmentView.as_view(), name='complete-appointment'),
    path('<int:pk>/no-show/',NoShowAppointmentView.as_view(),name='no-show-appointment'),
    path('queue/status/',QueueStatusView.as_view(),name='queue-status'),
    path('<int:pk>/cancel/',CancelScheduledAppointmentView.as_view(),name='cancel-appointment'),
    path('dashboard/',OrganizationDashboardView.as_view(),name='organization-dashboard'),
]
