"""Ask every laptop in parallel and say clearly which ones did not answer."""

from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor

from pydantic import BaseModel, ConfigDict

from .models import SearchQuery, Sighting

Fetch = Callable[[str, SearchQuery], list[Sighting]]


class SearchResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    sightings: tuple[Sighting, ...]
    answered: tuple[str, ...]
    unavailable: tuple[str, ...]
    answer_bytes: int

    @property
    def complete(self) -> bool:
        return not self.unavailable


def ask(
    query: SearchQuery,
    nodes: Mapping[str, str | None],
    fetch: Fetch,
    *,
    max_parallel: int = 8,
) -> SearchResult:
    """``nodes`` maps node ID to endpoint, or None when it is already known offline."""
    reachable = {node: endpoint for node, endpoint in nodes.items() if endpoint}
    unavailable = [node for node, endpoint in nodes.items() if not endpoint]
    found: list[Sighting] = []
    answered: list[str] = []
    size = 0
    if reachable:
        with ThreadPoolExecutor(min(max_parallel, len(reachable))) as pool:
            jobs = {node: pool.submit(fetch, url, query) for node, url in reachable.items()}
        for node, job in jobs.items():
            try:
                rows = [Sighting.model_validate(row) for row in job.result()]
                if any(row.node_id != node for row in rows):
                    raise ValueError("answer belongs to another node")
            except Exception:  # noqa: BLE001 - one bad laptop must not hide the others
                unavailable.append(node)
                continue
            answered.append(node)
            found.extend(rows)
            size += sum(len(row.model_dump_json()) for row in rows)
    found.sort(key=lambda row: (-row.last_seen_ms, row.node_id, row.local_track_id))
    return SearchResult(
        # Each laptop already limits its own answer. Cutting again here could hide a whole laptop.
        sightings=tuple(found),
        answered=tuple(sorted(answered)),
        unavailable=tuple(sorted(unavailable)),
        answer_bytes=size,
    )
