"""Shared inputs for PyInstaller's single-file and directory builds."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXE_OPTIONS = {
    "debug": False,
    "bootloader_ignore_signals": False,
    "strip": False,
    "upx": True,
    "console": True,
}


def ffmpeg_binaries():
    """Allow builds without the optional bundled ffmpeg binary."""
    try:
        from pyffmpeg import FFmpeg

        binary = FFmpeg().get_ffmpeg_bin()
        if not binary:
            raise ValueError("pyffmpeg returned no path")
    except Exception as error:
        print(f"Warning: skipping bundled ffmpeg ({error})")
        return []
    print(f"Bundling ffmpeg from {binary}")
    return [(binary, ".")]


def analyze(analysis):
    return analysis(
        [str(PROJECT_ROOT / "ofscraper" / "__main__.py")],
        pathex=[str(PROJECT_ROOT)],
        binaries=ffmpeg_binaries(),
        datas=[],
        hiddenimports=["diskcache"],
        hookspath=[],
        hooksconfig={},
        runtime_hooks=[],
        excludes=[],
        noarchive=False,
        optimize=0,
    )
