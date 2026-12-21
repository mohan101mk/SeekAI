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

export async function listDocuments(sessionId) {
  const data = await asJson(await fetch(`${BASE}/sessions/${sessionId}/documents`));
  if (!Array.isArray(data.documents)) throw new Error("The API did not return a document inventory. Restart the API.");
  return data.documents;
}

export async function getHealth() {
  return asJson(await fetch(`${BASE}/health`));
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
  let sawMeta = false;
  let completion = null;
  function handle(line) {
    if (!line.trim()) return;
    const event = JSON.parse(line);
    if (completion) throw new Error("Unexpected event after the answer completed.");
    if (event.type === "meta" && !sawMeta) {
      sawMeta = true;
      onMeta?.(event);
    } else if (event.type === "token" && sawMeta && typeof event.text === "string") {
      onToken?.(event.text);
    } else if (event.type === "done" && sawMeta) {
      completion = event;
    } else {
      throw new Error("The API returned an invalid answer stream.");
    }
  }
  try {
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      let newline;
      while ((newline = buffer.indexOf("\n")) >= 0) {
        handle(buffer.slice(0, newline));
        buffer = buffer.slice(newline + 1);
      }
    }
    handle(buffer + decoder.decode());
    if (!completion) throw new Error("The answer stream ended before completion. Try again.");
    onDone?.(completion);
  } catch (error) {
    await reader.cancel().catch(() => {});
    throw error;
  } finally {
    reader.releaseLock();
  }
}

export const MAX_FILE_MB = 20;
export const SUPPORTED = [".pdf", ".txt", ".docx", ".csv", ".md", ".html", ".json", ".pptx"];
export const NOT_FOUND = "I cannot find the answer in your document.";
export const NO_DOCUMENTS = "No document uploaded yet.";
