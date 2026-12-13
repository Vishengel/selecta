from typing import Protocol

from muziek_package.models import Capability, Playlist, ProviderRef, Track


class MusicProvider(Protocol):
    """A method outside `capabilities` raises NotSupportedError instead of returning an empty list."""

    name: str
    capabilities: frozenset[Capability]

    def is_logged_in(self) -> bool: ...

    def fetch_user_top_tracks(self, limit: int) -> list[Track]: ...

    def fetch_artist_top_tracks(self, artist: ProviderRef) -> list[Track]: ...

    def search_tracks(self, query: str, limit: int) -> list[Track]: ...

    def fetch_user_playlists(self) -> list[Playlist]: ...

    def fetch_playlist_tracks(self, playlist: ProviderRef) -> list[Track]: ...
