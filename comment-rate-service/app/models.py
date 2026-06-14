from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class f(models.Model):
    product_id = models.UUIDField(db_index=True)
    user_id = models.UUIDField(db_index=True)
    username = models.CharField(max_length=100)
    role = models.CharField(max_length=20)
    content = models.TextField()
    # rating is only for top-level customer comment, not for reply
    rating = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    # parent=None -> top-level comment; parent!=None -> staff/admin reply
    parent = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='replies',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Comment#{self.id} by {self.username} on product#{self.product_id}'
