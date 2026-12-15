"""External item providers (OMDb, IGDB, MyAnimeList, Open Library)."""

from .base import (
    InvalidItemId,
    ItemDetails,
    ItemNotFound,
    ItemSummary,
    Provider,
    ProviderError,
    UpstreamError,
    WrongCategory,
)
from .links import ExternalLink, external_link
from .registry import CATEGORIES, LEGACY_PREFIXES, get_provider, provider_for_item_id

__all__ = [
    'CATEGORIES',
    'ExternalLink',
    'InvalidItemId',
    'ItemDetails',
    'ItemNotFound',
    'ItemSummary',
    'LEGACY_PREFIXES',
    'Provider',
    'ProviderError',
    'UpstreamError',
    'WrongCategory',
    'external_link',
    'get_provider',
    'provider_for_item_id',
]
