import logging
from collections.abc import Callable, Mapping

from requests import (
    ConnectionError as RequestsConnectionError,
    RequestException,
    Timeout,
)
from spotipy import SpotifyException, SpotifyOauthError

from selecta.exceptions import NotAuthorizedError, ProviderError, QuotaExceededError, RateLimitedError

logger = logging.getLogger(__name__)

QUOTA_EXCEEDED_REASON: str = "QUOTA_EXCEEDED"
RETRY_AFTER_HEADER: str = "Retry-After"
UNAUTHORIZED_STATUS: int = 401
TOO_MANY_REQUESTS_STATUS: int = 429


def call_spotify[ResultT](function: Callable[[], ResultT]) -> ResultT:
    """Run a spotipy call and turn its errors into the package's shared exceptions."""
    try:
        return function()
    except SpotifyException as e:
        logger.warning("Spotify refused the request: %r", e)
        raise spotify_exception_to_provider_error(e) from e
    except SpotifyOauthError as e:
        # Spotify was reached, but refused to issue or renew a token, e.g. after the client secret changed
        logger.warning("Spotify refused the login: %r", e)
        raise NotAuthorizedError(
            f"Spotify refused the login ({e.error_description or e.error}). "
            "Check the client id and secret, or log in again"
        ) from e
    except RequestException as e:
        logger.warning("Could not reach Spotify: %r", e)
        raise ProviderError(f"Could not reach Spotify ({type(e).__name__})") from e


def call_spotify_safely_twice[ResultT](function: Callable[[], ResultT]) -> ResultT:
    """Like call_spotify, but tries once more after a dropped connection. Only for what may happen twice."""

    def call_twice_if_disconnected() -> ResultT:
        try:
            return function()
        except (RequestsConnectionError, Timeout):
            # Spotify drops connections that lay idle
            return function()

    return call_spotify(call_twice_if_disconnected)


def spotify_exception_to_provider_error(exception: SpotifyException) -> ProviderError:
    details = f"({exception.http_status}): {exception.reason or exception.msg}"
    # Checked before the status, because the status code of a quota error is not documented
    if _is_quota_exceeded(exception):
        return QuotaExceededError(f"Spotify app quota exceeded {details}. Wait for the quota to reset")
    if exception.http_status == TOO_MANY_REQUESTS_STATUS:
        retry_after = _get_retry_after_seconds(exception.headers)
        return RateLimitedError(f"Spotify rate limit reached {details}", retry_after=retry_after)
    if exception.http_status == UNAUTHORIZED_STATUS:
        return NotAuthorizedError(f"Spotify rejected the access token {details}. Log in again")
    return ProviderError(f"Spotify refused the request {details}")


def _is_quota_exceeded(exception: SpotifyException) -> bool:
    texts = (exception.reason, exception.msg)
    return any(isinstance(text, str) and QUOTA_EXCEEDED_REASON in text.upper() for text in texts)


def _get_retry_after_seconds(headers: Mapping[str, str] | None) -> float | None:
    # spotipy gives no headers when its own retries ran out, so there may be no hint
    retry_after = (headers or {}).get(RETRY_AFTER_HEADER)
    if retry_after is None:
        return None
    try:
        return float(retry_after)
    except ValueError:
        logger.warning("Ignoring Retry-After header that is not a number of seconds: %r", retry_after)
        return None
