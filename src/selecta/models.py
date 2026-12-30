from dataclasses import dataclass
from enum import StrEnum
from typing import Self

REF_SEPARATOR: str = ":"


class Capability(StrEnum):
    USER_TOP_TRACKS = "user_top_tracks"
    ARTIST_TOP_TRACKS = "artist_top_tracks"
    SEARCH_TRACKS = "search_tracks"
    USER_PLAYLISTS = "user_playlists"
    PLAYLIST_TRACKS = "playlist_tracks"


@dataclass(frozen=True)
class ProviderRef:
    provider: str
    native_id: str  # The id the service itself uses, e.g. a Spotify URI or a Last.fm MBID

    def __str__(self) -> str:
        return f"{self.provider}{REF_SEPARATOR}{self.native_id}"

    @classmethod
    def from_string(cls, value: str) -> Self:
        # Split on the first separator only: native ids such as Spotify URIs contain colons themselves
        provider, separator, native_id = value.partition(REF_SEPARATOR)
        if not separator or not provider or not native_id:
            raise ValueError(f"Expected '<provider>{REF_SEPARATOR}<native id>', got {value!r}")
        return cls(provider=provider, native_id=native_id)


@dataclass(frozen=True)
class Artist:
    ref: ProviderRef
    name: str


@dataclass(frozen=True)
class Track:
    ref: ProviderRef
    name: str
    artists: tuple[Artist, ...]
    isrc: str | None = None
    duration_ms: int | None = None
    album: str | None = None
    image_url: str | None = None  # The cover of the album

    def is_same_recording(self, other: "Track") -> bool:
        if self.ref == other.ref:
            return True
        return self.isrc is not None and self.isrc.upper() == (other.isrc or "").upper()


@dataclass(frozen=True)
class Playlist:
    ref: ProviderRef
    name: str
    n_tracks: int | None = None  # None when the service does not report a count
    owner_name: str | None = None
    is_own: bool | None = None  # Whether the user made it, not only follows it; None when unknown


@dataclass(frozen=True)
class Device:
    """A speaker, phone or computer the service can play on."""

    id: str
    name: str
    is_active: bool = False


@dataclass(frozen=True)
class PlaybackState:
    is_playing: bool
    device: Device | None = None
    track: Track | None = None  # None between songs, or for something that is not a song
    progress_ms: int | None = None
