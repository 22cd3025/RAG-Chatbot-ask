import re
from datetime import datetime
from typing import Any


HASHTAG_PATTERN = re.compile(r"#([\w\d_]+)")


def parse_int(value: Any) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        cleaned = value.replace(",", "").strip()
        multiplier = 1
        if cleaned.lower().endswith("k"):
            multiplier = 1_000
            cleaned = cleaned[:-1]
        elif cleaned.lower().endswith("m"):
            multiplier = 1_000_000
            cleaned = cleaned[:-1]
        try:
            return int(float(cleaned) * multiplier)
        except ValueError:
            return None
    return None


def extract_hashtags(*texts: str | None) -> list[str]:
    tags: set[str] = set()
    for text in texts:
        if not text:
            continue
        for match in HASHTAG_PATTERN.findall(text):
            tags.add(f"#{match}")
    return sorted(tags)


def normalize_upload_date(value: Any) -> str | None:
    if not value:
        return None
    text = str(value)
    if len(text) == 8 and text.isdigit():
        try:
            return datetime.strptime(text, "%Y%m%d").date().isoformat()
        except ValueError:
            return text
    return text
