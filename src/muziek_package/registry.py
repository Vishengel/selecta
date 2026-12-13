import importlib
from dataclasses import dataclass

from muziek_package.exceptions import ProviderNotInstalledError, UnknownProviderError
from muziek_package.provider_protocol import MusicProvider

DISTRIBUTION_NAME: str = "muziek-package"


@dataclass(frozen=True)
class _OptionalProvider:
    module: str  # Importing this module registers the provider
    extra: str


# Adapters that ship with the package but need an optional extra; imported on first use
OPTIONAL_PROVIDERS: dict[str, _OptionalProvider] = {
    "spotify": _OptionalProvider(module="muziek_package.spotify", extra="spotify"),
    "lastfm": _OptionalProvider(module="muziek_package.lastfm", extra="lastfm"),
}

_provider_classes: dict[str, type[MusicProvider]] = {}


def register_provider(name: str, provider_class: type[MusicProvider]) -> None:
    registered_class = _provider_classes.get(name)
    if registered_class is not None and registered_class is not provider_class:
        raise ValueError(f"Provider name {name!r} is already registered to {registered_class.__qualname__}")
    _provider_classes[name] = provider_class


def get_provider(name: str) -> type[MusicProvider]:
    if provider_class := _provider_classes.get(name):
        return provider_class

    optional_provider = OPTIONAL_PROVIDERS.get(name)
    if optional_provider is None:
        known_names = sorted({*_provider_classes, *OPTIONAL_PROVIDERS})
        raise UnknownProviderError(f"Unknown provider {name!r}, known providers: {', '.join(known_names)}")

    _import_optional_provider(name, optional_provider)
    if provider_class := _provider_classes.get(name):
        return provider_class
    raise UnknownProviderError(f"Module {optional_provider.module!r} did not register provider {name!r}")


def get_registered_provider_names() -> list[str]:
    return sorted(_provider_classes)


def _import_optional_provider(name: str, optional_provider: _OptionalProvider) -> None:
    try:
        importlib.import_module(optional_provider.module)
    except ModuleNotFoundError as e:
        raise ProviderNotInstalledError(
            f"Provider {name!r} needs the {optional_provider.extra!r} extra (missing module {e.name!r}). "
            f"Install it with: uv add '{DISTRIBUTION_NAME}[{optional_provider.extra}]'"
        ) from e
