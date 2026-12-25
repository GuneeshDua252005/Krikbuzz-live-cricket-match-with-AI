"""Optional OpenAI-compatible LLM adapter for commentary, moderation, and intent routing."""

import json
import re
from typing import Any

import httpx

from app.config import settings

VALID_INTENTS = {
    "top_scorer", "top_bowler", "score", "wickets", "run_rate", "current_over",
    "last_ball", "unknown",
}


class LLMService:
    """Uses an OpenAI-compatible chat-completions endpoint when an API key is set."""

    @property
    def enabled(self) -> bool:
        return bool(settings.llm_api_key.strip())

    async def _complete(self, system_prompt: str, user_prompt: str) -> str | None:
        if not self.enabled:
            return None
        url = f"{settings.llm_base_url}/chat/completions"
        payload = {
            "model": settings.llm_model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
        try:
            async with httpx.AsyncClient(
                timeout=settings.llm_timeout_seconds
            ) as client:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                return str(content).strip()
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError):
            return None

    async def commentary(self, ball: dict[str, Any]) -> str:
        """Create one short line from this delivery only; deterministic fallback is safe."""
        facts = {
            "batter": ball["batter"],
            "bowler": ball["bowler"],
            "batter_runs": ball["batter_runs"],
            "extra_runs": ball["extra_runs"],
            "total_runs": ball["total_runs"],
            "extra_type": ball.get("extra_type"),
            "wicket": ball["wicket"],
            "wicket_type": ball.get("wicket_type"),
            "innings": ball["innings"],
            "over": ball["over"],
            "ball": ball["ball"],
        }
        response = await self._complete(
            "You are a cricket commentator. Use only the supplied delivery facts. "
            "Do not infer match context, emotion, player history, or a score not provided. "
            "Return exactly one concise sentence and no heading.",
            json.dumps(facts, ensure_ascii=False),
        )
        if response:
            return response.splitlines()[0][:220]
        if ball["wicket"]:
            return f"Wicket! {ball['batter']} is out to {ball['bowler']}."
        if ball.get("extra_type"):
            return f"{ball['extra_type'].replace('_', ' ').title()} adds {ball['total_runs']} run(s)."
        runs = int(ball["total_runs"])
        if runs == 0:
            return f"Dot ball from {ball['bowler']} to {ball['batter']}."
        if runs == 4:
            return f"Four! {ball['batter']} finds the boundary."
        if runs == 6:
            return f"Six! {ball['batter']} clears the rope."
        return f"{ball['batter']} takes {runs} run(s) off {ball['bowler']}."

    async def moderate(self, text: str) -> tuple[bool, str]:
        """Return (blocked, reason); local rules remain available without an LLM key."""
        response = await self._complete(
            "You moderate a public cricket fan chat. Block targeted harassment, threats, "
            "slurs, sexual harassment, and violent abuse. Allow ordinary criticism and "
            "competitive banter. Return only JSON: {\"blocked\": true|false, "
            "\"reason\": \"short reason\"}.",
            json.dumps({"message": text}, ensure_ascii=False),
        )
        if response:
            try:
                cleaned = re.sub(r"^```(?:json)?|```$", "", response.strip()).strip()
                result = json.loads(cleaned)
                return bool(result.get("blocked")), str(result.get("reason", "Blocked by chat moderation"))
            except (json.JSONDecodeError, AttributeError, TypeError):
                pass
        normalized = re.sub(r"[^a-z0-9\s]", " ", text.lower())
        blocked_phrases = (
            "kill yourself", "go die", "rape you", "i will find you",
            "you are an idiot", "you are a moron", "shut up idiot",
        )
        blocked_words = {"fuck", "shit", "bitch", "cunt", "motherfucker", "asshole", "bastard", "slut", "whore"}
        words = set(normalized.split())
        has_blocked_word = any(
            word == stem or word.startswith(stem)
            for word in words for stem in blocked_words
        )
        if any(phrase in normalized for phrase in blocked_phrases) or has_blocked_word:
            return True, "Message violates the fan-chat conduct rules"
        return False, ""

    async def classify_question(self, question: str) -> str:
        """Classify the question into a small allow-listed data query, never a free-form answer."""
        response = await self._complete(
            "Classify a cricket-match question. Return only one enum value: "
            "top_scorer, top_bowler, score, wickets, run_rate, current_over, "
            "last_ball, unknown. Do not answer the question.",
            question,
        )
        if response:
            candidate = re.sub(r"[^a-z_]", "", response.lower().splitlines()[0])
            if candidate in VALID_INTENTS:
                return candidate

        normalized = question.lower()
        if any(term in normalized for term in ("top scorer", "most runs", "highest scorer", "scored the most")):
            return "top_scorer"
        if any(term in normalized for term in ("top bowler", "most wickets", "best bowling")):
            return "top_bowler"
        if any(term in normalized for term in ("last ball", "last delivery", "just happened")):
            return "last_ball"
        if "run rate" in normalized or "run-rate" in normalized:
            return "run_rate"
        if "wicket" in normalized or "out" in normalized:
            return "wickets"
        if any(term in normalized for term in ("over", "overs", "how far")):
            return "current_over"
        if any(term in normalized for term in ("score", "runs", "how many")):
            return "score"
        return "unknown"


llm = LLMService()
