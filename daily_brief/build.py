"""Puts every stage together and produces today's newspaper."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from . import ai, news, quran
from .config import Settings
from .extras import habit_box, journal_of_the_day, yoga_of_the_day
from .gardening import gardening_for
from .history import History
from .prices import Prices, fetch_prices
from .render import build_pdf
from .validate import validate_pdf
from .weather import fetch_weather

FONTS = Path(__file__).resolve().parent.parent / "fonts"
DEMO_NEWS = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "demo_news.json"


@dataclass
class Result:
    pdf: Path
    problems: list[str]
    feed_errors: dict
    fit_log: list[str]
    counts: dict


def load_demo_stories() -> list[news.Story]:
    data = json.loads(DEMO_NEWS.read_text(encoding="utf-8"))
    now = datetime.now().astimezone()
    out = []
    for d in data["stories"]:
        out.append(news.Story(published=now, source_kind=d.get("kind", "news"), source_name=d["publisher"],
                              **{k: d[k] for k in ("title", "link", "publisher", "category", "summary")}))
    return out


def build_edition(s: Settings, today: date | None = None, demo: bool = False,
                  deliver: bool = True, log=print) -> Result:
    cfg = s.config
    tz = s.timezone
    now = datetime.now(tz)
    today = today or now.date()
    on = {sec["id"]: sec.get("enabled", True) for sec in cfg["sections"]}

    history = History(s.path("data/history.json"))

    # News (stages 2-3)
    log("Collecting news…")
    if demo:
        stories, errors = load_demo_stories(), {}
    else:
        stories, errors = news.fetch_all(s.enabled_sources)
    for name, err in errors.items():
        log(f"  ! {name}: {err}")
    chosen = news.select_stories(stories, cfg)
    n_ai = ai.enrich(chosen, cfg)
    if n_ai:
        log(f"  AI explanations added to {n_ai} stories")

    # Quran (stage 4)
    verse = quran.verse_of_the_day(history, today, cfg["quran"]["avoid_repeat_days"]) if on.get("quran") else None
    # Prices (stage 5)
    if on.get("prices"):
        log("Checking gold and silver rates…")
        prices = Prices(False, note="Demo edition: prices not fetched.") if demo else fetch_prices(today, cfg["currency"]["grams_per_tola"], cfg.get("prices", {}).get("max_age_days", 1))
    else:
        prices = Prices(False)
    # Gardening, habits, yoga, journal (stages 6-7)
    rot = cfg.get("rotation", {})
    ctx = {
        "cfg": cfg, "on": on, "demo": demo,
        "date_long": f"{today:%A}, {today.day} {today:%B %Y}",
        "date_short": today.strftime("%d %b %Y"),
        "edition": f"Vol. {today.year} · No. {today.timetuple().tm_yday}",
        "generated": now.strftime("%d %b %Y %H:%M %Z"),
        "verse": verse,
        "translation_credit": quran.TRANSLATION_CREDIT, "text_credit": quran.TEXT_CREDIT,
        "lexicon_note": quran.LEXICON_NOTE,
        "world": chosen.get("world", []) if on.get("world") else [],
        "pakistan": chosen.get("pakistan", []) if on.get("pakistan") else [],
        "tech": chosen.get("technology", []) if on.get("technology") else [],
        "garden": gardening_for(today),
        "prices": prices,
        "weather": (fetch_weather(cfg["location"]["latitude"], cfg["location"]["longitude"], cfg["location"]["timezone"])
                    if on.get("weather") and not demo else {"available": False, "note": "Demo edition: forecast not fetched." if demo else ""}),
        "habits": habit_box(s),
        "yoga": yoga_of_the_day(history, today, rot.get("yoga_avoid_repeat_days", 14)),
        "journal": journal_of_the_day(history, today, rot.get("journal_avoid_repeat_days", 30)),
    }
    counts = {k: len(ctx[k]) for k in ("world", "pakistan", "tech")}

    # Design + PDF + validation (stages 8-9)
    out_dir = s.path(cfg["delivery"]["output_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf = out_dir / f"daily-brief-{today.isoformat()}{'-demo' if demo else ''}.pdf"
    log("Laying out and printing the PDF…")
    params = build_pdf(ctx, pdf, FONTS, cfg["appearance"])
    problems = validate_pdf(pdf, cfg["appearance"]["margin_mm"], out_dir / "preview")
    if not demo:
        history.save()

    # Delivery (stage 10)
    if deliver and not problems and cfg["delivery"]["method"] != "local" and not demo:
        from .deliver import deliver as send
        log(f"Sending by {cfg['delivery']['method']}…")
        where = send(pdf, cfg["delivery"]["method"], s.secrets, f"{cfg['newspaper']['name']} · {ctx['date_long']}")
        log(f"  sent: {where}")
    cleanup(out_dir, cfg["delivery"].get("keep_days", 14), today)
    return Result(pdf, problems, errors, params.log, counts)


def cleanup(out_dir: Path, keep_days: int, today: date) -> None:
    for f in out_dir.glob("daily-brief-*.*"):
        try:
            d = date.fromisoformat(f.stem[12:22])
        except ValueError:
            continue
        if (today - d).days > keep_days:
            f.unlink(missing_ok=True)
