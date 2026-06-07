import logging
from pathlib import Path
from typing import Any

import yt_dlp

logger = logging.getLogger(__name__)


def extract_with_ytdlp(url: str, download: bool = False, download_dir: Path | None = None) -> dict[str, Any]:
    options: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": not download,
        "writeautomaticsub": True,
        "writesubtitles": True,
        "subtitleslangs": ["en", "en-US", "en.*"],
        "extract_flat": False,
    }
    if download and download_dir:
        options.update(
            {
                "format": "bestaudio/best",
                "outtmpl": str(download_dir / "%(id)s.%(ext)s"),
            }
        )
    with yt_dlp.YoutubeDL(options) as ydl:
        return ydl.extract_info(url, download=download)


def first_existing_text(*values: Any) -> str | None:
    for value in values:
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None
