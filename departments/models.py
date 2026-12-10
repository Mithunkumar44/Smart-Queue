from django.db import models
from branches.models import Branch


class Department(models.Model):

    branch = models.ForeignKey(
        Branch,
        on_delete=models.CASCADE,
        related_name='departments'
    )

    name = models.CharField(max_length=200)

    description = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name