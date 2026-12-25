<<<<<<< HEAD
# Krikbuzz Live — real-time cricket match centre with AI

Krikbuzz Live is a full-stack, mobile-first cricket match centre. It includes a persistent demo match, a synthetic ball simulator, a REST API, a replay-capable WebSocket hub, fan predictions, a leaderboard, realtime chat, and an optional LLM adapter for commentary, moderation, and question-intent classification.

> **Demo-data notice:** The `demo` match is synthetic. It is not connected to an official cricket data provider and must not be presented as a real international fixture or live score.

## 1. What is included

| Requirement | Implementation |
|---|---|
| M1 — Authentication and roles | Signup/login, PBKDF2 password hashes, signed bearer JWTs, `fan` role on public signup, first-run admin from environment variables, server-side admin check |
| M2 — Live feed and scoreboard | Every delivery persisted in SQLite with a per-match increasing `seq`; legal balls alone advance overs; score and run rate are calculated from innings state |
| M3 — Realtime and reconnect | WebSocket `/ws`; one per-match lock protects both database insertion/broadcast and replay/subscription, so missed balls are replayed in sequence before live events |
| M4 — Predictions | One pick per fan for the next unstarted over; first delivery locks the over; 10 points exact, 3 points adjacent, otherwise 0 |
| M5 — Fan chat | Persistent messages, WebSocket broadcast, five-message/ten-second user/match rate limit, moderation returning HTTP 422 |
| M6 — AI | Background one-line commentary per delivery; model-based chat moderation; model-based question intent classification with all statistics computed from SQLite; deterministic fallbacks when no LLM key is configured |
| M7 — Product quality | Responsive React UI, loading/error/empty states, keyboard-operable controls, labels, live announcements, visible focus styles and reduced-motion support |
| G1 — Redis scale-out | Not implemented in this local starter; the current hub is intentionally single-process. See the scaling notes below. |
| G2 — Innings summary | Not implemented. |
| Bonus — PWA, push, voice | Not implemented. |

## 2. Technology choices

- **Frontend:** React + TypeScript + Vite.
- **Backend:** Python + FastAPI.
- **Storage:** SQLite with WAL journaling and foreign-key constraints. SQLite makes the first local run simple; the repository can be migrated to PostgreSQL later.
- **Realtime:** Native FastAPI WebSockets.
- **Authentication:** PBKDF2-HMAC-SHA256 password hashing and signed HS256 JWT bearer tokens.
- **LLM adapter:** OpenAI-compatible chat-completions API. It can be pointed at a compatible Groq, OpenRouter, or Gemini endpoint.

The frontend uses Vite 8.4 and React 19.3-compatible package ranges. Use Node.js 22.12+ for the Vite 8 toolchain. The backend supports Python 3.11+.

## 3. Project layout

```text
krikbuzz-live/
├── README.md
├── .gitignore
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── hub.py
│   │   ├── main.py
│   │   ├── schemas.py
│   │   ├── security.py
│   │   ├── simulator.py
│   │   └── services/
│   │       ├── __init__.py
│   │       └── llm.py
│   └── tests/
│       └── test_core.py
├── frontend/
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   └── src/
│       ├── App.tsx
│       ├── api.ts
│       ├── main.tsx
│       ├── styles.css
│       ├── types.ts
│       └── useLiveMatch.ts
├── docs/
│   ├── API_REFERENCE.md
│   └── CODE_WALKTHROUGH.md
```

The detailed source tour is in [`docs/CODE_WALKTHROUGH.md`](docs/CODE_WALKTHROUGH.md). The complete route and payload reference is in [`docs/API_REFERENCE.md`](docs/API_REFERENCE.md).

## 4. Prerequisites

Install these before running the project:

1. Python 3.11 or newer.
2. Node.js 22.12 or newer and npm.
3. Git, if you plan to push the project from a terminal. GitHub's website can also upload the repository files without installing Git.
4. An LLM API key is optional. Without it, the app runs using deterministic commentary and local fallback moderation/intent rules.

## 5. Run the backend on Windows 11 (PowerShell)

Open PowerShell in the repository folder. The backend commands below assume the current directory is `krikbuzz-live`.

### Step 1 — create and activate a virtual environment
=======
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
>>>>>>> b6171783859bb811259402d7dd67fefa5271499f

```powershell
cd backend
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
<<<<<<< HEAD
```

If PowerShell blocks activation in the current terminal, use this terminal-only policy and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### Step 2 — create the backend environment file

```powershell
Copy-Item .env.example .env
notepad .env
```

At minimum, change `JWT_SECRET` to a long random value and replace `ADMIN_PASSWORD` before starting the backend for the first time. Example format:

```dotenv
JWT_SECRET=paste-a-long-random-secret-here
ADMIN_EMAIL=admin@krikbuzz.local
ADMIN_PASSWORD=use-a-unique-strong-password-here
ADMIN_NAME=Krikbuzz Admin
DATABASE_PATH=./krikbuzz.db
CORS_ORIGINS=http://localhost:5173
```

The admin user is seeded only when the app first creates the database. If you already started the app with a different admin password, changing `.env` will not automatically reset the existing database user's password. For a fresh local demo, stop the backend, back up or delete `backend/krikbuzz.db`, then restart it after editing `.env`. Do not delete a database that contains work you need.

### Step 3 — install dependencies and start FastAPI

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API is available at `http://localhost:8000`. Interactive Swagger documentation is at `http://localhost:8000/docs`.

Verify the required health route in a second PowerShell terminal:

```powershell
Invoke-RestMethod http://localhost:8000/api/health
```

Expected result:

```text
status
------
ok
```

The simulator emits its first ball immediately after startup and continues at the configured interval (2.5 seconds by default). It moves through two innings and starts another cycle without deleting old ball records.

## 6. Run the frontend

Keep the backend terminal running. Open a second PowerShell terminal at the repository root:
=======
Copy-Item .env.example .env
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

### Frontend (second terminal)
>>>>>>> b6171783859bb811259402d7dd67fefa5271499f

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

The page loads the current match summary, latest deliveries, chat history, and leaderboard. It then connects to `/ws?matchId=demo&since=<last-seq>`. If the WebSocket drops, the client reconnects using the last sequence number it successfully received.

## 7. Sign in and test the roles

### Fan account

Use **Create account** in the page. Every public registration becomes a `fan`. A fan can:

- view the match and ball-by-ball commentary;
- predict the next unstarted over;
- join fan chat;
- view the leaderboard;
- ask questions about stored match data.

### Admin account

Use the email and password set in `backend/.env` (`ADMIN_EMAIL` and `ADMIN_PASSWORD`). The admin can use the extra **Emit one demo ball** control. The server independently enforces the `admin` role on `POST /api/matches/demo/simulate`; hiding the button in React is not the security boundary.

## 8. Enable an LLM provider (optional)

The app uses an OpenAI-compatible `/chat/completions` endpoint. Add the provider values to `backend/.env`:

```dotenv
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_API_KEY=your-provider-api-key
LLM_MODEL=your-currently-supported-model-id
LLM_TIMEOUT_SECONDS=8
```

Use the base URL and currently supported model identifier from your chosen provider's documentation. The example base URL is for a Groq-compatible endpoint; other providers may use a different base URL and model name. Keep the key only in the backend `.env` file. Never put an LLM secret in `frontend/.env` or commit it to GitHub.

LLM usage in this project:

- **Commentary:** one delivery-only prompt runs in a background task after the ball has been persisted and broadcast. A slow provider cannot delay the ball event.
- **Moderation:** chat text is checked before it is stored or broadcast. A blocked message returns HTTP 422.
- **Ask the match:** the LLM classifies the question into a fixed list of intents. The actual answer values come from database queries, not model-generated cricket statistics. Unknown intents are refused.

With a blank `LLM_API_KEY`, the project remains runnable. Commentary uses short deterministic templates, and moderation/question classification use small local fallback rules. For a deployed product, configure a real provider and evaluate the moderation prompts and fallback rules against a representative abuse test set.

## 9. API contract quick reference

| Method | Route | Authentication |
|---|---|---|
| `GET` | `/api/health` | Public |
| `POST` | `/api/auth/signup` | Public |
| `POST` | `/api/auth/login` | Public |
| `GET` | `/api/auth/me` | Bearer token |
| `GET` | `/api/matches` | Public |
| `GET` | `/api/matches/{id}/balls?since={seq}` | Public |
| `POST` | `/api/matches/{id}/predictions` | Bearer token |
| `GET` | `/api/matches/{id}/leaderboard` | Public |
| `GET` | `/api/matches/{id}/chat` | Public |
| `POST` | `/api/matches/{id}/chat` | Bearer token |
| `POST` | `/api/matches/{id}/ask` | Public |
| `POST` | `/api/matches/{id}/simulate` | Admin bearer token |
| WebSocket | `/ws?matchId={id}&since={seq}` | Public demo feed |

See [`docs/API_REFERENCE.md`](docs/API_REFERENCE.md) for example payloads, event formats, and error codes.

## 10. Important implementation details

### Sequence and replay guarantee

The ball simulator and a reconnecting WebSocket use the same per-match `asyncio.Lock` in `hub.py`:

1. Publishing acquires the lock, inserts the ball into SQLite, and sends the event to existing subscribers.
2. Reconnect acquires the same lock, reads every stored ball after the caller's `since` value, sends those balls in ascending `seq` order, and only then registers the socket for live messages.
3. A new ball cannot slip between the replay query and subscription registration. It is either part of the replay or broadcast after the socket joins.

This is the key ordering guarantee for the single-process implementation. It does not by itself coordinate separate API processes.

### Score and overs

Every delivery increments `seq`, including wides and no-balls. Only legal deliveries increase `innings_legal_balls`. Overs are represented as `legal_balls // 6` plus the remainder; the run rate is `innings_runs / (legal_balls / 6)`. A wide/no-ball therefore appears in the feed without advancing the legal-ball count.

### Prediction rules

`over` is one-based. The user is allowed to predict only the next unstarted over in the active innings. The first delivery of an over causes subsequent predictions for that over to be rejected. The database's unique constraint enforces one prediction per fan per over. Points are settled at the end of six legal balls or when the innings ends.

### Persistent storage

The default SQLite file is `backend/krikbuzz.db`. It is created on first backend start and excluded from Git by `.gitignore`. User accounts, balls, predictions, and chat messages remain across backend restarts.

## 11. Run tests

From the backend directory with its virtual environment active:

```powershell
python -m pip install pytest
python -m pytest -q
```

The included tests check salted password hashing, ordered sequence assignment, replay queries, prediction settlement, and the lock-after-first-delivery rule.

## 12. GitHub Repository

The Krikbuzz Live project is maintained in the following GitHub repository:

[https://github.com/GuneeshDua252005/Krikbuzz-live-cricket-match-with-AI](https://github.com/GuneeshDua252005/Krikbuzz-live-cricket-match-with-AI)

To obtain the source code:

```powershell
git clone https://github.com/GuneeshDua252005/Krikbuzz-live-cricket-match-with-AI.git
cd Krikbuzz-live-cricket-match-with-AI
```

Review `.gitignore` before committing future changes. Never commit `.env` files containing actual secrets, API keys, JWT credentials, local databases, virtual environments, or `node_modules`.

## 13. Deploying and scaling beyond the demo

The included hub is an in-process implementation. If you run two or more FastAPI workers, each process has its own subscriber set and lock. A ball emitted in one process would not automatically reach sockets connected to the other process. For G1, publish each committed ball/chat/commentary event to a Redis channel such as `match:demo`; each API process subscribes and fans the message out to its local WebSockets. Keep SQLite replaced by PostgreSQL (or another shared transactional database) so the sequence and prediction uniqueness rules are global. Use a transactional outbox if you need a guarantee that a committed database row and its Redis event cannot diverge after a process crash.

Before real public use, also add:

- HTTPS/WSS termination and secure deployment secrets;
- database migrations and backups;
- distributed rate limiting (for example, Redis sorted sets);
- stronger moderation, reporting, blocking, and human review;
- structured logs, metrics, tracing, and alerting;
- load tests for one-second fan-out under realistic connection counts;
- official score-data licensing/provider integration if real matches are required;
- PWA service worker, push notification permission flow, and voice input only after their privacy and offline behaviour have been designed.

## 14. Known boundaries

This is a complete runnable full-stack assignment starter, not a claim of a production-scale cricket platform. It satisfies the core local demo flows and persistence contract. The synthetic simulator, single-process WebSocket hub, local fallback moderation, and omitted PWA/push/voice/innings-summary features are explicit boundaries described above.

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
- Configure strong local values for `JWT_SECRET` and `ADMIN_PASSWORD` in `backend/.env`.
- Keep provider API credentials in local environment files and never commit actual secrets.
- The full Vite production build has not yet been independently verified.
