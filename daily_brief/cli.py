"""Command line: `python -m daily_brief init` and `python -m daily_brief check`."""

from __future__ import annotations

import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path

from .config import (CONFIG_FILE, HABITS_FILE, PROJECT_ROOT, SOURCES_FILE,
                     ConfigError, example_name, load_settings)


def cmd_init(root: Path) -> int:
    """Copy each example file to its personal name, without overwriting."""
    for name in (CONFIG_FILE, HABITS_FILE, SOURCES_FILE, ".env"):
        src = root / (".env.example" if name == ".env" else example_name(name))
        dst = root / name
        if dst.exists():
            print(f"  kept     {name} (already exists)")
        else:
            shutil.copyfile(src, dst)
            print(f"  created  {name}")
    (root / "data").mkdir(exist_ok=True)
    (root / "output").mkdir(exist_ok=True)
    print("\nDone. Edit these files to personalise your newspaper, then run:")
    print("  python -m daily_brief check")
    return 0


def cmd_check(root: Path) -> int:
    try:
        s = load_settings(root)
    except ConfigError as e:
        print("Your settings have problems that need fixing:\n")
        for p in e.problems:
            print(f"  ✗ {p}")
        return 1

    cfg = s.config
    now = datetime.now(s.timezone)
    print(f"✓ Settings are valid.\n")
    print(f"  Newspaper : {cfg['newspaper']['name']} - {cfg['newspaper']['tagline']}")
    print(f"  Location  : {cfg['location']['city']}, {cfg['location']['country']}"
          f" (local time {now:%Y-%m-%d %H:%M}, {cfg['location']['timezone']})")
    print(f"  Currency  : {cfg['currency']['code']}")
    print(f"  Layout    : {cfg['appearance']['page_size']}, {cfg['appearance']['page_count']} pages, "
          f"{cfg['appearance']['columns']} columns")
    for page in (1, 2):
        titles = [x["title"] for x in s.enabled_sections if x["page"] == page]
        print(f"  Page {page}    : {' | '.join(titles)}")
    by_cat: dict[str, int] = {}
    for src in s.enabled_sources:
        by_cat[src["category"]] = by_cat.get(src["category"], 0) + 1
    print(f"  Sources   : {len(s.enabled_sources)} enabled "
          f"({', '.join(f'{k}: {v}' for k, v in sorted(by_cat.items()))})")
    print(f"  {s.habits['heading']} ({len(s.active_habits)} items):")
    for h in s.active_habits:
        print(f"      [ ] {h}")
    print(f"  Delivery  : {cfg['delivery']['method']}, daily at {cfg['schedule']['generate_time_local']}")
    print(f"  Secrets   : {', '.join(s.secrets) if s.secrets else 'none set (fine for local delivery)'}")
    print(f"  Files used: {', '.join(sorted(set(s.used_files.values())))}")
    for w in s.warnings:
        print(f"\n  note: {w}")
    return 0


def cmd_sources(root: Path) -> int:
    """Test every enabled RSS feed and show how many stories each returned."""
    from .news import fetch_all
    s = load_settings(root)
    print(f"Testing {len(s.enabled_sources)} feeds (this needs internet)…\n")
    stories, errors = fetch_all(s.enabled_sources)
    counts: dict[str, int] = {}
    for st in stories:
        counts[st.source_name] = counts.get(st.source_name, 0) + 1
    for src in s.enabled_sources:
        name = src["name"]
        if name in errors:
            print(f"  ✗ {name:38} {errors[name][:70]}")
        else:
            print(f"  ✓ {name:38} {counts.get(name, 0)} stories")
    print(f"\n{len(errors)} feed(s) failed. Set \"enabled\": false for broken ones in news_sources.json.")
    return 0 if len(errors) < len(s.enabled_sources) else 1


def cmd_build(root: Path, day: str | None, demo: bool, deliver: bool) -> int:
    from datetime import date
    from .build import build_edition
    from .quran import validate_curated
    try:
        s = load_settings(root)
    except ConfigError as e:
        print("Fix your settings first (run: python -m daily_brief check)")
        for p in e.problems:
            print(f"  ✗ {p}")
        return 1
    bad = validate_curated()
    if bad:
        print("Problems in resources/quran/verses.json:", *bad, sep="\n  ✗ ")
        return 1
    result = build_edition(s, date.fromisoformat(day) if day else None, demo=demo, deliver=deliver)
    print(f"\nStories: world {result.counts['world']}, Pakistan {result.counts['pakistan']}, tech {result.counts['tech']}")
    if result.fit_log:
        print("Layout adjustments:", "; ".join(result.fit_log))
    if result.problems:
        print("\n✗ PDF check failed:")
        for p in result.problems:
            print(f"  - {p}")
        return 2
    print(f"\n✓ Newspaper ready: {result.pdf}")
    print(f"  Previews: {result.pdf.parent / 'preview'}")
    return 0


def cmd_send(root: Path, method: str | None) -> int:
    """Send the newest PDF by email or Telegram (to test delivery)."""
    from .deliver import REQUIRED, deliver
    s = load_settings(root)
    method = method or s.config["delivery"]["method"]
    if method == "local":
        print("Delivery is 'local'. Use: python -m daily_brief send --by email   (or --by telegram)")
        return 1
    missing = [n for n in REQUIRED[method] if n not in s.secrets]
    if missing:
        print("Missing in .env:", ", ".join(missing))
        return 1
    pdfs = sorted(s.path(s.config["delivery"]["output_dir"]).glob("daily-brief-*.pdf"))
    if not pdfs:
        print("No PDF yet. Run: python -m daily_brief build --demo")
        return 1
    where = deliver(pdfs[-1], method, s.secrets, f"{s.config['newspaper']['name']} · {pdfs[-1].stem}")
    print(f"✓ Sent {pdfs[-1].name} by {where}")
    return 0


def cmd_cron(root: Path) -> int:
    """Print the GitHub Actions cron line for the configured local time."""
    from datetime import datetime, timedelta
    s = load_settings(root)
    hh, mm = map(int, s.config["schedule"]["generate_time_local"].split(":"))
    local = datetime.now(s.timezone).replace(hour=hh, minute=mm, second=0, microsecond=0)
    utc = local.astimezone(__import__("zoneinfo").ZoneInfo("UTC"))
    print(f"Local time {hh:02d}:{mm:02d} ({s.config['location']['timezone']}) = {utc:%H:%M} UTC")
    print("Put this line in .github/workflows/daily.yml under 'schedule':")
    print(f"    - cron: \"{utc.minute} {utc.hour} * * *\"")
    return 0


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):   # Windows consoles: print ✓ and Urdu safely
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(prog="python -m daily_brief",
                                     description="The Daily Brief newspaper generator")
    parser.add_argument("--root", type=Path, default=PROJECT_ROOT,
                        help="project folder (default: this project)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="create your personal settings files from the examples")
    sub.add_parser("check", help="check your settings and show a summary")
    sub.add_parser("sources", help="test every news feed")
    sd = sub.add_parser("send", help="send the newest PDF by email or Telegram (delivery test)")
    sd.add_argument("--by", choices=["email", "telegram"], help="override the delivery method")
    sub.add_parser("cron", help="show the GitHub Actions schedule line for your local time")
    b = sub.add_parser("build", help="make today's newspaper PDF")
    b.add_argument("--date", help="build for another date, e.g. 2026-12-25")
    b.add_argument("--demo", action="store_true", help="use sample news (works offline)")
    b.add_argument("--no-deliver", action="store_true", help="do not send to Telegram")
    args = parser.parse_args(argv)
    if args.command == "init":
        return cmd_init(args.root)
    if args.command == "send":
        return cmd_send(args.root, args.by)
    if args.command == "cron":
        return cmd_cron(args.root)
    if args.command == "sources":
        return cmd_sources(args.root)
    if args.command == "build":
        return cmd_build(args.root, args.date, args.demo, not args.no_deliver)
    return cmd_check(args.root)


if __name__ == "__main__":
    sys.exit(main())
