import logging
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from spotipy import CacheFileHandler, SpotifyOAuth

from selecta.exceptions import NotAuthorizedError
from selecta.spotify.errors import call_spotify_safely_twice

logger = logging.getLogger(__name__)

DEFAULT_TOKEN_FILE_NAME: str = "credentials"


@dataclass(frozen=True)
class SpotifyAppConfig:
    client_id: str
    client_secret: str
    redirect_uri: str


def get_token_path(token_dir: Path, user_id: str | None = None) -> Path:
    # One token file per user, so a server can act for several accounts; without a user id it is the app owner's
    file_name = f"{DEFAULT_TOKEN_FILE_NAME}_{user_id}" if user_id else DEFAULT_TOKEN_FILE_NAME
    return token_dir / file_name


def make_oauth(config: SpotifyAppConfig, scope: Iterable[str], token_path: Path) -> SpotifyOAuth:
    # Without open_browser=False spotipy starts an interactive login when the token is missing, which hangs a server
    return SpotifyOAuth(
        client_id=config.client_id,
        client_secret=config.client_secret,
        redirect_uri=config.redirect_uri,
        scope=list(scope),
        cache_handler=CacheFileHandler(cache_path=str(token_path)),
        open_browser=False,
    )


def is_logged_in(oauth: SpotifyOAuth) -> bool:
    # validate_token rejects a token that lacks a requested scope and renews an expired one without any prompt
    token_info = oauth.cache_handler.get_cached_token()
    try:
        return call_spotify_safely_twice(lambda: oauth.validate_token(token_info)) is not None
    except NotAuthorizedError:
        logger.warning("Spotify refused to renew the token; the user needs to log in again")
        return False
