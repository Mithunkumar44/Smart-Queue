from django.db import transaction
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from .models import Organization, OrganizationMembership
from .serializers import OrganizationRegistrationSerializer
from .permissions import IsPlatformAdmin
from .serializers import OrganizationSerializer

class OrganizationRegisterView(generics.CreateAPIView):

    queryset = Organization.objects.all()

    serializer_class = OrganizationRegistrationSerializer

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def perform_create(self, serializer):

        organization = serializer.save(
            created_by=self.request.user
        )

        OrganizationMembership.objects.create(
            user=self.request.user,
            organization=organization,
            role='organization_admin'
        )



class PendingOrganizationsView(APIView):

    permission_classes=[ 
        IsAuthenticated,
        IsPlatformAdmin
    ]

    def get(self, request):

        organizations = Organization.objects.filter(
            status='pending'
        )

        serializer = OrganizationSerializer(
            organizations,
            many=True
        )

        return Response(serializer.data)



class ApproveOrganizationView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsPlatformAdmin
    ]

    def patch(self, request, pk):

        organization = get_object_or_404(
            Organization,
            pk=pk
        )

        if organization.status != 'pending':
            return Response(
                {'error': 'Organization is not pending approval'},
                status=status.HTTP_400_BAD_REQUEST
            )

        organization.status = 'approved'
        organization.save(update_fields=['status'])

        return Response(
            {
                'message': 'Organization approved successfully',
                'organization': OrganizationSerializer(organization).data
            },
            status=status.HTTP_200_OK
        )


class RejectOrganizationView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsPlatformAdmin
    ]

    def patch(self, request, pk):

        organization = get_object_or_404(
            Organization,
            pk=pk
        )

        if organization.status != 'pending':
            return Response(
                {'error': 'Organization is not pending approval'},
                status=status.HTTP_400_BAD_REQUEST
            )

        organization.status = 'rejected'
        organization.save(update_fields=['status'])

        return Response(
            {
                'message': 'Organization rejected successfully',
                'organization': OrganizationSerializer(organization).data
            },
            status=status.HTTP_200_OK
        )
