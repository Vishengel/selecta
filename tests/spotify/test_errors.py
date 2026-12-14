import pytest
from pytest_assume.plugin import assume
from requests import ConnectionError as RequestsConnectionError
from spotipy import SpotifyException, SpotifyOauthError

from muziek_package.exceptions import NotAuthorizedError, ProviderError, QuotaExceededError, RateLimitedError
from muziek_package.spotify.errors import call_spotify, spotify_exception_to_provider_error


def make_spotify_exception(
    http_status: int, reason: str | None = None, headers: dict[str, str] | None = None
) -> SpotifyException:
    return SpotifyException(http_status, -1, "https://api.spotify.com/v1/me:\n some message", reason, headers)


def test_rate_limit_carries_retry_after_seconds():
    error = spotify_exception_to_provider_error(make_spotify_exception(429, headers={"Retry-After": "12"}))

    assume(isinstance(error, RateLimitedError))
    assume(isinstance(error, RateLimitedError) and error.retry_after == 12.0)


@pytest.mark.parametrize("headers", [None, {}, {"Retry-After": "Wed, 21 Oct 2026 07:28:00 GMT"}])
def test_rate_limit_without_usable_retry_after_gives_none(headers: dict[str, str] | None):
    error = spotify_exception_to_provider_error(make_spotify_exception(429, headers=headers))

    assert isinstance(error, RateLimitedError) and error.retry_after is None


@pytest.mark.parametrize("http_status", [403, 429])
def test_quota_exceeded_reason_wins_over_status(http_status: int):
    error = spotify_exception_to_provider_error(make_spotify_exception(http_status, reason="QUOTA_EXCEEDED"))

    assert isinstance(error, QuotaExceededError)


def test_unauthorized_status_gives_not_authorized():
    assert isinstance(spotify_exception_to_provider_error(make_spotify_exception(401)), NotAuthorizedError)


def test_other_status_gives_generic_provider_error():
    error = spotify_exception_to_provider_error(make_spotify_exception(404))

    assert type(error) is ProviderError


def test_call_spotify_returns_result():
    assert call_spotify(lambda: {"ok": True}) == {"ok": True}


def test_call_spotify_translates_and_chains_spotify_exception():
    def fail() -> None:
        raise make_spotify_exception(401)

    with pytest.raises(NotAuthorizedError) as exc_info:
        call_spotify(fail)
    assert isinstance(exc_info.value.__cause__, SpotifyException)


def test_call_spotify_translates_oauth_error():
    def fail() -> None:
        raise SpotifyOauthError("refused", error="invalid_client", error_description="Invalid client secret")

    with pytest.raises(NotAuthorizedError, match="Invalid client secret"):
        call_spotify(fail)


def test_call_spotify_translates_network_error():
    def fail() -> None:
        raise RequestsConnectionError("no route")

    with pytest.raises(ProviderError, match="Could not reach Spotify"):
        call_spotify(fail)
