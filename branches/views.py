
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from .models import Branch
from .serializers import BranchSerializer


class BranchListCreateView(generics.ListCreateAPIView):

    serializer_class = BranchSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        user = self.request.user

        # Platform Admin can view all branches
        if user.is_platform_admin:
            return Branch.objects.all()

        # Organization Admin can view only their organization's branches
        return Branch.objects.filter(
            organization__memberships__user=user,
            organization__memberships__role='organization_admin',
            organization__memberships__is_active=True
        ).distinct()


class BranchDetailView(generics.RetrieveUpdateDestroyAPIView):

    serializer_class = BranchSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        user = self.request.user

        if user.is_platform_admin:
            return Branch.objects.all()

        return Branch.objects.filter(
            organization__memberships__user=user,
            organization__memberships__role='organization_admin',
            organization__memberships__is_active=True
        ).distinct()