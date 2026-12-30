"""Name the dominant colour of a detection. Uncertain crops return None."""

from __future__ import annotations

from typing import Any

HUES = (
    ("red", 15), ("orange", 40), ("yellow", 70), ("green", 165),
    ("blue", 255), ("purple", 300), ("pink", 335), ("red", 361),
)
COLOURS = tuple(dict.fromkeys(name for name, _ in HUES)) + ("black", "white", "grey")


def dominant_colour(
    pixels: Any,
    bbox: tuple[float, float, float, float],
    label: str,
    *,
    min_share: float = 0.4,
) -> str | None:
    """Classify a BGR crop. For people, look at the upper clothing only."""
    import numpy as np

    height, width = pixels.shape[:2]
    x1, y1, x2, y2 = bbox
    w, h = x2 - x1, y2 - y1
    top, bottom = (0.2, 0.55) if label == "person" else (0.2, 0.8)
    left, right = max(0, int(x1 + 0.25 * w)), min(width, int(x2 - 0.25 * w) + 1)
    upper, lower = max(0, int(y1 + top * h)), min(height, int(y1 + bottom * h) + 1)
    crop = pixels[upper:lower, left:right]
    if crop.size == 0:
        return None
    step = max(1, int((crop.shape[0] * crop.shape[1] / 4_096) ** 0.5))
    sample = crop[::step, ::step].reshape(-1, 3).astype("float32") / 255
    blue, green, red = sample[:, 0], sample[:, 1], sample[:, 2]
    high, low = sample.max(axis=1), sample.min(axis=1)
    spread = high - low
    safe = np.where(spread == 0, 1, spread)
    hue = np.where(
        high == red,
        (green - blue) / safe % 6,
        np.where(high == green, (blue - red) / safe + 2, (red - green) / safe + 4),
    ) * 60
    saturation = np.where(high == 0, 0, spread / np.where(high == 0, 1, high))

    names = np.empty(len(sample), dtype="<U8")
    lower_bound = 0
    for name, upper_bound in HUES:
        names[(hue >= lower_bound) & (hue < upper_bound)] = name
        lower_bound = upper_bound
    grey = saturation < 0.2
    names[grey] = "grey"
    names[grey & (high > 0.8)] = "white"
    names[high < 0.2] = "black"
    values, counts = np.unique(names, return_counts=True)
    best = int(counts.argmax())
    return str(values[best]) if counts[best] / len(sample) >= min_share else None
