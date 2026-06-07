import json
from collections import defaultdict
from typing import AsyncIterator

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict

from ..config import get_settings
from .vector_store import retrieve_chunks
from ..schemas import VideoMetadata


class GraphState(TypedDict):
    session_id: str
    message: str
    videos: list[dict]
    history: list[dict]
    context: str


SESSION_MEMORY: dict[str, list[dict]] = defaultdict(list)
SESSION_METADATA: dict[str, list[VideoMetadata]] = {}


def save_session_metadata(session_id: str, videos: list[VideoMetadata]) -> None:
    SESSION_METADATA[session_id] = videos
    SESSION_MEMORY[session_id] = []


def _metadata_context(videos: list[VideoMetadata]) -> str:
    rows = []
    for video in videos:
        rows.append(
            {
                "video": video.video_id,
                "platform": video.platform,
                "creator": video.creator or "not available",
                "creator_followers": video.creator_followers if video.creator_followers is not None else "not available",
                "creator_followers_reason": video.creator_followers_reason,
                "views": video.views,
                "likes": video.likes,
                "comments": video.comments,
                "engagement_rate": video.engagement_rate,
                "hashtags": video.hashtags,
                "upload_date": video.upload_date,
                "duration_seconds": video.duration_seconds,
            }
        )
    return json.dumps(rows, indent=2)


def _build_context(state: GraphState) -> GraphState:
    chunks = retrieve_chunks(state["session_id"], state["message"])
    lines = []
    for chunk in chunks:
        meta = chunk["metadata"]
        lines.append(
            f"[Video {meta['video_id']}, chunk {meta['chunk_index']}] "
            f"{meta['platform']} creator={meta.get('creator')} time={meta.get('timestamp_range')}: {chunk['text']}"
        )
    state["context"] = "\n\n".join(lines)
    return state


def build_graph():
    graph = StateGraph(GraphState)
    graph.add_node("retrieve", _build_context)
    graph.add_edge(START, "retrieve")
    graph.add_edge("retrieve", END)
    return graph.compile()


RAG_GRAPH = build_graph()


def _messages(session_id: str, message: str, context: str) -> list:
    videos = SESSION_METADATA.get(session_id, [])
    history = SESSION_MEMORY.get(session_id, [])[-8:]
    system = SystemMessage(
        content=(
            "You are a senior social video strategist answering with RAG evidence. "
            "Compare Video A (YouTube) and Video B (Instagram Reel). "
            "Use only provided metadata/context for factual claims. "
            "If a metric is missing, say not available and explain the limitation. "
            "Every substantive transcript claim must cite [Video A, chunk 0] or [Video B, chunk 2]. "
            "Be concise, practical, and specific.\n\n"
            f"Video metadata:\n{_metadata_context(videos)}\n\nRetrieved transcript chunks:\n{context}"
        )
    )
    converted = [system]
    for item in history:
        converted.append(HumanMessage(content=item["user"]))
        converted.append(AIMessage(content=item["assistant"]))
    converted.append(HumanMessage(content=message))
    return converted


async def stream_chat(session_id: str, message: str) -> AsyncIterator[str]:
    settings = get_settings()
    state = RAG_GRAPH.invoke(
        {
            "session_id": session_id,
            "message": message,
            "videos": [v.model_dump() for v in SESSION_METADATA.get(session_id, [])],
            "history": SESSION_MEMORY.get(session_id, []),
            "context": "",
        }
    )
    
    # Try Gemini first (free), fall back to OpenAI, or show error
    llm = None
    if settings.gemini_api_key:
        llm = ChatGoogleGenerativeAI(
            model=settings.gemini_chat_model,
            temperature=0.2,
            google_api_key=settings.gemini_api_key,
            streaming=True,
        )
    elif settings.openai_api_key:
        llm = ChatOpenAI(
            model=settings.openai_chat_model,
            temperature=0.2,
            streaming=True,
            api_key=settings.openai_api_key,
        )
    else:
        fallback = (
            "No LLM API key configured. Set either GEMINI_API_KEY (free) or OPENAI_API_KEY. "
            "I retrieved relevant context and can run once configured. "
            f"Context available:\n{state['context'][:1200]}"
        )
        SESSION_MEMORY[session_id].append({"user": message, "assistant": fallback})
        for token in fallback.split(" "):
            yield token + " "
        return

    answer_parts: list[str] = []
    async for chunk in llm.astream(_messages(session_id, message, state["context"])):
        if chunk.content:
            answer_parts.append(str(chunk.content))
            yield str(chunk.content)
    SESSION_MEMORY[session_id].append({"user": message, "assistant": "".join(answer_parts)})
