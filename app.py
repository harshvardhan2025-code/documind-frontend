import os

import requests
import streamlit as st

# Backend: run `uv run fastapi dev` inside documind-backend
API_URL = os.getenv("DOCUMIND_API_URL", "http://127.0.0.1:8000")


# ===== API CALLS =====


def api_list_documents():
    r = requests.get(f"{API_URL}/documents", timeout=30)
    r.raise_for_status()
    return r.json()["documents"]


def api_ingest(uploaded_file):
    r = requests.post(
        f"{API_URL}/ingest",
        files={"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")},
        timeout=300,
    )
    r.raise_for_status()
    return r.json()


def api_delete(filename):
    r = requests.delete(f"{API_URL}/documents/{filename}", timeout=30)
    r.raise_for_status()


def api_chat(question, history, source):
    r = requests.post(
        f"{API_URL}/chat",
        json={"question": question, "history": history, "source": source},
        timeout=120,
    )
    r.raise_for_status()
    return r.json()


def error_text(e):
    if isinstance(e, requests.HTTPError):
        try:
            return e.response.json().get("detail", str(e))
        except ValueError:
            return str(e)
    return f"Could not reach the backend at {API_URL}. Is it running?"


# ===== UI =====
st.set_page_config(page_title="Chat with your PDF", page_icon="📄")
st.title("📄 Chat with your PDF")
st.caption("Upload a PDF, then ask questions about it. Every answer comes with citations.")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "ingested" not in st.session_state:
    st.session_state.ingested = set()

# --- Sidebar: upload ---
uploaded_files = st.sidebar.file_uploader(
    "Upload a PDF", type="pdf", accept_multiple_files=True
)

# Streamlit re-runs this file on every click, so only send NEW files to the backend.
for f in uploaded_files or []:
    key = f"{f.name}-{f.size}"
    if key in st.session_state.ingested:
        continue
    with st.spinner(f"Indexing {f.name}..."):
        try:
            result = api_ingest(f)
            st.session_state.ingested.add(key)
            st.sidebar.success(f"{f.name}: {result['chunks']} chunks indexed")
        except requests.RequestException as e:
            st.sidebar.error(f"{f.name}: {error_text(e)}")

# --- Sidebar: documents stored in the backend (they persist across restarts) ---
try:
    pdf_names = api_list_documents()
except requests.RequestException as e:
    st.error(error_text(e))
    st.stop()

if not pdf_names:
    st.info("👈 Upload a PDF from the sidebar to get started.")
    st.stop()

selected_file = st.sidebar.selectbox("📚 Select Document", ["All Documents"] + pdf_names)

if selected_file != "All Documents" and st.sidebar.button("🗑️ Delete this document"):
    try:
        api_delete(selected_file)
        st.session_state.ingested = set()
        st.rerun()
    except requests.RequestException as e:
        st.sidebar.error(error_text(e))


def show_sources(sources):
    with st.expander(f"📚 Sources ({len(sources)})"):
        for s in sources:
            st.markdown(f"**[{s['id']}] {s['file']} · page {s['page']}**")
            st.caption(s["text"])


# Show the conversation so far
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("sources"):
            show_sources(m["sources"])

# Wait for a new question
question = st.chat_input("Ask a question about your PDF")

if question:
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Searching the documents..."):
            try:
                history = [
                    {"role": m["role"], "content": m["content"]}
                    for m in st.session_state.messages
                ]
                source = None if selected_file == "All Documents" else selected_file
                result = api_chat(question, history, source)
            except requests.RequestException as e:
                st.error(error_text(e))
                st.stop()
        st.markdown(result["answer"])
        show_sources(result["sources"])

    # Save both messages so they appear again after the next re-run
    st.session_state.messages.append({"role": "user", "content": question})
    st.session_state.messages.append(
        {"role": "assistant", "content": result["answer"], "sources": result["sources"]}
    )
