from django.db import models
from django.conf import settings


class Organization(models.Model):

    ORGANIZATION_TYPES = [
        ('hospital', 'Hospital'),
        ('bank', 'Bank'),
        ('company', 'Company'),
        ('clinic', 'Clinic'),
        ('government', 'Government Office'),
        ('other', 'Other'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('suspended', 'Suspended'),
    ]

    name = models.CharField(max_length=200)

    organization_type = models.CharField(
        max_length=30,
        choices=ORGANIZATION_TYPES
    )

    email = models.EmailField(unique=True)

    phone = models.CharField(max_length=15)

    address = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_organizations'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class OrganizationMembership(models.Model):

    ROLE_CHOICES = [
        ('organization_admin', 'Organization Admin'),
        ('member', 'Member'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='memberships'
    )

    role = models.CharField(
        max_length=30,
        choices=ROLE_CHOICES
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'organization'],
                name='unique_user_organization'
            )
        ]

    def __str__(self):
        return f"{self.user.email} - {self.organization.name}"