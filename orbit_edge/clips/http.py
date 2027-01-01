"""Answer signed picture requests on the laptop that owns the camera."""

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from .ghost import GhostMaker
from .grants import GrantError, read_grant
from .store import ClipStore, Picture

INDEX, PICTURE, GHOST = "/v1/clips/index", "/v1/clips/picture", "/v1/clips/ghost"
# A ghost link can never open the real picture.
ALLOWED = {"clip": {INDEX, PICTURE}, "live": {PICTURE}, "ghost": {GHOST}}


@dataclass(frozen=True)
class Reply:
    status: int
    body: bytes
    content_type: str = "application/json"
    headers: dict[str, str] = field(default_factory=dict)


# The signature is the permission, so any page that holds a valid link may read the answer.
OPEN = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Expose-Headers": "X-Orbit-At, X-Orbit-Boxes, X-Orbit-Synthetic",
    "Cache-Control": "no-store",
}


def _json(status: int, data: dict) -> Reply:
    return Reply(status, json.dumps(data).encode(), headers=OPEN)


class ClipRoutes:
    def __init__(
        self, store: ClipStore, token: str, clock_ms: Callable[[], int],
        ghost: GhostMaker | None = None,
    ) -> None:
        self._store = store
        self._token = token
        self._clock_ms = clock_ms
        self._ghost = ghost

    def get(self, target: str) -> Reply:
        parts = urlsplit(target)
        if parts.path not in {INDEX, PICTURE, GHOST}:
            return _json(404, {"error": "not found"})
        now = self._clock_ms()
        try:
            grant, extra = read_grant(self._token, parts.query, now)
        except GrantError as error:
            return _json(403, {"error": str(error)})
        if parts.path not in ALLOWED.get(grant.kind, ()):
            return _json(403, {"error": "this link does not open that"})
        if grant.kind != "clip":
            picture = self._store.newest(grant.camera_id, now)
            after = extra.get("after")
            if grant.kind == "ghost":
                return self._figures(grant.camera_id, picture, after)
            if picture and after == str(picture.at_ms):
                return Reply(204, b"", headers=OPEN)
            return self._picture(picture)
        pictures = self._store.between(grant.camera_id, grant.since_ms, grant.until_ms, now)
        if parts.path == INDEX:
            return _json(200, {
                "schema_version": 1, "at_ms": [picture.at_ms for picture in pictures],
                "keep_ms": self._store.keep_ms, "synthetic": self._store.synthetic,
            })
        try:
            wanted = int(extra["at"])
        except (KeyError, ValueError):
            return _json(400, {"error": "name a time"})
        nearest = min(pictures, key=lambda picture: abs(picture.at_ms - wanted), default=None)
        return self._picture(nearest)

    def _figures(self, camera_id: str, picture: Picture | None, after: str | None) -> Reply:
        if self._ghost is None:
            return _json(501, {"error": "this laptop has no pose model"})
        if picture is None:
            return _json(404, {"error": "no picture"})
        view = self._ghost.describe(camera_id, picture)
        if after == str(view["at_ms"]):
            return Reply(204, b"", headers=OPEN)
        answer = _json(200, view | {"synthetic": self._store.synthetic})
        self._store.note_sent(len(answer.body))
        return answer

    def _picture(self, picture: Picture | None) -> Reply:
        if picture is None:
            return _json(404, {"error": "no picture"})
        self._store.note_sent(len(picture.jpeg))
        return Reply(200, picture.jpeg, "image/jpeg", OPEN | {
            "X-Orbit-At": str(picture.at_ms),
            "X-Orbit-Boxes": json.dumps([box.as_dict() for box in picture.boxes]),
            "X-Orbit-Synthetic": "true" if self._store.synthetic else "false",
        })
