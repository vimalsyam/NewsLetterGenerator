import json
import logging

from openai import OpenAI

import config

logger = logging.getLogger(__name__)

_client: OpenAI | None = None

SYSTEM_PROMPT = """You are a personalized learning content curator. Your job is to score content items for a user based on their Learning Context.

**Learning Context:**
{context}

**Task:**
For each item in the provided JSON array, output a JSON array with the same order containing objects with:
- "idx": the same index integer from the input
- "score": integer 0-10 based on:
  - Relevance to current learning goals and project context (50%)
  - Alignment with skill level — not too basic, not too advanced (20%)
  - Match with learning style and depth preference (20%)
  - Actionability — can the user apply this to their current project? (10%)
- "justification": exactly 1 sentence (use "you/your"), tying the score to the user's specific goals or project

**Guardrails:**
- Do NOT over-filter. Borderline items (score 5-6) should still be included.
- Do NOT penalize recency unless the content discusses deprecated/outdated technology.
- Do NOT assume interests beyond the stated Learning Context.
- Score must be an integer 0-10 (no decimals).
- Justification must be exactly 1 sentence.

Output ONLY a valid JSON array — no markdown, no extra text."""


def score_items(items: list[dict], learning_context: dict) -> list[dict]:
    """Score each item using GPT-4o. Returns items with 'score' and 'justification' fields added.
    On any failure, assigns score=5 and an empty justification so the pipeline can continue."""
    if not items:
        return []

    context_str = json.dumps(learning_context, indent=2)
    input_payload = [
        {
            "idx": i,
            "title": item.get("title", ""),
            "text": item.get("text", ""),
            "source": item.get("source", ""),
            "url": item.get("url", ""),
        }
        for i, item in enumerate(items)
    ]

    raw_scores = _call_gpt(context_str, input_payload)
    if raw_scores is None:
        logger.warning("GPT scoring failed; assigning default score=5 to all items")
        for item in items:
            item["score"] = 5
            item["justification"] = ""
        return items

    score_map = {entry["idx"]: entry for entry in raw_scores}
    for i, item in enumerate(items):
        entry = score_map.get(i, {})
        item["score"] = _clamp(entry.get("score", 5))
        item["justification"] = str(entry.get("justification", ""))

    logger.info("Scored %d items via GPT-4o", len(items))
    return items


def _call_gpt(context_str: str, payload: list[dict]) -> list[dict] | None:
    global _client
    if _client is None:
        _client = OpenAI(api_key=config.OPENAI_API_KEY)

    for attempt in range(2):
        try:
            response = _client.chat.completions.create(
                model=config.OPENAI_MODEL,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT.format(context=context_str)},
                    {"role": "user", "content": json.dumps(payload)},
                ],
                temperature=0.2,
            )
            raw = response.choices[0].message.content
            parsed = json.loads(raw)
            # GPT may wrap the array in a key — unwrap if needed
            if isinstance(parsed, dict):
                parsed = next(iter(parsed.values()))
            if isinstance(parsed, list):
                return parsed
            logger.warning("Unexpected GPT response shape: %s", type(parsed))
        except Exception as exc:
            logger.warning("GPT scoring attempt %d failed: %s", attempt + 1, exc)
    return None


def _clamp(value) -> int:
    try:
        return max(0, min(10, int(value)))
    except (TypeError, ValueError):
        return 5
