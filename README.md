# muziek-package (werknaam)

Eén Python-interface voor meerdere muziekdiensten (Spotify, Last.fm, later Tidal), met per dienst een adapter
als optionele extra. De kern hangt van geen enkele dienst af.

```bash
uv sync                      # alleen de kern + dev-tools
uv sync --extra spotify      # met de Spotify-adapter
uv run pytest
uv run pre-commit install
```

De volledige README (wat het package wel en niet is, tabel per provider) volgt.
