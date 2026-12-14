from pydantic import AliasChoices, BaseModel, ConfigDict, Field

PROVIDER_NAME: str = "spotify"
TRACK_TYPE: str = "track"


class _SpotifyModel(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)


class SpotifyArtist(_SpotifyModel):
    uri: str | None = None  # None for artists on local files
    name: str


class SpotifyTrack(_SpotifyModel):
    uri: str
    name: str
    type: str = TRACK_TYPE  # Playlist entries can also be podcast episodes
    is_local: bool = False
    artists: list[SpotifyArtist] = []
    duration_ms: int | None = None
    external_ids: dict[str, str] = {}

    @property
    def is_playable_track(self) -> bool:
        return self.type == TRACK_TYPE and not self.is_local


class SpotifyPlaylistEntry(_SpotifyModel):
    # Spotify renamed each playlist entry's "track" to "item" in February 2026; accept both
    item: SpotifyTrack | None = Field(default=None, validation_alias=AliasChoices("item", "track"))


class SpotifyItemsSummary(_SpotifyModel):
    total: int | None = None


class SpotifyPlaylist(_SpotifyModel):
    uri: str
    name: str
    # Spotify renamed a playlist's "tracks" to "items" in February 2026; accept both
    items: SpotifyItemsSummary | None = Field(default=None, validation_alias=AliasChoices("items", "tracks"))
