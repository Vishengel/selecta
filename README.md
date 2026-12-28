# selecta

One Python interface for several music services, with an adapter per service. Named after the selecta, who picks the
records at a sound system.

| | Spotify | Last.fm | Tidal |
|---|---|---|---|
| Search, your top tracks, your playlists | yes | planned | planned |
| Playing music on your devices | yes, with Premium | no | no |

The core depends on no service. Each adapter is an extra:

```bash
uv add "selecta[spotify] @ git+https://github.com/Vishengel/selecta"
```

```python
from pathlib import Path

from selecta.spotify import SpotifyAppConfig, SpotifyClient, SpotifyPlayer, SpotifyProvider, make_oauth

oauth = make_oauth(SpotifyAppConfig(client_id, client_secret, redirect_uri), SpotifyPlayer.SCOPE, Path("token.json"))
client = SpotifyClient(oauth)
tracks = SpotifyProvider(client).search_tracks("dancing on my own", limit=5)
SpotifyPlayer(client).add_to_queue(tracks[0].ref, device_id)
```

For Spotify it is a layer on top of [spotipy](https://github.com/spotipy-dev/spotipy), not a replacement. It adds:

- the field names and limits of Spotify's API changes of 2026;
- shared exceptions, e.g. `RateLimitedError` with the seconds to wait, instead of a call that hangs that long;
- a login that never waits for input, so a server can use it.

## Development

```bash
uv sync --all-extras
uv run pytest
uv run pre-commit install
```
