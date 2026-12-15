"""Links to an item's page on another site, worked out from its id."""

from dataclasses import dataclass
from typing import Optional

from .igdb import IGDBProvider
from .mal import MALProvider
from .omdb import OMDbProvider
from .openlibrary import OpenLibraryProvider


@dataclass(frozen=True)
class ExternalLink:
    site: str
    url: str


# Prefix: (site, URL format, the provider's id pattern). The table reuses each
# provider's own id pattern as a class attribute, so a malformed stored id
# never becomes a broken URL, and no provider (which needs API keys) is made.
_ID_LINKS = {
    'omdb_': ('IMDb', 'https://www.imdb.com/title/{}/', OMDbProvider._IMDB_ID_RE),
    'mal_anime_': ('MyAnimeList', 'https://myanimelist.net/anime/{}', MALProvider._MAL_ID_RE),
    'mal_manga_': ('MyAnimeList', 'https://myanimelist.net/manga/{}', MALProvider._MAL_ID_RE),
    'olib_': ('Open Library', 'https://openlibrary.org/works/{}', OpenLibraryProvider._WORK_ID_RE),
}
# Games link to their Steam store page, by the app id IGDB gave.
_STEAM_PREFIX = 'igdb_'
_STEAM_URL = 'https://store.steampowered.com/app/{}/'


def external_link(item_id: str, steam_app_id: str = '') -> Optional[ExternalLink]:
    """The item's page on IMDb, MyAnimeList, Open Library or Steam.

    None for legacy and unknown prefixes, an id that fails its provider's
    pattern, and a game without a Steam app id.
    """
    if item_id.startswith(_STEAM_PREFIX):
        if steam_app_id and IGDBProvider._STEAM_APP_ID_RE.fullmatch(steam_app_id):
            return ExternalLink('Steam', _STEAM_URL.format(steam_app_id))
        return None
    for prefix in sorted(_ID_LINKS, key=len, reverse=True):
        if item_id.startswith(prefix):
            site, url, id_re = _ID_LINKS[prefix]
            provider_id = item_id[len(prefix):]
            if id_re.fullmatch(provider_id):
                return ExternalLink(site, url.format(provider_id))
            return None
    return None
