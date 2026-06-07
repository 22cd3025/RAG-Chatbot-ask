import logging
from pathlib import Path
from openai import OpenAI

from ..config import get_settings
from ..schemas import TranscriptSegment

logger = logging.getLogger(__name__)


def normalize_subtitles(subtitles: list[dict]) -> list[TranscriptSegment]:
    segments: list[TranscriptSegment] = []
    for item in subtitles:
        text = (item.get("text") or "").replace("\n", " ").strip()
        if not text:
            continue
        start = item.get("start")
        duration = item.get("duration")
        end = start + duration if isinstance(start, (int, float)) and isinstance(duration, (int, float)) else None
        segments.append(TranscriptSegment(text=text, start=start, end=end))
    return segments


def transcript_from_description(description: str | None, warning: str) -> tuple[list[TranscriptSegment], list[str]]:
    if not description:
        return [], [warning]
    return [TranscriptSegment(text=description, start=None, end=None)], [warning]


def transcribe_audio_with_whisper(audio_path: Path) -> tuple[list[TranscriptSegment], list[str]]:
    settings = get_settings()
    if not settings.openai_api_key:
        return [], ["Whisper fallback skipped because OPENAI_API_KEY is not configured."]
    try:
        client = OpenAI(api_key=settings.openai_api_key)
        with audio_path.open("rb") as audio_file:
            result = client.audio.transcriptions.create(
                model=settings.whisper_model,
                file=audio_file,
                response_format="verbose_json",
                timestamp_granularities=["segment"],
            )
        segments = [
            TranscriptSegment(text=s.text, start=s.start, end=s.end)
            for s in getattr(result, "segments", []) or []
            if getattr(s, "text", "").strip()
        ]
        return segments, []
    except Exception as exc:
        logger.exception("Whisper transcription failed")
        return [], [f"Whisper fallback failed: {exc}"]
