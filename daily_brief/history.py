"""Remembers what was used on which day (verses, yoga poses, journal prompts),
so the newspaper can rotate content and avoid repeating it too soon.

The record lives in data/history.json (private; not committed to Git).
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, timedelta
from pathlib import Path


class History:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.data: dict[str, list[dict]] = {}
        if self.path.exists():
            try:
                self.data = json.loads(self.path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                self.data = {}

    def used(self, kind: str) -> list[dict]:
        return self.data.get(kind, [])

    def last_used(self, kind: str, item_id: str) -> date | None:
        dates = [date.fromisoformat(e["date"]) for e in self.used(kind) if e["id"] == item_id]
        return max(dates) if dates else None

    def pick(self, kind: str, ids: list[str], today: date, avoid_days: int) -> str:
        """Choose an id not used in the last `avoid_days` days.

        If today already has a pick (e.g. the paper is rebuilt), reuse it.
        If every id was used recently, take the one used longest ago.
        The choice is stable for a given date (same date -> same result).
        """
        if not ids:
            raise ValueError(f"No {kind} items to choose from.")
        for e in self.used(kind):
            if e["date"] == today.isoformat() and e["id"] in ids:
                return e["id"]
        avoid_days = min(avoid_days, len(ids) - 1)
        cutoff = today - timedelta(days=avoid_days)
        fresh = [i for i in ids if (self.last_used(kind, i) or date.min) <= cutoff]
        if not fresh:
            fresh = sorted(ids, key=lambda i: self.last_used(kind, i) or date.min)[:1]
        seed = int(hashlib.sha256(f"{kind}{today}".encode()).hexdigest(), 16)
        # Prefer never-used items first, then a date-seeded choice among them.
        never = [i for i in fresh if self.last_used(kind, i) is None]
        pool = never or fresh
        return pool[seed % len(pool)]

    def record(self, kind: str, item_id: str, today: date, keep_days: int = 800) -> None:
        entries = [e for e in self.used(kind) if e["date"] != today.isoformat()]
        entries.append({"id": item_id, "date": today.isoformat()})
        cutoff = (today - timedelta(days=keep_days)).isoformat()
        self.data[kind] = [e for e in entries if e["date"] >= cutoff]

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")
