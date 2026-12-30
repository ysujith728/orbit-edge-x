"""Rule-based parser for short questions. Words it cannot use are reported back."""

import re
from dataclasses import dataclass

from .colour import COLOURS
from .models import SearchQuery

DEFAULT_WINDOW_MS = 10 * 60_000
UNITS = {"second": 1_000, "sec": 1_000, "minute": 60_000, "min": 60_000, "hour": 3_600_000}
WORDS = {
    "person": ("person",), "people": ("person",), "man": ("person",), "woman": ("person",),
    "bag": ("backpack", "handbag", "suitcase"), "backpack": ("backpack",),
    "rucksack": ("backpack",), "handbag": ("handbag",), "suitcase": ("suitcase",),
    "luggage": ("suitcase",), "phone": ("cell phone",), "laptop": ("laptop",),
    "umbrella": ("umbrella",), "bottle": ("bottle",), "car": ("car",), "bus": ("bus",),
    "truck": ("truck",), "motorcycle": ("motorcycle",), "motorbike": ("motorcycle",),
    "bicycle": ("bicycle",), "bike": ("bicycle", "motorcycle"),
    "vehicle": ("car", "bus", "truck", "motorcycle"), "dog": ("dog",), "cat": ("cat",),
}
FILLER = {
    "a", "an", "the", "find", "show", "me", "where", "is", "was", "in", "for", "any",
    "last", "past", "with", "of", "my", "did", "you", "see", "seen", "from", "all", "and",
}
WINDOW = re.compile(r"\b(?:last|past)\s+(\d{1,4})?\s*(second|sec|minute|min|hour)s?\b")


@dataclass(frozen=True)
class ParsedPhrase:
    query: SearchQuery
    ignored: tuple[str, ...]


def parse_phrase(text: str, now_ms: int) -> ParsedPhrase:
    """Turn "red backpack last 10 minutes" into a bounded query."""
    if not text.strip() or len(text) > 200:
        raise ValueError("ask with 1 to 200 characters")
    lowered = text.lower()
    window = DEFAULT_WINDOW_MS
    match = WINDOW.search(lowered)
    if match:
        window = int(match.group(1) or 1) * UNITS[match.group(2)]
        if window == 0:
            raise ValueError("time window must be positive")
        lowered = lowered[: match.start()] + " " + lowered[match.end() :]
    labels: list[str] = []
    colours: list[str] = []
    ignored: list[str] = []
    for word in re.findall(r"[a-z0-9]+", lowered):
        singular = word[:-1] if word.endswith("s") and word not in WORDS else word
        if singular in WORDS:
            labels.extend(WORDS[singular])
        elif word in COLOURS or word == "gray":
            colours.append("grey" if word == "gray" else word)
        elif word not in FILLER:
            ignored.append(word)
    if not labels and not colours:
        raise ValueError("name an object or a colour, for example: red backpack")
    if len(set(colours)) > 1:
        raise ValueError("ask for one colour at a time")
    return ParsedPhrase(
        SearchQuery(
            labels=tuple(dict.fromkeys(labels)),
            colour=colours[0] if colours else None,
            since_ms=max(0, now_ms - window),
            until_ms=now_ms,
        ),
        tuple(ignored),
    )
