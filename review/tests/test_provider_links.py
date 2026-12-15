from django.test import SimpleTestCase

from review.providers import ExternalLink, external_link


class ExternalLinkTest(SimpleTestCase):
    def test_links(self):
        cases = [
            (('omdb_tt5884052',), ExternalLink('IMDb', 'https://www.imdb.com/title/tt5884052/')),
            (('mal_anime_52991',), ExternalLink('MyAnimeList', 'https://myanimelist.net/anime/52991')),
            (('mal_manga_2',), ExternalLink('MyAnimeList', 'https://myanimelist.net/manga/2')),
            (('olib_OL27482W',), ExternalLink('Open Library', 'https://openlibrary.org/works/OL27482W')),
            (('igdb_1942', '292030'), ExternalLink('Steam', 'https://store.steampowered.com/app/292030/')),
        ]
        for args, expected in cases:
            with self.subTest(args=args):
                self.assertEqual(external_link(*args), expected)

    def test_no_link(self):
        cases = [
            # A game without a Steam app id, or with a malformed one.
            ('igdb_1942', ''),
            ('igdb_1942', '0292'),
            # Legacy and unknown prefixes.
            ('rawg_3498', ''),
            ('xyz_1', ''),
            # Ids that fail their provider's pattern.
            ('omdb_', ''),
            ('omdb_123', ''),
            ('mal_anime_0012', ''),
            ('mal_anime_1/../x', ''),
            ('olib_OL1A', ''),
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assertIsNone(external_link(*args))

    def test_steam_app_id_is_ignored_for_other_prefixes(self):
        self.assertEqual(
            external_link('omdb_tt5884052', '292030'),
            ExternalLink('IMDb', 'https://www.imdb.com/title/tt5884052/'),
        )
        self.assertIsNone(external_link('rawg_3498', '292030'))
