"""AI safety tagger using local Ollama LLM."""
import json
import logging
import re
from dataclasses import dataclass
from typing import Optional

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)

AI_SAFETY_CATEGORIES = [
    "alignment_control",      # AI alignment, control, "kill switch", corrigibility
    "governance_regulation",  # Laws, policies, regulatory frameworks
    "military_dual_use",      # Military AI, autonomous weapons, dual-use concerns
    "international_competition",  # US-China AI race, tech supremacy
    "domestic_surveillance",  # Social credit, mass surveillance, AI for control
    "existential_risk",       # Catastrophic or civilizational risk mentions
    "safety_research",        # Technical AI safety, red-teaming, auditing
    "labor_economic",         # Job displacement, economic disruption
    "disinformation",         # Deepfakes, synthetic media, info manipulation
    "other_safety",           # Other safety-adjacent content
]

SYSTEM_PROMPT = """You are an AI safety policy analyst specializing in Chinese AI governance.
Your task is to analyze statements from CCP leaders and Chinese state sources for their AI safety relevance.

AI safety relevance includes:
- Statements about AI risks, control, or governance mechanisms
- Mentions of AI oversight, alignment, or corrigibility
- Dual-use AI concerns (military, surveillance, disinformation)
- International AI governance or competition framing
- Catastrophic or existential risk framing (even indirectly)
- Policy frameworks that constrain or enable AI development
- Statements that reveal assumptions about human control over AI

Be analytical. Even statements that seem mundane may have safety implications.
Return ONLY valid JSON with no additional text."""

TAG_PROMPT_TEMPLATE = """Analyze this statement for AI safety relevance:

SPEAKER: {speaker} ({role})
DATE: {date}
STATEMENT: {quote}

Return a JSON object with exactly these fields:
{{
  "ai_safety_score": <float 0.0 to 1.0>,
  "ai_safety_summary": "<1-2 sentence analysis of safety relevance>",
  "ai_safety_categories": [<list of applicable categories from: {categories}>],
  "topic_tags": [<list of 3-8 topic tags>]
}}

Score guide:
- 0.0-0.2: No meaningful AI safety content
- 0.2-0.4: Peripheral mention of AI governance or development
- 0.4-0.6: Moderate relevance — governance frameworks, policy implications
- 0.6-0.8: High relevance — control, oversight, risk, international dimensions
- 0.8-1.0: Direct, explicit AI safety content — alignment, control, catastrophic risk"""


@dataclass
class TagResult:
    ai_safety_score: float
    ai_safety_summary: str
    ai_safety_categories: list[str]
    topic_tags: list[str]


class OllamaTagger:
    def __init__(self):
        settings = get_settings()
        self.base_url = settings.ollama_base_url
        self.model = settings.ollama_model
        self.client = httpx.Client(timeout=120)

    def close(self):
        self.client.close()

    def _call_ollama(self, prompt: str) -> str:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "system": SYSTEM_PROMPT,
            "stream": False,
            "options": {"temperature": 0.1},
        }
        resp = self.client.post(f"{self.base_url}/api/generate", json=payload)
        resp.raise_for_status()
        return resp.json()["response"]

    def tag(self, speaker: str, role: str, date_str: str, quote: str) -> Optional[TagResult]:
        prompt = TAG_PROMPT_TEMPLATE.format(
            speaker=speaker,
            role=role or "Unknown role",
            date=date_str or "Unknown date",
            quote=quote[:2000],
            categories=", ".join(AI_SAFETY_CATEGORIES),
        )
        try:
            raw = self._call_ollama(prompt)
            # Extract JSON block if surrounded by markdown fences
            json_match = re.search(r"\{.*\}", raw, re.DOTALL)
            if not json_match:
                logger.warning("No JSON found in LLM response")
                return None
            data = json.loads(json_match.group())
            return TagResult(
                ai_safety_score=float(data.get("ai_safety_score", 0.0)),
                ai_safety_summary=str(data.get("ai_safety_summary", "")),
                ai_safety_categories=[
                    c for c in data.get("ai_safety_categories", [])
                    if c in AI_SAFETY_CATEGORIES
                ],
                topic_tags=data.get("topic_tags", []),
            )
        except Exception as e:
            logger.error(f"Tagging failed: {e}\nRaw response: {raw if 'raw' in dir() else 'N/A'}")
            return None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
