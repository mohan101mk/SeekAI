import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import {
  MAX_FILE_MB,
  SUPPORTED,
  createSession,
  deleteSession,
  streamQuery,
  uploadDocument,
} from "./api";
import { Icon } from "./icons";
import Markdown from "./Markdown";

const STORE_KEY = "seekai.session.v1";
const CUTOFF = "0.40";

// Why a v2 answer was withheld (backend refusal_reason).
const REFUSAL_WHY = {
  gate: `No passage scored above ${CUTOFF} for this question, so the model was not called.`,
  cutoff: `No passage scored above ${CUTOFF} for this question, so the model was not called.`,
  llm: "The model read the closest passages and found no answer in them, so SeekAI declined instead of guessing.",
  unverified: "The model drafted an answer, but none of its claims could be matched to the quoted source text, so SeekAI withheld it.",
  critic: "A second model read the cited passages and found they don’t support the drafted answer, so SeekAI withheld it.",
  low_confidence: "Some claims checked out, but confidence was below the calibrated threshold, so SeekAI declined rather than risk a wrong answer.",
};
const SAMPLE = { url: "/sample/northwind-handbook.md", name: "northwind-handbook.md" };
const SAMPLE_QUESTIONS = [
  { q: "How many days of paid annual leave do employees get?", why: "Fact lookup" },
  { q: "And how many of those can be carried forward?", why: "Follow-up, uses the chat history" },
  { q: "How do I bake sourdough bread?", why: "Out of scope, should decline" },
];

const uid = () => (crypto.randomUUID ? crypto.randomUUID() : String(Date.now() + Math.random()));

function load() {
  try {
    return JSON.parse(sessionStorage.getItem(STORE_KEY)) || {};
  } catch {
    return {};
  }
}
function save(state) {
  try {
    sessionStorage.setItem(STORE_KEY, JSON.stringify(state));
  } catch {
    /* storage unavailable: the app still works, it just won't survive a reload */
  }
}

const isRefusal = (text) => /^\s*I cannot find the answer/i.test(text || "");
const isNoDocs = (text) => /^\s*No document uploaded yet/i.test(text || "");

function fmtMs(ms) {
  if (ms == null) return null;
  return ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(2)} s`;
}

function timingLine(t = {}, modelCalled) {
  const parts = [];
  if (t.condense != null) parts.push(`rewrite ${fmtMs(t.condense)}`);
  if (t.retrieval != null) parts.push(`retrieval ${fmtMs(t.retrieval)}`);
  if (t.first_token != null) parts.push(`first token ${fmtMs(t.first_token)}`);
  if (t.total != null) parts.push(`total ${fmtMs(t.total)}`);
  if (!modelCalled && t.total != null) parts.push("model not called");
  return parts.join(" · ");
}

function plain(text) {
  return (text || "")
    .split("\n")
    .map((l) =>
      l
        .replace(/^#{1,6}\s*/, "")
        .replace(/\*\*([^*]+)\*\*/g, "$1")
        .replace(/(^|\s)\*([^*\s][^*]*)\*/g, "$1$2")
        .trim()
    )
    .filter(Boolean)
    .join("\n");
}

const STOP = new Set(
  "the a an and or of to in on for is are was be by with as at it its that this from how what when who which do does can i my your our their there many much".split(" ")
);
const words = (s) => (s.toLowerCase().match(/[a-z0-9₹$%,.]+/g) || []).map((w) => w.replace(/[,.]+$/, "")).filter((w) => w && !STOP.has(w));

/**
 * Finds the sentence in a retrieved chunk that best matches the question and
 * answer (simple word overlap, computed in the browser) so a label can show the
 * passage that matters instead of the chunk's first line.
 */
const MIN_OVERLAP = 2; // shared content words before a sentence counts as "closest"

function bestPassage(text, query) {
  const clean = plain(text);
  const sentences = clean.split(/(?<=[.!?])\s+|\n+/).filter((s) => s.trim().length > 12);
  if (!sentences.length) return { before: "", hit: clean, after: "", matched: false };
  const q = new Set(words(query));
  let best = 0;
  let bestScore = -1;
  sentences.forEach((s, i) => {
    const score = words(s).filter((w) => q.has(w)).length;
    if (score > bestScore) [best, bestScore] = [i, score];
  });
  const hit = sentences[best];
  const at = clean.indexOf(hit);
  return { before: clean.slice(0, at), hit, after: clean.slice(at + hit.length), matched: bestScore >= MIN_OVERLAP };
}

/** The nearest heading above a sentence in the raw chunk ("## 2. Leave Policy" -> "Leave Policy"). */
function sectionFor(rawText, sentence) {
  const probe = (sentence || "").slice(0, 32);
  let heading = null;
  for (const line of (rawText || "").split("\n")) {
    const md = line.match(/^#{1,6}\s+(.+)$/);
    const numbered = line.match(/^\s*\d+(?:\.\d+)*\.?\s+([A-Z][^.!?]{2,60})$/);
    // Readers often keep headings as a bare short line ("Security"): title-like, no end punctuation.
    const bare = !md && !numbered && /^[A-Z][^.!?:;,]{2,48}$/.test(line.trim()) && line.trim().split(/\s+/).length <= 6 ? [null, line.trim()] : null;
    const found = md || numbered || bare;
    if (found) heading = found[1].replace(/^\d+(?:\.\d+)*\.?\s*/, "").replace(/\*/g, "").trim();
    if (probe && plain(line).includes(probe)) break;
  }
  return heading;
}

/* ----------------------------- Evidence ------------------------------ */

const LINE = 13.5 * 1.55; // .label-text font-size × line-height

/** Removes the heading line that already titles the label, so it isn't printed twice. */
function withoutHeading(text, heading, fromEnd) {
  if (!heading) return text;
  const lines = text.split("\n");
  const same = (l) => l.trim().replace(/^\d+(?:\.\d+)*\.?\s*/, "") === heading;
  const idx = fromEnd ? lines.map(same).lastIndexOf(true) : lines.findIndex(same);
  if (idx < 0) return text;
  lines.splice(idx, 1);
  return lines.join("\n");
}

function Passage({ passage, heading, full }) {
  const { before, hit, after, matched } = passage;
  // The expanded view shows the chunk exactly as written, headings included, so every
  // line keeps its section. Only the collapsed excerpt drops the heading that titles the label.
  const collapsedBefore = withoutHeading(before, heading, false);
  const boxRef = useRef(null);
  const markRef = useRef(null);
  const headRef = useRef(null);
  // Split `before` at the section heading that titles the label, so the expanded view can open on it.
  const lines = before.split("\n");
  const same = (l) => heading && l.trim().replace(/^\d+(?:\.\d+)*\.?\s*/, "") === heading;
  const hIdx = matched ? lines.map(same).lastIndexOf(true) : -1;
  const preHead = hIdx >= 0 ? lines.slice(0, hIdx).join("\n") + (hIdx > 0 ? "\n" : "") : before;
  const headLine = hIdx >= 0 ? lines[hIdx] : null;
  const postHead = hIdx >= 0 ? "\n" + lines.slice(hIdx + 1).join("\n") : "";

  // When a label opens to the full chunk, scroll so it opens on the section heading (or two lines
  // above the matched sentence), snapped to a whole line so no row is half-clipped.
  useEffect(() => {
    const box = boxRef.current;
    const anchor = headRef.current || markRef.current;
    if (!full || !box || !anchor) return;
    // .is-full is position: relative, so offsetTop is measured from the box
    const target = headRef.current ? anchor.offsetTop - 6 : anchor.offsetTop - 2 * LINE;
    box.scrollTop = Math.max(0, Math.round(target / LINE) * LINE);
  }, [full]);

  if (full)
    return (
      <>
        <span className="label-text is-full" ref={boxRef}>
          {matched ? (
            <>
              {preHead}
              {headLine != null && <span ref={headRef}>{headLine}</span>}
              {postHead}
              <mark ref={markRef}>{hit}</mark>
              {after}
            </>
          ) : (
            `${before}${hit}${after}`
          )}
        </span>
        {matched && <span className="label-note">Highlight: closest sentence by word overlap</span>}
      </>
    );
  // Collapsed: open on the closest sentence when there is one, unhighlighted.
  const shown = matched ? `${hit} ${after}` : `${collapsedBefore}${hit}${after}`;
  return <span className="label-text">{shown}</span>;
}

function EvidenceLabels({ sources, query }) {
  const [focused, setFocused] = useState(null);
  const toggle = (i) => setFocused(focused === i ? null : i);
  return (
    <div className={`labels ${focused != null ? "is-dimmed" : ""}`} onKeyDown={(e) => e.key === "Escape" && setFocused(null)}>
      {sources.map((s, i) => {
        const passage = bestPassage(s.text, query);
        const section = sectionFor(s.text, passage.hit);
        const isFocused = focused === i;
        return (
          <div
            key={i}
            className={`label ${isFocused ? "is-focused" : ""}`}
            // Clicking the card toggles it, unless the reader is selecting text to copy.
            onClick={(e) => {
              if (e.target.closest("button")) return;
              if (window.getSelection()?.isCollapsed !== false) toggle(i);
            }}
          >
            <button type="button" className="label-head" aria-expanded={isFocused} onClick={() => toggle(i)}>
              <span className="label-acc mono">
                {String(i + 1).padStart(2, "0")} · {s.file_name}
                {s.page ? ` · p. ${s.page}` : ""}
              </span>
              <span className="label-title">{section || (s.page ? `Page ${s.page}` : "Passage")}</span>
              <span className="score mono">
                <span>{s.score.toFixed(2)}</span>
                <span className="track" aria-hidden="true">
                  <i style={{ width: `${Math.max(4, Math.min(100, s.score * 100))}%` }} />
                </span>
                <span className="sr-only">similarity</span>
              </span>
            </button>
            <Passage passage={passage} heading={section} full={isFocused} />
          </div>
        );
      })}
    </div>
  );
}

/** The answer is the exhibit; file citations belong on the labels, not in its text. */
function stripFileCitations(text) {
  return (text || "")
    .replace(/\s*\((?:see\s+|source:\s*)?[^()]*?\.(?:md|pdf|docx|pptx|txt|csv|html|json)\b[^()]*\)/gi, "")
    .replace(/\s+([.,;:])/g, "$1");
}

/* ---------------------------- Verification ---------------------------- */

/** v2 only: how many drafted claims survived the source check, and the calibrated confidence. */
function Verification({ claims, confidence, threshold }) {
  const [open, setOpen] = useState(false);
  if (!claims?.length) return null;
  const kept = claims.filter((c) => c.verified).length;
  const dropped = claims.filter((c) => !c.verified);
  return (
    <div className="verify">
      <p className="verify-line">
        <span className="mono">
          {kept}/{claims.length}
        </span>{" "}
        {claims.length === 1 ? "claim" : "claims"} checked against the source
        {claims.some((c) => c.critic === "checked") && " and by a second model"}
        {confidence != null && (
          <>
            {" · "}confidence <span className="mono">{confidence.toFixed(2)}</span>
            {threshold != null && (
              <span className="verify-threshold">
                {" "}
                (answers below <span className="mono">{threshold.toFixed(2)}</span> are withheld)
              </span>
            )}
          </>
        )}
        {dropped.length > 0 && (
          <>
            {" · "}
            <button type="button" className="link-quiet" aria-expanded={open} onClick={() => setOpen(!open)}>
              {dropped.length} removed
            </button>
          </>
        )}
      </p>
      {open && (
        <ul className="dropped">
          {dropped.map((c, i) => (
            <li key={i}>
              <s>{c.text}</s>
              <span>{c.reason || "not supported by the cited passage"}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/* ------------------------------- Turn -------------------------------- */

function Turn({ turn, isLatest, onToggleEvidence }) {
  const { question, answer, sources, timings, standalone, status, error, stopped, claims, confidence, threshold, refusalReason } = turn;
  const refused = (status === "done" || status === "streaming") && isRefusal(answer);
  const noDocs = isNoDocs(answer);
  const modelCalled = timings?.first_token != null || timings?.generation != null;
  const hasEvidence = sources?.length > 0 && status === "done" && !noDocs;
  const open = turn.evidenceOpen ?? (isLatest && !refused);
  const rewritten = standalone && standalone.trim().toLowerCase() !== question.trim().toLowerCase();

  let body;
  if (status === "pending") {
    body = (
      <div className="thinking" role="status">
        <i aria-hidden="true" /> Searching your documents
      </div>
    );
  } else if (status === "error") {
    body = <div className="answer is-error">Couldn’t get an answer: {error}. Check that the API is running, then ask again.</div>;
  } else if (refused || noDocs) {
    body = (
      <>
        <div className="answer is-refusal">{noDocs ? "No documents yet." : "Not in your documents."}</div>
        <p className="refusal-note">
          {noDocs
            ? "Upload a document first, then ask again."
            : REFUSAL_WHY[refusalReason] ||
              (modelCalled
                ? "The closest passages didn’t contain the answer, so SeekAI declined instead of guessing."
                : `No passage scored above ${CUTOFF} for this question, so the model was not called.`)}
        </p>
      </>
    );
  } else {
    const long = answer.length > 320;
    body = (
      <div className={`answer ${long ? "is-long" : ""}`} aria-live={status === "streaming" ? "polite" : undefined}>
        <Markdown text={stripFileCitations(answer)}>{status === "streaming" && <span className="caret" aria-hidden="true" />}</Markdown>
        {stopped && <p className="refusal-note">Stopped.</p>}
      </div>
    );
  }
  const showVerification = status === "done" && !refused && !noDocs && claims?.length > 0;

  return (
    <article className="turn">
      <h3 className="q">{question}</h3>
      {rewritten && status !== "pending" && (
        <p className="rewrite">
          Searched as <em>{standalone}</em>
        </p>
      )}
      {body}
      {showVerification && <Verification claims={claims} confidence={confidence} threshold={threshold} />}
      {status === "done" && !noDocs && (
        <div className="meta-row">
          {hasEvidence && (
            <button type="button" className="evidence-toggle" aria-expanded={open} onClick={() => onToggleEvidence(turn.id, !open)}>
              {refused ? "Closest passages" : "Evidence"} ({sources.length})
              <Icon name="chevron" />
            </button>
          )}
          <span className="timing mono">{timingLine(timings, modelCalled)}</span>
        </div>
      )}
      {hasEvidence && open && <EvidenceLabels sources={sources} query={`${standalone || question} ${refused ? "" : answer}`} />}
    </article>
  );
}

/* -------------------------------- App -------------------------------- */

export default function App() {
  const stored = useRef(load()).current;
  const [sessionId, setSessionId] = useState(stored.sessionId || null);
  const [docs, setDocs] = useState(stored.docs || []);
  const [turns, setTurns] = useState((stored.turns || []).filter((t) => t.status === "done"));
  const [apiDown, setApiDown] = useState(false);
  const [apiInfo, setApiInfo] = useState(null);
  const [draft, setDraft] = useState("");
  const [dragOver, setDragOver] = useState(false);
  const [confirmClear, setConfirmClear] = useState(false);
  const [busy, setBusy] = useState(false);

  const fileInput = useRef(null);
  const feedRef = useRef(null);
  const textareaRef = useRef(null);
  const abortRef = useRef(null);

  const readyDocs = docs.filter((d) => d.status === "ready");
  const indexing = docs.some((d) => d.status === "indexing");
  const maxChunks = Math.max(1, ...readyDocs.map((d) => d.chunks || 0));
  const totalChunks = readyDocs.reduce((n, d) => n + (d.chunks || 0), 0);
  const hasSample = readyDocs.some((d) => d.file_name === SAMPLE.name);

  useEffect(() => {
    save({ sessionId, docs: docs.filter((d) => d.status === "ready"), turns: turns.filter((t) => t.status === "done") });
  }, [sessionId, docs, turns]);

  const ensureSession = useCallback(async () => {
    if (sessionId) return sessionId;
    const id = await createSession();
    setSessionId(id);
    return id;
  }, [sessionId]);

  const checkApi = useCallback(async () => {
    try {
      const res = await fetch("/api/health");
      if (!res.ok) throw new Error();
      setApiInfo(await res.json());
      setApiDown(false);
      await ensureSession();
    } catch {
      setApiDown(true);
    }
  }, [ensureSession]);

  useEffect(() => {
    checkApi();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // Follow new content (a new question, streaming tokens, labels arriving) unless the
  // reader scrolled up. Opening or closing evidence on a finished turn never scrolls.
  const followRef = useRef({ count: turns.length, lastStatus: null });
  useLayoutEffect(() => {
    const el = feedRef.current;
    const last = turns[turns.length - 1];
    const prev = followRef.current;
    const grew = turns.length > prev.count;
    const live = last && (last.status !== "done" || prev.lastStatus !== "done");
    followRef.current = { count: turns.length, lastStatus: last?.status ?? null };
    if (!el || !(grew || live)) return;
    if (grew || el.scrollHeight - el.scrollTop - el.clientHeight < 260) el.scrollTop = el.scrollHeight;
  }, [turns]);

  useLayoutEffect(() => {
    const ta = textareaRef.current;
    if (!ta) return;
    if (!draft) {
      ta.style.height = ""; // empty: keep the one-line height, never grow for a wrapping placeholder
      return;
    }
    ta.style.height = "auto";
    ta.style.height = `${Math.min(ta.scrollHeight, 160)}px`;
  }, [draft]);

  const patchDoc = (id, patch) => setDocs((ds) => ds.map((d) => (d.id === id ? { ...d, ...patch } : d)));
  const patchTurn = (id, patch) =>
    setTurns((ts) => ts.map((t) => (t.id === id ? { ...t, ...(typeof patch === "function" ? patch(t) : patch) } : t)));

  async function addFiles(fileList) {
    const files = Array.from(fileList || []);
    if (!files.length) return;
    let sid;
    try {
      sid = await ensureSession();
      setApiDown(false);
    } catch {
      setApiDown(true);
      return;
    }
    for (const file of files) {
      const id = uid();
      const ext = `.${file.name.split(".").pop().toLowerCase()}`;
      const base = { id, file_name: file.name, size: file.size };
      if (docs.some((d) => d.status === "ready" && d.file_name === file.name && d.size === file.size)) continue;
      if (!SUPPORTED.includes(ext)) {
        setDocs((ds) => [...ds, { ...base, status: "error", error: `${ext} files aren’t supported. Use PDF, DOCX, PPTX, CSV, MD, HTML, JSON or TXT.` }]);
        continue;
      }
      if (file.size > MAX_FILE_MB * 1024 * 1024) {
        const mb = (file.size / 1024 / 1024).toFixed(1);
        setDocs((ds) => [...ds, { ...base, status: "error", error: `This file is ${mb} MB. The limit is ${MAX_FILE_MB} MB.` }]);
        continue;
      }
      setDocs((ds) => [...ds, { ...base, status: "indexing" }]);
      try {
        const stats = await uploadDocument(sid, file);
        patchDoc(id, { ...stats, status: "ready" });
      } catch (e) {
        patchDoc(id, { status: "error", error: e.message });
      }
    }
  }

  async function loadSample() {
    try {
      const res = await fetch(SAMPLE.url);
      const blob = await res.blob();
      await addFiles([new File([blob], SAMPLE.name, { type: "text/markdown" })]);
    } catch {
      setApiDown(true);
    }
  }

  async function clearAll() {
    setConfirmClear(false);
    abortRef.current?.abort();
    if (sessionId) {
      try {
        await deleteSession(sessionId);
      } catch {
        /* the janitor removes it within 24 h anyway */
      }
    }
    setDocs([]);
    setTurns([]);
    setSessionId(null);
    try {
      setSessionId(await createSession());
    } catch {
      setApiDown(true);
    }
  }

  async function ask(text) {
    const question = (text ?? draft).trim();
    if (!question || busy || !readyDocs.length) return;
    setDraft("");
    const history = turns
      .filter((t) => t.status === "done" && t.answer)
      .flatMap((t) => [
        { role: "user", content: t.question },
        { role: "assistant", content: t.answer },
      ]);
    const id = uid();
    setTurns((ts) => [
      ...ts.map((t) => ({ ...t, evidenceOpen: t.evidenceOpen ?? false })),
      { id, question, answer: "", sources: [], timings: {}, standalone: null, status: "pending" },
    ]);
    setBusy(true);
    const controller = new AbortController();
    abortRef.current = controller;
    try {
      const sid = await ensureSession();
      await streamQuery(sid, question, history, {
        signal: controller.signal,
        onMeta: (m) =>
          patchTurn(id, {
            sources: m.sources,
            standalone: m.standalone_question,
            timings: m.timings_ms,
            claims: m.claims || [],
            confidence: m.confidence ?? null,
            threshold: m.threshold ?? null,
            refusalReason: m.refusal_reason ?? null,
            status: "streaming",
          }),
        onToken: (tok) => patchTurn(id, (t) => ({ answer: t.answer + tok })),
        onDone: (d) => patchTurn(id, { timings: d.timings_ms, status: "done" }),
      });
    } catch (e) {
      if (e.name === "AbortError") patchTurn(id, (t) => ({ status: "done", stopped: true, answer: t.answer || "…" }));
      else patchTurn(id, { status: "error", error: e.message });
    } finally {
      setBusy(false);
      abortRef.current = null;
      textareaRef.current?.focus();
    }
  }

  const onDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    addFiles(e.dataTransfer.files);
  };

  const composerDisabled = !readyDocs.length || apiDown;
  const placeholder = apiDown
    ? "Start the API to ask"
    : readyDocs.length
      ? "Ask about your documents…"
      : indexing
        ? "Indexing your document…"
        : "Upload a document to start";

  return (
    <div className="app">
      <aside className="rail" aria-label="Documents">
        <h1 className="brand">
          SeekAI
          <span className="brand-tag">Answers from your documents, with the evidence.</span>
        </h1>
        <nav className="rail-nav">
          <a href="#/" aria-current="page">
            Chat
          </a>
          <a href="#/evals">Evaluation</a>
        </nav>

        <div
          className={`drop ${dragOver ? "is-over" : ""}`}
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={onDrop}
        >
          <p>Drop PDF, DOCX, PPTX, CSV, MD or TXT files here, up to {MAX_FILE_MB} MB each.</p>
          <button type="button" className="btn btn-primary" onClick={() => fileInput.current?.click()} disabled={apiDown}>
            <Icon name="upload" /> Upload documents
          </button>
          <input
            ref={fileInput}
            type="file"
            multiple
            accept={SUPPORTED.join(",")}
            hidden
            onChange={(e) => {
              addFiles(e.target.files);
              e.target.value = "";
            }}
          />
        </div>

        <section>
          <h2 className="docs-head">
            Documents
            {readyDocs.length > 0 && (
              <span className="mono">
                {readyDocs.length} · {totalChunks} chunks
              </span>
            )}
          </h2>
          {docs.length === 0 ? (
            <p className="docs-empty">Nothing uploaded yet.</p>
          ) : (
            <ul className="docs">
              {docs.map((d) => (
                <li key={d.id} className={`doc is-${d.status}`}>
                  <div className="doc-name">{d.file_name}</div>
                  {d.status !== "error" && (
                    <div className="doc-bar" aria-hidden="true">
                      <i style={{ width: `${Math.max(4, ((d.chunks || 0) / maxChunks) * 100)}%` }} />
                    </div>
                  )}
                  {d.status === "ready" && (
                    <div className="doc-meta mono">
                      {d.pages > 1 ? `${d.pages} pages · ` : ""}
                      {d.chunks} chunk{d.chunks === 1 ? "" : "s"} · indexed in {d.total_s} s
                    </div>
                  )}
                  {d.status === "indexing" && <div className="doc-meta">Parsing, chunking and embedding…</div>}
                  {d.status === "error" && <div className="doc-error">{d.error}</div>}
                </li>
              ))}
            </ul>
          )}
        </section>

        <div className="rail-foot">
          <p>Visible only to this session. Deleted automatically after 24 hours.</p>
          {(docs.length > 0 || turns.length > 0) &&
            (confirmClear ? (
              <div className="confirm">
                Delete all documents and answers?
                <button type="button" className="danger" onClick={clearAll}>
                  Delete
                </button>
                <button type="button" className="link-btn" onClick={() => setConfirmClear(false)}>
                  Cancel
                </button>
              </div>
            ) : (
              <button type="button" className="link-btn" onClick={() => setConfirmClear(true)}>
                Clear documents
              </button>
            ))}
        </div>
      </aside>

      <main className="main">
        <header className="top">
          <h2>Ask about your documents</h2>
          {sessionId && (
            <span className="mono">
              session {sessionId.slice(0, 8)}
              {apiInfo?.pipeline === "v2"
                ? ` · ${apiInfo.retrieval} · top-${apiInfo.top_k}${apiInfo.verify ? " · claims checked" : ""}`
                : ` · top-3 · cut-off ${CUTOFF}`}
            </span>
          )}
        </header>

        {apiDown && (
          <div className="banner" role="alert">
            <Icon name="alert" />
            <div>
              SeekAI can’t reach its API. In the project folder run <code>venv/bin/python -m uvicorn api:app --port 8000</code>, then{" "}
              <button type="button" className="link-btn" style={{ color: "inherit" }} onClick={checkApi}>
                try again
              </button>
              .
            </div>
          </div>
        )}

        <div className="feed" ref={feedRef}>
          <div className="feed-inner">
            {turns.length === 0 ? (
              <section className="welcome">
                <h3>{readyDocs.length ? "Ask anything. Every answer shows its evidence." : "Ask your documents. See the evidence."}</h3>
                <p>
                  {readyDocs.length
                    ? `SeekAI searches ${readyDocs.length === 1 ? readyDocs[0].file_name : `your ${readyDocs.length} documents`} and answers only from what it finds, with the passages it used and how closely they matched.`
                    : "Upload a PDF, Word file or slides and SeekAI answers only from what’s inside, with the passages it used and how closely they matched. Or start with a sample handbook."}
                </p>
                {!readyDocs.length && (
                  <div className="label invite">
                    <span className="label-acc mono">sample · {SAMPLE.name} · 6 sections</span>
                    <span className="label-title">Northwind Robotics employee handbook</span>
                    <span className="label-text">
                      A short, fictional handbook covering leave, expenses, security and reviews. Use it to try a fact lookup, a follow-up
                      question and one SeekAI should decline.
                    </span>
                    <button type="button" className="btn btn-ghost" onClick={loadSample} disabled={apiDown || indexing}>
                      <Icon name="book" /> Load the sample handbook
                    </button>
                  </div>
                )}
                {hasSample && (
                  <div className="suggest">
                    <h4>Try these, in order</h4>
                    <ul>
                      {SAMPLE_QUESTIONS.map((s) => (
                        <li key={s.q}>
                          <button type="button" onClick={() => ask(s.q)} disabled={busy}>
                            {s.q}
                            <span className="why">{s.why}</span>
                          </button>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </section>
            ) : (
              turns.map((t, i) => (
                <Turn
                  key={t.id}
                  turn={t}
                  isLatest={i === turns.length - 1}
                  onToggleEvidence={(id, open) => patchTurn(id, { evidenceOpen: open })}
                />
              ))
            )}
          </div>
        </div>

        <div className="composer">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              busy ? abortRef.current?.abort() : ask();
            }}
          >
            <label htmlFor="question" className="sr-only">
              Question
            </label>
            <textarea
              id="question"
              ref={textareaRef}
              rows={1}
              value={draft}
              placeholder={placeholder}
              disabled={composerDisabled}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                  e.preventDefault();
                  ask();
                }
              }}
            />
            {busy ? (
              <button type="submit" className="btn btn-ghost">
                <Icon name="stop" /> Stop
              </button>
            ) : (
              <button type="submit" className="btn btn-primary" disabled={composerDisabled || !draft.trim()}>
                Ask <Icon name="send" />
              </button>
            )}
          </form>
          <p className="composer-hint">Enter to ask · Shift + Enter for a new line · follow-up questions use the conversation so far</p>
        </div>
      </main>
    </div>
  );
}
