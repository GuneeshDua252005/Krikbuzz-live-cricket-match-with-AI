# Krikbuzz Live — source line guide

This guide is a line-numbered navigation companion to `CODE_WALKTHROUGH.md`. It maps every source file to its executable regions and explains the purpose of each import, declaration, function, component, SQL block, style section, and configuration block. The exact source is in the neighbouring files; use your editor's **Go to Line** command with the ranges below. Blank lines, braces, and formatting-only lines are explained together with their surrounding block rather than repeated as standalone prose.

The most important end-to-end path is: `main.py` starts the app → `simulator.py` creates a delivery → `database.py` commits it → `hub.py` broadcasts it → `useLiveMatch.ts` updates the browser → `App.tsx` renders the updated state.

---

## Backend source

### `backend/app/config.py` — lines 1–42

- **Lines 1–5:** import the dataclass, environment/path helpers, and dotenv loader. `load_dotenv()` loads local `.env` settings before the settings object is instantiated.
- **Lines 8–12:** define the immutable `Settings` configuration object. Values are captured from environment variables with development-safe defaults; deployment secrets must be replaced.
- **Lines 13–20:** configure environment name, JWT signing secret and expiry, SQLite location, and the comma-separated CORS allow-list.
- **Lines 21–28:** configure the first-run administrator identity and the optional OpenAI-compatible LLM endpoint, API key, model name, and request timeout.
- **Lines 29–37:** configure simulator cadence and the maximum number of legal overs per innings. The cadence is clamped to 0.25–3.0 seconds so an environment value cannot violate the required three-second maximum.
- **Lines 38–39:** expose `database_file`, resolving the configured SQLite path to an absolute `Path`.
- **Lines 42:** instantiate the single settings object imported by the backend modules.

### `backend/app/schemas.py` — lines 1–30

- **Lines 1–5:** import typing and Pydantic validation primitives.
- **Lines 8–11 (`SignupRequest`):** validate signup email/name lengths and require a password between 8 and 128 characters. There is intentionally no `role` field, so a public caller cannot register as admin.
- **Lines 14–16 (`LoginRequest`):** accept only email and password for login.
- **Lines 19–22 (`PredictionRequest`):** restrict innings to 1 or 2, over to a positive bounded integer, and bucket to exactly `0-5`, `6-10`, or `11+`.
- **Lines 25–26 (`ChatRequest`):** constrain fan-chat messages to 1–500 characters.
- **Lines 29–30 (`AskRequest`):** constrain match questions to 3–500 characters.

### `backend/app/security.py` — lines 1–62

- **Lines 1–14:** import date/time, hashing, HMAC, random salt, JWT and settings dependencies.
- **Lines 16–18:** define HS256 and the PBKDF2 iteration count used for password storage.
- **Lines 21–23 (`hash_password`):** generate a per-password random salt, derive a SHA-256 digest with PBKDF2, and serialize algorithm/rounds/salt/digest into one stored string.
- **Lines 26–40 (`verify_password`):** parse the stored format, recompute the digest with the stored salt and work factor, and compare using `hmac.compare_digest`. Malformed values fail closed.
- **Lines 43–54 (`create_access_token`):** generate a signed JWT with the user's ID, role, issue time, and expiration.
- **Lines 57–62 (`decode_access_token`):** verify signature and expiry; return `None` on invalid or expired tokens.

### `backend/app/database.py` — lines 1–627

- **Lines 1–11:** import SQLite, timezone-aware datetime helpers, path, regex and typing utilities, shared settings, and the password hasher used for seeding the administrator.
- **Lines 14–15 (`utc_now`):** produce ISO-formatted UTC timestamps for persistent records.
- **Lines 18–23 (`Database.__init__`):** store the database path and create its parent directory if needed.
- **Lines 26–38 (`connection`):** open one SQLite connection per operation, enable row dictionaries, foreign-key checking and WAL journaling, then commit on success, roll back on error, and always close.
- **Lines 40–145 (`initialize`):** create the five persistent tables (`users`, `matches`, `balls`, `predictions`, `chat_messages`) and the indexes used for sequence replay, over/innings lookup, leaderboard ordering, and chat history. Seed the `demo` match and create the environment-defined admin only when no user with that email exists.
- **Lines 147–158 (`create_user`):** insert a new public account with the SQL role fixed to `fan`, then return only public profile fields.
- **Lines 160–166 (`get_user_by_email`):** retrieve an account case-insensitively for login.
- **Lines 168–174 (`get_user_by_id`):** retrieve only public user fields by numeric ID; password hashes are not returned to API dependencies.
- **Lines 176–181 (`get_match`):** load a match row by its primary key.
- **Lines 183–186 (`list_matches`):** read all matches and convert each row into a scoreboard-oriented summary.
- **Lines 188–193 (`match_summary`):** return one match's derived summary, or `None` when the ID does not exist.
- **Lines 195–217 (`_match_summary`):** derive cricket overs from legal balls only; compute run rate; inspect the latest over represented in the active innings; determine the next unstarted over; preserve the match-level last sequence.
- **Lines 219–332 (`create_ball`):** perform the main delivery transaction. Read the active cycle/innings and counters; calculate global `seq`, cricket over/ball labels, extras, score and wicket counts; insert the ball; settle a completed over; update the match counters; build the live scoreboard snapshot; and advance to innings 2 or the next synthetic cycle when an innings ends. The sequence counter is not reset between innings or cycles.
- **Lines 335–364 (`_settle_over_predictions`):** sum all total runs in the selected cycle/innings/over, map that sum to one of the three buckets, and assign 10 points for exact, 3 for adjacent, or 0 for the other bucket.
- **Lines 366–371 (`update_commentary`):** update the stored commentary field after the asynchronously generated sentence is ready.
- **Lines 373–450 (`list_balls`):** use cumulative SQL window functions partitioned by cycle and innings. Each returned ball therefore has a correct historical score snapshot even when the caller requests only `seq > since`. Calculate innings completion by looking at the following row and the currently active match state. A bounded query returns its selected rows oldest-to-newest.
- **Lines 453–462 (`_ball_from_row`):** remove SQL-only calculation fields; convert integer flags to booleans; rename `over_number`/`ball_in_over` to API-facing `over`/`ball`.
- **Lines 464–510 (`add_prediction`):** enforce active innings and exactly the next unstarted over, then insert the user's pick. The unique database constraint is the final protection against duplicate predictions.
- **Lines 512–525 (`leaderboard`):** group prediction points by fan and order by points, exact hits, prediction count, then name for deterministic ties.
- **Lines 527–540 (`add_chat_message`):** persist accepted chat with the sender's current display name and timestamp; return the stored row.
- **Lines 542–551 (`list_chat`):** select the newest messages but return the selected window in chronological order.
- **Lines 553–618 (`ask_facts`):** retrieve only stored balls for the current cycle/innings and calculate a constrained set of answer facts: score, wickets, legal-ball overs, run rate, top scorer, leading wicket-taker, or last delivery. No LLM-generated number enters these calculations.
- **Lines 622–627 (`is_valid_email` and `db`):** perform a lightweight email format check and create the shared database repository instance.

### `backend/app/hub.py` — lines 1–65

- **Lines 1–9:** import async locking, subscriber collections, typing and FastAPI's WebSocket type; import the database type for repository operations.
- **Lines 12–17 (`WebSocketHub.__init__`):** create per-match socket sets and per-match async locks.
- **Lines 19–30 (`persist_and_broadcast_ball`):** acquire the match lock, persist the delivery first (allocating its increasing sequence), then send the exact committed event to all current subscribers while retaining the same ordering lock.
- **Lines 32–40 (`replay_then_subscribe`):** acquire that same lock, load all missing balls, send them in ascending sequence with cumulative scoreboard snapshots, and register the socket only after replay completes. This closes the replay/live race.
- **Lines 42–44 (`broadcast`):** serialize chat/commentary broadcasts with delivery events by taking the same match lock.
- **Lines 46–58 (`_broadcast_locked`):** send to subscribers concurrently and remove sockets whose sends fail.
- **Lines 60–62 (`remove`):** remove a disconnected socket under its match lock.
- **Lines 65:** instantiate the process-local hub. It is intentionally not a Redis-backed multi-instance hub.

### `backend/app/services/llm.py` — lines 1–156

- **Lines 1–14:** import JSON handling, regular expressions, types, HTTPX and settings.
- **Lines 17–22 (`LLMService.enabled`):** determine whether a provider API key is configured.
- **Lines 24–47 (`_complete`):** construct an OpenAI-compatible chat-completions request, call the configured provider with a timeout, validate the response shape, and return `None` on network/provider/format errors rather than stopping the match loop.
- **Lines 49–83 (`commentary`):** create a minimal prompt containing only this delivery's batter, bowler, runs, extras, wicket and ball position. Return one short line; if no provider is available, derive a deterministic line from the same ball fields.
- **Lines 85–114 (`moderate`):** ask a configured model for a JSON moderation result. If the service is not configured or returns unusable content, apply a small local conduct-word/phrase fallback. A block is translated into HTTP 422 by the API route.
- **Lines 116–153 (`classify_question`):** reject unsupported scorecard metrics such as fours, sixes, strike rate, extras, partnerships, toss, venue, or weather before classification; constrain LLM output to a fixed intent allow-list; use local keyword fallbacks for supported cricket queries; unsupported intent becomes `unknown` and is refused by the API formatter.
- **Lines 156:** instantiate the LLM adapter.

### `backend/app/simulator.py` — lines 1–85

- **Lines 1–13:** import async scheduling, randomness, typing, settings, database, WebSocket hub, and LLM adapter.
- **Lines 10–13:** define small synthetic batter and bowler pools used only for the demo fixture.
- **Lines 16–20 (`MatchSimulator.__init__`):** initialize a set that tracks outstanding background commentary tasks.
- **Lines 22–58 (`_next_delivery`):** read the active demo innings, choose a batter/bowler, produce occasional wides/no-balls, otherwise choose a batter-run outcome and possible wicket. Illegal deliveries do not advance legal-ball count.
- **Lines 60–68 (`emit_one`):** ask the hub to persist and publish the delivery, then schedule commentary with `asyncio.create_task` so the live ball does not wait for the model.
- **Lines 70–76 (`_add_commentary`):** request one line, save it against the same sequence number, and publish a separate commentary update.
- **Lines 78–82 (`run_forever`):** emit immediately, then sleep for the configured interval and repeat indefinitely. The database advances innings and cycles.
- **Lines 85:** instantiate the simulator.

### `backend/app/main.py` — lines 1–267

- **Lines 1–20:** import async/lifespan helpers, SQLite, FastAPI route/dependency primitives, CORS, schemas, security, LLM, simulator and the shared hub/database.
- **Lines 23–34 (`lifespan`):** initialize durable tables before requests, start the infinite simulator, and cancel its task when the server shuts down.
- **Lines 37–53:** create the FastAPI application and configure CORS using the environment-provided origin list.
- **Lines 56–69 (`get_current_user`):** require a Bearer token, verify the JWT, check the user ID shape, and reload the current user/role from SQLite.
- **Lines 72–78 (`require_admin`):** reject authenticated fans with HTTP 403; never rely on the browser's role display as authorization.
- **Lines 81–85 (`require_match`):** standardize unknown match IDs as HTTP 404.
- **Lines 89–90 (`health`):** implement the exact `{ "status": "ok" }` health contract.
- **Lines 94–103 (`signup`):** normalize and validate email, hash the password, create a fan account, and return a token plus public user object. Duplicate email is a conflict.
- **Lines 107–113 (`login`):** validate the stored password hash and return a fresh token/profile; invalid credentials return 401.
- **Lines 117–118 (`who_am_i`):** return the authenticated public profile for frontend session restoration.
- **Lines 122–123 (`matches`):** return the match list with live summaries.
- **Lines 127–133 (`balls`):** validate match ID and return stored balls after `since`; the database helper attaches the cumulative scoreboard snapshots required for reconnect repair.
- **Lines 137–155 (`create_prediction`):** require authentication, validate the match, insert the prediction, and map closed/duplicate over errors to HTTP 409.
- **Lines 159–161 (`leaderboard`):** return the persistent leaderboard for the selected match.
- **Lines 165–169 (`chat_history`):** return the latest stored chat messages.
- **Lines 173–199 (`post_chat`):** require a fan/admin session, reject blank text, enforce the sliding five-per-ten-second rate window, perform moderation, store the message, and broadcast it only after approval.
- **Lines 203–237 (`ask_match`):** classify the question, fetch allow-listed facts from SQLite, build the answer from those facts, and return a refusal for unknown or unavailable data.
- **Lines 241–246 (`simulate_one_ball`):** require the persisted admin role and emit one extra synthetic demo delivery.
- **Lines 250–267 (`match_socket`):** accept `/ws?matchId=...&since=...`, reject unknown matches, replay missed balls before live subscription, keep the socket open, and remove it on disconnect.

### `backend/tests/test_core.py` — lines 1–149

- **Lines 1–4:** import database/security helpers, LLM adapter, and the asyncio runner used to test async classification without extra pytest plugins.
- **Lines 7–12:** verify password hashing is salted, correct passwords validate, and incorrect passwords fail.
- **Lines 15–45:** create an isolated test database, insert a fan prediction, emit six legal deliveries, verify increasing `seq`, cumulative score and overs, ordered replay, and 10-point exact-bucket scoring.
- **Lines 48–68:** verify that even an illegal delivery (wide) locks the over as soon as it begins.
- **Lines 71–97:** verify the match summary offers the next unstarted over, and that a wide in that over locks it and advances the prediction target.
- **Lines 100–128:** verify the innings/cycle transition, reset of innings scoreboard and prediction target, global sequence continuity, and the `innings_complete` marker in replay rows.
- **Lines 131–138:** verify unsupported statistics such as number of fours are rejected before the LLM can invent or misclassify an answer.
- **Lines 141–149:** verify known questions such as top scorer and current score classify correctly with the local fallback when no provider is configured.

---

## Frontend source

### `frontend/src/types.ts` — lines 1–71

- **Lines 1–8 (`User`):** define the public account fields and role union (`fan` or `admin`).
- **Lines 10–24 (`Match`):** define match metadata and the current innings score, over notation, run rate, next prediction over, and global last sequence.
- **Lines 26–51 (`Ball`):** define one delivery, its legal/wicket/extra/commentary fields, optional innings completion flag, and optional cumulative scoreboard snapshot. Snapshot fields are present on live events and enriched REST/replay deliveries.
- **Lines 53–62 (`ChatMessage`):** type persistent chat records.
- **Lines 64–70 (`LeaderboardEntry`):** type leaderboard aggregate values.
- **Line 71:** type the `{ token, user }` authentication response.

### `frontend/src/api.ts` — lines 1–53

- **Lines 1–8:** import response types so every client call has a typed request/response shape.
- **Line 10:** read `VITE_API_URL`, default to the local FastAPI URL, and remove a trailing slash.
- **Lines 12–24 (`request<T>`):** centralize JSON headers, Bearer-token attachment, fetch, JSON parsing, HTTP error extraction, and generic result typing.
- **Lines 26–52 (`api`):** expose one function per route: signup, login, profile, matches, balls, leaderboard, chat history, prediction submission, chat submission, match question, and admin simulator action. UI components call this object rather than constructing URLs independently.
- **Line 53:** close the typed API object/module.

### `frontend/src/useLiveMatch.ts` — lines 1–169

- **Lines 1–3:** import React hooks, API helper, and domain types.
- **Line 5:** centralize the demo match ID.
- **Lines 7–15:** initialize match, balls, chat, leaderboard, connection/loading/error state and a ref for the last successfully received sequence.
- **Lines 17–24 (`refreshLeaderboard`):** refresh leaderboard data without allowing its request failure to tear down the live score feed.
- **Lines 26–110 (`useEffect` and initial load):** create lifecycle-local socket/retry variables; load match, recent balls, chat and leaderboard concurrently; identify the `demo` match; initialize `lastSeqRef`; and start the WebSocket connection. A failed initial load shows an error and retries.
- **Lines 51–109 (`handleMessage`):** parse the server event. Ball events are de-duplicated by sequence and appended in order; the score state updates from each cumulative snapshot; an innings boundary resets the visible counters and prediction target for the next innings/cycle; commentary events patch the matching ball; chat events append once by message ID. Over/innings completion triggers a leaderboard refresh.
- **Lines 113–151 (`connect`):** construct ws/wss from the configured API base, send the current last sequence, mark the connection state, refresh commentary and match data, and reconnect with exponential delay if the socket closes. On reconnect the backend replays every missed sequence before future live balls.
- **Lines 155–158 (`refreshMatch`):** explicitly refresh the match summary, used after an admin-triggered manual delivery.
- **Lines 160–163 (`refreshChat`):** reload the stored chat window.
- **Lines 165–170:** return the hook's data, connection states, and refresh callbacks to page components.

### `frontend/src/App.tsx` — lines 1–475

- **Lines 1–8:** import React event/state primitives, typed API, live-match hook and user type; define the fixed demo match ID and the login/signup mode type.
- **Lines 10–96 (`AuthPanel`):** manage the login/signup form, input values, busy/error states, call the correct API route on submit, persist successful authentication through the parent callback, and show account/logout state after sign-in.
- **Lines 98–130 (`Scoreboard`):** derive the batting team from the active innings, render runs/wickets/overs/run rate/sequence and expose WebSocket connected state using a live region.
- **Lines 132–160 (`BallFeed`):** render loading, empty or populated states; display latest deliveries with sequence, player names, outcome and generated commentary; preserve source array ordering.
- **Lines 162–233 (`PredictionPanel`):** keep the selected bucket, pending state and feedback; submit active innings/next-over/bucket with Bearer token; expose the three buckets as keyboard-operable radio choices; state the scoring rule.
- **Lines 235–255 (`Leaderboard`):** render ranked users and points or an informative empty state.
- **Lines 257–315 (`FanChat`):** load the user's draft, require an authenticated user for sending, display server errors such as 422/429, and show messages as a scrollable accessible feed.
- **Lines 317–355 (`AskMatch`):** submit a question, show pending/error states, and render the server's data-backed answer.
- **Lines 357–380 (`App` state restoration):** initialize the live hook and authentication state, then validate a saved token against `/api/auth/me` on page load.
- **Lines 382–392 (`authenticated` and `logout`):** persist or clear the browser token and update the current user.
- **Lines 394–404 (`simulateBall`):** call the admin-only simulate endpoint and refresh match data or display an error.
- **Lines 406–475 (`App` render):** assemble header/navigation, loading/error notices, scoreboard, ball feed, predictions, Ask, leaderboard, admin controls, auth, chat, rules and footer. Admin controls are only displayed to admins, but FastAPI still rechecks the role server-side.

### `frontend/src/main.tsx` — lines 1–10

- **Lines 1–2:** import React's root renderer, the app component and global stylesheet.
- **Lines 4–10:** find the `root` node and render the React app inside `React.StrictMode`.

### `frontend/src/styles.css` — lines 1–229

- **Lines 1–19:** define fonts, colour and spacing variables, default font families, and global box sizing.
- **Lines 21–26:** set document scrolling, body background, inherited form fonts, anchor defaults, and visible keyboard focus outlines.
- **Lines 28–47:** style the application shell, header/navigation, brand mark, intro section and page title.
- **Lines 49–72:** style the live scoreboard hero, live/connection indicator, team title, innings label, score, wickets, overs and run-rate metrics.
- **Lines 74–98:** define responsive dashboard columns, shared panels and ball-by-ball feed rows/outcome states.
- **Lines 100–119:** style prediction bucket controls, selected state, button variants, disabled state and inline feedback.
- **Lines 121–133:** style the dark Ask the Match panel, question form, answer region and helper text.
- **Lines 135–144:** style leaderboard rows, ranks, winner highlights, fan names and points.
- **Lines 146–160:** style login/signup tabs, fields, account summary and avatar.
- **Lines 162–176:** style chat stream/messages/composer and match-rules explainer.
- **Lines 178–186:** style loading spinner, error banner, screen-reader-only helper class and footer.
- **Lines 188–226:** apply tablet/mobile breakpoints that collapse columns, simplify header navigation, and keep controls usable on narrow screens.
- **Lines 227–229:** honor `prefers-reduced-motion` by removing non-essential animation/transitions.

### `frontend/index.html` — lines 1–14

- **Lines 1–4:** declare HTML5, language and document head.
- **Lines 5–10:** set encoding, mobile viewport, title and description metadata.
- **Lines 11–14:** create the React root and load the Vite TypeScript entry point as an ES module.

### `frontend/vite.config.ts` — lines 1–7

- **Lines 1–2:** import Vite configuration and the React plugin.
- **Lines 4–7:** register React transformation and set the development server port to 5173.

### `frontend/tsconfig.json` — lines 1–20

- **Lines 1–4:** start the TypeScript project configuration.
- **Lines 5–17:** choose modern ECMAScript/DOM libraries, bundler module resolution, React JSX transform, strict typing, and compiler checks for unused declarations and unsafe fall-through.
- **Lines 18–20:** limit the app compilation input to the `src` directory.

### `frontend/package.json` — lines 1–22

- **Lines 1–7:** define package metadata and mark the frontend as an ES module project.
- **Lines 8–12:** define development, production build and preview commands.
- **Lines 13–21:** declare React/React DOM runtime packages and Vite/React plugin/TypeScript development tools.
- **Line 22:** close the manifest.

### `frontend/src/vite-env.d.ts` — line 1

- Adds Vite's client-side TypeScript ambient declarations, including the typed `import.meta.env` interface.

---

## Root and environment files

- **`backend/app/__init__.py` line 1:** mark the backend application directory as a Python package.
- **`backend/app/services/__init__.py` line 1:** mark the LLM/service directory as a Python package.
- **`.gitignore` lines 1–22:** prevents Python bytecode/virtual environments, `.env` secrets, SQLite databases, pytest caches, `node_modules`, build output, editor settings and OS metadata from being committed.
- **`backend/requirements.txt` lines 1–6:** pins supported version ranges for FastAPI, Uvicorn, HTTPX, PyJWT, dotenv and pytest.
- **`backend/.env.example` lines 1–25:** template for server environment, JWT, seeded admin, optional LLM and simulator settings. Copy it to `.env`; do not commit the real `.env`.
- **`frontend/.env.example` line 1:** sets the local API base URL for Vite.
- **`README.md`:** prerequisite versions, Windows PowerShell startup, authentication roles, provider configuration, endpoint summary, tests, GitHub upload and deployment boundaries.
- **`docs/API_REFERENCE.md`:** endpoint contract, request JSON, auth requirements, WebSocket event format and expected error codes.
- **`docs/CODE_WALKTHROUGH.md`:** conceptual explanation of the runtime, security, persistence, realtime ordering, AI path and UI component responsibilities.

## How to use this guide while studying the code

1. Open the file named in a heading.
2. Navigate to the listed line range in VS Code (`Ctrl+G`, then enter a line number).
3. Read the range together with its bullet explanation.
4. Follow the end-to-end path in the first paragraph to understand how one simulator delivery reaches the scoreboard.
5. For a route, compare `main.py` with the matching request model in `schemas.py`, persistence method in `database.py`, typed caller in `api.ts`, and form/component in `App.tsx`.

The code remains the executable source of truth. If you edit files, line numbers may shift; the file/function names remain stable navigation anchors.
