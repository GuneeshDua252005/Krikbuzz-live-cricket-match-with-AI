"""FastAPI application exposing the Krikbuzz Live REST and WebSocket contract."""

import asyncio
from collections import defaultdict, deque
from contextlib import asynccontextmanager
import sqlite3
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings
from app.database import db, is_valid_email
from app.hub import hub
from app.schemas import AskRequest, ChatRequest, LoginRequest, PredictionRequest, SignupRequest
from app.security import create_access_token, decode_access_token, hash_password, verify_password
from app.services.llm import llm
from app.simulator import simulator


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize persistence and run the demo simulator for the app's lifetime."""
    db.initialize()
    simulator_task = asyncio.create_task(simulator.run_forever())
    try:
        yield
    finally:
        simulator_task.cancel()
        try:
            await simulator_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="Krikbuzz Live API",
    version="1.0.0",
    description="Real-time cricket match centre with predictions, fan chat, and AI features.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins) or ["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

bearer_scheme = HTTPBearer(auto_error=False)
chat_timestamps: dict[tuple[int, str], deque[float]] = defaultdict(deque)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict[str, Any]:
    """Validate the bearer JWT and reload the user's current role from the database."""
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Bearer token required")
    payload = decode_access_token(credentials.credentials)
    subject = payload.get("sub") if payload else None
    if not isinstance(subject, str) or not subject.isdecimal():
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.get_user_by_id(int(subject))
    if not user:
        raise HTTPException(status_code=401, detail="User no longer exists")
    return user


async def require_admin(
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Enforce the admin role on the server, not in the browser."""
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin role required")
    return user


def require_match(match_id: str) -> dict[str, Any]:
    match = db.get_match(match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    return match


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/auth/signup")
async def signup(body: SignupRequest) -> dict[str, Any]:
    email = body.email.strip().lower()
    if not is_valid_email(email):
        raise HTTPException(status_code=422, detail="Enter a valid email address")
    try:
        user = db.create_user(email, body.name, hash_password(body.password))
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="An account with that email already exists")
    token = create_access_token(int(user["id"]), user["role"])
    return {"token": token, "user": user}


@app.post("/api/auth/login")
async def login(body: LoginRequest) -> dict[str, Any]:
    user = db.get_user_by_email(body.email)
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    public_user = {key: user[key] for key in ("id", "email", "name", "role", "created_at")}
    token = create_access_token(int(user["id"]), user["role"])
    return {"token": token, "user": public_user}


@app.get("/api/auth/me")
async def who_am_i(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return user


@app.get("/api/matches")
async def matches() -> list[dict[str, Any]]:
    return db.list_matches()


@app.get("/api/matches/{match_id}/balls")
async def balls(
    match_id: str,
    since: int = Query(default=0, ge=0),
    limit: int | None = Query(default=None, ge=1, le=200),
) -> dict[str, Any]:
    require_match(match_id)
    return {"balls": db.list_balls(match_id, since=since, limit=limit)}


@app.post("/api/matches/{match_id}/predictions")
async def create_prediction(
    match_id: str,
    body: PredictionRequest,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    require_match(match_id)
    try:
        prediction = db.add_prediction(
            match_id,
            int(user["id"]),
            body.innings,
            body.over,
            body.bucket,
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="You have already predicted this over")
    return {"prediction": prediction}


@app.get("/api/matches/{match_id}/leaderboard")
async def leaderboard(match_id: str) -> dict[str, Any]:
    require_match(match_id)
    return {"leaderboard": db.leaderboard(match_id)}


@app.get("/api/matches/{match_id}/chat")
async def chat_history(
    match_id: str, limit: int = Query(default=30, ge=1, le=100)
) -> dict[str, Any]:
    require_match(match_id)
    return {"messages": db.list_chat(match_id, limit)}


@app.post("/api/matches/{match_id}/chat")
async def post_chat(
    match_id: str,
    body: ChatRequest,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    require_match(match_id)
    message = body.text.strip()
    if not message:
        raise HTTPException(status_code=422, detail="Message cannot be empty")

    now = asyncio.get_running_loop().time()
    key = (int(user["id"]), match_id)
    timestamps = chat_timestamps[key]
    while timestamps and now - timestamps[0] >= 10:
        timestamps.popleft()
    if len(timestamps) >= 5:
        raise HTTPException(status_code=429, detail="Chat limit: 5 messages per 10 seconds")

    # Reserve the rate-limit slot before awaiting moderation so parallel requests cannot race past it.
    timestamps.append(now)
    blocked, reason = await llm.moderate(message)
    if blocked:
        raise HTTPException(status_code=422, detail=reason or "Message blocked by moderation")

    stored = db.add_chat_message(match_id, int(user["id"]), user["name"], message)
    await hub.broadcast(match_id, {"type": "chat", "message": stored})
    return {"message": stored}


@app.post("/api/matches/{match_id}/ask")
async def ask_match(match_id: str, body: AskRequest) -> dict[str, str]:
    match = require_match(match_id)
    intent = await llm.classify_question(body.question)
    facts = db.ask_facts(match_id, intent)
    team = match["home_team"] if match["current_innings"] == 1 else match["away_team"]

    if not facts:
        answer = "I can't answer that from the stored match data yet."
    elif intent == "top_scorer":
        answer = f"The top scorer in the current innings is {facts['batter']} with {facts['runs']} run(s)."
    elif intent == "top_bowler":
        if int(facts.get("wickets", 0)) == 0:
            answer = "No wicket has been recorded in the current innings yet."
        else:
            answer = f"The leading wicket-taker in the current innings is {facts['bowler']} with {facts['wickets']} wicket(s)."
    elif intent == "score":
        answer = (
            f"{team} are {facts['runs']}/{facts['wickets']} in {facts['overs']} overs; "
            f"the run rate is {facts['run_rate']:.2f}."
        )
    elif intent == "wickets":
        answer = f"{team} have lost {facts['wickets']} wicket(s) in the current innings."
    elif intent == "run_rate":
        answer = f"The current run rate is {facts['run_rate']:.2f} runs per over."
    elif intent == "current_over":
        answer = f"The innings has completed {facts['overs']} overs."
    elif intent == "last_ball":
        outcome = "a wicket" if facts["wicket"] else f"{facts['total_runs']} run(s)"
        answer = (
            f"The latest stored delivery is over {facts['over_number']}.{facts['ball_in_over']}: "
            f"{facts['batter']} faced {facts['bowler']} and the result was {outcome}."
        )
    else:
        answer = "I can't answer that from the stored match data. Try asking about the score, top scorer, wickets, run rate, overs, or last ball."
    return {"answer": answer}


@app.post("/api/matches/{match_id}/simulate")
async def simulate_one_ball(
    match_id: str, _: dict[str, Any] = Depends(require_admin)
) -> dict[str, Any]:
    require_match(match_id)
    ball = await simulator.emit_one()
    return {"ball": ball}


@app.websocket("/ws")
async def match_socket(
    websocket: WebSocket,
    match_id: str = Query(alias="matchId"),
    since: int = Query(default=0, ge=0),
) -> None:
    await websocket.accept()
    if not db.get_match(match_id):
        await websocket.close(code=1008, reason="Unknown match")
        return
    try:
        await hub.replay_then_subscribe(websocket, db, match_id, since)
        while True:
            # The client may send lightweight keep-alives; match events are server-pushed.
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await hub.remove(match_id, websocket)
