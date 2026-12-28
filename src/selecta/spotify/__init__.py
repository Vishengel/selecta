from selecta.registry import register_provider
from selecta.spotify.auth import SpotifyAppConfig, get_token_path, make_oauth
from selecta.spotify.client import SpotifyClient
from selecta.spotify.player import SpotifyPlayer
from selecta.spotify.provider import SpotifyProvider
from selecta.spotify.response_models import PROVIDER_NAME

__all__ = ["SpotifyAppConfig", "SpotifyClient", "SpotifyPlayer", "SpotifyProvider", "get_token_path", "make_oauth"]

register_provider(PROVIDER_NAME, SpotifyProvider)
