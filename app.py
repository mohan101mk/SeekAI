import os
import pathlib
import tempfile
import uuid

import streamlit as st

from backend import (
    MAX_FILE_MB,
    SUPPORTED_EXTENSIONS,
    answer_question,
    delete_session_documents,
    run_janitor,
    upsert_documents,
)

st.set_page_config(page_title="SeekAI", page_icon="🔍")


@st.cache_data(ttl=3600, show_spinner=False)
def janitor_hourly() -> bool:
    """Retention cleanup runs at most once an hour per server, not on every new tab."""
    run_janitor(max_age_hours=24)
    return True


def format_timings(t: dict) -> str:
    labels = {
        "condense": "rewrite",
        "retrieval": "retrieval",
        "verification": "verification",
        "first_token": "first token",
        "total": "total",
    }
    return " · ".join(f"{labels[k]} {t[k]} ms" for k in labels if k in t)


def render_trust(meta: dict) -> None:
    """v2: how many claims survived verification, and the calibrated confidence."""
    claims = meta.get("claims") or []
    if not claims and meta.get("confidence") is None:
        return
    kept = sum(c["verified"] for c in claims)
    bits = []
    if claims:
        bits.append(f"✅ {kept}/{len(claims)} claims verified against the source text")
        if any(c.get("critic") == "checked" for c in claims):
            bits.append("checked by a second model")
    if meta.get("confidence") is not None:
        bits.append(f"confidence {meta['confidence']:.2f}")
    if meta.get("route"):
        bits.append(f"route: {meta['route']}")
    st.caption(" · ".join(bits))
    dropped = [c for c in claims if not c["verified"]]
    if dropped:
        with st.expander(f"Removed {len(dropped)} unsupported claim(s)"):
            for c in dropped:
                st.markdown(f"~~{c['text']}~~  \n<small>{c['reason']}</small>", unsafe_allow_html=True)


def render_sources(sources: list) -> None:
    if not sources:
        return
    with st.expander(f"Sources ({len(sources)})"):
        for i, s in enumerate(sources, 1):
            page = f", page {s['page']}" if s.get("page") else ""
            st.markdown(f"**[{i}] {s['file_name']}{page}** — similarity {s['score']:.2f}")
            snippet = s["text"][:400] + ("…" if len(s["text"]) > 400 else "")
            st.caption(snippet)


# --- 1. SESSION STATE ----------------------------------------------------------
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())  # tenant key for Qdrant filtering
    st.session_state.messages = []
    st.session_state.indexed = {}  # upload key -> ingestion stats
    st.session_state.uploader_key = 0  # bumped on "Clear" so the uploader forgets its files

janitor_hourly()

st.title("SeekAI 🔍")
st.caption(f"Chat with your documents · Session {st.session_state.session_id[:8]}")

# --- 2. SIDEBAR: UPLOAD --------------------------------------------------------
with st.sidebar:
    st.header("Your documents")
    uploaded_files = st.file_uploader(
        f"Upload documents (max {MAX_FILE_MB} MB each)",
        type=[e.lstrip(".") for e in SUPPORTED_EXTENSIONS],
        accept_multiple_files=True,
        key=f"uploader_{st.session_state.get('uploader_key', 0)}",
    )

    for uploaded_file in uploaded_files or []:
        key = f"{uploaded_file.name}:{uploaded_file.size}"
        if key in st.session_state.indexed:
            continue
        if uploaded_file.size > MAX_FILE_MB * 1024 * 1024:
            st.error(f"{uploaded_file.name} is larger than {MAX_FILE_MB} MB.")
            continue

        suffix = pathlib.Path(uploaded_file.name).suffix
        with st.spinner(f"Indexing {uploaded_file.name}..."):
            # LlamaIndex readers need a real file on disk; write a temp copy.
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(uploaded_file.getbuffer())
                temp_path = tmp.name
            try:
                stats = upsert_documents(temp_path, st.session_state.session_id, file_name=uploaded_file.name)
                st.session_state.indexed[key] = stats
            except ValueError as e:
                st.error(f"{uploaded_file.name}: {e}")
            except Exception as e:
                st.error(f"Could not index {uploaded_file.name}: {e}")
            finally:
                os.remove(temp_path)

    if st.session_state.indexed:
        st.subheader("Indexed")
        for stats in st.session_state.indexed.values():
            st.markdown(
                f"📄 **{stats['file_name']}**  \n"
                f"<small>{stats['chunks']} chunks · {stats['total_s']} s</small>",
                unsafe_allow_html=True,
            )
        if st.button("Clear my documents", type="secondary"):
            delete_session_documents(st.session_state.session_id)
            st.session_state.indexed = {}
            st.session_state.messages = []
            # A fresh widget key empties the uploader; otherwise the next rerun re-indexes its files.
            st.session_state.uploader_key = st.session_state.get("uploader_key", 0) + 1
            st.rerun()

    st.divider()
    st.caption("Documents are visible only to this session and are deleted automatically after 24 hours.")

# --- 3. CHAT -------------------------------------------------------------------
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        render_trust(message.get("trust", {}))
        render_sources(message.get("sources", []))
        if message.get("timings"):
            st.caption(format_timings(message["timings"]))

if prompt := st.chat_input("Ask something about your documents..."):
    if not st.session_state.indexed:
        st.warning("Please upload a document first!")
    else:
        history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            try:
                with st.spinner("Searching your documents..."):
                    result = answer_question(prompt, st.session_state.session_id, history=history, stream=True)
                if isinstance(result.answer, str):
                    answer = result.answer
                    st.markdown(answer)
                else:
                    answer = st.write_stream(result.answer)
                sources = [s.__dict__ for s in result.sources]
                if answer.strip().startswith("I cannot find the answer"):
                    sources = []
                trust = {"claims": result.claims, "confidence": result.confidence, "route": result.route}
                render_trust(trust)
                render_sources(sources)
                st.caption(format_timings(result.timings_ms))
            except Exception as e:
                answer, sources, trust = f"Something went wrong while answering: {e}", [], {}
                st.error(answer)
                result = None

        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": answer,
                "sources": sources,
                "trust": trust,
                "timings": result.timings_ms if result else {},
            }
        )
