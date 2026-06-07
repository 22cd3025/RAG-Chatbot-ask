import logging
from pathlib import Path

from ..config import get_settings
from ..schemas import ExtractedVideo, VideoMetadata
from ..services.engagement import compute_engagement_rate
from ..services.metadata import extract_hashtags, normalize_upload_date, parse_int
from ..services.transcript import transcript_from_description, transcribe_audio_with_whisper
from .common import extract_with_ytdlp, first_existing_text

logger = logging.getLogger(__name__)


def extract_instagram(url: str, video_id: str = "B") -> ExtractedVideo:
    settings = get_settings()
    warnings: list[str] = []
    info = {}
    try:
        info = extract_with_ytdlp(url)
    except Exception as exc:
        logger.exception("yt-dlp Instagram metadata extraction failed")
        warnings.append(f"Instagram metadata extraction failed, often due to login/rate limits: {exc}")

    transcript = []
    if info:
        try:
            downloaded = extract_with_ytdlp(url, download=True, download_dir=settings.downloads_path)
            filepath = downloaded.get("requested_downloads", [{}])[0].get("filepath")
            if filepath:
                transcript, whisper_warnings = transcribe_audio_with_whisper(Path(filepath))
                warnings.extend(whisper_warnings)
        except Exception as exc:
            warnings.append(f"Instagram audio transcription fallback failed: {exc}")

    if not transcript:
        fallback, fallback_warnings = transcript_from_description(
            first_existing_text(info.get("description"), info.get("title")),
            "No Instagram transcript was available; using caption/title as a low-quality fallback.",
        )
        transcript = fallback
        warnings.extend(fallback_warnings)

    title = info.get("title")
    description = info.get("description")
    likes = parse_int(info.get("like_count"))
    comments = parse_int(info.get("comment_count"))
    views = parse_int(info.get("view_count") or info.get("play_count"))
    follower_count = parse_int(info.get("channel_follower_count") or info.get("uploader_follower_count"))
    metadata = VideoMetadata(
        video_id=video_id,
        platform="Instagram",
        source_url=url,
        title=title,
        creator=first_existing_text(info.get("uploader"), info.get("channel"), info.get("creator")),
        creator_followers=follower_count,
        creator_followers_reason=None if follower_count else "Follower count is not available from public Instagram extraction without authenticated access.",
        views=views,
        likes=likes,
        comments=comments,
        hashtags=extract_hashtags(title, description),
        upload_date=normalize_upload_date(info.get("upload_date") or info.get("timestamp")),
        duration_seconds=info.get("duration"),
        engagement_rate=compute_engagement_rate(likes, comments, views),
        extraction_warnings=warnings,
    )
    return ExtractedVideo(metadata=metadata, transcript=transcript)
