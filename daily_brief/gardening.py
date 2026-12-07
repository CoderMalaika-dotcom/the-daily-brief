"""Stage 6: Kitchen gardening advice for the current month and week."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from .illustrations import garden_svg

RES = Path(__file__).parent / "resources"


def load_calendar(filename: str = "gardening_islamabad.json") -> dict:
    return json.loads((RES / filename).read_text(encoding="utf-8"))


def gardening_for(today: date, filename: str = "gardening_islamabad.json") -> dict:
    cal = load_calendar(filename)
    month = cal["months"][str(today.month)]
    week = min((today.day - 1) // 7, len(month["tasks"]) - 1)
    def pick(group: str) -> dict:
        items = [g for g in cal["guides"] if g.get("group") == group] or cal["guides"]
        return items[today.toordinal() % len(items)]
    guide, pest, method = pick("fertility"), pick("pest"), pick("method")
    return {
        "location": cal["location"],
        "month_name": today.strftime("%B"),
        "season": month["season"],
        "sow_direct": month["sow_direct"],
        "transplant": month["transplant"],
        "nursery": month["nursery"],
        "harvest": month["harvest"],
        "care": month["care"],
        "task": month["tasks"][week],
        "guide": guide,
        "pest": pest,
        "method": method,
        "always": cal.get("always", {}),
        "seed_sources": cal["seed_sources"],
        "illustration": garden_svg(guide.get("illustration", "pot")),
    }
