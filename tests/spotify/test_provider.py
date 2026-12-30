from unittest.mock import MagicMock

import pytest
from pytest_assume.plugin import assume
from requests import ConnectionError as RequestsConnectionError
from spotipy import Spotify, SpotifyOAuth

from selecta.exceptions import NotAuthorizedError, ProviderError
from selecta.models import ProviderRef
from selecta.registry import get_provider
from selecta.spotify import SpotifyClient, SpotifyPlayer, SpotifyProvider

TRACK_DICT: dict[str, object] = {
    "uri": "spotify:track:1",
    "name": "Song",
    "album": {"name": "Album", "images": [{"url": "small", "width": 64}, {"url": "big", "width": 640}]},
}
TRACK_REF = ProviderRef(provider="spotify", native_id="spotify:track:1")


@pytest.fixture
def spotify() -> MagicMock:
    return MagicMock(spec=Spotify)


@pytest.fixture
def oauth() -> MagicMock:
    return MagicMock(spec=SpotifyOAuth, cache_handler=MagicMock())


@pytest.fixture
def client(oauth: MagicMock, spotify: MagicMock) -> SpotifyClient:
    return SpotifyClient(oauth, spotify=spotify)


def test_registry_finds_the_spotify_provider():
    assert get_provider("spotify") is SpotifyProvider


def test_search_asks_for_at_most_ten_tracks_and_reads_the_cover(client: SpotifyClient, spotify: MagicMock):
    spotify.search.return_value = {"tracks": {"items": [TRACK_DICT]}}

    tracks = SpotifyProvider(client).search_tracks("song", limit=50)

    assume(spotify.search.call_args.kwargs["limit"] == 10)
    assume(tracks[0].album == "Album")
    assume(tracks[0].image_url == "big")


def test_playlists_are_fetched_page_by_page(client: SpotifyClient, spotify: MagicMock):
    spotify.current_user_playlists.return_value = {"items": [{"uri": "a", "name": "A"}, None], "next": "url"}
    spotify.current_user.return_value = {"id": "me"}
    spotify.next.return_value = {"items": [{"uri": "b", "name": "B"}], "next": None}

    playlists = SpotifyProvider(client).fetch_user_playlists()

    assert [playlist.name for playlist in playlists] == ["A", "B"]


def test_playlists_tell_own_from_followed(client: SpotifyClient, spotify: MagicMock):
    spotify.current_user.return_value = {"id": "me"}
    owners = [{"id": "me", "display_name": "Me"}, {"id": "other", "display_name": "Other"}, None]
    spotify.current_user_playlists.return_value = {
        "items": [{"uri": f"uri{index}", "name": "A", "owner": owner} for index, owner in enumerate(owners)]
    }

    playlists = SpotifyProvider(client).fetch_user_playlists()

    assume([playlist.is_own for playlist in playlists] == [True, False, None])
    assume([playlist.owner_name for playlist in playlists] == ["Me", "Other", None])


def test_renewing_the_token_tries_again_when_the_connection_dropped(client: SpotifyClient, oauth: MagicMock):
    oauth.validate_token.side_effect = [RequestsConnectionError(), {"access_token": "new"}]

    assert client.is_logged_in()


def test_reading_tries_again_when_the_connection_dropped(client: SpotifyClient, spotify: MagicMock):
    spotify.devices.side_effect = [RequestsConnectionError(), {"devices": [{"id": "1", "name": "Tv"}, {"name": "X"}]}]

    devices = SpotifyPlayer(client).fetch_devices()

    assert [device.name for device in devices] == ["Tv"]


def test_queueing_never_tries_twice(client: SpotifyClient, spotify: MagicMock):
    spotify.add_to_queue.side_effect = RequestsConnectionError()

    with pytest.raises(ProviderError):
        SpotifyPlayer(client).add_to_queue(TRACK_REF, device_id="1")

    assert spotify.add_to_queue.call_count == 1


def test_without_login_spotify_is_not_called(client: SpotifyClient, oauth: MagicMock, spotify: MagicMock):
    oauth.validate_token.return_value = None

    with pytest.raises(NotAuthorizedError):
        SpotifyPlayer(client).fetch_devices()

    assert not spotify.devices.called


def test_playback_state_without_active_device_is_none(client: SpotifyClient, spotify: MagicMock):
    spotify.current_playback.return_value = None

    assert SpotifyPlayer(client).fetch_playback_state() is None


def test_playback_state_reads_track_and_progress(client: SpotifyClient, spotify: MagicMock):
    spotify.current_playback.return_value = {
        "is_playing": True,
        "progress_ms": 1000,
        "device": {"id": "1", "name": "Tv", "is_active": True},
        "item": TRACK_DICT,
    }

    state = SpotifyPlayer(client).fetch_playback_state()

    assert state is not None
    assume(state.track is not None and state.track.ref == TRACK_REF)
    assume(state.progress_ms == 1000)


def test_upcoming_tracks_leave_out_podcasts(client: SpotifyClient, spotify: MagicMock):
    episode = {"type": "episode", "uri": "spotify:episode:5", "name": "Podcast"}
    spotify.queue.return_value = {"currently_playing": None, "queue": [episode, TRACK_DICT]}

    assert [track.ref for track in SpotifyPlayer(client).fetch_upcoming_tracks()] == [TRACK_REF]
