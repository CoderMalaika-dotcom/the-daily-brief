"""Loads and checks every setting the newspaper needs.

How it works, in plain words:
1. Each setting file has an "example" version that lives in Git
   (config.example.json, habits.example.json, news_sources.example.json).
2. You copy them to personal files (config.json, habits.json, news_sources.json)
   and edit those. Personal files are ignored by Git, so they stay private.
3. When the program runs, it starts from the example values and lays your
   personal values on top. Anything you leave out keeps its example value.
4. Secrets (like a Telegram token) come only from environment variables or a
   .env file, never from the JSON files.
5. Everything is checked, and any mistake is reported in simple language.
"""

from __future__ import annotations

import copy
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

PROJECT_ROOT = Path(__file__).resolve().parent.parent

CONFIG_FILE = "config.json"
HABITS_FILE = "habits.json"
SOURCES_FILE = "news_sources.json"

KNOWN_SECTIONS = {
    "quran", "world", "pakistan", "technology", "gardening",
    "prices", "weather", "habits", "yoga", "journal",
}
NEWS_CATEGORIES = {"world", "pakistan", "technology"}
SOURCE_KINDS = {"news", "official", "research", "analysis"}
DELIVERY_METHODS = {"local", "telegram", "email"}
SECRET_NAMES = ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "EMAIL_ADDRESS", "EMAIL_APP_PASSWORD",
                "EMAIL_TO", "SMTP_HOST", "SMTP_PORT")
OPTIONAL_ENV = ("AI_API_KEY", "AI_BASE_URL", "AI_MODEL")


class ConfigError(Exception):
    """Raised when a setting file is missing, broken or has wrong values."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("\n".join(f"- {p}" for p in problems))


@dataclass
class Settings:
    """Everything the rest of the program needs, already checked."""

    config: dict
    habits: dict
    sources: list[dict]
    secrets: dict[str, str]
    root: Path
    used_files: dict[str, str] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    @property
    def timezone(self) -> ZoneInfo:
        return ZoneInfo(self.config["location"]["timezone"])

    @property
    def enabled_sections(self) -> list[dict]:
        return [s for s in self.config["sections"] if s.get("enabled", True)]

    @property
    def active_habits(self) -> list[str]:
        names = [h["name"] for h in self.habits["habits"] if h.get("enabled", True)]
        return names[: self.habits["max_items"]]

    @property
    def enabled_sources(self) -> list[dict]:
        return [s for s in self.sources if s.get("enabled", True)]

    def path(self, relative: str) -> Path:
        return self.root / relative


# ---------------------------------------------------------------- helpers

def example_name(filename: str) -> str:
    stem, ext = filename.rsplit(".", 1)
    return f"{stem}.example.{ext}"


def read_json(path: Path) -> dict:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ConfigError([f"File not found: {path.name}"])
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise ConfigError([
            f"{path.name} is not valid JSON (line {e.lineno}, column {e.colno}): {e.msg}. "
            "Common causes: a missing comma, an extra comma before } or ], or curly quotes."
        ])


def deep_merge(base: dict, override: dict) -> dict:
    """Return base with override laid on top. Nested dicts merge; lists replace."""
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def strip_comments(data: dict) -> dict:
    """Remove keys starting with "_" (used for notes inside JSON files)."""
    if isinstance(data, dict):
        return {k: strip_comments(v) for k, v in data.items() if not k.startswith("_")}
    if isinstance(data, list):
        return [strip_comments(v) for v in data]
    return data


def load_layered(root: Path, filename: str, used: dict, warnings: list) -> dict:
    """Load the example file, then lay the personal file on top if it exists."""
    example_path = root / example_name(filename)
    personal_path = root / filename
    base = strip_comments(read_json(example_path))
    if personal_path.exists():
        used[filename] = filename
        return deep_merge(base, strip_comments(read_json(personal_path)))
    used[filename] = example_name(filename)
    warnings.append(
        f"{filename} not found, using {example_name(filename)}. "
        "Run 'python -m daily_brief init' to create your personal copy."
    )
    return base


def load_dotenv(path: Path) -> dict[str, str]:
    """Read simple KEY=value lines from a .env file (no extra library needed)."""
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def load_secrets(root: Path) -> dict[str, str]:
    """Real environment variables win over the .env file."""
    from_file = load_dotenv(root / ".env")
    for name in OPTIONAL_ENV:          # optional AI settings are read from the environment
        if from_file.get(name) and not os.environ.get(name):
            os.environ[name] = from_file[name]
    secrets = {}
    for name in SECRET_NAMES:
        value = os.environ.get(name) or from_file.get(name, "")
        if value:
            secrets[name] = value
    return secrets


# ---------------------------------------------------------------- checks

def _is_positive_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v > 0


def validate_config(cfg: dict) -> list[str]:
    problems: list[str] = []

    for key in ("newspaper", "location", "currency", "news", "sections",
                "habits", "appearance", "delivery", "schedule"):
        if key not in cfg:
            problems.append(f"config: missing section '{key}'.")
    if problems:
        return problems

    if not str(cfg["newspaper"].get("name", "")).strip():
        problems.append("config.newspaper.name must not be empty.")

    tz = cfg["location"].get("timezone", "")
    try:
        ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError, TypeError):
        problems.append(
            f"config.location.timezone '{tz}' is not a real time zone. "
            "Use a name like 'Asia/Karachi'."
        )
    for coord, limit in (("latitude", 90), ("longitude", 180)):
        v = cfg["location"].get(coord)
        if not isinstance(v, (int, float)) or not -limit <= v <= limit:
            problems.append(f"config.location.{coord} must be a number between -{limit} and {limit}.")

    if not re.fullmatch(r"[A-Z]{3}", str(cfg["currency"].get("code", ""))):
        problems.append("config.currency.code must be a 3-letter code like 'PKR'.")
    tola = cfg["currency"].get("grams_per_tola")
    if not isinstance(tola, (int, float)) or tola <= 0:
        problems.append("config.currency.grams_per_tola must be a positive number (11.6638 in Pakistan).")

    news = cfg["news"]
    if not _is_positive_int(news.get("max_age_hours")):
        problems.append("config.news.max_age_hours must be a whole number above 0.")
    for cat, n in news.get("stories_per_section", {}).items():
        if cat not in NEWS_CATEGORIES:
            problems.append(f"config.news.stories_per_section has unknown category '{cat}'. "
                            f"Allowed: {', '.join(sorted(NEWS_CATEGORIES))}.")
        elif not isinstance(n, int) or isinstance(n, bool) or not 0 <= n <= 8:
            problems.append(f"config.news.stories_per_section.{cat} must be a whole number from 0 to 8 "
                            "(more will not fit on one sheet).")

    sections = cfg["sections"]
    if not isinstance(sections, list) or not sections:
        problems.append("config.sections must be a non-empty list.")
    else:
        seen = set()
        for i, s in enumerate(sections):
            sid = s.get("id")
            if sid not in KNOWN_SECTIONS:
                problems.append(f"config.sections[{i}] has unknown id '{sid}'. "
                                f"Allowed: {', '.join(sorted(KNOWN_SECTIONS))}.")
            if sid in seen:
                problems.append(f"config.sections lists '{sid}' twice.")
            seen.add(sid)
            if s.get("page") not in (1, 2):
                problems.append(f"config.sections '{sid}' must have page 1 or 2 (the paper is one sheet).")

    app = cfg["appearance"]
    if app.get("page_size") != "A4":
        problems.append("config.appearance.page_size must be 'A4'.")
    if app.get("page_count") != 2:
        problems.append("config.appearance.page_count must be 2 (one sheet, front and back).")
    if app.get("columns") not in (2, 3):
        problems.append("config.appearance.columns must be 2 or 3.")
    margin = app.get("margin_mm")
    if not isinstance(margin, (int, float)) or not 6 <= margin <= 20:
        problems.append("config.appearance.margin_mm must be between 6 and 20 (print-safe).")
    for key in ("background_color", "text_color"):
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(app.get(key, ""))):
            problems.append(f"config.appearance.{key} must be a colour like '#1A1A1A'.")
    body, minimum = app.get("body_font_size_pt"), app.get("min_font_size_pt")
    if not isinstance(minimum, (int, float)) or minimum < 7:
        problems.append("config.appearance.min_font_size_pt must be at least 7 so text stays readable.")
    elif not isinstance(body, (int, float)) or body < minimum:
        problems.append("config.appearance.body_font_size_pt must be at least min_font_size_pt.")

    method = cfg["delivery"].get("method")
    if method not in DELIVERY_METHODS:
        problems.append(f"config.delivery.method must be one of: {', '.join(sorted(DELIVERY_METHODS))}.")

    t = str(cfg["schedule"].get("generate_time_local", ""))
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", t):
        problems.append("config.schedule.generate_time_local must be 24-hour time like '05:30'.")

    return problems


def validate_habits(h: dict) -> list[str]:
    problems: list[str] = []
    if not str(h.get("heading", "")).strip():
        problems.append("habits.heading must not be empty.")
    max_items = h.get("max_items")
    if not _is_positive_int(max_items) or max_items > 15:
        problems.append("habits.max_items must be a whole number from 1 to 15.")
    items = h.get("habits")
    if not isinstance(items, list) or not items:
        problems.append("habits.habits must be a list with at least one habit.")
        return problems
    names = []
    for i, item in enumerate(items):
        name = item.get("name") if isinstance(item, dict) else None
        if not isinstance(name, str) or not name.strip():
            problems.append(f"habits.habits[{i}] needs a non-empty \"name\".")
            continue
        if len(name) > 40:
            problems.append(f"Habit '{name[:20]}...' is too long (max 40 characters).")
        names.append(name.strip().lower())
    dupes = {n for n in names if names.count(n) > 1}
    if dupes:
        problems.append(f"habits list has duplicates: {', '.join(sorted(dupes))}.")
    return problems


def validate_sources(data: dict) -> list[str]:
    problems: list[str] = []
    sources = data.get("sources")
    if not isinstance(sources, list) or not sources:
        return ["news_sources.sources must be a non-empty list."]
    urls = []
    for i, s in enumerate(sources):
        label = s.get("name") or f"sources[{i}]"
        for key in ("name", "publisher", "url", "category"):
            if not str(s.get(key, "")).strip():
                problems.append(f"news source '{label}' is missing \"{key}\".")
        if s.get("url") and not str(s["url"]).startswith("https://"):
            problems.append(f"news source '{label}' URL must start with https://")
        if s.get("category") and s["category"] not in NEWS_CATEGORIES:
            problems.append(f"news source '{label}' has unknown category '{s['category']}'. "
                            f"Allowed: {', '.join(sorted(NEWS_CATEGORIES))}.")
        if s.get("kind", "news") not in SOURCE_KINDS:
            problems.append(f"news source '{label}' has unknown kind '{s['kind']}'. "
                            f"Allowed: {', '.join(sorted(SOURCE_KINDS))}.")
        urls.append(s.get("url"))
    dupes = {u for u in urls if u and urls.count(u) > 1}
    if dupes:
        problems.append(f"news sources list the same URL twice: {', '.join(sorted(dupes))}")
    if not any(s.get("enabled", True) for s in sources):
        problems.append("All news sources are disabled; enable at least one.")
    return problems


# ---------------------------------------------------------------- main entry

def load_settings(root: Path | str | None = None) -> Settings:
    """Load, merge and check all settings. Raises ConfigError listing every problem."""
    root = Path(root) if root else PROJECT_ROOT
    used: dict[str, str] = {}
    warnings: list[str] = []
    problems: list[str] = []

    config = habits = sources_data = None
    for name in (CONFIG_FILE, HABITS_FILE, SOURCES_FILE):
        try:
            data = load_layered(root, name, used, warnings)
        except ConfigError as e:
            problems.extend(e.problems)
            continue
        if name == CONFIG_FILE:
            config = data
        elif name == HABITS_FILE:
            habits = data
        else:
            sources_data = data
    if problems:
        raise ConfigError(problems)

    # Habits and sources files can be renamed in config.json.
    for key, default, label in (("habits", HABITS_FILE, "habits.file"),
                                ("news", SOURCES_FILE, "news.sources_file")):
        section = config.get(key, {})
        custom = section.get("file" if key == "habits" else "sources_file", default)
        if custom != default:
            try:
                data = strip_comments(read_json(root / custom))
            except ConfigError as e:
                raise ConfigError([f"config.{label}: " + p for p in e.problems])
            used[default] = custom
            if key == "habits":
                habits = data
            else:
                sources_data = data

    # GitHub Actions can switch delivery on without editing config.json.
    env_delivery = os.environ.get("DAILY_BRIEF_DELIVERY", "").strip()
    if env_delivery and isinstance(config.get("delivery"), dict):
        config["delivery"]["method"] = env_delivery

    problems += validate_config(config)
    problems += validate_habits(habits)
    problems += validate_sources(sources_data)

    secrets = load_secrets(root)
    method = config["delivery"]["method"] if not problems else "local"
    if method in ("telegram", "email"):
        from .deliver import REQUIRED
        missing = [n for n in REQUIRED[method] if n not in secrets]
        if missing:
            problems.append(
                f"Delivery method is '{method}' but these secrets are not set: "
                + ", ".join(missing) + ". Put them in .env (see .env.example)."
            )

    if problems:
        raise ConfigError(problems)

    return Settings(config=config, habits=habits, sources=sources_data["sources"],
                    secrets=secrets, root=root, used_files=used, warnings=warnings)
