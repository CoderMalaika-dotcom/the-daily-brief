"""Stages 2 and 3: collect news from RSS feeds, then clean, filter,
label, de-duplicate and choose the most meaningful stories.

No paid API is used. Each story keeps its publisher, date and original link.
Only a short summary from the feed is kept (never full articles).
"""

from __future__ import annotations

import html
import re
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import feedparser

USER_AGENT = "TheDailyBrief/1.0 (+https://github.com/; personal RSS reader)"
TIMEOUT = 20

CLICKBAIT = re.compile(
    r"\b(you won'?t believe|shocking|watch:|video:|in pictures|photos:|quiz|live updates?|"
    r"as it happened|horoscope|celebrity|gossip|recipe|top \d+|\d+ (things|ways|reasons))\b",
    re.I,
)
OPINION = re.compile(r"(/opinion/|/comment/|/commentisfree/|/editorial|/blogs?/|\bopinion\b|\bop-ed\b|\bcolumn\b)", re.I)
ANALYSIS = re.compile(r"(\banalysis\b|\bexplainer\b|\bexplained\b|/analysis/|/features?/)", re.I)

STATUS_PATTERNS = [
    ("Measured results", re.compile(r"\b(data show|figures show|report(ed)? a \d|fell by|rose by|reduced by|increased by|grew by)\b", re.I)),
    ("Being implemented", re.compile(r"\b(takes? effect|comes? into (force|effect)|rolled out|rolls out|implementing|implementation|enforced|launch(ed|es))\b", re.I)),
    ("Approved", re.compile(r"\b(approved|approves|passed|passes|signed into law|enacted|ratified|adopted|endorsed)\b", re.I)),
    ("Proposed", re.compile(r"\b(propos(ed|es|al)|draft|bill|plans? to|considering|mulls|weighs|consultation|tabled)\b", re.I)),
]
POLICY_WORDS = re.compile(r"\b(law|bill|policy|regulation|act|ordinance|budget|tax|tariff|ban|rule|agreement|treaty|framework|strategy|programme|program)\b", re.I)


@dataclass
class Story:
    title: str
    link: str
    publisher: str
    source_name: str
    category: str
    source_kind: str
    published: datetime | None
    summary: str
    score: float = 0.0
    label: str = "Report"          # Report / Analysis / Opinion / Official
    status: str = ""               # policy stage, if it looks like a policy story
    also_reported_by: list[str] = field(default_factory=list)
    topics: list[str] = field(default_factory=list)
    ai: dict = field(default_factory=dict)  # optional AI explanation fields

    @property
    def date_text(self) -> str:
        return self.published.strftime("%d %b %Y") if self.published else "date n/a"


# ------------------------------------------------------------------ fetching

def clean_text(raw: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw or "")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"(Continue reading\.*|Read more\.*|The post .* appeared first on .*)$", "", text, flags=re.I).strip()
    text = re.sub(r"\s*\[(…|\.\.\.)\]\s*$", "…", text)
    return text


def _entry_date(entry) -> datetime | None:
    for key in ("published_parsed", "updated_parsed"):
        t = entry.get(key)
        if t:
            return datetime(*t[:6], tzinfo=timezone.utc)
    for key in ("published", "updated"):
        if entry.get(key):
            try:
                return parsedate_to_datetime(entry[key]).astimezone(timezone.utc)
            except (TypeError, ValueError):
                pass
    return None


def fetch_feed(source: dict) -> tuple[dict, list[Story], str | None]:
    """Download one feed. Returns (source, stories, error message or None)."""
    body, error = None, None
    for attempt in range(2):  # one retry: slow sites often answer the second time
        try:
            req = urllib.request.Request(source["url"], headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=TIMEOUT + 10 * attempt) as resp:
                body = resp.read()
            break
        except urllib.error.HTTPError as e:   # e.g. 403: the site blocks readers; retrying won't help
            return source, [], f"HTTPError: {e}"
        except Exception as e:  # network errors vary a lot; report them all simply
            error = f"{type(e).__name__}: {e}"
    if body is None:
        return source, [], error
    parsed = feedparser.parse(body)
    if parsed.bozo and not parsed.entries:
        return source, [], f"not a valid feed ({parsed.bozo_exception})"
    stories = []
    for entry in parsed.entries:
        title = clean_text(entry.get("title", ""))
        link = entry.get("link", "")
        if not title or not link:
            continue
        summary = clean_text(entry.get("summary") or entry.get("description") or "")
        stories.append(Story(
            title=title, link=link, publisher=source["publisher"], source_name=source["name"],
            category=source["category"], source_kind=source.get("kind", "news"),
            published=_entry_date(entry), summary=summary,
        ))
    return source, stories, None


def fetch_all(sources: list[dict], workers: int = 8) -> tuple[list[Story], dict[str, str]]:
    """Fetch all feeds in parallel. Returns (stories, {source name: error})."""
    stories, errors = [], {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for source, items, err in pool.map(fetch_feed, sources):
            if err:
                errors[source["name"]] = err
            stories.extend(items)
    return stories, errors


# ------------------------------------------------------------------ filtering

def words(text: str) -> set[str]:
    stop = {"the", "a", "an", "of", "to", "in", "on", "for", "and", "or", "is", "are", "was",
            "with", "as", "at", "by", "from", "after", "over", "its", "it", "be", "has", "have",
            "says", "said", "new", "will", "amid", "into", "that", "this", "how", "why", "what"}
    return {w for w in re.findall(r"[a-z0-9']+", text.lower()) if w not in stop and len(w) > 2}


def similarity(a: Story, b: Story) -> float:
    wa, wb = words(a.title), words(b.title)
    if not wa or not wb:
        return 0.0
    return len(wa & wb) / min(len(wa), len(wb))


def label_story(s: Story) -> None:
    probe = f"{s.link} {s.title}"
    if OPINION.search(probe):
        s.label = "Opinion"
    elif ANALYSIS.search(probe):
        s.label = "Analysis"
    elif s.source_kind == "official":
        s.label = "Official"
    else:
        s.label = "Report"
    text = f"{s.title}. {s.summary}"
    if POLICY_WORDS.search(text):
        for name, pattern in STATUS_PATTERNS:
            if pattern.search(text):
                s.status = name
                break


def score_story(s: Story, topics: list[str], now: datetime, country: str) -> float:
    text = f"{s.title} {s.summary}".lower()
    s.topics = [t for t in topics if t.lower() in text]
    score = 3.0 * len(s.topics)
    if country.lower() in text:
        score += 2.0
    if s.source_kind in ("official", "research"):
        score += 1.0
    if s.status:
        score += 1.0
    if len(s.summary) > 120:
        score += 0.5        # a real summary is more useful in print
    if s.label == "Opinion":
        score -= 2.0
    if s.published:
        hours = (now - s.published).total_seconds() / 3600
        score += max(0.0, 2.0 - hours / 12)   # fresher is better
    return score


def select_stories(stories: list[Story], cfg: dict, now: datetime | None = None) -> dict[str, list[Story]]:
    """Filter, score, de-duplicate and choose stories for each news section."""
    now = now or datetime.now(timezone.utc)
    news_cfg = cfg["news"]
    max_age = timedelta(hours=news_cfg["max_age_hours"])
    country = cfg["location"]["country"]
    topics = news_cfg.get("priority_topics", [])
    exclude = news_cfg.get("exclude_title_patterns", [])

    fresh = []
    for s in stories:
        # Stories up to twice the age limit are kept only as back-up (they score lower),
        # so a quiet news day still fills the page with recent, meaningful items.
        if s.published and now - s.published > 2 * max_age:
            continue
        if s.published and s.published - now > timedelta(hours=2):
            continue  # dates in the future are usually errors
        if CLICKBAIT.search(s.title) or any(re.search(p, s.title, re.I) for p in exclude):
            continue
        label_story(s)
        s.score = score_story(s, topics, now, country)
        if s.published and now - s.published > max_age:
            s.score -= 5.0
        fresh.append(s)

    # A world story mainly about the home country also counts for that section.
    for s in fresh:
        if s.category == "world" and country.lower() in s.title.lower():
            s.category = "pakistan" if country.lower() == "pakistan" else s.category

    fresh.sort(key=lambda s: s.score, reverse=True)
    unique: list[Story] = []
    for s in fresh:
        dup = next((u for u in unique if similarity(s, u) >= 0.6), None)
        if dup:
            if s.publisher != dup.publisher and s.publisher not in dup.also_reported_by:
                dup.also_reported_by.append(s.publisher)
            continue
        unique.append(s)

    result: dict[str, list[Story]] = {}
    for cat, n in news_cfg["stories_per_section"].items():
        picked, per_publisher = [], {}
        for s in unique:
            if s.category != cat or len(picked) >= n:
                continue
            # Variety: at most 2 stories from one publisher per section.
            if per_publisher.get(s.publisher, 0) >= 2:
                continue
            per_publisher[s.publisher] = per_publisher.get(s.publisher, 0) + 1
            picked.append(s)
        result[cat] = picked
    return result


def shorten(text: str, max_words: int) -> str:
    """Cut text at a sentence end near max_words, else at a word with an ellipsis."""
    w = text.split()
    if len(w) <= max_words:
        return text
    cut = " ".join(w[:max_words])
    end = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
    if end > len(cut) * 0.5:
        return cut[: end + 1]
    return cut.rstrip(",;:") + "…"
