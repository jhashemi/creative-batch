"""Builds the placeholder fixtures.

These are stand-ins, not Larry's files. They let the structural tests run.
Larry's real swipe file, product shots and labeled golden set go in fixtures/larry/
(see fixtures/README.md); the tests that need them stay blocked until then.
"""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "fixtures"

PALETTE = [
    (34, 85, 51), (200, 60, 50), (40, 90, 170), (230, 190, 60), (120, 70, 150),
    (240, 140, 40), (90, 90, 90), (20, 20, 20), (235, 235, 230), (150, 100, 60),
]
SIZES = [(240, 300), (300, 300), (240, 427), (400, 266)]


def _tile(path, label, color, size):
    img = Image.new("RGB", size, color)
    draw = ImageDraw.Draw(img)
    w, h = size
    draw.rectangle([8, 8, w - 9, h - 9], outline=(255, 255, 255), width=2)
    draw.text((16, 16), "PLACEHOLDER", fill=(255, 255, 255))
    draw.text((16, 32), label, fill=(255, 255, 255))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def _set(folder, prefix, count, offset=0):
    for i in range(count):
        n = i + 1
        color = PALETTE[(i + offset) % len(PALETTE)]
        # vary the shade so every image hashes differently
        color = tuple(min(255, c + 7 * i) for c in color)
        _tile(FIX / folder / f"{prefix}{n:02d}.png", f"{prefix}{n:02d}", color, SIZES[i % len(SIZES)])


def ensure():
    if not (FIX / "swipe").exists():
        _set("swipe", "ref", 20)
    if not (FIX / "product").exists():
        _set("product", "grip-guard-", 3, offset=3)
    if not (FIX / "standin-renders").exists():
        _set("standin-renders", "render-", 5, offset=5)
    if not (FIX / "swipe-b").exists():
        _set("swipe-b", "ref", 12, offset=2)
    if not (FIX / "product-b").exists():
        _set("product-b", "product-b-", 2, offset=7)


if __name__ == "__main__":
    ensure()
    print("fixtures ready in", FIX)
