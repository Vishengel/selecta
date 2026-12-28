from typing import ClassVar

from selecta.models import Device, PlaybackState, ProviderRef, Track
from selecta.spotify.client import SpotifyClient
from selecta.spotify.parsing import (
    devices_from_spotify_dict,
    playback_state_from_spotify_dict,
    upcoming_tracks_from_spotify_dict,
)


class SpotifyPlayer:
    """Play music on the devices of the logged-in account, which needs Spotify Premium."""

    SCOPE: ClassVar[tuple[str, ...]] = ("user-read-playback-state", "user-modify-playback-state")
    # To be a speaker itself, with the Web Playback SDK in a web page
    WEB_PLAYER_SCOPE: ClassVar[tuple[str, ...]] = ("streaming", "user-read-email", "user-read-private")

    def __init__(self, client: SpotifyClient) -> None:
        self.client = client

    def fetch_devices(self) -> list[Device]:
        return devices_from_spotify_dict(self.client.read_dict(self.client.spotify.devices))

    def fetch_playback_state(self) -> PlaybackState | None:
        """Fetch what plays now. None when no device is active."""
        playback_dict = self.client.read(self.client.spotify.current_playback)
        return playback_state_from_spotify_dict(playback_dict) if playback_dict else None

    def fetch_upcoming_tracks(self) -> list[Track]:
        """Fetch what Spotify plays after the current song: first the queue, then the rest of the playlist."""
        return upcoming_tracks_from_spotify_dict(self.client.read_dict(self.client.spotify.queue))

    def play_playlist(self, playlist: ProviderRef, device_id: str, position: int = 0) -> None:
        """:param position: The song to start with, counted from 0."""
        spotify = self.client.spotify
        offset = {"position": position}
        self.client.write(
            lambda: spotify.start_playback(device_id=device_id, context_uri=playlist.native_id, offset=offset)
        )

    def transfer_playback(self, device_id: str) -> None:
        """Go on playing on another device."""
        self.client.write(lambda: self.client.spotify.transfer_playback(device_id, force_play=True))

    def play_tracks(self, tracks: list[ProviderRef], device_id: str) -> None:
        uris = [track.native_id for track in tracks]
        self.client.write(lambda: self.client.spotify.start_playback(device_id=device_id, uris=uris))

    def add_to_queue(self, track: ProviderRef, device_id: str) -> None:
        """Play this after the current song. Spotify has no way to take it out again."""
        self.client.write(lambda: self.client.spotify.add_to_queue(track.native_id, device_id=device_id))

    def skip(self, device_id: str) -> None:
        self.client.write(lambda: self.client.spotify.next_track(device_id=device_id))

    def pause(self, device_id: str) -> None:
        self.client.write(lambda: self.client.spotify.pause_playback(device_id=device_id))

    def resume(self, device_id: str) -> None:
        self.client.write(lambda: self.client.spotify.start_playback(device_id=device_id))

    def set_shuffle(self, is_on: bool, device_id: str) -> None:
        self.client.write(lambda: self.client.spotify.shuffle(is_on, device_id=device_id))

    def set_repeat_playlist(self, is_on: bool, device_id: str) -> None:
        """Start the playlist again at its end, instead of going silent."""
        repeat_state = "context" if is_on else "off"
        self.client.write(lambda: self.client.spotify.repeat(repeat_state, device_id=device_id))
