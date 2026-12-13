from collections.abc import Iterator
from typing import override

import pytest

from muziek_package import registry
from muziek_package.exceptions import NotSupportedError
from muziek_package.models import Artist, Capability, Playlist, ProviderRef, Track
from muziek_package.provider_protocol import MusicProvider

FAKE_PROVIDER_NAME: str = "fake"


def make_track(native_id: str, isrc: str | None = None, provider: str = FAKE_PROVIDER_NAME) -> Track:
    artist = Artist(ref=ProviderRef(provider=provider, native_id="artist-1"), name="Some Artist")
    return Track(ref=ProviderRef(provider=provider, native_id=native_id), name=native_id, artists=(artist,), isrc=isrc)


class FakeProvider(MusicProvider):
    """In-memory provider that can search and list top tracks, but has no playlists."""

    name: str = FAKE_PROVIDER_NAME
    capabilities: frozenset[Capability] = frozenset({Capability.USER_TOP_TRACKS, Capability.SEARCH_TRACKS})

    def __init__(self, tracks: list[Track] | None = None) -> None:
        self.tracks = tracks or [make_track("track-1"), make_track("track-2")]

    @override
    def is_logged_in(self) -> bool:
        return True

    @override
    def fetch_user_top_tracks(self, limit: int) -> list[Track]:
        return self.tracks[:limit]

    @override
    def fetch_artist_top_tracks(self, artist: ProviderRef) -> list[Track]:
        raise NotSupportedError(self.name, Capability.ARTIST_TOP_TRACKS)

    @override
    def search_tracks(self, query: str, limit: int) -> list[Track]:
        return [track for track in self.tracks if query.lower() in track.name.lower()][:limit]

    @override
    def fetch_user_playlists(self) -> list[Playlist]:
        raise NotSupportedError(self.name, Capability.USER_PLAYLISTS)

    @override
    def fetch_playlist_tracks(self, playlist: ProviderRef) -> list[Track]:
        raise NotSupportedError(self.name, Capability.PLAYLIST_TRACKS)


@pytest.fixture
def clean_registry(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Empty registry, so tests don't see each other's registrations."""
    monkeypatch.setattr(registry, "_provider_classes", {})
    yield
