import json
import time
from pathlib import Path

import pytest
from pytest_assume.plugin import assume
from requests import ConnectionError as RequestsConnectionError
from spotipy import SpotifyOAuth, SpotifyOauthError

from muziek_package.exceptions import ProviderError
from muziek_package.spotify.auth import SpotifyAppConfig, get_token_path, is_logged_in, make_oauth

SCOPE: list[str] = ["user-top-read", "playlist-read-private"]
APP_CONFIG: SpotifyAppConfig = SpotifyAppConfig(
    client_id="client-id",
    client_secret="client-secret",
    redirect_uri="http://127.0.0.1:8000/callback",
)


def write_token(token_path: Path, scope: list[str], expires_in_seconds: int) -> None:
    token_info = {
        "access_token": "access",
        "refresh_token": "refresh",
        "scope": " ".join(scope),
        "expires_at": int(time.time()) + expires_in_seconds,
    }
    token_path.write_text(json.dumps(token_info), encoding="utf-8")


def make_test_oauth(tmp_path: Path) -> SpotifyOAuth:
    return make_oauth(config=APP_CONFIG, scope=SCOPE, token_path=get_token_path(tmp_path, "user-1"))


def test_token_path_per_user():
    assume(get_token_path(Path("cache"), "user-1") == Path("cache/credentials_user-1"))
    assume(get_token_path(Path("cache")) == Path("cache/credentials"))


def test_oauth_never_opens_a_browser(tmp_path: Path):
    assert make_test_oauth(tmp_path).open_browser is False


def test_valid_token_is_logged_in(tmp_path: Path):
    write_token(get_token_path(tmp_path, "user-1"), scope=SCOPE, expires_in_seconds=3600)

    assert is_logged_in(make_test_oauth(tmp_path))


def test_missing_token_is_not_logged_in(tmp_path: Path):
    assert not is_logged_in(make_test_oauth(tmp_path))


def test_unreadable_token_is_not_logged_in(tmp_path: Path):
    get_token_path(tmp_path, "user-1").write_text("not json", encoding="utf-8")

    assert not is_logged_in(make_test_oauth(tmp_path))


def test_token_without_requested_scope_is_not_logged_in(tmp_path: Path):
    write_token(get_token_path(tmp_path, "user-1"), scope=SCOPE[:1], expires_in_seconds=3600)

    assert not is_logged_in(make_test_oauth(tmp_path))


def test_expired_token_is_renewed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    write_token(get_token_path(tmp_path, "user-1"), scope=SCOPE, expires_in_seconds=-60)
    refreshed_tokens: list[str] = []

    def fake_refresh(_oauth: SpotifyOAuth, refresh_token: str) -> dict[str, str]:
        refreshed_tokens.append(refresh_token)
        return {"access_token": "new-access", "scope": " ".join(SCOPE)}

    monkeypatch.setattr(SpotifyOAuth, "refresh_access_token", fake_refresh)

    assume(is_logged_in(make_test_oauth(tmp_path)))
    assume(refreshed_tokens == ["refresh"])


def test_revoked_refresh_token_is_not_logged_in(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    write_token(get_token_path(tmp_path, "user-1"), scope=SCOPE, expires_in_seconds=-60)

    def fake_refresh(_oauth: SpotifyOAuth, _refresh_token: str) -> dict[str, str]:
        raise SpotifyOauthError("Refresh token revoked", error="invalid_grant")

    monkeypatch.setattr(SpotifyOAuth, "refresh_access_token", fake_refresh)

    assert not is_logged_in(make_test_oauth(tmp_path))


def test_unreachable_spotify_is_an_error_not_a_logout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    write_token(get_token_path(tmp_path, "user-1"), scope=SCOPE, expires_in_seconds=-60)

    def fake_refresh(_oauth: SpotifyOAuth, _refresh_token: str) -> dict[str, str]:
        raise RequestsConnectionError("no network")

    monkeypatch.setattr(SpotifyOAuth, "refresh_access_token", fake_refresh)

    with pytest.raises(ProviderError):
        is_logged_in(make_test_oauth(tmp_path))
