
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from .models import Service
from .serializers import ServiceSerializer


class ServiceListCreateView(generics.ListCreateAPIView):

    serializer_class = ServiceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        user = self.request.user

        # Platform Admin can view all services
        if user.is_platform_admin:
            return Service.objects.all()

        # Organization Admin can view services
        # belonging to their own organization
        return Service.objects.filter(
            branch__organization__memberships__user=user,
            branch__organization__memberships__role='organization_admin',
            branch__organization__memberships__is_active=True
        ).distinct()


class ServiceDetailView(generics.RetrieveUpdateDestroyAPIView):

    serializer_class = ServiceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        user = self.request.user

        if user.is_platform_admin:
            return Service.objects.all()

        return Service.objects.filter(
            branch__organization__memberships__user=user,
            branch__organization__memberships__role='organization_admin',
            branch__organization__memberships__is_active=True
        ).distinct()
