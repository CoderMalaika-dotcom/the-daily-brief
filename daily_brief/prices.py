"""Stage 5: Gold and silver prices for Pakistan.

Source: Business Recorder's daily "Gold, silver rates" page, which reports the
rates fixed by the Sarafa associations. The page is updated every day at the
same address. Rules followed:
- The date printed on the source page is always shown next to the rates.
- Sarafa rates are announced during the day, so a 05:30 edition normally shows
  the previous day's closing rates, clearly labelled with that date and
  "latest published", never as today's. Rates older than max_age_days are
  shown as unavailable.
- Numbers are only shown if they were found on the page and look sensible.
"""

from __future__ import annotations

import html
import re
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime

SOURCE_URL = "https://www.brecorder.com/news/40261593"
SOURCE_NAME = "Business Recorder / Sarafa associations"
GRAMS_PER_TOLA = 11.6638

PATTERNS = {
    "gold_tola": [r"Gold per tola\s*[-–:]\s*Rs\.?\s*([\d,]+)", r"Rs\.?\s*([\d,]+) per tola for 24 ?(?:carat|karat|k)"],
    "gold_10g": [r"Gold per 10 gram\s*[-–:]\s*Rs\.?\s*([\d,]+)", r"10 gram gold is Rs\.?\s*([\d,]+)"],
    "silver_tola": [r"Silver per tola\s*[-–:]\s*Rs\.?\s*([\d,]+)", r"Silver 24 ?kt rate in Pakistan is Rs\.?\s*([\d,]+) per tola"],
    "silver_10g": [r"Silver per 10 gram\s*[-–:]\s*Rs\.?\s*([\d,]+)", r"price of 10-gram silver is Rs\.?\s*([\d,]+)"],
}
DATE_PATTERN = r"today,? on ([A-Z][a-z]+ \d{1,2},? \d{4})"


@dataclass
class Prices:
    available: bool
    rate_date: date | None = None
    gold_gram: int | None = None
    gold_tola: int | None = None
    silver_gram: int | None = None
    silver_tola: int | None = None
    source: str = SOURCE_NAME
    url: str = SOURCE_URL
    note: str = ""
    is_today: bool = False


def _num(text: str, keys: list[str]) -> int | None:
    for p in keys:
        m = re.search(p, text, re.I)
        if m:
            return int(m.group(1).replace(",", ""))
    return None


def parse_page(page_html: str) -> dict:
    text = html.unescape(re.sub(r"<[^>]+>", " ", page_html))
    text = re.sub(r"\s+", " ", text)
    found = {k: _num(text, p) for k, p in PATTERNS.items()}
    m = re.search(DATE_PATTERN, text)
    found["date"] = None
    if m:
        for fmt in ("%B %d, %Y", "%B %d %Y"):
            try:
                found["date"] = datetime.strptime(m.group(1), fmt).date()
                break
            except ValueError:
                pass
    return found


def build_prices(found: dict, today: date, grams_per_tola: float = GRAMS_PER_TOLA,
                 max_age_days: int = 1) -> Prices:
    gt, st = found.get("gold_tola"), found.get("silver_tola")
    rate_date = found.get("date")
    if not gt or not st:
        return Prices(False, rate_date, note="Rates could not be read from the source today.")
    if not (50_000 <= gt <= 5_000_000) or not (500 <= st <= 100_000):
        return Prices(False, rate_date, note="Source values looked wrong, so they are not shown.")
    if rate_date is None or rate_date > today or (today - rate_date).days > max_age_days:
        when = rate_date.strftime("%d %b %Y") if rate_date else "an unknown date"
        return Prices(False, rate_date, note=f"No recent rates published (latest source date: {when}).")
    g10, s10 = found.get("gold_10g"), found.get("silver_10g")
    gold_gram = round(g10 / 10) if g10 else round(gt / grams_per_tola)
    silver_gram = round(s10 / 10) if s10 else round(st / grams_per_tola)
    # Cross-check: the per-gram figure must agree with per-tola within 3%.
    if abs(gold_gram * grams_per_tola - gt) / gt > 0.03:
        gold_gram = round(gt / grams_per_tola)
    if abs(silver_gram * grams_per_tola - st) / st > 0.03:
        silver_gram = round(st / grams_per_tola)
    return Prices(True, rate_date, gold_gram, gt, silver_gram, st, is_today=(rate_date == today),
                  note="" if rate_date == today else "Latest published rates; today's not yet announced.")


def fetch_prices(today: date, grams_per_tola: float = GRAMS_PER_TOLA, max_age_days: int = 1) -> Prices:
    try:
        req = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "Mozilla/5.0 TheDailyBrief/1.0"})
        with urllib.request.urlopen(req, timeout=25) as r:
            page = r.read().decode("utf-8", "replace")
    except Exception as e:
        return Prices(False, note=f"Price source could not be reached ({type(e).__name__}).")
    return build_prices(parse_page(page), today, grams_per_tola, max_age_days)
