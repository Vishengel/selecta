import pytest
from pytest_assume.plugin import assume

from muziek_package import registry
from muziek_package.exceptions import NotSupportedError, ProviderNotInstalledError, UnknownProviderError
from muziek_package.models import Capability, ProviderRef
from muziek_package.registry import get_provider, get_registered_provider_names, register_provider
from tests.conftest import FAKE_PROVIDER_NAME, FakeProvider

pytestmark = pytest.mark.usefixtures("clean_registry")


def test_get_provider_returns_registered_class() -> None:
    register_provider(FAKE_PROVIDER_NAME, FakeProvider)

    actual = get_provider(FAKE_PROVIDER_NAME)

    assume(actual is FakeProvider)
    assume(get_registered_provider_names() == [FAKE_PROVIDER_NAME])


def test_register_provider_twice_with_same_class_is_allowed() -> None:
    register_provider(FAKE_PROVIDER_NAME, FakeProvider)
    register_provider(FAKE_PROVIDER_NAME, FakeProvider)

    assert get_provider(FAKE_PROVIDER_NAME) is FakeProvider


def test_register_provider_rejects_name_taken_by_other_class() -> None:
    class OtherFakeProvider(FakeProvider):
        pass

    register_provider(FAKE_PROVIDER_NAME, FakeProvider)

    with pytest.raises(ValueError, match="already registered"):
        register_provider(FAKE_PROVIDER_NAME, OtherFakeProvider)


def test_get_provider_unknown_name_lists_known_providers() -> None:
    with pytest.raises(UnknownProviderError, match="known providers: lastfm, spotify"):
        get_provider("napster")


def test_get_provider_without_installed_extra_explains_how_to_install(monkeypatch: pytest.MonkeyPatch) -> None:
    missing_provider = registry._OptionalProvider(module="muziek_package._not_installed", extra="tidal")
    monkeypatch.setitem(registry.OPTIONAL_PROVIDERS, "tidal", missing_provider)

    with pytest.raises(ProviderNotInstalledError, match=r"muziek-package\[tidal\]"):
        get_provider("tidal")


def test_optional_provider_module_that_does_not_register_fails_loudly(monkeypatch: pytest.MonkeyPatch) -> None:
    silent_provider = registry._OptionalProvider(module="muziek_package.models", extra="tidal")
    monkeypatch.setitem(registry.OPTIONAL_PROVIDERS, "tidal", silent_provider)

    with pytest.raises(UnknownProviderError, match="did not register"):
        get_provider("tidal")


def test_fake_provider_reports_missing_capability_explicitly() -> None:
    provider = FakeProvider()

    assume(Capability.USER_PLAYLISTS not in provider.capabilities)
    with pytest.raises(NotSupportedError, match="user_playlists"):
        provider.fetch_user_playlists()
    with pytest.raises(NotSupportedError, match="artist_top_tracks"):
        provider.fetch_artist_top_tracks(ProviderRef(provider=FAKE_PROVIDER_NAME, native_id="artist-1"))
