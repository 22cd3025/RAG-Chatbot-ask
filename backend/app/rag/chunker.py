from langchain_text_splitters import RecursiveCharacterTextSplitter

from ..schemas import TranscriptSegment, VideoMetadata


def _time_range(segments: list[TranscriptSegment]) -> str | None:
    starts = [s.start for s in segments if s.start is not None]
    ends = [s.end for s in segments if s.end is not None]
    if not starts or not ends:
        return None
    return f"{min(starts):.1f}s-{max(ends):.1f}s"


def chunk_transcript(metadata: VideoMetadata, transcript: list[TranscriptSegment]) -> list[dict]:
    splitter = RecursiveCharacterTextSplitter(chunk_size=900, chunk_overlap=120)
    chunks: list[dict] = []
    for segment_index, segment in enumerate(transcript):
        for text in splitter.split_text(segment.text):
            chunk_index = len(chunks)
            chunks.append(
                {
                    "id": f"{metadata.video_id}-{chunk_index}",
                    "text": text,
                    "metadata": {
                        "video_id": metadata.video_id,
                        "platform": metadata.platform,
                        "creator": metadata.creator or "not available",
                        "chunk_index": chunk_index,
                        "timestamp_range": _time_range([segment]) or "not available",
                        "source_url": metadata.source_url,
                        "segment_index": segment_index,
                    },
                }
            )
    if not chunks:
        chunks.append(
            {
                "id": f"{metadata.video_id}-0",
                "text": "Transcript not available.",
                "metadata": {
                    "video_id": metadata.video_id,
                    "platform": metadata.platform,
                    "creator": metadata.creator or "not available",
                    "chunk_index": 0,
                    "timestamp_range": "not available",
                    "source_url": metadata.source_url,
                    "segment_index": 0,
                },
            }
        )
    return chunks
