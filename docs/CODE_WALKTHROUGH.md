# Krikbuzz Live — source-code walkthrough

This guide follows the source files in execution order and explains their imports, configuration, functions, component state, event handlers, and key statement blocks. Source files also include inline comments and docstrings. Exact editor line numbers may shift as you modify the code, so use the file and function names as the stable navigation points.

## 1. Repository map

```text
krikbuzz-live/
├── backend/
│   ├── app/
│   │   ├── config.py          Environment settings
│   │   ├── database.py        SQLite schema and persistence operations
│   │   ├── hub.py             Ordered WebSocket replay and fan-out
│   │   ├── main.py            REST API, auth dependencies, WebSocket route
│   │   ├── schemas.py         Pydantic request validation
│   │   ├── security.py        Password hashing and bearer JWTs
│   │   ├── simulator.py       Infinite demo-ball generator
│   │   └── services/llm.py    LLM adapter and safe fallbacks
│   ├── tests/test_core.py     Core persistence and security tests
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/App.tsx            Match-centre page and interactive panels
│   ├── src/api.ts             Typed REST client
│   ├── src/main.tsx           React entry point
│   ├── src/styles.css         Responsive and accessible presentation
│   ├── src/types.ts           Shared API data types
│   └── src/useLiveMatch.ts    Initial load, WebSocket, reconnect and UI state
├── docs/
│   ├── API_REFERENCE.md
│   └── CODE_WALKTHROUGH.md
└── README.md
```

## 2. Backend: configuration and schemas

### `backend/app/config.py`

- Imports `dataclass`, `os`, `Path`, and `load_dotenv`. These make environment variables available from a local `.env` file and give the app one typed settings object.
- `Settings` is frozen so runtime code cannot accidentally mutate configuration.
- `jwt_secret` signs tokens; `jwt_expire_minutes` controls token lifetime; `database_path` chooses the SQLite file.
- `cors_origins` is split on commas so local and deployed frontend domains can be configured without code changes.
- `admin_email`, `admin_password`, and `admin_name` define the first-run admin seed. The admin password is hashed before storage.
- `llm_base_url`, `llm_api_key`, `llm_model`, and `llm_timeout_seconds` configure any OpenAI-compatible chat-completions endpoint.
- `simulator_interval_seconds` and `simulator_max_overs` control the synthetic match cadence and innings length.
- `database_file` resolves the configured path to an absolute `Path`, preventing ambiguity about the SQLite file location.

### `backend/app/schemas.py`

- Each Pydantic model describes one request body. FastAPI validates it before the route function executes.
- `SignupRequest` bounds email, password, and name lengths. Passwords must be at least eight characters.
- `LoginRequest` accepts only the email and password needed to authenticate.
- `PredictionRequest` limits innings to 1–2, over to a sensible positive range, and bucket to the three allowed literal strings.
- `ChatRequest` requires 1–500 characters. `AskRequest` requires 3–500 characters.
- The frontend cannot set a role because none of the public request models contains a role field.

## 3. Backend: security

### `backend/app/security.py`

- `PBKDF2_ITERATIONS` sets the work factor used by password hashing.
- `hash_password` creates a new cryptographically random salt for each password, derives a SHA-256 key with PBKDF2, and stores algorithm, iteration count, salt, and digest in one encoded string.
- `verify_password` splits that encoded format, recomputes the digest, and uses `hmac.compare_digest` to avoid a normal string-comparison timing leak.
- `create_access_token` creates a signed HS256 JWT with user ID (`sub`), role, issue time, and expiry time.
- `decode_access_token` verifies the signature and expiry. Invalid tokens produce `None`; callers do not receive raw JWT exceptions.
- The API additionally reloads a user's role from SQLite for each protected request. It does not trust the role claim supplied by the browser.

## 4. Backend: database and scoring rules

### `backend/app/database.py`

- `utc_now` returns timezone-aware ISO timestamps, giving records a consistent time basis.
- `Database.__init__` resolves the SQLite path and creates the parent folder when needed.
- `connection` opens one SQLite connection per operation, enables foreign keys and WAL journaling, commits successful work, rolls back exceptions, and always closes the connection.
- `initialize` creates five durable tables: `users`, `matches`, `balls`, `predictions`, and `chat_messages`. It also creates lookup indexes for sequence replay, over scoring, leaderboard queries, and chat history.
- The `users` table stores only the password hash, not the original password. `role` is constrained to `fan` or `admin`.
- The `matches` table keeps the currently active innings counters and the last global sequence number. `current_cycle` advances after the second innings so the demo can repeat without deleting historical deliveries.
- The `balls` table stores every delivery. `seq` is unique per match. `legal` determines whether the delivery advances the over; wides and no-balls still receive their own sequence numbers.
- The `predictions` table has a unique key over match, cycle, innings, over, and user. This database constraint prevents duplicate picks even if two requests race.
- The `chat_messages` table stores the sender name and text so history remains readable even if a user's profile later changes.
- `create_user`, `get_user_by_email`, and `get_user_by_id` handle account persistence. Public signup hardcodes role `fan` in the SQL statement.
- `get_match`, `list_matches`, and `match_summary` expose match state. `_match_summary` derives overs from legal balls only and computes run rate as runs divided by completed legal overs.
- `create_ball` performs the core state transition in a transaction. It reads the active innings, assigns the next sequence number and over label, writes the delivery, updates the score, settles a completed over, and advances to innings 2 or a new match cycle when required.
- `over_number = legal_balls // 6 + 1` and `ball_in_over = legal_balls % 6 + 1` are calculated before inserting the delivery. An illegal delivery therefore does not consume a legal-ball position.
- An over is scored after six legal deliveries. An innings ending due to ten wickets or the configured over limit also settles any predictions for its final partial over.
- `_settle_over_predictions` sums the `total_runs` in that over and maps the actual total into one of the three buckets. Matching buckets earn 10; an adjacent bucket earns 3; all others earn 0.
- `update_commentary` stores the asynchronous commentary after the initial live ball has already been published.
- `list_balls` returns sequence-ordered rows after the supplied sequence. The optional limit chooses the most recent rows but returns them oldest-to-newest, which keeps the UI timeline ordered.
- `_ball_from_row` turns SQLite integer flags into JSON booleans and renames internal SQL fields to API-friendly `over` and `ball` fields.
- `add_prediction` accepts only the active innings and exactly the next unstarted over. Once any delivery—including a wide—exists in that over, its prediction is locked.
- `leaderboard` totals points and exact hits by user, then applies stable tie-break ordering.
- `add_chat_message` and `list_chat` persist fan messages and retrieve the latest chat window.
- `ask_facts` calculates score, wickets, run rate, top scorer, top bowler, current overs, and the last delivery from stored balls. The LLM never calculates statistics.
- `is_valid_email` is a light format check for this demo. A production registration flow should additionally send email verification links.

## 5. Backend: realtime delivery ordering

### `backend/app/hub.py`

- `_subscribers` keeps the active WebSocket set for each match.
- `_locks` creates one asynchronous lock per match. The same lock protects both ball publication and replay subscription.
- `persist_and_broadcast_ball` acquires the match lock, commits the new ball to SQLite, then broadcasts it before releasing the lock.
- `replay_then_subscribe` acquires that same lock, reads all rows with `seq > since`, sends them in ascending order, and only then adds the socket to the live subscriber set.
- This shared lock closes the common reconnect race: a ball cannot be committed between the replay query and subscriber registration without being either replayed or sent live.
- `_broadcast_locked` sends an event to every subscriber concurrently. A socket that raises during send is removed so it cannot block later fan-out.
- `broadcast` uses the match lock for commentary and chat events as well, preserving a consistent per-match event stream.
- `remove` cleans up the disconnected socket.
- This is a single-process hub. For multiple API processes, publish the same events through Redis pub/sub and keep sequence replay in the shared database.

## 6. Backend: the LLM adapter

### `backend/app/services/llm.py`

- `LLMService.enabled` checks whether an API key has been configured.
- `_complete` sends a standard chat-completions request to the configured endpoint. It catches network, timeout, and response-shape failures so an LLM outage cannot stop the simulator.
- `commentary` serializes only the ball fields needed for a delivery comment. The prompt explicitly prohibits unsupported match context. If the provider is missing or fails, the function uses a deterministic one-line fallback based on the delivery.
- `moderate` asks the configured model to return a JSON decision. If no provider is configured or its response cannot be parsed, a small local conduct-rule check remains available. An HTTP 422 is returned by the route when moderation blocks a message.
- `classify_question` asks the LLM to return one value from a fixed enum. If the provider is unavailable, keyword rules select the same small set of intents.
- The model is not asked to invent or calculate a score. `ask_facts` reads the actual ball rows and the API formats the response from those facts. Unknown intents are declined.

## 7. Backend: simulator and API routes

### `backend/app/simulator.py`

- `BATTERS` and `BOWLERS` are the small synthetic player pools used by the demo generator.
- `_next_delivery` reads the active innings state, selects a batter and bowler, and chooses a synthetic delivery outcome.
- Wide and no-ball outcomes set `legal` to false and add an extra run. Normal outcomes can be dots, singles, boundaries, sixes, or wickets.
- `emit_one` asks the hub to persist and publish the delivery first. It then creates a background task for commentary, so a slow language model cannot delay the ball event.
- `_add_commentary` gets one line from the LLM service, stores it, and broadcasts a `commentary` update keyed by the same ball sequence.
- `run_forever` emits immediately, sleeps for the configured interval, and repeats. Innings/cycle advancement is handled transactionally by the database layer.

### `backend/app/main.py`

- `lifespan` initializes SQLite before requests are served and starts the infinite simulator task. On shutdown it cancels the task cleanly.
- `FastAPI` defines the API title, version, OpenAPI metadata, and lifespan hook.
- `CORSMiddleware` allows the configured frontend origins to call the API.
- `get_current_user` extracts a bearer token, verifies it, and fetches the user from SQLite. Missing/invalid tokens return 401.
- `require_admin` checks the persisted role and returns 403 for a fan. The UI's visibility checks are only convenience; the backend dependency is the actual enforcement.
- `require_match` centralizes 404 handling for unknown match IDs.
- `/api/health` returns the exact health contract.
- Signup validates email, hashes the password, creates a fan account, and returns a JWT plus public user data. Login verifies the stored hash and returns a new token.
- `/api/auth/me` is used by the frontend to restore a login after a page refresh.
- Match, ball, leaderboard, and chat-history GET routes expose the durable read model.
- The predictions POST validates the active match and translates lock/duplicate errors to HTTP 409.
- The chat POST checks the rolling ten-second limit, calls moderation, persists accepted messages, then broadcasts them to fans.
- The ask POST classifies the question, fetches supported facts, and formats a deterministic answer. Unsupported questions receive a refusal instead of a guessed statistic.
- The simulate POST has `require_admin` as a dependency, so only a database-backed admin can trigger a manual ball.
- The `/ws` route accepts a connection, validates the match, runs replay-before-live subscription, and removes the client on disconnect.

## 8. Frontend data flow

### `frontend/src/types.ts`

- Defines TypeScript shapes for users, matches, balls, chat messages, leaderboard entries, and auth responses.
- These types make the frontend's assumptions explicit and allow the compiler to catch mismatched API fields.

### `frontend/src/api.ts`

- `API_BASE` reads `VITE_API_URL` and defaults to the local FastAPI server.
- `request<T>` centralizes fetch, JSON parsing, bearer headers, and conversion of HTTP error details into JavaScript errors.
- The `api` object gives the components typed functions for each route. It does not contain business logic or prediction scoring.

### `frontend/src/useLiveMatch.ts`

- The hook owns match, ball, chat, leaderboard, loading, error, and connection state.
- Initial REST calls fetch the match summary, the latest 50 deliveries, chat history, and leaderboard.
- `lastSeqRef` stores the highest successfully received ball sequence without causing component re-renders.
- The WebSocket URL sends `matchId=demo` and `since=<lastSeq>`. If the socket closes, reconnect attempts use exponential backoff up to ten seconds.
- Ball events are de-duplicated by sequence. New deliveries append to the feed; old deliveries from a replay are ignored if already present.
- Commentary events patch the matching ball row. Chat events append to the chat stream. Completing an over refreshes the leaderboard.
- A component cleanup closes the socket and cancels the reconnect timer.

### `frontend/src/App.tsx`

- The imports bring in React state/effect hooks, the typed API client, the live-match hook, and the `User` type. `MATCH_ID` centralizes the selected demo match ID.
- `AuthPanel` keeps the active mode (`login` or `signup`), form fields, pending state, and feedback message in local component state. Its submit handler chooses the signup or login API based on the selected tab, passes the returned token/user to the parent, and always clears the pending flag in `finally`. When a token and user are present, it renders the account summary and logout action instead of the form.
- `Scoreboard` derives the batting team from the active innings number. It presents `innings_runs`, `innings_wickets`, `overs`, `run_rate`, `last_seq`, and the WebSocket connected/reconnecting state. The `aria-live` region announces important score changes to assistive technology.
- `BallFeed` handles all three render states: loading, no deliveries, and a populated timeline. It reverses a copy of the balls array for newest-first presentation; it does not mutate the hook's ordered state. Each list key is the globally increasing ball sequence. Commentary is shown when available, with an interim text while the background generation task is pending.
- `PredictionPanel` owns the selected run bucket, pending state, and success/error feedback. The three bucket buttons use `role=radio` and `aria-checked`. The submit handler sends the active innings and `next_prediction_over` from the API, rather than trusting an over value typed by the browser.
- `Leaderboard` renders the server's ranking, score, exact predictions, and total picks. It shows a useful empty state before the first prediction is scored.
- `FanChat` owns the draft and submit feedback. It sends text only after confirming the local session is present; the backend remains responsible for actual authorization, rate limiting, and moderation. Incoming messages are added by the WebSocket hook.
- `AskMatch` submits the entered question to the public ask endpoint and separates answer, loading, and error states. The example question is editable and can be replaced by any supported match query.
- `App` creates the live data hook, restores the token from local storage, and calls `/api/auth/me` to check whether the token still represents an active account. Invalid tokens are removed. `authenticated` persists a new token; `logout` clears it.
- The admin simulation button is displayed only when the server-returned user role is `admin`. This is presentation logic only; `require_admin` in FastAPI is the security control. The rest of the page composes the panels into desktop columns and a mobile stacked layout.

### `frontend/src/styles.css`

- The `:root` block defines typography, page colours, and reusable theme variables. Global box sizing and focus-visible rules establish predictable layout and keyboard focus.
- Header and page-container rules establish the max-width layout and responsive spacing.
- Score hero rules create the high-contrast scoreboard, live badge, score typography, overs/run-rate metrics, and decorative stadium-like rings.
- Panel, section-heading, chip, and button rules provide shared reusable card and control styles.
- Ball-feed and leaderboard rules define alignment for sequence labels, commentary, outcomes, rank, and points.
- Prediction, chat, auth, and Ask the Match rules style their interactive controls and feedback states.
- The 900px and 720px media queries collapse the desktop grid and hide the compact navigation on smaller screens. The 380px query tightens spacing for narrow phones.
- `prefers-reduced-motion` disables non-essential transitions/animation for users who request reduced motion.

### `frontend/src/styles.css`, `main.tsx`, and `index.html`

- `main.tsx` mounts the React component tree into the `root` element.
- `index.html` provides the viewport metadata, page title, description, and React mount point.
- `styles.css` provides the dark match header, live scoreboard, responsive dashboard columns, mobile single-column layout, visible focus outlines, screen-reader-only labels, and reduced-motion handling.

## 9. Key end-to-end event sequence

1. The app starts. FastAPI creates the schema and seeds the demo match/admin if they do not exist.
2. The simulator emits a delivery. The hub lock is acquired, the database inserts the next sequence, and the event is sent to currently connected fans.
3. A separate background task asks the LLM for commentary (or uses the deterministic fallback), saves it, and broadcasts a commentary update.
4. A reconnecting browser opens `/ws` with its last sequence. Under the same per-match lock, the server replays every missing delivery before adding the socket to live subscribers.
5. A fan submits a prediction for the next unstarted over. SQLite's unique constraint protects the one-pick rule; the first delivery locks the over.
6. At over completion, the database sums that over's runs and assigns points. The frontend refreshes the leaderboard.
7. A fan chat post passes rate limiting and moderation before being inserted and broadcast.
8. Ask the Match classifies the question, retrieves facts from SQLite, and returns a deterministic response or a clear refusal.

## 10. Current implementation boundaries

- The repository uses SQLite and one in-process WebSocket hub to keep local setup easy. Multi-instance Redis pub/sub is an extension, not silently simulated.
- The demo players and deliveries are synthetic. This is not a live score provider or official cricket feed.
- Push notifications, a service-worker-backed offline PWA, and voice input are not included in this implementation.
- The LLM provider is optional to keep the app runnable with no paid key. Configure a provider to enable model-generated commentary and model-based moderation/question-intent classification; deterministic fallbacks keep the demo operating without it.
- The local conduct-rule fallback is intentionally small and is not a replacement for a production trust-and-safety moderation system.
- Before public deployment, add HTTPS, stronger operational secrets, migrations, persistent distributed rate limiting, observability, abuse review tooling, and load testing.
