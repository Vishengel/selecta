from collections.abc import Callable
from typing import ClassVar

from requests import (
    ConnectionError as RequestsConnectionError,
    Session,
    Timeout,
)
from spotipy import Spotify, SpotifyOAuth

from selecta.exceptions import NotAuthorizedError, ProviderError
from selecta.spotify.auth import is_logged_in
from selecta.spotify.errors import call_spotify


class SpotifyClient:
    """spotipy, with the shared exceptions and without its long waits and its login prompt."""

    REQUESTS_TIMEOUT: ClassVar[int] = 10  # Seconds

    def __init__(self, oauth: SpotifyOAuth, spotify: Spotify | None = None) -> None:
        self.oauth = oauth
        # A plain session: spotipy's own waits for as long as Spotify asks after a 429, which can take hours
        self.spotify = spotify or Spotify(
            auth_manager=oauth, requests_session=Session(), requests_timeout=self.REQUESTS_TIMEOUT
        )

    def is_logged_in(self) -> bool:
        return is_logged_in(self.oauth)

    def read[ResultT](self, function: Callable[[], ResultT]) -> ResultT:
        """Call Spotify for something that is safe to ask twice."""

        def call_twice_if_disconnected() -> ResultT:
            try:
                return function()
            except (RequestsConnectionError, Timeout):
                # Spotify drops connections that lay idle
                return function()

        self._require_login()
        return call_spotify(call_twice_if_disconnected)

    def read_dict(self, function: Callable[[], dict | None]) -> dict:
        # spotipy returns None for an empty response body
        if (response := self.read(function)) is None:
            raise ProviderError("Spotify returned an empty response")
        return response

    def write[ResultT](self, function: Callable[[], ResultT]) -> ResultT:
        """Call Spotify once: doing it again could e.g. queue a song twice."""
        self._require_login()
        return call_spotify(function)

    def fetch_access_token(self) -> str:
        self._require_login()
        return call_spotify(lambda: self.oauth.get_access_token(as_dict=False))

    def _require_login(self) -> None:
        # Without a token spotipy waits for a login typed into a terminal
        if not self.is_logged_in():
            raise NotAuthorizedError("Not logged in to Spotify, or the login lacks a permission. Log in again")
