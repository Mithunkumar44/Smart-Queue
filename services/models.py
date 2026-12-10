
from django.db import models
from django.core.validators import MinValueValidator
from branches.models import Branch


class Service(models.Model):

    branch = models.ForeignKey(
        Branch,
        on_delete=models.CASCADE,
        related_name='services'
    )

    service_name = models.CharField(max_length=200)

    description = models.TextField(blank=True)

    average_duration = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        help_text="Estimated service duration in minutes"
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['branch', 'service_name'],
                name='unique_service_per_branch'
            )
        ]

    def __str__(self):
        return f"{self.service_name} - {self.branch.branch_name}"
