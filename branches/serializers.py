
from rest_framework import serializers

from .models import Branch
from organizations.models import Organization
from organizations.models import OrganizationMembership


class BranchSerializer(serializers.ModelSerializer):

    organization = serializers.PrimaryKeyRelatedField(
        queryset=Organization.objects.all()
    )

    class Meta:
        model = Branch

        fields = [
            'id',
            'organization',
            'branch_name',
            'address',
            'phone',
            'is_active',
            'created_at'
        ]

        read_only_fields = [
            'id',
            'is_active',
            'created_at'
        ]

    def validate_organization(self, organization):

        user = self.context['request'].user

        # Check organization approval
        if organization.status != 'approved':
            raise serializers.ValidationError(
                "This organization is not approved."
            )

        # Platform Admin can create branches for any approved organization
        if user.is_platform_admin:
            return organization

        # Check organization admin membership
        membership = OrganizationMembership.objects.filter(
            user=user,
            organization=organization,
            role='organization_admin',
            is_active=True
        ).exists()

        if not membership:
            raise serializers.ValidationError(
                "You are not an admin of this organization."
            )

        return organization
