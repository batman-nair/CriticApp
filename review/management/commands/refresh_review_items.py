from datetime import timedelta
import time
from collections import defaultdict

from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone

from review.models import ReviewItem
from review.providers import LEGACY_PREFIXES, ProviderError, get_provider
from review.utils.metrics import normalize_provider, push_refresh_run_metrics


class Command(BaseCommand):
    help = 'Refresh stale ReviewItem metadata from external providers with per-run rate limiting.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--stale-days',
            type=int,
            default=14,
            help='Refresh items older than this many days (default: 14).',
        )
        parser.add_argument(
            '--max-items',
            type=int,
            default=25,
            help='Maximum number of stale items to refresh in one run (default: 25).',
        )
        parser.add_argument(
            '--min-retry-hours',
            type=int,
            default=6,
            help='Minimum hours between refresh attempts for the same item (default: 6).',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Select and report items but do not persist updates.',
        )
        parser.add_argument(
            '--request-delay-ms',
            type=int,
            default=400,
            help='Delay between external refresh requests in milliseconds (default: 400).',
        )

    def handle(self, *args, **options):
        started_monotonic = time.monotonic()
        stale_days = options['stale_days']
        max_items = options['max_items']
        min_retry_hours = options['min_retry_hours']
        dry_run = options['dry_run']
        request_delay_ms = options['request_delay_ms']
        emit_metrics = False
        run_success = False

        if stale_days < 0:
            self.stderr.write(self.style.ERROR('--stale-days must be >= 0'))
            return
        if max_items <= 0:
            self.stderr.write(self.style.ERROR('--max-items must be > 0'))
            return
        if min_retry_hours < 0:
            self.stderr.write(self.style.ERROR('--min-retry-hours must be >= 0'))
            return
        if request_delay_ms < 0:
            self.stderr.write(self.style.ERROR('--request-delay-ms must be >= 0'))
            return

        emit_metrics = True

        now = timezone.now()
        stale_cutoff = now - timedelta(days=stale_days)
        retry_cutoff = now - timedelta(hours=min_retry_hours)

        legacy_items = Q()
        for prefix in LEGACY_PREFIXES:
            legacy_items |= Q(item_id__startswith=prefix)
        stale_items = (
            ReviewItem.objects.filter(
                Q(last_refreshed_at__isnull=True) | Q(last_refreshed_at__lte=stale_cutoff),
                Q(last_refresh_attempt_at__isnull=True) | Q(last_refresh_attempt_at__lte=retry_cutoff),
            )
            # Legacy items have no provider. Left in, they'd never refresh,
            # sort first and fill --max-items on every run.
            .exclude(legacy_items)
            .order_by('last_refreshed_at', 'item_id')[:max_items]
        )

        providers = {}
        processed = 0
        refreshed = 0
        failed = 0
        skipped = 0
        provider_totals = defaultdict(lambda: defaultdict(int))

        try:
            for item in stale_items:
                processed += 1
                provider_name = self._provider_name_for_category(item.category)
                provider_totals[provider_name]['processed'] += 1
                provider = providers.get(item.category)
                if item.category not in providers:
                    provider = self._build_provider(item.category)
                    providers[item.category] = provider

                if provider is None:
                    skipped += 1
                    provider_totals[provider_name]['skipped'] += 1
                    self.stderr.write(self.style.WARNING(
                        f'Skipping {item.item_id}: no provider available for category "{item.category}".'
                    ))
                    if not dry_run:
                        item.last_refresh_attempt_at = now
                        item.refresh_error_count += 1
                        item.save(update_fields=['last_refresh_attempt_at', 'refresh_error_count'])
                    continue

                if request_delay_ms:
                    time.sleep(request_delay_ms / 1000)

                try:
                    details = provider.get_details(item.item_id)
                except ProviderError as ex:
                    failed += 1
                    provider_totals[provider_name]['failed'] += 1
                    if not dry_run:
                        item.last_refresh_attempt_at = now
                        item.refresh_error_count += 1
                        item.save(update_fields=['last_refresh_attempt_at', 'refresh_error_count'])
                    err_message = ex.message or "Unknown error"
                    # A 404 arrives as ItemNotFound raised from the UpstreamError holding the status.
                    upstream = ex if hasattr(ex, 'status_code') else ex.__cause__
                    status_code = getattr(upstream, 'status_code', None)
                    upstream_reason = getattr(upstream, 'upstream_reason', None)
                    if status_code:
                        err_message = f'{err_message} status={status_code}'
                    if upstream_reason:
                        err_message = f'{err_message} reason={upstream_reason}'
                    self.stderr.write(self.style.WARNING(
                        f'Failed refresh for {item.item_id}: {err_message}.'
                    ))
                    continue

                refreshed += 1
                provider_totals[provider_name]['refreshed'] += 1
                if dry_run:
                    continue

                fields = details.to_review_item_fields()
                item.title = fields.get('title', item.title)
                item.image_url = fields.get('image_url', item.image_url)
                item.year = fields.get('year', item.year)
                item.attr1 = fields.get('attr1', item.attr1)
                item.attr2 = fields.get('attr2', item.attr2)
                item.attr3 = fields.get('attr3', item.attr3)
                item.language = fields.get('language', item.language)
                item.alternative_titles = fields.get('alternative_titles', item.alternative_titles)
                item.steam_app_id = fields.get('steam_app_id', item.steam_app_id)
                item.description = fields.get('description', item.description)
                item.rating = fields.get('rating', item.rating)
                item.last_refreshed_at = now
                item.last_refresh_attempt_at = now
                item.refresh_error_count = 0
                item.save()

            self.stdout.write(self.style.SUCCESS(
                f'Refresh complete. processed={processed} refreshed={refreshed} failed={failed} skipped={skipped} dry_run={dry_run}'
            ))
            run_success = True
        finally:
            if emit_metrics:
                push_refresh_run_metrics(
                    processed=processed,
                    refreshed=refreshed,
                    failed=failed,
                    skipped=skipped,
                    duration_seconds=time.monotonic() - started_monotonic,
                    dry_run=dry_run,
                    success=run_success,
                    provider_totals=provider_totals,
                )

    def _provider_name_for_category(self, category):
        if category in ('movie', 'series'):
            return 'omdb'
        if category == 'game':
            return 'igdb'
        if category in ('anime', 'manga'):
            return 'mal'
        if category == 'book':
            return 'openlibrary'
        return normalize_provider(category)

    def _build_provider(self, category):
        try:
            return get_provider(category)
        except ValueError:
            return None
        except RuntimeError as ex:
            self.stderr.write(self.style.WARNING(f'Provider init failed for {category}: {ex}'))
            return None
