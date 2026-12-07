"""Stage 7: habit tracker, yoga pose of the day and journal prompt."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from .history import History
from .illustrations import yoga_svg

RES = Path(__file__).parent / "resources"


def _load(name: str, key: str) -> list[dict]:
    return json.loads((RES / name).read_text(encoding="utf-8"))[key]


def yoga_of_the_day(history: History, today: date, avoid_days: int) -> dict:
    poses = _load("yoga_poses.json", "poses")
    ids = [p["id"] for p in poses]
    chosen = history.pick("yoga", ids, today, avoid_days)
    history.record("yoga", chosen, today)
    pose = dict(poses[ids.index(chosen)])
    pose["minutes"] = max(2, min(5, int(pose.get("minutes", 3))))
    pose["svg"] = yoga_svg(pose["figure"])
    return pose


def journal_of_the_day(history: History, today: date, avoid_days: int) -> dict:
    prompts = _load("journal_prompts.json", "prompts")
    ids = [p["id"] for p in prompts]
    chosen = history.pick("journal", ids, today, avoid_days)
    history.record("journal", chosen, today)
    return prompts[ids.index(chosen)]


def habit_box(settings) -> dict:
    return {"heading": settings.habits["heading"], "items": settings.active_habits}
