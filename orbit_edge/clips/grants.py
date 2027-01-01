"""Signed permission to open one camera for a short time.

The Head signs and the laptop checks. The join token itself never reaches the browser.
"""

import hmac
from dataclasses import dataclass
from hashlib import sha256
from typing import Literal
from urllib.parse import parse_qs, urlencode

MAX_CLIP_MS = 61_000
FIELDS = ("kind", "camera", "since", "until", "expires")


class GrantError(PermissionError):
    """The link is missing, changed or out of date."""


@dataclass(frozen=True)
class Grant:
    kind: Literal["clip", "live", "ghost"]
    camera_id: str
    since_ms: int
    until_ms: int
    expires_ms: int


def _sign(token: str, values: tuple[str, ...]) -> str:
    if not token:
        raise ValueError("a nonempty token is required")
    key = hmac.new(token.encode(), b"orbit-edge clip link v1", sha256).digest()
    return hmac.new(key, "\n".join(values).encode(), sha256).hexdigest()


def write_grant(token: str, grant: Grant) -> str:
    """Return the query string for one grant."""
    if grant.kind == "clip" and not 0 <= grant.until_ms - grant.since_ms <= MAX_CLIP_MS:
        raise ValueError("a clip covers at most one minute")
    values = (
        grant.kind, grant.camera_id, str(grant.since_ms), str(grant.until_ms),
        str(grant.expires_ms),
    )
    return urlencode([*zip(FIELDS, values, strict=True), ("sig", _sign(token, values))])


def read_grant(token: str, query: str, now_ms: int) -> tuple[Grant, dict[str, str]]:
    """Check the signature before trusting any field. Extra values are returned unsigned."""
    try:
        items = {key: value for key, (value,) in parse_qs(query, max_num_fields=8).items()}
        values = tuple(items.pop(name) for name in FIELDS)
        supplied = items.pop("sig")
    except (KeyError, ValueError) as error:
        raise GrantError("incomplete link") from error
    if not hmac.compare_digest(supplied.encode(), _sign(token, values).encode()):
        raise GrantError("changed link")
    kind, camera_id, since, until, expires = values
    grant = Grant(kind, camera_id, int(since), int(until), int(expires))
    if now_ms > grant.expires_ms:
        raise GrantError("expired link")
    return grant, items
