export type VideoMetadata = {
  video_id: string;
  platform: string;
  source_url: string;
  title?: string | null;
  creator?: string | null;
  creator_followers?: number | null;
  creator_followers_reason?: string | null;
  views?: number | null;
  likes?: number | null;
  comments?: number | null;
  hashtags: string[];
  upload_date?: string | null;
  duration_seconds?: number | null;
  engagement_rate?: number | null;
  extraction_warnings: string[];
};

export type AnalyzeResponse = {
  session_id: string;
  videos: VideoMetadata[];
  chunk_count: number;
  warnings: string[];
};

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export async function analyzeVideos(youtubeUrl: string, instagramUrl: string, sessionId?: string) {
  const response = await fetch(`${API_BASE}/api/analyze`, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({youtube_url: youtubeUrl, instagram_url: instagramUrl, session_id: sessionId}),
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || "Analysis failed");
  }
  return response.json() as Promise<AnalyzeResponse>;
}

export async function streamChat(
  sessionId: string,
  message: string,
  onToken: (token: string) => void,
) {
  const response = await fetch(`${API_BASE}/api/chat/stream`, {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({session_id: sessionId, message}),
  });
  if (!response.ok || !response.body) {
    throw new Error(await response.text());
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  while (true) {
    const {value, done} = await reader.read();
    if (done) break;
    onToken(decoder.decode(value, {stream: true}));
  }
}
