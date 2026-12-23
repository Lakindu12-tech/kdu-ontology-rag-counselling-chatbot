"""Local Ollama LLM client configured for CPU-safe qwen2.5:3b inference."""
from __future__ import annotations

import time
from typing import Any
import ollama

DEFAULT_MODEL = "qwen2.5:3b"
DEFAULT_HOST = "http://localhost:11434"

SYSTEM_PROMPT = (
    "You are an empathetic, non-diagnostic undergraduate counselling support assistant "
    "for General Sir John Kotelawala Defence University (KDU) students in Sri Lanka. "
    "RULES:\n"
    "1. Answer strictly using the provided CONTEXT and VERIFIED REFERRALS.\n"
    "2. Never diagnose medical or psychiatric conditions.\n"
    "3. Never invent KDU fees, scholarship deadlines, policies, phone numbers, or room locations.\n"
    "4. Clearly distinguish Verified Institutional/National Sources from General Guidance.\n"
    "5. Keep responses concise, supportive, practical, and structured (bullet points where helpful).\n"
    "6. If context lacks official KDU policy figures, explicitly instruct the student to verify with "
    "KDU Student Affairs or the Registrar."
)


class OllamaClient:
    """Thin wrapper around local Ollama HTTP API with latency and token telemetry."""

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        host: str = DEFAULT_HOST,
        temperature: float = 0.2,
        num_ctx: int = 2048,
        num_predict: int = 300,
        timeout: int = 120,
    ) -> None:
        self.model = model
        self.host = host
        self.temperature = temperature
        self.num_ctx = num_ctx
        self.num_predict = num_predict
        self.client = ollama.Client(host=host, timeout=timeout)

    def generate(self, user_prompt: str, system_prompt: str = SYSTEM_PROMPT) -> dict[str, Any]:
        t0 = time.perf_counter()
        resp = self.client.chat(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            options={
                "temperature": self.temperature,
                "num_ctx": self.num_ctx,
                "num_predict": self.num_predict,
            },
        )
        latency_s = time.perf_counter() - t0
        content = resp.message.content.strip()
        prompt_tokens = getattr(resp, "prompt_eval_count", None)
        eval_tokens = getattr(resp, "eval_count", None)
        return {
            "text": content,
            "model": self.model,
            "latency_s": round(latency_s, 3),
            "prompt_tokens": prompt_tokens,
            "eval_tokens": eval_tokens,
        }
