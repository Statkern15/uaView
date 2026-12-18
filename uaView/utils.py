"""Small helpers shared across uaView modules."""

from typing import Any

SENSITIVE_KEYS = {"password", "passwd", "pwd", "secret", "token", "key", "access_token"}
MASK = "******"


def mask_sensitive(data: Any) -> Any:
    """Return a copy of data with sensitive values (passwords, tokens) masked.

    Works recursively for dicts and lists; other values are returned unchanged.
    """
    if isinstance(data, dict):
        return {
            k: (MASK if isinstance(k, str) and k.lower() in SENSITIVE_KEYS else mask_sensitive(v))
            for k, v in data.items()
        }
    if isinstance(data, list):
        return [mask_sensitive(x) for x in data]
    return data
