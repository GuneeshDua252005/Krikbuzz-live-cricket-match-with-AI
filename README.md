# Krikbuzz Live — AI-powered real-time cricket match centre

A full-stack live cricket match-centre project built with React, TypeScript, FastAPI, SQLite and WebSockets.

> **Repository status:** This repository currently contains the project landing README. The application source tree has not yet been uploaded. Use the steps below to add the contents of the project ZIP. Do not assume the project is runnable from this GitHub repository until `backend/`, `frontend/` and `docs/` appear in its root.

## Project features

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

## Add the full project source

1. Download `Krikbuzz_Live_Full_Stack_Project.zip` from the ChatGPT conversation where it was generated.
2. Extract the ZIP on your Windows computer.
3. Install Git for Windows if `git --version` is not recognized.
4. Open PowerShell in the extracted `krikbuzz-live` folder.
5. Run:

```powershell
git init
git branch -M main
git remote add origin https://github.com/GuneeshDua252005/Krikbuzz-live-cricket-match-with-AI.git
git pull origin main --allow-unrelated-histories
git add .
git commit -m "feat: add complete Krikbuzz Live full-stack source"
git push -u origin main
```

If Git says that `origin` already exists, use `git remote set-url origin https://github.com/GuneeshDua252005/Krikbuzz-live-cricket-match-with-AI.git` instead of `git remote add origin ...`.

If Git reports that there is nothing to commit, check that you opened PowerShell in the extracted project root and that `backend/`, `frontend/`, `docs/` and `.github/` are present.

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

## Security and implementation notes

- Set strong local values for `JWT_SECRET` and `ADMIN_PASSWORD` in `backend/.env`.
- Add provider API credentials only to local `.env` files; never commit them.
- The WebSocket hub in this version is single-process; Redis multi-instance fan-out is not implemented.
- AI provider functionality requires the configured API key; local deterministic fallbacks are available.
- The full Vite production build has not yet been independently verified in the authoring environment.
