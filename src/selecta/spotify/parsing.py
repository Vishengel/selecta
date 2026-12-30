import logging
from collections.abc import Iterable, Mapping

from selecta.models import Artist, Device, PlaybackState, Playlist, ProviderRef, Track
from selecta.spotify.response_models import (
    PROVIDER_NAME,
    SpotifyDevice,
    SpotifyPlayback,
    SpotifyPlaylist,
    SpotifyPlaylistEntry,
    SpotifyTrack,
)

logger = logging.getLogger(__name__)

ISRC_KEY: str = "isrc"


def playlist_from_spotify_dict(playlist_dict: Mapping[str, object], user_id: str | None = None) -> Playlist:
    """:param user_id: Of the logged in user, to tell their own playlists from the ones they follow."""
    spotify_playlist = SpotifyPlaylist.model_validate(playlist_dict)
    owner = spotify_playlist.owner
    return Playlist(
        ref=_make_ref(spotify_playlist.uri),
        name=spotify_playlist.name,
        n_tracks=spotify_playlist.items.total if spotify_playlist.items else None,
        owner_name=owner.display_name if owner else None,
        is_own=owner.id == user_id if owner and owner.id and user_id else None,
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


def devices_from_spotify_dict(devices_dict: Mapping[str, list[Mapping[str, object]]]) -> list[Device]:
    """Skips the devices Spotify won't let the API control."""
    spotify_devices = [SpotifyDevice.model_validate(device_dict) for device_dict in devices_dict["devices"]]
    return [device for spotify_device in spotify_devices if (device := _spotify_device_to_device(spotify_device))]


def upcoming_tracks_from_spotify_dict(queue_dict: Mapping[str, list[Mapping[str, object]]]) -> list[Track]:
    spotify_tracks = [SpotifyTrack.model_validate(track_dict) for track_dict in queue_dict["queue"] if track_dict]
    return [_spotify_track_to_track(track) for track in spotify_tracks if track.is_playable_track]


def playback_state_from_spotify_dict(playback_dict: Mapping[str, object]) -> PlaybackState:
    playback = SpotifyPlayback.model_validate(playback_dict)
    return PlaybackState(
        is_playing=playback.is_playing,
        device=_spotify_device_to_device(playback.device) if playback.device else None,
        track=_spotify_track_to_track(playback.item) if playback.item and playback.item.is_playable_track else None,
        progress_ms=playback.progress_ms,
    )


def _spotify_device_to_device(spotify_device: SpotifyDevice) -> Device | None:
    if spotify_device.id is None:
        return None
    return Device(id=spotify_device.id, name=spotify_device.name, is_active=spotify_device.is_active)


def _spotify_track_to_track(spotify_track: SpotifyTrack) -> Track:
    images = spotify_track.album.images if spotify_track.album else []
    return Track(
        ref=_make_ref(spotify_track.uri),
        name=spotify_track.name,
        artists=tuple(
            Artist(ref=_make_ref(artist.uri), name=artist.name) for artist in spotify_track.artists if artist.uri
        ),
        isrc=spotify_track.external_ids.get(ISRC_KEY),
        duration_ms=spotify_track.duration_ms,
        album=spotify_track.album.name if spotify_track.album else None,
        image_url=max(images, key=lambda image: image.width or 0).url if images else None,
    )


def _make_ref(uri: str) -> ProviderRef:
    return ProviderRef(provider=PROVIDER_NAME, native_id=uri)
