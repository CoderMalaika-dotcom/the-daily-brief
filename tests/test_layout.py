"""Builds real PDFs (needs Playwright + a browser) and checks the print rules.

Run all verses (slow):   python -m pytest tests/test_layout.py --all-verses
"""

from datetime import date, datetime

import pytest

from daily_brief import build as build_mod
from daily_brief import quran
from daily_brief.config import load_settings
from daily_brief.prices import Prices

LONG = ("This is a deliberately long placeholder summary used to stress the layout. " * 6).strip()


def _settings(tmp_path):
    import shutil
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    for f in ("config.example.json", "habits.example.json", "news_sources.example.json"):
        shutil.copyfile(root / f, tmp_path / f)
    return load_settings(tmp_path)


def _verse_ids(all_verses):
    entries = quran.load_curated()
    if all_verses:
        return [f"{e['surah']}:{e['ayah']}" for e in entries]
    # the three longest verses are the hardest to fit
    longest = sorted(entries, key=lambda e: -len(quran.get_text(e["surah"], e["ayah"])[1]["text"]))[:3]
    return [f"{e['surah']}:{e['ayah']}" for e in longest]


def pytest_generate_tests(metafunc):
    if "verse_id" in metafunc.fixturenames:
        metafunc.parametrize("verse_id", _verse_ids(metafunc.config.getoption("--all-verses", False)))


def test_two_a4_pages_with_long_content(tmp_path, monkeypatch, verse_id):
    pytest.importorskip("playwright")
    s = _settings(tmp_path)
    entries = {f"{e['surah']}:{e['ayah']}": e for e in quran.load_curated()}
    monkeypatch.setattr(build_mod.quran, "verse_of_the_day", lambda *a, **k: quran.build_verse(entries[verse_id]))

    real_loader = build_mod.load_demo_stories
    def long_stories():
        items = real_loader()
        for st in items:
            st.summary = LONG
            st.title = st.title + " with a longer headline to test wrapping"
        return items
    monkeypatch.setattr(build_mod, "load_demo_stories", long_stories)
    monkeypatch.setattr(build_mod, "fetch_weather", lambda *a: {"available": True, "min": 1, "max": 17, "rain": 10,
                                                               "sunrise": "06:58", "sunset": "17:03", "note": "Frost risk tonight: cover tender seedlings."})
    result = build_mod.build_edition(s, date(2026, 12, 7), demo=True, deliver=False, log=lambda *_: None)
    assert result.problems == [], result.problems
    assert result.counts["world"] >= 2 and result.counts["pakistan"] >= 2
