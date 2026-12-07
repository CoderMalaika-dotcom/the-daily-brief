# The Daily Brief

*Understand the World. Prepare for Tomorrow.*

A free, automated, personal morning newspaper. Every day it makes **one A4 sheet printed on both sides**:

| Front (page 1) | Back (page 2) |
|---|---|
| Quranic Reflection: Arabic verse, Urdu translation, root words, reflection, lesson | Technology & Science |
| World Affairs & Policy Watch | Kitchen Gardening (Islamabad calendar) + weather |
| Pakistan Watch | Gold & Silver prices · Habit Tracker · Journal Prompt · Yoga Pose |

It uses only free tools: Python, RSS feeds, HTML/CSS, Playwright (Chromium) and GitHub Actions. It can email you the PDF each morning. No paid API is needed. AI explanations are optional.

**New here? Read [GUIDE.md](GUIDE.md).** It explains every step from installing Python to printing.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium
python -m daily_brief init         # creates your private settings files
python -m daily_brief build --demo # offline test edition with sample news
python -m daily_brief build        # today's real edition (needs internet)
```

The PDF appears in `output/`. Previews of both pages are in `output/preview/`.

## Commands

| Command | What it does |
|---|---|
| `python -m daily_brief init` | Copy the example settings to your own private files |
| `python -m daily_brief check` | Check your settings and show a summary |
| `python -m daily_brief sources` | Test every RSS feed |
| `python -m daily_brief build` | Make today's newspaper (add `--demo` for sample news, `--date 2026-12-25` for another day) |
| `python -m daily_brief send --by email` | Email the newest PDF (or `--by telegram`) |
| `python -m daily_brief cron` | Show the GitHub Actions schedule line for your local time |
| `python -m pytest` | Run the automatic tests |

## How the content is made

- **Quran.** Arabic (Uthmani script) and the Urdu translation (Syed Abul A'la Maududi, *Tafheem-ul-Quran*) are printed exactly as they appear in a published dataset ([quran-json](https://github.com/risan/quran-json), CC BY-SA 4.0, from quranenc.com). Root-word notes, reflections and lessons come from `daily_brief/resources/quran/verses.json`, a hand-curated file with 31 verses. Nothing is generated at print time. A record in `data/history.json` stops verses from repeating too soon. Linguistic notes and editorial reflection are labelled separately from tafsir.
- **News.** RSS feeds from the BBC, Al Jazeera, the Guardian, UN News, Dawn, Business Recorder, NASA, Nature, Science and MIT Technology Review. Stories from the last 24 hours are preferred. Clickbait is filtered out, duplicates are merged ("Also: …"), and stories that match your priority topics rank higher. Each story shows its publisher, date and link, and is labelled Report, Analysis, Opinion or Official. Policy stories get a stage label (Proposed, Approved, Being implemented or Measured results). The label is detected automatically from the wording, so it is a hint, not a verdict. Reuters and AP have no free public RSS, so they are not included.
- **Gold and silver.** Read from Business Recorder's daily Sarafa rates page, always printed with the date of the rates. An early edition shows the previous day's closing rates labelled "latest published"; anything older is marked *unavailable*. Prices are never invented.
- **Gardening.** A month-by-month calendar for Islamabad and Rawalpindi, plus rotating guides on compost, vermicompost, leaf mould, manure safety and neem spray, and an Open-Meteo forecast with frost and rain warnings.
- **Yoga and journal.** 15 gentle illustrated poses and 60 prompts, rotated without repeats.
- **Fit.** The browser measures every section. If anything overflows, summaries get shorter, then the least important story is dropped, then the font shrinks slightly, but never below `min_font_size_pt`. The finished PDF is then checked: exactly 2 pages, A4 portrait, Arabic/Urdu text present, nothing printed near the paper edge.

## Customising

Everything is in `config.json`, `habits.json` and `news_sources.json` (your private copies). Nothing personal is hardcoded in Python. See GUIDE.md, part 5.

## Project layout

```
daily_brief/
  config.py        settings: load, merge, check
  news.py          RSS collection, filtering, labels, de-duplication
  ai.py            optional AI explanations (off by default)
  quran.py         verse of the day
  prices.py        gold & silver
  gardening.py     Islamabad gardening
  weather.py       local forecast (Open-Meteo)
  extras.py        habits, yoga, journal
  illustrations.py small SVG drawings
  render.py        HTML → fit → PDF (Playwright)
  validate.py      PDF checks + page previews
  deliver.py       email (Gmail SMTP) and Telegram
  build.py         puts everything together
  cli.py           the commands above
  templates/       newspaper.html + style.css
  resources/       Quran data, verses, gardening calendar, yoga poses, prompts
fonts/             Amiri Quran, Noto Nastaliq Urdu, Playfair Display, Source Serif 4 (all SIL OFL)
tests/             automatic tests
.github/workflows/ daily.yml (schedule) + tests.yml
```

## Licences

Code: MIT (see LICENSE). Quran text and translation data: CC BY-SA 4.0 (`daily_brief/resources/quran/`). Fonts: SIL Open Font License (`fonts/OFL.txt`). News summaries belong to their publishers; only short feed summaries are printed, each with a link to the original.
