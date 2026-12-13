from muziek_package.models import Capability


class ProviderError(Exception):
    pass


class NotAuthorizedError(ProviderError):
    pass


class QuotaExceededError(ProviderError):
    pass


class RateLimitedError(ProviderError):
    def __init__(self, message: str, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after  # Seconds to wait as reported by the service, None if it gave no hint


class NotSupportedError(ProviderError):
    def __init__(self, provider: str, capability: Capability) -> None:
        super().__init__(f"Provider {provider!r} does not support {capability.value!r}")
        self.provider = provider
        self.capability = capability


class UnknownProviderError(LookupError):
    pass


class ProviderNotInstalledError(ImportError):
    pass
