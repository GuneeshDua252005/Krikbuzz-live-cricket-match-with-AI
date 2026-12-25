"""Always-live demo match simulator."""

import asyncio
import random
from typing import Any

from app.config import settings
from app.database import db
from app.hub import hub
from app.services.llm import llm

BATTERS = ["Rohit Sharma", "Shubman Gill", "Virat Kohli", "KL Rahul", "Suryakumar Yadav"]
BOWLERS = ["Pat Cummins", "Mitchell Starc", "Josh Hazlewood", "Adam Zampa"]


class MatchSimulator:
    """Emits one synthetic delivery per interval and repeats innings forever."""

    def __init__(self) -> None:
        self._commentary_tasks: set[asyncio.Task[None]] = set()

    def _next_delivery(self) -> dict[str, Any]:
        match = db.get_match("demo")
        if not match:
            raise RuntimeError("The demo match has not been initialized")
        legal_balls = int(match["innings_legal_balls"])
        over_index = legal_balls // 6
        batter = BATTERS[(legal_balls // 3) % len(BATTERS)]
        bowler = BOWLERS[over_index % len(BOWLERS)]

        if random.random() < 0.065:
            extra_type = "wide" if random.random() < 0.65 else "no_ball"
            return {
                "batter": batter,
                "bowler": bowler,
                "batter_runs": 0,
                "extra_runs": 1,
                "extra_type": extra_type,
                "legal": False,
                "wicket": False,
                "wicket_type": None,
            }

        outcomes = [0, 0, 0, 1, 1, 1, 1, 2, 2, 3, 4, 4, 4, 6]
        batter_runs = random.choice(outcomes)
        wicket = random.random() < 0.035
        if wicket:
            batter_runs = 0
        return {
            "batter": batter,
            "bowler": bowler,
            "batter_runs": batter_runs,
            "extra_runs": 0,
            "extra_type": None,
            "legal": True,
            "wicket": wicket,
            "wicket_type": random.choice(["caught", "bowled", "run out"]) if wicket else None,
        }

    async def emit_one(self) -> dict[str, Any]:
        """Create and publish one delivery, then schedule commentary independently."""
        ball = await hub.persist_and_broadcast_ball(
            db, "demo", self._next_delivery(), settings.simulator_max_overs
        )
        task = asyncio.create_task(self._add_commentary(ball))
        self._commentary_tasks.add(task)
        task.add_done_callback(self._commentary_tasks.discard)
        return ball

    async def _add_commentary(self, ball: dict[str, Any]) -> None:
        commentary = await llm.commentary(ball)
        db.update_commentary("demo", int(ball["seq"]), commentary)
        await hub.broadcast(
            "demo",
            {"type": "commentary", "seq": ball["seq"], "commentary": commentary},
        )

    async def run_forever(self) -> None:
        """Start immediately, then keep the demo feed moving at the configured cadence."""
        while True:
            await self.emit_one()
            await asyncio.sleep(settings.simulator_interval_seconds)


simulator = MatchSimulator()
