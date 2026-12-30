"""Opt-in visual detector (+ optional OCR) for tilted white-pill @username promo stickers.

Used when ``content_filter_options.block_sticker_ads`` is enabled to catch
shoutout-for-shoutout (S4S) promo images whose ``@handle`` is baked into the
image pixels rather than the post caption.
"""

from __future__ import annotations

import logging
import pathlib
import re
import shutil
import subprocess
import tempfile

log = logging.getLogger("shared")

_MAX_SCAN_WIDTH = 480
_MIN_FG_ON_BG_PTS = 120
_MIN_BG_RATIO = 0.20
_MIN_STROKES = 12
_MIN_BOX_WIDTH = 40
_HANDLE_RE = re.compile(r"@([a-z0-9][a-z0-9._-]{2,})")


def _is_of_blue(r: int, g: int, b: int) -> bool:
    return b > 150 and g > 90 and r < 75 and (b - r) > 105 and (b - g) > 15


def _is_hot_pink(r: int, g: int, b: int) -> bool:
    return r > 205 and b > 175 and g < 115 and (r - g) > 100 and (b - g) > 80


def _is_near_white(r: int, g: int, b: int) -> bool:
    return r > 225 and g > 225 and b > 225


def _decode_rgb(path: pathlib.Path) -> tuple[bytes, int, int] | None:
    """Decode an image to downscaled RGB24 bytes via PyAV (already installed with aiortc)."""
    try:
        import av
    except ImportError:
        return None
    try:
        with av.open(str(path)) as container:
            frame = next(container.decode(video=0))
            w, h = frame.width, frame.height
            if w <= 0 or h <= 0:
                return None
            if w > _MAX_SCAN_WIDTH:
                nh = max(1, int(h * _MAX_SCAN_WIDTH / w))
                rgb = frame.reformat(width=_MAX_SCAN_WIDTH, height=nh, format="rgb24")
            else:
                rgb = frame.to_rgb()
            return bytes(rgb.planes[0]), rgb.width, rgb.height
    except (OSError, ValueError, StopIteration, RuntimeError) as exc:
        log.debug(f"sticker_ads: could not decode {path.name}: {exc}")
        return None


def _detect_pill_box(
    raw: bytes,
    w: int,
    h: int,
    is_fg,
    is_bg,
) -> tuple[int, int, int, int] | None:
    stride = w * 3
    pts: list[tuple[int, int]] = []
    for y in range(4, h - 4):
        row = y * stride
        for x in range(4, w - 4):
            i = row + x * 3
            if not is_fg(raw[i], raw[i + 1], raw[i + 2]):
                continue
            for dy, dx in ((-4, 0), (4, 0), (0, -4), (0, 4)):
                ni = (y + dy) * stride + (x + dx) * 3
                if is_bg(raw[ni], raw[ni + 1], raw[ni + 2]):
                    pts.append((x, y))
                    break

    if len(pts) < _MIN_FG_ON_BG_PTS:
        return None

    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    bw = max(xs) - min(xs) + 1
    bh = max(ys) - min(ys) + 1
    if bw < _MIN_BOX_WIDTH:
        return None

    x0, x1 = max(0, min(xs) - 4), min(w - 1, max(xs) + 4)
    y0, y1 = max(0, min(ys) - 4), min(h - 1, max(ys) + 4)

    box_bg = 0
    box_total = 0
    for y in range(y0, y1 + 1, 2):
        row = y * stride
        for x in range(x0, x1 + 1, 2):
            i = row + x * 3
            box_total += 1
            if is_bg(raw[i], raw[i + 1], raw[i + 2]):
                box_bg += 1
    if box_bg / max(1, box_total) < _MIN_BG_RATIO:
        return None

    strokes = 0
    step_y = max(1, bh // 10)
    for y in range(y0, y1 + 1, step_y):
        row = y * stride
        prev_fg = False
        for x in range(x0, x1 + 1):
            i = row + x * 3
            fg = is_fg(raw[i], raw[i + 1], raw[i + 2])
            if fg and not prev_fg:
                strokes += 1
            prev_fg = fg
    if strokes < _MIN_STROKES:
        return None

    return (x0, y0, x1, y1)


def detect_mention_sticker_box(
    raw: bytes, w: int, h: int
) -> tuple[int, int, int, int] | None:
    """Return ``(x0, y0, x1, y1)`` of a white/blue or pink/white promo pill sticker, or ``None``."""
    if w < 16 or h < 16 or len(raw) < w * h * 3:
        return None
    return _detect_pill_box(raw, w, h, _is_of_blue, _is_near_white) or _detect_pill_box(
        raw, w, h, _is_near_white, _is_hot_pink
    )


def has_mention_sticker(path: pathlib.Path | str) -> bool:
    """Fast visual pre-filter: True if *path* contains a white-pill + OF-blue mention sticker."""
    decoded = _decode_rgb(pathlib.Path(path))
    if decoded is None:
        return False
    return detect_mention_sticker_box(*decoded) is not None


def _ocr_crop_with_tesseract(
    raw: bytes, w: int, box: tuple[int, int, int, int]
) -> str | None:
    tesseract = shutil.which("tesseract")
    if not tesseract:
        return None
    x0, y0, x1, y1 = box
    cw, ch = x1 - x0 + 1, y1 - y0 + 1
    stride = w * 3
    header = f"P6\n{cw} {ch}\n255\n".encode("ascii")
    crop_rows = [raw[y * stride + x0 * 3 : y * stride + (x1 + 1) * 3] for y in range(y0, y1 + 1)]
    ppm = header + b"".join(crop_rows)
    try:
        with tempfile.NamedTemporaryFile(suffix=".ppm", delete=False) as tmp:
            tmp.write(ppm)
            tmp_path = pathlib.Path(tmp.name)
        try:
            res = subprocess.run(
                [tesseract, str(tmp_path), "stdout", "--psm", "7"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            return res.stdout if res.returncode == 0 else None
        finally:
            tmp_path.unlink(missing_ok=True)
    except (OSError, subprocess.SubprocessError):
        return None


def extract_sticker_handle(
    raw: bytes, w: int, box: tuple[int, int, int, int]
) -> str | None:
    """Run optional local OCR (tesseract) on the cropped sticker box and return the @handle."""
    text = _ocr_crop_with_tesseract(raw, w, box)
    if not text:
        return None
    match = _HANDLE_RE.search(text.lower())
    return match.group(1).rstrip(".-") if match else None


def is_sticker_ad(path: pathlib.Path | str, creator_username: str | None = None) -> bool:
    """Return True if *path* is a promo sticker ad (skips self-watermarks when OCR is available)."""
    decoded = _decode_rgb(pathlib.Path(path))
    if decoded is None:
        return False
    raw, w, h = decoded
    box = detect_mention_sticker_box(raw, w, h)
    if box is None:
        return False
    handle = extract_sticker_handle(raw, w, box)
    if handle and creator_username:
        own = creator_username.strip().lstrip("@").rstrip(".-").lower()
        if handle == own:
            return False
    return True
