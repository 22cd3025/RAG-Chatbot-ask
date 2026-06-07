"use client";

import {FormEvent, useMemo, useState} from "react";
import {AlertCircle, Loader2, MessageSquare, Play, Send} from "lucide-react";
import {AnalyzeResponse, VideoMetadata, analyzeVideos, streamChat} from "@/lib/api";

type ChatMessage = { role: "user" | "assistant"; content: string };

const examples = [
  "Why did Video A get more engagement than Video B?",
  "What is the engagement rate of each?",
  "Compare the hooks in the first 5 seconds.",
  "Who is the creator of Video B and what is their follower count?",
  "Suggest improvements for B based on what worked in A.",
];

function formatNumber(value?: number | null) {
  if (value === null || value === undefined) return "not available";
  return new Intl.NumberFormat().format(value);
}

function formatRate(value?: number | null) {
  if (value === null || value === undefined) return "not available";
  return `${value.toFixed(3)}%`;
}

function VideoCard({video}: { video: VideoMetadata }) {
  return (
    <section className="rounded-lg border border-line bg-white p-5 shadow-sm">
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="text-sm font-semibold text-mint">Video {video.video_id} - {video.platform}</div>
          <h2 className="mt-2 text-xl font-semibold text-ink">{video.title || "Untitled video"}</h2>
          <p className="mt-1 text-sm text-ink/70">{video.creator || "creator not available"}</p>
        </div>
        <a className="rounded-md border border-line p-2 text-ink hover:border-mint" href={video.source_url} target="_blank" rel="noreferrer">
          <Play size={18} />
        </a>
      </div>
      <div className="mt-5 grid grid-cols-2 gap-3 text-sm">
        <Metric label="Views" value={formatNumber(video.views)} />
        <Metric label="Likes" value={formatNumber(video.likes)} />
        <Metric label="Comments" value={formatNumber(video.comments)} />
        <Metric label="Engagement" value={formatRate(video.engagement_rate)} accent />
        <Metric label="Followers/subscribers" value={formatNumber(video.creator_followers)} />
        <Metric label="Duration" value={video.duration_seconds ? `${Math.round(video.duration_seconds)}s` : "not available"} />
        <Metric label="Upload date" value={video.upload_date || "not available"} />
        <Metric label="Hashtags" value={video.hashtags.length ? video.hashtags.join(" ") : "not available"} />
      </div>
      {video.creator_followers_reason && (
        <p className="mt-4 rounded-md bg-paper p-3 text-xs text-ink/70">{video.creator_followers_reason}</p>
      )}
      {video.extraction_warnings.length > 0 && (
        <div className="mt-4 space-y-2">
          {video.extraction_warnings.map((warning) => (
            <p key={warning} className="flex gap-2 text-xs text-coral">
              <AlertCircle size={14} className="mt-0.5 shrink-0" /> {warning}
            </p>
          ))}
        </div>
      )}
    </section>
  );
}

function Metric({label, value, accent}: { label: string; value: string; accent?: boolean }) {
  return (
    <div className="rounded-md border border-line bg-paper p-3">
      <div className="text-xs uppercase tracking-wide text-ink/55">{label}</div>
      <div className={`mt-1 break-words text-sm font-semibold ${accent ? "text-coral" : "text-ink"}`}>{value}</div>
    </div>
  );
}

export default function Home() {
  const [youtubeUrl, setYoutubeUrl] = useState("");
  const [instagramUrl, setInstagramUrl] = useState("");
  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [chatInput, setChatInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [chatLoading, setChatLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canChat = useMemo(() => Boolean(analysis?.session_id && !loading), [analysis, loading]);

  async function onAnalyze(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setLoading(true);
    setMessages([]);
    try {
      const result = await analyzeVideos(youtubeUrl, instagramUrl, analysis?.session_id);
      setAnalysis(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analysis failed");
    } finally {
      setLoading(false);
    }
  }

  async function sendMessage(message = chatInput) {
    if (!analysis?.session_id || !message.trim()) return;
    setChatInput("");
    setChatLoading(true);
    setMessages((current) => [...current, {role: "user", content: message}, {role: "assistant", content: ""}]);
    try {
      await streamChat(analysis.session_id, message, (token) => {
        setMessages((current) => {
          const next = [...current];
          const last = next[next.length - 1];
          next[next.length - 1] = {...last, content: last.content + token};
          return next;
        });
      });
    } catch (err) {
      setMessages((current) => {
        const next = [...current];
        const last = next[next.length - 1];
        next[next.length - 1] = {...last, content: err instanceof Error ? err.message : "Chat failed"};
        return next;
      });
    } finally {
      setChatLoading(false);
    }
  }

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col gap-6 px-4 py-6 lg:px-8">
      <header className="flex flex-col gap-2 border-b border-line pb-5">
        <h1 className="text-3xl font-semibold text-ink">Video RAG Comparator</h1>
        <p className="max-w-3xl text-sm text-ink/70">Analyze one YouTube URL and one Instagram Reel URL, then ask cited questions across transcript chunks and performance metadata.</p>
      </header>

      <form onSubmit={onAnalyze} className="grid gap-3 rounded-lg border border-line bg-white p-4 shadow-sm lg:grid-cols-[1fr_1fr_auto]">
        <input className="rounded-md border border-line px-3 py-3 outline-none focus:border-mint" placeholder="YouTube URL" value={youtubeUrl} onChange={(e) => setYoutubeUrl(e.target.value)} required />
        <input className="rounded-md border border-line px-3 py-3 outline-none focus:border-mint" placeholder="Instagram Reel URL" value={instagramUrl} onChange={(e) => setInstagramUrl(e.target.value)} required />
        <button className="inline-flex items-center justify-center gap-2 rounded-md bg-ink px-5 py-3 font-semibold text-white hover:bg-mint disabled:cursor-not-allowed disabled:opacity-60" disabled={loading}>
          {loading ? <Loader2 className="animate-spin" size={18} /> : <Play size={18} />}
          Analyze
        </button>
      </form>

      {error && <div className="rounded-md border border-coral bg-white p-4 text-sm text-coral">{error}</div>}

      {analysis && (
        <div className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
          <div className="space-y-4">
            <div className="grid gap-4 xl:grid-cols-2">
              {analysis.videos.map((video) => <VideoCard key={video.video_id} video={video} />)}
            </div>
            <div className="rounded-lg border border-line bg-white p-4 text-sm text-ink/70">
              Indexed {analysis.chunk_count} transcript chunks for session <span className="font-mono text-ink">{analysis.session_id}</span>.
            </div>
          </div>

          <section className="flex min-h-[620px] flex-col rounded-lg border border-line bg-white shadow-sm">
            <div className="flex items-center gap-2 border-b border-line p-4">
              <MessageSquare size={18} />
              <h2 className="font-semibold">RAG Chat</h2>
            </div>
            <div className="flex flex-wrap gap-2 border-b border-line p-3">
              {examples.map((example) => (
                <button key={example} type="button" onClick={() => sendMessage(example)} disabled={!canChat || chatLoading} className="rounded-md border border-line px-3 py-2 text-left text-xs hover:border-mint disabled:opacity-50">
                  {example}
                </button>
              ))}
            </div>
            <div className="flex-1 space-y-3 overflow-y-auto p-4">
              {messages.map((message, index) => (
                <div key={index} className={`rounded-md p-3 text-sm ${message.role === "user" ? "ml-8 bg-ink text-white" : "mr-8 bg-paper text-ink"}`}>
                  <div className="whitespace-pre-wrap">{message.content || (chatLoading ? "Thinking..." : "")}</div>
                </div>
              ))}
            </div>
            <form onSubmit={(e) => { e.preventDefault(); sendMessage(); }} className="flex gap-2 border-t border-line p-3">
              <input className="min-w-0 flex-1 rounded-md border border-line px-3 py-3 outline-none focus:border-mint" placeholder="Ask about hooks, engagement, creators, or improvements..." value={chatInput} onChange={(e) => setChatInput(e.target.value)} disabled={!canChat || chatLoading} />
              <button className="rounded-md bg-mint p-3 text-white disabled:opacity-50" disabled={!canChat || chatLoading || !chatInput.trim()}>
                {chatLoading ? <Loader2 className="animate-spin" size={18} /> : <Send size={18} />}
              </button>
            </form>
          </section>
        </div>
      )}
    </main>
  );
}
