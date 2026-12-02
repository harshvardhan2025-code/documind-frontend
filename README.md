# DocuMind Chat (Streamlit Frontend)

A Streamlit app for chatting with your PDF documents. Upload PDFs, pick a document, ask questions, and get answers with citations showing the source file, page, and text.

This is only the user interface. All the work (PDF parsing, embeddings, vector search, Gemini) is done by the **documind-backend** API, which this app calls over HTTP. You need the backend running to use it.

## Features

- Upload multiple PDFs from the sidebar
- Choose **All Documents** or a single PDF to search
- Answers with source references (filename, page, retrieved text)
- Conversation history within the session
- Documents persist in the backend, so they are still there after a restart
- Delete a document from the sidebar
- Clear error messages if the backend is unreachable

## How it works

```
Streamlit UI  ──HTTP──▶  documind-backend (FastAPI)  ──▶  ChromaDB + Gemini
```

| User action | API call |
|---|---|
| Upload a PDF | `POST /ingest` |
| Open the app / refresh the document list | `GET /documents` |
| Ask a question | `POST /chat` (with chat history and selected document) |
| Delete a document | `DELETE /documents/{filename}` |

Streamlit re-runs the whole script on every interaction, so the app remembers which files it has already sent to the backend and only uploads new ones. Chat messages are kept in `st.session_state` for the current session.

## Setup

### Prerequisites

- Python 3.12 or newer
- [uv](https://docs.astral.sh/uv/)
- The **documind-backend** repository, set up and running (see its README)

### 1. Start the backend

In the backend project:

```bash
cd documind-backend
uv run fastapi dev
```

It should be available at http://127.0.0.1:8000.

### 2. Install and run the frontend

```bash
git clone https://github.com/harshvardhan2025-code/documind-frontend.git
cd documind-frontend
uv sync
cp .env.example .env
uv run streamlit run app.py
```

The app opens at http://localhost:8501.

### Configuration

| Variable | Default | Description |
|---|---|---|
| `DOCUMIND_API_URL` | `http://127.0.0.1:8000` | Where the backend is running |

Set it in `.env` or export it in your shell if the backend runs on another host or port. No API keys are needed here, since the Gemini key belongs to the backend.

## Usage

1. Upload one or more PDFs in the sidebar and wait for the "chunks indexed" confirmation.
2. Pick **All Documents** or a single PDF in the dropdown.
3. Type a question in the chat box.
4. Read the answer, and expand **Sources** under it to see which pages it came from.

Changing the dropdown doesn't re-index anything. Starting the app later shows the documents you uploaded before.

## Troubleshooting

| Problem | Fix |
|---|---|
| "Could not reach the backend" | Start the backend and check `DOCUMIND_API_URL` |
| "No extractable text found" | The PDF is probably scanned images. Run OCR on it first |
| Document list is empty after upload | Check the backend terminal for errors, such as a missing or invalid `GOOGLE_API_KEY` |

## Project structure

```
pdf-rag-chatbot/
├── app.py            # the whole Streamlit app
├── pyproject.toml
├── requirements.txt
└── .env.example
```

## Tech stack

Python 3.12+, Streamlit, Requests, uv.
