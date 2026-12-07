"""Optional AI explanations. The newspaper works fully without this.

If enabled in config.json ("ai_summary": {"enabled": true}) and the secrets
AI_API_KEY (+ optional AI_BASE_URL, AI_MODEL) are set, each chosen policy story
gets a short structured explanation from any OpenAI-compatible chat API
(for example a free tier, or a local Ollama server). Any error is ignored and
the plain RSS summary is used instead.
"""

from __future__ import annotations

import json
import os
import urllib.request

PROMPT = """You explain news for a careful reader in Pakistan. Use ONLY the facts given
below; do not add facts, numbers or quotes. If something is not stated, write "Not stated".
Return compact JSON with keys: what, who, objective, impact, benefits_risks, status
(status is one of Proposed, Approved, Being implemented, Measured results, Not a policy).
Each value at most 25 words.

Title: {title}
Publisher: {publisher}
Summary: {summary}"""


def enabled(cfg: dict) -> bool:
    return bool(cfg.get("ai_summary", {}).get("enabled")) and bool(os.environ.get("AI_API_KEY"))


def explain(story, cfg: dict) -> dict:
    base = os.environ.get("AI_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/")
    model = os.environ.get("AI_MODEL", "llama-3.1-8b-instant")
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": PROMPT.format(
            title=story.title, publisher=story.publisher, summary=story.summary[:1500])}],
        "temperature": 0.1,
        "response_format": {"type": "json_object"},
    }).encode()
    req = urllib.request.Request(f"{base}/chat/completions", data=body, headers={
        "Content-Type": "application/json",
        "Authorization": f"Bearer {os.environ['AI_API_KEY']}",
    })
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            content = json.loads(r.read())["choices"][0]["message"]["content"]
        data = json.loads(content)
        return {k: str(data.get(k, ""))[:220] for k in
                ("what", "who", "objective", "impact", "benefits_risks", "status")}
    except Exception:
        return {}


def enrich(sections: dict, cfg: dict) -> int:
    """Add AI explanations to world/pakistan stories. Returns how many succeeded."""
    if not enabled(cfg):
        return 0
    done = 0
    for cat in ("world", "pakistan"):
        for s in sections.get(cat, []):
            s.ai = explain(s, cfg)
            done += bool(s.ai)
    return done
