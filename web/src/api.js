// Thin client for the SeekAI FastAPI backend (proxied at /api by Vite).

const BASE = "/api";

async function asJson(res) {
  if (res.ok) return res.json();
  let detail = `${res.status} ${res.statusText}`;
  try {
    const body = await res.json();
    if (body.detail) detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
  } catch {
    /* non-JSON error body */
  }
  throw new Error(detail);
}

export async function createSession() {
  return (await asJson(await fetch(`${BASE}/sessions`, { method: "POST" }))).session_id;
}

export async function uploadDocument(sessionId, file) {
  const form = new FormData();
  form.append("file", file);
  return asJson(await fetch(`${BASE}/sessions/${sessionId}/documents`, { method: "POST", body: form }));
}

export async function deleteSession(sessionId) {
  return asJson(await fetch(`${BASE}/sessions/${sessionId}`, { method: "DELETE" }));
}

/**
 * Streams an answer. The backend sends NDJSON lines:
 *   meta  -> { standalone_question, sources, timings_ms }
 *   token -> { text }
 *   done  -> { timings_ms }
 */
export async function streamQuery(sessionId, question, history, { onMeta, onToken, onDone, signal }) {
  const res = await fetch(`${BASE}/sessions/${sessionId}/query/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, history }),
    signal,
  });
  if (!res.ok) await asJson(res);

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let newline;
    while ((newline = buffer.indexOf("\n")) >= 0) {
      const line = buffer.slice(0, newline).trim();
      buffer = buffer.slice(newline + 1);
      if (!line) continue;
      const event = JSON.parse(line);
      if (event.type === "meta") onMeta?.(event);
      else if (event.type === "token") onToken?.(event.text);
      else if (event.type === "done") onDone?.(event);
    }
  }
}

export const MAX_FILE_MB = 20;
export const SUPPORTED = [".pdf", ".txt", ".docx", ".csv", ".md", ".html", ".json", ".pptx"];
export const NOT_FOUND = "I cannot find the answer in your document.";
export const NO_DOCUMENTS = "No document uploaded yet.";
