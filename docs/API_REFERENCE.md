# Krikbuzz Live API reference

Base URL during local development: `http://localhost:8000`.

## Authentication

### `POST /api/auth/signup`

Request:

```json
{"email":"fan@example.com","password":"strong-passphrase","name":"Cricket Fan"}
```

Response: `{ "token": "...", "user": { "id": 2, "email": "...", "name": "...", "role": "fan" } }`.

All public sign-ups are assigned the `fan` role by the backend. The role is not accepted from the request body.

### `POST /api/auth/login`

Request: `{ "email": "fan@example.com", "password": "strong-passphrase" }`.

Returns the same `{token,user}` shape. Supply `Authorization: Bearer <token>` to protected routes.

### `GET /api/auth/me`

Returns the authenticated user profile. The server reloads the role from SQLite on each request.

## Match and live feed

- `GET /api/health` returns exactly `{ "status": "ok" }`.
- `GET /api/matches` returns match metadata and the current innings scoreboard.
- `GET /api/matches/demo/balls?since=12` returns all stored balls with `seq > 12` in ascending order.
- Optional `limit=50` returns the most recent `limit` rows after `since`, still ordered oldest-to-newest.
- `GET /api/matches/demo/leaderboard` returns prediction points by fan.
- `GET /api/matches/demo/chat?limit=40` returns recent chat messages.

A ball has an increasing match-level `seq`, `cycle`, `innings`, one-based `over` and `ball`, batter/bowler names, batter runs, extras, total runs, legal-delivery flag, wicket information, commentary, and creation timestamp. Live WebSocket events also include a scoreboard snapshot.

## WebSocket

Connect to:

```text
ws://localhost:8000/ws?matchId=demo&since=12
```

The server replays every ball with `seq > 12` in ascending order before it subscribes the connection to live broadcasts. Each delivery event has `type: "ball"`. Commentary updates use `type: "commentary"`; chat updates use `type: "chat"`.

## Predictions

### `POST /api/matches/demo/predictions`

Requires a bearer token.

```json
{"innings":1,"over":2,"bucket":"6-10"}
```

`over` is one-based. The API accepts a prediction only for the next unstarted over in the active innings. A fan can submit once for that over. The first delivery locks it. The prediction is scored when the over ends (or the innings ends): exact bucket = 10, adjacent bucket = 3, otherwise 0.

Allowed bucket values: `0-5`, `6-10`, `11+`.

## Chat

### `POST /api/matches/demo/chat`

Requires a bearer token.

```json
{"text":"That was a brilliant cover drive!"}
```

The per-process sliding window permits five messages per user per match per ten seconds. Moderation blocks a disallowed message with HTTP 422. Rate limiting returns HTTP 429.

## Ask the match

### `POST /api/matches/demo/ask`

```json
{"question":"Who is the top scorer?"}
```

Returns `{ "answer": "..." }`. The LLM is used only to classify the question into a small allow-list of supported intents. The answer itself is assembled from stored balls. Unsupported questions are declined.

## Admin-only simulator endpoint

### `POST /api/matches/demo/simulate`

Requires a bearer token for the seeded admin account. Emits one additional synthetic ball. Ordinary sign-ups cannot grant themselves the admin role.

## Common errors

| Status | Meaning |
|---|---|
| 401 | Missing, invalid, or expired bearer token |
| 403 | User is authenticated but is not an admin |
| 404 | Match does not exist |
| 409 | Duplicate prediction, or prediction submitted after the over started |
| 422 | Request validation failure or moderated chat message |
| 429 | Chat rate limit exceeded |
