from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

# ponytail: Atkinson only — swap to hitherdither if you need more algorithms
_ATKINSON_KERNEL = (
    (1, 0, 1 / 8),
    (-1, 1, 1 / 8),
    (0, 1, 1 / 8),
    (1, 1, 1 / 8),
    (-2, 2, 1 / 8),
    (-1, 2, 1 / 8),
    (0, 2, 1 / 8),
    (1, 2, 1 / 8),
)


def _atkinson(gray: Image.Image) -> Image.Image:
    src = gray.convert("L")
    w, h = src.size
    pixels = src.load()
    out = Image.new("1", (w, h))
    opx = out.load()

    for y in range(h):
        for x in range(w):
            old = pixels[x, y]
            new = 255 if old >= 128 else 0
            opx[x, y] = 0 if new == 0 else 255
            err = (old - new) / 8.0
            for dx, dy, weight in _ATKINSON_KERNEL:
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h:
                    pixels[nx, ny] = max(0, min(255, int(pixels[nx, ny] + err * weight * 8)))

    return out


def _dither(gray: Image.Image, method: str) -> Image.Image:
    method = method.lower()
    if method == "atkinson":
        return _atkinson(gray)
    if method == "threshold":
        return gray.point(lambda p: 0 if p < 128 else 255, mode="1")
    if method == "ordered":
        return gray.convert("1", dither=Image.Dither.ORDERED)
    return gray.convert("1", dither=Image.Dither.FLOYDSTEINBERG)


def prepare_for_print(
    source: str | Path,
    *,
    width_px: int = 384,
    dither: str = "floyd-steinberg",
    gamma: float = 1.15,
    contrast: float = 1.08,
    max_height_px: int | None = None,
) -> Image.Image:
    """Resize, lightly process, and dither for 1-bit thermal output."""
    img = Image.open(source)
    img = ImageOps.exif_transpose(img).convert("RGB")

    # Fit to receipt width; photobooth strips are usually portrait.
    ratio = width_px / img.width
    height = int(img.height * ratio)
    if max_height_px and height > max_height_px:
        ratio = max_height_px / img.height
        width_px = int(img.width * ratio)
        height = max_height_px
    img = img.resize((width_px, height), Image.Resampling.LANCZOS)

    gray = ImageOps.grayscale(img)
    if gamma != 1.0:
        gray = ImageEnhance.Brightness(gray).enhance(gamma)
    if contrast != 1.0:
        gray = ImageEnhance.Contrast(gray).enhance(contrast)

    return _dither(gray, dither)


def save_preview(bitmap: Image.Image, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    bitmap.save(path)
    return path


if __name__ == "__main__":
    # ponytail: runnable check without camera or printer
    from booth.config import ROOT, load

    cfg = load()
    test = ROOT / "captures" / "_test_gradient.png"
    test.parent.mkdir(parents=True, exist_ok=True)
    g = Image.linear_gradient("L").resize((200, 400))
    g.save(test)
    out = prepare_for_print(test, width_px=cfg.print.width_px, dither=cfg.print.dither)
    preview = ROOT / "output" / "selfcheck.png"
    save_preview(out, preview)
    assert out.mode == "1" and out.width == cfg.print.width_px
    print(f"selfcheck ok -> {preview}")
