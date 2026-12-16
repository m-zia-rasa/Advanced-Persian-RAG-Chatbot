"""Security errors. Messages are deliberately generic: they must not reveal what exists."""


class AuthenticationError(Exception):
    """The caller could not be authenticated (HTTP 401)."""


class AccessDenied(Exception):
    """Authenticated, but not allowed (HTTP 403). Same message whether the thing exists or not."""


class TenantSelectionRequired(Exception):
    """The user belongs to several tenants and did not choose one (HTTP 400)."""
