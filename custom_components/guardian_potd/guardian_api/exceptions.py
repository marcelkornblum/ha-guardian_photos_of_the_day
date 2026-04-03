"""Exception types for Guardian Content API."""


class GuardianApiError(Exception):
    """Base exception for Guardian API errors."""


class GuardianAuthError(GuardianApiError):
    """Raised when the API key is invalid or unauthorized."""


class GuardianRateLimitError(GuardianApiError):
    """Raised when the API rate limit is exceeded."""
