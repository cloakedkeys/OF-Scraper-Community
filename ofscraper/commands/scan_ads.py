"""Offline tool to scan an existing downloaded library for visual promo ads and blurred previews.

Run as ``ofscraper scan-ads [PATH]`` (dry-run by default). Pass ``--apply`` to
move flagged files safely into ``<PATH>/_quarantined_ads/`` (or ``--delete``
to remove them permanently).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
from collections.abc import Sequence
from dataclasses import dataclass

import ofscraper.utils.sticker_ads as sticker_ads

_IMAGE_EXTS = frozenset({".jpg", ".jpeg", ".png", ".webp"})
_QUARANTINE_DIRNAME = "_quarantined_ads"


@dataclass(frozen=True, slots=True)
class ScanHit:
    path: pathlib.Path
    reason: str  # "sticker" | "blurred"
    size_bytes: int


def _iter_images(root: pathlib.Path, *, creator: str | None = None) -> list[pathlib.Path]:
    creator_low = creator.strip().lstrip("@").lower() if creator else None
    found: list[pathlib.Path] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in _IMAGE_EXTS:
            continue
        if _QUARANTINE_DIRNAME in path.parts:
            continue
        if creator_low and creator_low not in {p.lower() for p in path.relative_to(root).parts}:
            continue
        found.append(path)
    return found


def _guess_creator(root: pathlib.Path, path: pathlib.Path, explicit: str | None) -> str | None:
    if explicit:
        return explicit.strip().lstrip("@")
    rel = path.relative_to(root).parts
    return rel[0] if len(rel) >= 2 else None


def scan_library(
    root: pathlib.Path,
    *,
    creator: str | None = None,
    check_stickers: bool = True,
    check_blurs: bool = True,
) -> tuple[int, list[ScanHit]]:
    """Scan *root* for visual promo stickers/OCR ads and blurred teaser previews."""
    images = _iter_images(root, creator=creator)
    hits: list[ScanHit] = []
    for path in images:
        owner = _guess_creator(root, path, creator)
        reason: str | None = None
        if check_stickers and sticker_ads.is_sticker_ad(path, creator_username=owner):
            reason = "sticker"
        elif check_blurs and sticker_ads.is_blurred_preview(path):
            reason = "blurred"
        if reason is not None:
            size = path.stat().st_size if path.exists() else 0
            hits.append(ScanHit(path=path, reason=reason, size_bytes=size))
    return len(images), hits


def _quarantine_file(root: pathlib.Path, path: pathlib.Path, dest_root: pathlib.Path) -> pathlib.Path:
    rel = path.relative_to(root)
    target = dest_root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        stem, suffix = target.stem, target.suffix
        idx = 1
        while target.exists():
            target = target.with_name(f"{stem}_{idx}{suffix}")
            idx += 1
    shutil.move(str(path), str(target))
    return target


def build_parser() -> argparse.ArgumentParser:
    import ofscraper.commands.tools as tools

    parser = argparse.ArgumentParser(
        prog=tools.typed_prog("ofscraper db scan-ads"),
        description="Scan an existing download folder for visual promo ads and blurred teaser previews.",
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=None,
        help="Folder to scan (defaults to your configured save_location).",
    )
    parser.add_argument("--creator", default=None, help="Only scan files under this creator folder.")
    parser.add_argument("--no-stickers", action="store_true", help="Skip sticker/OCR/chat-screenshot detection.")
    parser.add_argument("--no-blurs", action="store_true", help="Skip blurred preview detection.")
    parser.add_argument(
        "--apply",
        action="store_true",
        help=f"Move flagged files into <path>/{_QUARANTINE_DIRNAME}/ instead of dry-run.",
    )
    parser.add_argument(
        "--quarantine",
        default=None,
        help="Move flagged files into this custom folder (implies --apply).",
    )
    parser.add_argument(
        "--delete",
        action="store_true",
        help="Permanently delete flagged files instead of quarantining them.",
    )
    parser.add_argument("--json", dest="as_json", action="store_true", help="Output JSON summary.")
    return parser


def _default_root() -> pathlib.Path:
    import ofscraper.utils.paths.common as common_paths

    return pathlib.Path(common_paths.get_save_location())


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else [])
    root = pathlib.Path(args.path).expanduser() if args.path else _default_root()
    if not root.exists() or not root.is_dir():
        print(f"Folder not found: {root}")
        return 1

    scanned, hits = scan_library(
        root,
        creator=args.creator,
        check_stickers=not args.no_stickers,
        check_blurs=not args.no_blurs,
    )

    action = "preview"
    moved_to: pathlib.Path | None = None
    if args.delete:
        action = "deleted"
        for hit in hits:
            hit.path.unlink(missing_ok=True)
    elif args.apply or args.quarantine:
        action = "quarantined"
        moved_to = pathlib.Path(args.quarantine).expanduser() if args.quarantine else (root / _QUARANTINE_DIRNAME)
        for hit in hits:
            _quarantine_file(root, hit.path, moved_to)

    if args.as_json:
        payload = {
            "root": str(root),
            "scanned": scanned,
            "flagged": len(hits),
            "action": action,
            "quarantine_dir": str(moved_to) if moved_to else None,
            "hits": [
                {"path": str(h.path), "reason": h.reason, "bytes": h.size_bytes}
                for h in hits
            ],
        }
        print(json.dumps(payload, indent=2))
        return 0

    ocr_state = "with Tesseract OCR" if sticker_ads.find_tesseract() else "visual-only (no Tesseract OCR)"
    print(f"Scanned {scanned} image(s) in {root} ({ocr_state}).")
    if not hits:
        print("No visual promo ads or blurred previews found.")
        return 0

    total_mb = sum(h.size_bytes for h in hits) / (1024 * 1024)
    print(f"Flagged {len(hits)} image(s) ({total_mb:.2f} MB) [{action}]:")
    for hit in hits:
        print(f"  [{hit.reason}] {hit.path}")
    if action == "preview":
        print(f"Dry run only. Pass --apply to move flagged files to {root / _QUARANTINE_DIRNAME} or --delete to remove them.")
    elif moved_to is not None:
        print(f"Moved {len(hits)} file(s) to {moved_to}")
    return 0
