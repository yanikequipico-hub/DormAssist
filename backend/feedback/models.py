from django.db import models
from django.db.models import Q
from django.utils import timezone


class Feedback(models.Model):
    feedback_id = models.BigAutoField(primary_key=True)
    # One-to-one gives the "one feedback per request" rule a unique constraint.
    request = models.OneToOneField(
        'maintenance.MaintenanceRequest', on_delete=models.PROTECT, related_name='feedback'
    )
    rating = models.PositiveSmallIntegerField()
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = 'feedback'
        ordering = ['-created_at', '-feedback_id']
        constraints = [
            models.CheckConstraint(condition=Q(rating__gte=1, rating__lte=5), name='ck_feedback_rating_range'),
        ]

    def __str__(self):
        return f'{self.rating}/5 for request #{self.request_id}'
