from pydantic import BaseModel, Field, HttpUrl


class AnalyzeRequest(BaseModel):
    youtube_url: HttpUrl
    instagram_url: HttpUrl
    session_id: str | None = None


class ChatRequest(BaseModel):
    session_id: str
    message: str = Field(min_length=1, max_length=4000)


class VideoMetadata(BaseModel):
    video_id: str
    platform: str
    source_url: str
    title: str | None = None
    creator: str | None = None
    creator_followers: int | None = None
    creator_followers_reason: str | None = None
    views: int | None = None
    likes: int | None = None
    comments: int | None = None
    hashtags: list[str] = Field(default_factory=list)
    upload_date: str | None = None
    duration_seconds: float | None = None
    engagement_rate: float | None = None
    extraction_warnings: list[str] = Field(default_factory=list)


class TranscriptSegment(BaseModel):
    text: str
    start: float | None = None
    end: float | None = None


class ChunkCitation(BaseModel):
    video_id: str
    chunk_index: int
    platform: str
    creator: str | None = None
    timestamp_range: str | None = None
    source_url: str


class AnalyzeResponse(BaseModel):
    session_id: str
    videos: list[VideoMetadata]
    chunk_count: int
    warnings: list[str] = Field(default_factory=list)


class ExtractedVideo(BaseModel):
    metadata: VideoMetadata
    transcript: list[TranscriptSegment]
