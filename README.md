# Krikbuzz Live — AI-powered real-time cricket match centre

This repository contains the full-stack Krikbuzz Live project source archive.

## Included implementation

- React + TypeScript + Vite mobile-first web client
- FastAPI backend with SQLite persistence
- JWT authentication and fan/admin roles
- Persistent ball-by-ball feed with sequence numbers
- WebSocket live broadcast and reconnect replay
- Always-running demo match simulator (match ID: `demo`)
- Over predictions, scoring and leaderboard
- Realtime fan chat with rate limiting and moderation
- Ask the Match with stored-data-grounded answers
- Configurable LLM integration for commentary, moderation and Q&A
- Backend automated tests and GitHub Actions CI workflow

## Get the source code

Download **Krikbuzz_Live_Full_Stack_Project.zip** from the repository's root, then extract it. The archive contains the `backend/`, `frontend/`, `docs/` and `.github/workflows/` folders.

## Local setup

### Backend (Windows PowerShell)

```powershell
cd backend
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

### Frontend (second terminal)

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Open http://localhost:5173 for the client and http://localhost:8000/docs for the API documentation.

## Documentation

- `docs/CODE_WALKTHROUGH.md` — architecture and execution walkthrough
- `docs/SOURCE_LINE_GUIDE.md` — source-file and line-range explanations
- `docs/API_REFERENCE.md` — API contract and examples

## Important notes

- Set strong local values for `JWT_SECRET` and `ADMIN_PASSWORD` in `backend/.env`.
- Add provider API credentials only to local `.env` files; never commit them.
- The WebSocket hub in this version is single-process; Redis multi-instance fan-out is not implemented.
- The full Vite production build has not yet been independently verified in the authoring environment.
- Review the README inside the extracted source archive for the complete installation, configuration, testing and troubleshooting guide.
