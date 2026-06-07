import logging
import uuid

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .config import get_settings
from .rag.chain import save_session_metadata, stream_chat
from .rag.chunker import chunk_transcript
from .rag.vector_store import add_chunks
from .schemas import AnalyzeRequest, AnalyzeResponse, ChatRequest
from .video_extractors.instagram import extract_instagram
from .video_extractors.youtube import extract_youtube

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)

settings = get_settings()
app = FastAPI(title=settings.app_name)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/analyze", response_model=AnalyzeResponse)
def analyze(payload: AnalyzeRequest):
    session_id = payload.session_id or str(uuid.uuid4())
    logger.info("Analyzing videos for session %s", session_id)
    try:
        youtube = extract_youtube(str(payload.youtube_url), "A")
        instagram = extract_instagram(str(payload.instagram_url), "B")
        all_chunks = chunk_transcript(youtube.metadata, youtube.transcript) + chunk_transcript(instagram.metadata, instagram.transcript)
        chunk_count = add_chunks(session_id, all_chunks)
        videos = [youtube.metadata, instagram.metadata]
        save_session_metadata(session_id, videos)
        warnings = youtube.metadata.extraction_warnings + instagram.metadata.extraction_warnings
        return AnalyzeResponse(session_id=session_id, videos=videos, chunk_count=chunk_count, warnings=warnings)
    except Exception as exc:
        logger.exception("Analyze failed")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {exc}") from exc


@app.post("/api/chat/stream")
async def chat_stream(payload: ChatRequest):
    async def token_stream():
        try:
            async for token in stream_chat(payload.session_id, payload.message):
                yield token
        except Exception as exc:
            logger.exception("Chat stream failed")
            yield f"\n\n[error] Chat failed: {exc}"

    return StreamingResponse(token_stream(), media_type="text/plain")
