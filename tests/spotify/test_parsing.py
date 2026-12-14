import pytest
from pytest_assume.plugin import assume

from muziek_package.models import ProviderRef
from muziek_package.spotify.parsing import (
    playlist_from_spotify_dict,
    track_from_spotify_dict,
    tracks_from_playlist_entries,
)

TRACK_DICT: dict[str, object] = {
    "type": "track",
    "uri": "spotify:track:1",
    "name": "Song",
    "duration_ms": 180000,
    "is_local": False,
    "external_ids": {"isrc": "NLA123456789"},
    "artists": [{"uri": "spotify:artist:9", "name": "Band"}],
}


def test_playlist_from_dict_reads_items_field_since_february_2026():
    playlist = playlist_from_spotify_dict({"uri": "spotify:playlist:a", "name": "Mix", "items": {"total": 7}})

    assume(playlist.n_tracks == 7)
    assume(playlist.ref == ProviderRef(provider="spotify", native_id="spotify:playlist:a"))


def test_playlist_from_dict_reads_old_tracks_field():
    playlist = playlist_from_spotify_dict({"uri": "spotify:playlist:a", "name": "Mix", "tracks": {"total": 3}})

    assert playlist.n_tracks == 3


def test_playlist_from_dict_without_count_gives_none():
    playlist = playlist_from_spotify_dict({"uri": "spotify:playlist:a", "name": "Mix"})

    assert playlist.n_tracks is None


def test_track_from_dict_maps_isrc_artists_and_duration():
    track = track_from_spotify_dict(TRACK_DICT)

    assume(track.isrc == "NLA123456789")
    assume(track.duration_ms == 180000)
    assume([artist.name for artist in track.artists] == ["Band"])


def test_track_from_dict_without_external_ids_has_no_isrc():
    track_dict = {key: value for key, value in TRACK_DICT.items() if key != "external_ids"}

    assert track_from_spotify_dict(track_dict).isrc is None


@pytest.mark.parametrize("entry_key", ["item", "track"])
def test_tracks_from_playlist_entries_accepts_old_and_new_entry_field(entry_key: str):
    tracks = tracks_from_playlist_entries([{entry_key: TRACK_DICT}])

    assert [str(track.ref) for track in tracks] == ["spotify:spotify:track:1"]


def test_tracks_from_playlist_entries_skips_empty_local_and_episode_entries():
    local_track = {**TRACK_DICT, "uri": "spotify:local:x", "is_local": True, "artists": [{"uri": None, "name": "Me"}]}
    episode = {"type": "episode", "uri": "spotify:episode:5", "name": "Podcast"}
    entries = [None, {"item": None}, {"item": local_track}, {"item": episode}, {"item": TRACK_DICT}]

    tracks = tracks_from_playlist_entries(entries)

    assert [track.ref.native_id for track in tracks] == ["spotify:track:1"]
