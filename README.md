# Video RAG Comparator

Production-style technical screening submission: a full-stack RAG chatbot that compares one YouTube video URL and one Instagram Reel URL using dynamic transcript/metadata extraction, chunking, embeddings, ChromaDB retrieval, LangGraph orchestration, streaming chat, citations, and per-session memory.

## Architecture

```text
Next.js UI
  | POST /api/analyze
  v
FastAPI
  |-- video_extractors/youtube.py       youtube-transcript-api + yt-dlp metadata
  |-- video_extractors/instagram.py     yt-dlp metadata + Whisper/audio fallback when possible
  |-- services/engagement.py            (likes + comments) / views * 100
  |-- rag/chunker.py                    transcript chunks with Video A/B metadata
  |-- rag/vector_store.py               ChromaDB + OpenAI embeddings or local BGE fallback
  |-- rag/chain.py                      LangGraph retrieval + LangChain streaming LLM
  v
Chroma collection per session
```

## Features

- Inputs: one YouTube URL and one Instagram Reel URL.
- Extracts views, likes, comments, creator, follower/subscriber count when public, hashtags, upload date, duration, transcript/captions.
- Computes `engagement_rate = (likes + comments) / views * 100`.
- Stores transcript chunks with `video_id`, platform, creator, chunk index, timestamp range, and source URL.
- Streams assistant responses token-by-token.
- Uses citations like `[Video A, chunk 3]`.
- Keeps conversation memory per `session_id`.
- Handles blocked Instagram metadata/transcripts with explicit warnings instead of fabricated data.

## Local Setup

```bash
cp .env.example backend/.env
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Use Python 3.12 or 3.13 for the backend. Python 3.14 is still too new for some native wheels in this stack.

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

If your backend runs somewhere other than `http://localhost:8000`, create `frontend/.env.local` with `NEXT_PUBLIC_API_BASE_URL=...`.

Open `http://localhost:3000`.

## Environment Variables

- `OPENAI_API_KEY`: enables OpenAI embeddings, GPT-4o-mini chat, and Whisper fallback.
- `OPENAI_CHAT_MODEL`: defaults to `gpt-4o-mini`.
- `OPENAI_EMBEDDING_MODEL`: defaults to `text-embedding-3-small`.
- `EMBEDDING_PROVIDER`: `openai` or local fallback via `sentence-transformers`.
- `LOCAL_EMBEDDING_MODEL`: defaults to `BAAI/bge-small-en-v1.5`.
- `CHROMA_DIR`: local persistent vector DB path.
- `DOWNLOAD_DIR`: temporary audio/video download path for transcription fallback.
- `CORS_ORIGINS`: frontend origins.
- `NEXT_PUBLIC_API_BASE_URL`: frontend backend URL.

For local BGE embeddings instead of OpenAI, install the optional backend extras with `pip install -r requirements-local-embeddings.txt` and set `EMBEDDING_PROVIDER=local`. If neither OpenAI nor local BGE is available, the app falls back to deterministic hash embeddings so the demo can still index and retrieve chunks offline.

## API

- `GET /api/health`
- `POST /api/analyze`

```json
{
  "youtube_url": "https://www.youtube.com/watch?v=...",
  "instagram_url": "https://www.instagram.com/reel/...",
  "session_id": "optional-existing-session"
}
```

- `POST /api/chat/stream`

```json
{
  "session_id": "returned-from-analyze",
  "message": "Why did Video A get more engagement than Video B?"
}
```

## Known Limitations

- Instagram public extraction is frequently rate-limited or requires authenticated cookies. This app reports missing follower counts as `not available` with a reason.
- Some YouTube creators hide subscriber counts; those are also reported as unavailable.
- Exact first-five-second hook comparison depends on timestamped captions. If only captions without timestamps or fallback captions are available, the answer explains the uncertainty.
- Local Chroma is intended for development and demos, not large multi-tenant production.

## Cost and Scalability for 1000 Creators/Day

At 1000 creators/day with two videos each, assume roughly 2000 videos/day. The main costs are extraction reliability, transcription, embedding, and chat.

- Extraction: YouTube is comparatively cheap; Instagram needs authenticated infrastructure or a compliant third-party data provider for reliability.
- Transcription: Whisper fallback is the largest variable cost if captions are unavailable. Cache audio hashes and transcripts aggressively.
- Embeddings: Use `text-embedding-3-small` for cost efficiency, batch embeddings, and deduplicate repeated chunks.
- Vector DB: migrate from Chroma to Qdrant, Pinecone, or Weaviate with namespaces by tenant/session and TTL for temporary analyses.
- Chat: `gpt-4o-mini` is a practical default. Keep prompts compact by retrieving top-k chunks plus structured metrics, not full transcripts.
- Operations: queue analysis jobs with Celery/RQ/Temporal, persist metadata in Postgres, store transcripts in object storage, and add rate limits per user.

## Trade-offs

- ChromaDB keeps the submission easy to run locally; Qdrant/Pinecone would be stronger for production scale and concurrent tenants.
- In-memory chat memory is simple for a demo; Redis/Postgres should back it in production.
- `yt-dlp` maximizes coverage but platform behavior changes often. Production should add observability, retries, authenticated extraction where allowed, and provider-specific adapters.
- Local BGE embeddings avoid blocking when no OpenAI key is present, but first install/model download is heavier than hosted embeddings.

## Loom Demo Script

1. Start the backend and frontend.
2. Paste one YouTube URL and one Instagram Reel URL.
3. Click Analyze and point out loading, warnings, metadata cards, and engagement rate.
4. Ask: "What is the engagement rate of each?"
5. Ask: "Compare the hooks in the first 5 seconds."
6. Ask: "Suggest improvements for B based on what worked in A."
7. Highlight streamed tokens, citations, memory across follow-up questions, and honest unavailable fields.

## Sample Questions

- Why did Video A get more engagement than Video B?
- What is the engagement rate of each?
- Compare the hooks in the first 5 seconds.
- Who is the creator of Video B and what is their follower count?
- Suggest improvements for B based on what worked in A.

## Suggested Git Commit Sequence

1. `chore: scaffold full-stack video rag comparator`
2. `feat: add dynamic video extraction and engagement metrics`
3. `feat: add transcript chunking and chroma vector storage`
4. `feat: add langgraph rag streaming chat with citations`
5. `feat: build nextjs comparison dashboard and chat UI`
6. `docs: add setup architecture scalability and demo notes`
