
from django.db import models
from organizations.models import Organization


class Branch(models.Model):

    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name='branches'
    )

    branch_name = models.CharField(max_length=200)

    address = models.TextField()

    phone = models.CharField(max_length=15)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['organization', 'branch_name'],
                name='unique_branch_per_organization'
            )
        ]

    def __str__(self):
        return self.branch_name
