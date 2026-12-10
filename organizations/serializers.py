from rest_framework import serializers
from .models import Organization


class OrganizationRegistrationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Organization
        fields = [
            'id',
            'name',
            'organization_type',
            'email',
            'phone',
            'address',
            'status',
            'created_at'
        ]

        read_only_fields = [
            'id',
            'status',
            'created_at'
        ]


class OrganizationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Organization
        fields = '__all__'
        read_only_fields = ['id', 'status', 'created_at']