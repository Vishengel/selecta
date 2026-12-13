import pytest
from pytest_assume.plugin import assume

from muziek_package.models import ProviderRef
from tests.conftest import make_track


def test_provider_ref_round_trips_native_id_with_colons() -> None:
    expected = ProviderRef(provider="spotify", native_id="spotify:track:4uLU6hMCjMI75M1A2tKUQC")

    actual = ProviderRef.from_string(str(expected))

    assert actual == expected


@pytest.mark.parametrize("value", ["spotify", "spotify:", ":abc", ""])
def test_provider_ref_from_string_rejects_incomplete_value(value: str) -> None:
    with pytest.raises(ValueError, match="Expected"):
        ProviderRef.from_string(value)


def test_is_same_recording_matches_on_isrc_across_providers() -> None:
    spotify_track = make_track("abc", isrc="USUM71703861", provider="spotify")
    tidal_track = make_track("123", isrc="usum71703861", provider="tidal")
    other_track = make_track("456", isrc="GBAYE0601498", provider="tidal")

    assume(spotify_track.is_same_recording(tidal_track))
    assume(not spotify_track.is_same_recording(other_track))


def test_is_same_recording_without_isrc_only_matches_same_ref() -> None:
    track = make_track("abc")
    other_track = make_track("def")

    assume(track.is_same_recording(make_track("abc")))
    assume(not track.is_same_recording(other_track))
