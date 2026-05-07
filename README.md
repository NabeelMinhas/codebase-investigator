# Codebase Investigator

Codebase Investigator lets a user paste a public GitHub URL, ask questions about the codebase in plain English, and receive answers grounded in cited files and line ranges. Each answer also gets a separate audit pass so a reviewer can judge whether the answer is worth trusting.

## Architecture

- `frontend/`: Next.js app for repo loading, chat, citations, and audit display
- `backend/`: FastAPI API for repo ingestion, hybrid retrieval, answering, auditing, and session storage
- `backend/data/`: local SQLite database and cloned repositories generated at runtime

## Backend flow

1. Clone a public repository and capture commit SHA.
2. Chunk indexed source files into line-based evidence windows.
3. Rank chunks with hybrid retrieval:
   - lexical overlap
   - TF-IDF cosine similarity
4. Send retrieved context plus prior claims to the investigator model.
5. Send the generated answer plus the same context to a separate audit prompt/model.
6. Persist turns and extracted claims for multi-turn consistency.

## Environment

Copy `backend/.env.example` to `backend/.env` and configure:

- `OPENAI_API_KEY`
- `OPENAI_MODEL`
- `OPENAI_AUDIT_MODEL`
- `OPENAI_BASE_URL` if you use an OpenAI-compatible provider

If no API key is configured, the app still runs in fallback mode:

- answers degrade to retrieval-first summaries
- audits degrade to citation-presence checks

## Run backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Run frontend

```bash
cd frontend
npm install
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000 npm run dev -- --port 3000
```

## API

- `POST /api/sessions`
- `GET /api/sessions/{session_id}`
- `POST /api/sessions/{session_id}/questions`

## Notes

- The audit is intentionally a separate pass from answer generation.
- Session memory stores prior claims, not just chat history.
- Retrieval is local and does not require an embeddings service.
