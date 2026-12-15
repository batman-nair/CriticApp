from decimal import Decimal

from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator

class ReviewItem(models.Model):
    item_id = models.CharField(max_length=20, primary_key=True)
    category = models.CharField(max_length=20)
    title = models.CharField(max_length=100)
    image_url = models.URLField()
    year = models.CharField(max_length=10)
    attr1 = models.CharField(max_length=300)
    attr2 = models.CharField(max_length=300)
    attr3 = models.CharField(max_length=300)
    language = models.CharField(max_length=300, blank=True, default='')
    # Other names the provider knows the item by (MAL's English and Japanese
    # titles and synonyms), one per line. Only searched, not shown.
    alternative_titles = models.TextField(blank=True, default='')
    # The game's Steam app id from IGDB. Only used to build the Steam link.
    steam_app_id = models.CharField(max_length=20, blank=True, default='')
    description = models.TextField()
    rating = models.CharField(max_length=5)
    last_refreshed_at = models.DateTimeField(null=True, blank=True, db_index=True)
    last_refresh_attempt_at = models.DateTimeField(null=True, blank=True)
    refresh_error_count = models.PositiveIntegerField(default=0)

    def __str__(self):
        return '{}({})'.format(self.title, self.item_id)

class Review(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    review_item = models.ForeignKey(ReviewItem, on_delete=models.CASCADE)
    review_rating = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.0")), MaxValueValidator(Decimal("10.0"))],
    )
    review_data = models.TextField(null=True)
    review_tags = models.CharField(max_length=100, null=True)
    created_at = models.DateTimeField(null=True, auto_now_add=True)
    updated_at = models.DateTimeField(null=True, auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'review_item'], name='unique review')
            ]

    def __str__(self):
        return '{}'.format(self.review_item.title)


class WatchlistEntry(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    review_item = models.ForeignKey(ReviewItem, on_delete=models.CASCADE)
    # Not auto_now_add: undoing a removal sends the original value back.
    added_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'review_item'], name='unique watchlist entry')
            ]

    def __str__(self):
        return '{}'.format(self.review_item.title)


class UpstreamApiUsage(models.Model):
    provider = models.CharField(max_length=32)
    date = models.DateField()
    requests = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-date', 'provider']
        constraints = [
            models.UniqueConstraint(fields=['provider', 'date'], name='unique upstream usage per day')
            ]

    def __str__(self):
        return '{} {}: {}'.format(self.provider, self.date, self.requests)
