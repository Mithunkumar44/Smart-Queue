
from rest_framework import serializers

from .models import Service
from branches.models import Branch
from organizations.models import OrganizationMembership


class ServiceSerializer(serializers.ModelSerializer):

    branch = serializers.PrimaryKeyRelatedField(
        queryset=Branch.objects.all()
    )

    class Meta:
        model = Service

        fields = [
            'id',
            'branch',
            'service_name',
            'description',
            'average_duration',
            'is_active',
            'created_at'
        ]

        read_only_fields = [
            'id',
            'is_active',
            'created_at'
        ]

    def validate_branch(self, branch):

        user = self.context['request'].user
        organization = branch.organization

        if organization.status != 'approved':
            raise serializers.ValidationError(
                "This organization is not approved."
            )

        if not branch.is_active:
            raise serializers.ValidationError(
                "Cannot add services to an inactive branch."
            )

        if user.is_platform_admin:
            return branch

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

        return branch
