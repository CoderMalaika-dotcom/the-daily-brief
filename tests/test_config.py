"""Tests for the settings system. Run with:  python -m pytest"""

import json
import shutil
from pathlib import Path

import pytest

from daily_brief.cli import main
from daily_brief.config import ConfigError, deep_merge, load_settings

PROJECT = Path(__file__).resolve().parent.parent
EXAMPLES = ["config.example.json", "habits.example.json",
            "news_sources.example.json", ".env.example"]


@pytest.fixture
def root(tmp_path, monkeypatch):
    """A fresh copy of the project's example files in a temporary folder."""
    for name in EXAMPLES:
        shutil.copyfile(PROJECT / name, tmp_path / name)
    for var in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
        monkeypatch.delenv(var, raising=False)
    return tmp_path


def write(root, name, data):
    (root / name).write_text(json.dumps(data), encoding="utf-8")


def problems_for(root):
    with pytest.raises(ConfigError) as e:
        load_settings(root)
    return " ".join(e.value.problems)


def test_examples_load_and_are_valid(root):
    s = load_settings(root)
    assert s.config["newspaper"]["name"] == "THE DAILY BRIEF"
    assert s.config["location"]["timezone"] == "Asia/Karachi"
    assert len(s.active_habits) == 9
    assert s.active_habits[0] == "Wake up"
    assert len(s.warnings) == 3  # no personal files yet


def test_personal_file_overrides_only_what_it_sets(root):
    write(root, "config.json", {"location": {"city": "Lahore"}})
    s = load_settings(root)
    assert s.config["location"]["city"] == "Lahore"
    assert s.config["location"]["timezone"] == "Asia/Karachi"  # kept from example


def test_habits_can_be_renamed_added_removed_reordered(root):
    write(root, "habits.json", {
        "heading": "Morning Routine",
        "max_items": 3,
        "habits": [
            {"name": "Fajr"},
            {"name": "Walk", "enabled": True},
            {"name": "Yoga", "enabled": False},
            {"name": "Read 10 pages"},
            {"name": "Tea"},
        ],
    })
    s = load_settings(root)
    assert s.habits["heading"] == "Morning Routine"
    assert s.active_habits == ["Fajr", "Walk", "Read 10 pages"]  # disabled skipped, capped at 3


def test_broken_json_gives_friendly_message(root):
    (root / "config.json").write_text('{"newspaper": {"name": "X",}}', encoding="utf-8")
    assert "not valid JSON" in problems_for(root)


def test_bad_values_are_all_reported(root):
    write(root, "config.json", {
        "location": {"timezone": "Mars/Base"},
        "appearance": {"page_count": 3, "min_font_size_pt": 5},
        "schedule": {"generate_time_local": "5.30am"},
    })
    msg = problems_for(root)
    assert "timezone" in msg
    assert "page_count must be 2" in msg
    assert "at least 7" in msg
    assert "24-hour time" in msg


def test_duplicate_and_empty_habits_rejected(root):
    write(root, "habits.json", {"habits": [{"name": "Fajr"}, {"name": "fajr"}, {"name": ""}]})
    msg = problems_for(root)
    assert "duplicates" in msg
    assert "non-empty" in msg


def test_bad_news_source_rejected(root):
    write(root, "news_sources.json", {"sources": [
        {"name": "X", "publisher": "X", "url": "http://insecure.example", "category": "sports"}
    ]})
    msg = problems_for(root)
    assert "https://" in msg
    assert "unknown category" in msg


def test_telegram_needs_secrets(root, monkeypatch):
    write(root, "config.json", {"delivery": {"method": "telegram"}})
    assert "TELEGRAM_BOT_TOKEN" in problems_for(root)
    (root / ".env").write_text("TELEGRAM_BOT_TOKEN=abc\n", encoding="utf-8")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "123")
    s = load_settings(root)
    assert s.secrets == {"TELEGRAM_BOT_TOKEN": "abc", "TELEGRAM_CHAT_ID": "123"}


def test_deep_merge_replaces_lists():
    assert deep_merge({"a": {"b": 1, "c": [1, 2]}}, {"a": {"c": [3]}}) == {"a": {"b": 1, "c": [3]}}


def test_init_creates_personal_files_without_overwriting(root, capsys):
    write(root, "habits.json", {"heading": "Mine", "max_items": 5, "habits": [{"name": "A"}]})
    assert main(["--root", str(root), "init"]) == 0
    for name in ("config.json", "news_sources.json", ".env"):
        assert (root / name).exists()
    assert json.loads((root / "habits.json").read_text(encoding="utf-8"))["heading"] == "Mine"
    assert main(["--root", str(root), "check"]) == 0
    assert "Settings are valid" in capsys.readouterr().out


def test_no_personal_habits_hardcoded_in_python():
    code = " ".join(p.read_text(encoding="utf-8") for p in (PROJECT / "daily_brief").glob("*.py"))
    for habit in ("Tahajjud", "Oil pulling", "Soaked figs"):
        assert habit not in code


def test_email_needs_address_and_app_password(root, monkeypatch):
    for v in ("EMAIL_ADDRESS", "EMAIL_APP_PASSWORD", "EMAIL_TO"):
        monkeypatch.delenv(v, raising=False)
    write(root, "config.json", {"delivery": {"method": "email"}})
    assert "EMAIL_APP_PASSWORD" in problems_for(root)
    (root / ".env").write_text("EMAIL_ADDRESS=me@gmail.com\nEMAIL_APP_PASSWORD=abcd efgh ijkl mnop\n", encoding="utf-8")
    assert load_settings(root).secrets["EMAIL_ADDRESS"] == "me@gmail.com"


def test_email_is_sent_with_pdf_attached(tmp_path, monkeypatch):
    import daily_brief.deliver as d
    sent = {}

    class FakeSMTP:
        def __init__(self, host, port, context=None, timeout=None):
            sent["host"] = (host, port)
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def login(self, user, pw): sent["login"] = (user, pw)
        def send_message(self, msg): sent["msg"] = msg

    monkeypatch.setattr(d.smtplib, "SMTP_SSL", FakeSMTP)
    pdf = tmp_path / "daily-brief-2026-12-07.pdf"
    pdf.write_bytes(b"%PDF-1.4 test")
    where = d.deliver(pdf, "email", {"EMAIL_ADDRESS": "me@gmail.com", "EMAIL_APP_PASSWORD": "abcd efgh ijkl mnop"}, "The Daily Brief")
    assert sent["host"] == ("smtp.gmail.com", 465)
    assert sent["login"] == ("me@gmail.com", "abcdefghijklmnop")   # spaces removed
    assert sent["msg"]["To"] == "me@gmail.com" and "me@gmail.com" in where
    att = [p for p in sent["msg"].iter_attachments()]
    assert att[0].get_filename() == pdf.name
