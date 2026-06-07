import logging
from urllib.parse import parse_qs, urlparse

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound

from ..schemas import ExtractedVideo, VideoMetadata
from ..services.engagement import compute_engagement_rate
from ..services.metadata import extract_hashtags, normalize_upload_date, parse_int
from ..services.transcript import normalize_subtitles, transcript_from_description
from .common import extract_with_ytdlp, first_existing_text

logger = logging.getLogger(__name__)


def _youtube_id(url: str) -> str | None:
    parsed = urlparse(url)
    if parsed.hostname in {"youtu.be", "www.youtu.be"}:
        return parsed.path.strip("/") or None
    if parsed.hostname and "youtube.com" in parsed.hostname:
        return parse_qs(parsed.query).get("v", [None])[0]
    return None


def extract_youtube(url: str, video_id: str = "A") -> ExtractedVideo:
    warnings: list[str] = []
    info = {}
    try:
        info = extract_with_ytdlp(url)
    except Exception as exc:
        logger.exception("yt-dlp YouTube metadata extraction failed")
        warnings.append(f"YouTube metadata extraction failed: {exc}")

    transcript = []
    yt_id = _youtube_id(url) or info.get("id")
    if yt_id:
        try:
            if hasattr(YouTubeTranscriptApi, "get_transcript"):
                raw_transcript = YouTubeTranscriptApi.get_transcript(yt_id, languages=["en", "en-US"])
            else:
                fetched = YouTubeTranscriptApi().fetch(yt_id, languages=["en", "en-US"])
                snippets = getattr(fetched, "snippets", fetched)
                raw_transcript = [
                    {
                        "text": getattr(snippet, "text", ""),
                        "start": getattr(snippet, "start", None),
                        "duration": getattr(snippet, "duration", None),
                    }
                    for snippet in snippets
                ]
            transcript = normalize_subtitles(raw_transcript)
        except (TranscriptsDisabled, NoTranscriptFound) as exc:
            warnings.append(f"YouTube transcript API did not return captions: {exc}")
        except Exception as exc:
            warnings.append(f"YouTube transcript API failed: {exc}")

    if not transcript:
        fallback, fallback_warnings = transcript_from_description(
            first_existing_text(info.get("description"), info.get("title")),
            "No transcript was available; using description/title as a low-quality fallback.",
        )
        transcript = fallback
        warnings.extend(fallback_warnings)

    title = info.get("title")
    description = info.get("description")
    likes = parse_int(info.get("like_count"))
    comments = parse_int(info.get("comment_count"))
    views = parse_int(info.get("view_count"))
    metadata = VideoMetadata(
        video_id=video_id,
        platform="YouTube",
        source_url=url,
        title=title,
        creator=first_existing_text(info.get("uploader"), info.get("channel")),
        creator_followers=parse_int(info.get("channel_follower_count")),
        creator_followers_reason=None if info.get("channel_follower_count") else "Subscriber count not exposed by extractor or hidden by creator.",
        views=views,
        likes=likes,
        comments=comments,
        hashtags=extract_hashtags(title, description),
        upload_date=normalize_upload_date(info.get("upload_date")),
        duration_seconds=info.get("duration"),
        engagement_rate=compute_engagement_rate(likes, comments, views),
        extraction_warnings=warnings,
    )
    return ExtractedVideo(metadata=metadata, transcript=transcript)
