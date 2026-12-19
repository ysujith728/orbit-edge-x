"""Deterministic pixel fixture and independent baseline detector."""


def synthetic_frame(sequence: int, width: int = 64, height: int = 48) -> bytes:
    if width < 8 or height < 8:
        raise ValueError("frame must be at least 8 by 8")
    pixels = bytearray(width * height)
    position = sequence % (width - 7)
    vertical = height // 2 - 4
    for row in range(vertical, vertical + 8):
        offset = row * width + position
        pixels[offset:offset + 8] = bytes([240]) * 8
    return bytes(pixels)


def count_bright_pixels(frame: bytes, threshold: int = 200) -> int:
    return sum(pixel >= threshold for pixel in frame)

