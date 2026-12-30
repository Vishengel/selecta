from collections.abc import Callable
from typing import ClassVar, override

from selecta.exceptions import NotSupportedError
from selecta.models import Capability, Playlist, ProviderRef, Track
from selecta.provider_protocol import MusicProvider
from selecta.spotify.client import SpotifyClient
from selecta.spotify.parsing import playlist_from_spotify_dict, track_from_spotify_dict, tracks_from_playlist_entries
from selecta.spotify.response_models import PROVIDER_NAME, TRACK_TYPE


class SpotifyProvider(MusicProvider):
    GET_ITEM_LIMIT: ClassVar[int] = 50  # Spotify allows up to 50 items per get request
    SEARCH_LIMIT: ClassVar[int] = 10  # Spotify allows up to 10 search results since February 2026

    name: str = PROVIDER_NAME
    capabilities: frozenset[Capability] = frozenset(
        {
            Capability.USER_TOP_TRACKS,
            Capability.SEARCH_TRACKS,
            Capability.USER_PLAYLISTS,
            Capability.PLAYLIST_TRACKS,
        }
    )

    def __init__(self, client: SpotifyClient) -> None:
        self.client = client

    @override
    def is_logged_in(self) -> bool:
        return self.client.is_logged_in()

    @override
    def fetch_user_top_tracks(self, limit: int) -> list[Track]:
        spotify = self.client.spotify
        page = self.client.read_dict(lambda: spotify.current_user_top_tracks(limit=min(limit, self.GET_ITEM_LIMIT)))
        return [track_from_spotify_dict(track_dict) for track_dict in page["items"]]

    @override
    def fetch_artist_top_tracks(self, artist: ProviderRef) -> list[Track]:
        # Spotify removed this endpoint in February 2026
        raise NotSupportedError(self.name, Capability.ARTIST_TOP_TRACKS)

    @override
    def search_tracks(self, query: str, limit: int) -> list[Track]:
        spotify = self.client.spotify
        result = self.client.read_dict(
            lambda: spotify.search(q=query, type=TRACK_TYPE, limit=min(limit, self.SEARCH_LIMIT))
        )
        return [track_from_spotify_dict(track_dict) for track_dict in result["tracks"]["items"] if track_dict]

    @override
    def fetch_user_playlists(self) -> list[Playlist]:
        """
        Fetch the user's own and followed playlists, in the order of the Spotify app.

        Spotify leaves out the folders: https://developer.spotify.com/documentation/web-api/concepts/playlists
        """
        user_id = self.client.read_dict(self.client.spotify.current_user).get("id")
        playlist_dicts = self._fetch_all_items(
            lambda: self.client.spotify.current_user_playlists(limit=self.GET_ITEM_LIMIT)
        )
        return [playlist_from_spotify_dict(playlist_dict, user_id) for playlist_dict in playlist_dicts if playlist_dict]

    @override
    def fetch_playlist_tracks(self, playlist: ProviderRef) -> list[Track]:
        entry_dicts = self._fetch_all_items(
            lambda: self.client.spotify.playlist_items(playlist.native_id, limit=self.GET_ITEM_LIMIT)
        )
        return tracks_from_playlist_entries(entry_dicts)

    def _fetch_all_items(self, fetch_first_page: Callable[[], dict | None]) -> list[dict]:
        page = self.client.read_dict(fetch_first_page)
        items = list(page["items"])
        while page.get("next"):
            previous_page = page
            page = self.client.read_dict(lambda previous_page=previous_page: self.client.spotify.next(previous_page))
            items.extend(page["items"])
        return items
