
from django.db import models
from django.conf import settings


class Expense(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    description = models.CharField(max_length=200)

    category = models.CharField(max_length=100)

    date = models.DateField(auto_now_add=True)

    def __str__(self):
        return self.description


class Budget(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    month_start = models.DateField()

    monthly_limit = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "month_start"],
                name="unique_user_month_budget"
            )
        ]

    def __str__(self):
        return f"{self.user.username} - {self.month_start}"


class FaceProfile(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    face_encoding = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Face Profile - {self.user.username}"

