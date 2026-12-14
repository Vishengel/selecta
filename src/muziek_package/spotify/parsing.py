import logging
from collections.abc import Iterable, Mapping

from muziek_package.models import Artist, Playlist, ProviderRef, Track
from muziek_package.spotify.response_models import (
    PROVIDER_NAME,
    SpotifyPlaylist,
    SpotifyPlaylistEntry,
    SpotifyTrack,
)

logger = logging.getLogger(__name__)

ISRC_KEY: str = "isrc"


def playlist_from_spotify_dict(playlist_dict: Mapping[str, object]) -> Playlist:
    spotify_playlist = SpotifyPlaylist.model_validate(playlist_dict)
    return Playlist(
        ref=_make_ref(spotify_playlist.uri),
        name=spotify_playlist.name,
        n_tracks=spotify_playlist.items.total if spotify_playlist.items else None,
    )


def track_from_spotify_dict(track_dict: Mapping[str, object]) -> Track:
    return _spotify_track_to_track(SpotifyTrack.model_validate(track_dict))


def tracks_from_playlist_entries(entry_dicts: Iterable[Mapping[str, object] | None]) -> list[Track]:
    """Skips empty entries, local files and podcast episodes, which have no Spotify track to refer to."""
    entries = [SpotifyPlaylistEntry.model_validate(entry_dict) for entry_dict in entry_dicts if entry_dict]
    tracks = [_spotify_track_to_track(entry.item) for entry in entries if entry.item and entry.item.is_playable_track]
    if n_skipped := len(entries) - len(tracks):
        logger.debug("Skipped %d playlist entries without a playable Spotify track", n_skipped)
    return tracks


def _spotify_track_to_track(spotify_track: SpotifyTrack) -> Track:
    return Track(
        ref=_make_ref(spotify_track.uri),
        name=spotify_track.name,
        artists=tuple(
            Artist(ref=_make_ref(artist.uri), name=artist.name) for artist in spotify_track.artists if artist.uri
        ),
        isrc=spotify_track.external_ids.get(ISRC_KEY),
        duration_ms=spotify_track.duration_ms,
    )


def _make_ref(uri: str) -> ProviderRef:
    return ProviderRef(provider=PROVIDER_NAME, native_id=uri)
