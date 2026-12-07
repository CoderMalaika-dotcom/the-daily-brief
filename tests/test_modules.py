"""Unit tests for news filtering, prices, history, Quran data and rotation."""

from datetime import date, datetime, timedelta, timezone

from daily_brief import news, prices, quran
from daily_brief.extras import journal_of_the_day, yoga_of_the_day
from daily_brief.gardening import gardening_for
from daily_brief.history import History

NOW = datetime(2026, 12, 7, 6, 0, tzinfo=timezone.utc)
CFG = {"news": {"max_age_hours": 24, "stories_per_section": {"world": 3, "pakistan": 2, "technology": 2},
                "priority_topics": ["seed", "food security", "IMF"]},
       "location": {"country": "Pakistan"}}


def story(title, cat="world", pub="BBC", hours=2, summary="Some summary text.", link=None):
    return news.Story(title=title, link=link or f"https://x.com/{abs(hash(title))}", publisher=pub,
                      source_name=pub, category=cat, source_kind="news",
                      published=NOW - timedelta(hours=hours), summary=summary)


def test_old_and_clickbait_stories_are_removed():
    items = [story("Old seed law story", hours=60), story("Live updates: market news"),
             story("Seed law passed by parliament")]
    picked = news.select_stories(items, CFG, NOW)["world"]
    assert [s.title for s in picked] == ["Seed law passed by parliament"]


def test_slightly_older_story_only_fills_a_gap():
    items = [story("Seed bank opens in Lahore", hours=30), story("Food security plan approved", hours=3)]
    picked = news.select_stories(items, CFG, NOW)["world"]
    assert [s.title for s in picked] == ["Food security plan approved", "Seed bank opens in Lahore"]


def test_duplicates_merge_and_keep_other_publisher():
    items = [story("IMF approves loan tranche for Pakistan economy", pub="Dawn", cat="pakistan"),
             story("IMF approves loan tranche for Pakistan", pub="Business Recorder", cat="pakistan")]
    picked = news.select_stories(items, CFG, NOW)["pakistan"]
    assert len(picked) == 1 and picked[0].also_reported_by


def test_priority_topics_rank_higher_and_policy_stage_detected():
    items = [story("Celebrity chef opens restaurant"), story("Government proposes new seed bill for farmers")]
    picked = news.select_stories(items, CFG, NOW)["world"]
    assert picked[0].title.startswith("Government proposes")
    assert picked[0].status == "Proposed"


def test_opinion_is_labelled():
    s = story("Why the budget fails", link="https://theguardian.com/commentisfree/2026/x")
    news.label_story(s)
    assert s.label == "Opinion"


def test_shorten_never_cuts_mid_word():
    text = "One two three. Four five six seven eight nine ten eleven twelve."
    assert news.shorten(text, 5) == "One two three."
    assert news.shorten("a b c d e f g h", 4).endswith("…")


def test_price_parsing_and_date_rules():
    page = """<p>Gold rate in Pakistan today on December 7, 2026, is Rs399,336 per tola for 24 carat</p>
      <li>Gold per tola - Rs399,336</li><li>Silver per tola - Rs5,056</li>
      <li>Gold per 10 gram - Rs342,366</li><li>Silver per 10 gram - Rs4,334</li>"""
    found = prices.parse_page(page)
    ok = prices.build_prices(found, date(2026, 12, 7))
    assert ok.available and ok.gold_tola == 399336 and ok.gold_gram == 34237 and ok.silver_gram == 433
    yesterday = prices.build_prices(found, date(2026, 12, 8))
    assert yesterday.available and not yesterday.is_today and "not yet announced" in yesterday.note
    stale = prices.build_prices(found, date(2026, 12, 10))
    assert not stale.available and "No recent rates" in stale.note
    missing = prices.build_prices(prices.parse_page("<p>nothing</p>"), date(2026, 12, 7))
    assert not missing.available


def test_history_avoids_recent_repeats(tmp_path):
    h = History(tmp_path / "h.json")
    ids = ["a", "b", "c", "d"]
    seen = [h.pick("x", ids, date(2026, 1, 1) + timedelta(i), 3) for i in range(4)]
    for i, item in enumerate(seen):
        h.record("x", item, date(2026, 1, 1) + timedelta(i))
    # recompute properly with recording each day
    h2 = History(tmp_path / "h2.json")
    got = []
    for i in range(4):
        d = date(2026, 1, 1) + timedelta(i)
        got.append(h2.pick("x", ids, d, 3)); h2.record("x", got[-1], d)
    assert len(set(got)) == 4


def test_same_day_rebuild_gives_same_choice(tmp_path):
    h = History(tmp_path / "h.json")
    d = date(2026, 12, 7)
    a = yoga_of_the_day(h, d, 14)["id"]
    assert yoga_of_the_day(h, d, 14)["id"] == a
    assert journal_of_the_day(h, d, 30)["text"]


def test_quran_data_is_complete_and_verbatim():
    assert quran.validate_curated() == []
    chapter, verse = quran.get_text(1, 1)
    assert verse["text"].startswith("بِسۡمِ")
    v = quran.build_verse({"surah": 94, "ayah": 5, "roots": [], "reflection": "x", "lesson": "y"})
    assert v.arabic == quran.get_text(94, 5)[1]["text"]  # printed exactly as in the dataset


def test_gardening_follows_the_month():
    dec = gardening_for(date(2026, 12, 7))
    jul = gardening_for(date(2026, 7, 7))
    assert "winter" in dec["season"].lower() and "monsoon" in jul["season"].lower()
    assert dec["guide"]["group"] == "fertility" and dec["pest"]["group"] == "pest"
