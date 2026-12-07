"""Quranic Reflection of the Day.

- Arabic text and Urdu translation are read verbatim from the bundled
  dataset resources/quran/quran_ur.json (quran-json 3.1.2: Uthmani text from
  The Noble Qur'an Encyclopedia, quranenc.com; Urdu translation by
  Syed Abul A'la Maududi, Tafheem-ul-Quran). Licence: CC BY-SA 4.0.
- Root-word notes, reflection and lesson come from resources/quran/verses.json,
  a curated file you can extend. Nothing is generated or invented at run time.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path

from .history import History

RES = Path(__file__).parent / "resources" / "quran"
TRANSLATION_CREDIT = "ترجمہ: سید ابوالاعلیٰ مودودیؒ (تفہیم القرآن)"
TEXT_CREDIT = "Arabic: Uthmani script via quranenc.com · Urdu: Maududi, Tafheem-ul-Quran · quran-json (CC BY-SA 4.0)"
LEXICON_NOTE = ("لغوی معانی کا خلاصہ کلاسیکی عربی لغات (مفردات راغب، لسان العرب، Lane's Lexicon) "
                "سے لیا گیا ہے؛ تدبر اور سبق ادارتی ہیں، تفسیر نہیں۔")

# Urdu names of surahs used in curated verses fall back to the dataset's Arabic name.


@dataclass
class Verse:
    surah: int
    ayah: int
    surah_name_ar: str
    surah_name_en: str
    arabic: str
    urdu: str
    roots: list[dict]
    reflection: str
    lesson: str
    theme: str

    @property
    def id(self) -> str:
        return f"{self.surah}:{self.ayah}"

    @property
    def reference(self) -> str:
        return f"سورۃ {self.surah_name_ar} ({self.surah}:{self.ayah})"


@lru_cache(maxsize=1)
def load_quran() -> list[dict]:
    return json.loads((RES / "quran_ur.json").read_text(encoding="utf-8"))


def load_curated() -> list[dict]:
    return json.loads((RES / "verses.json").read_text(encoding="utf-8"))["verses"]


def get_text(surah: int, ayah: int) -> tuple[dict, dict]:
    quran = load_quran()
    if not 1 <= surah <= len(quran):
        raise ValueError(f"Surah {surah} does not exist.")
    chapter = quran[surah - 1]
    if not 1 <= ayah <= len(chapter["verses"]):
        raise ValueError(f"Surah {surah} has no ayah {ayah}.")
    verse = chapter["verses"][ayah - 1]
    assert verse["id"] == ayah, "dataset order mismatch"
    return chapter, verse


def build_verse(entry: dict) -> Verse:
    chapter, verse = get_text(entry["surah"], entry["ayah"])
    return Verse(
        surah=entry["surah"], ayah=entry["ayah"],
        surah_name_ar=chapter["name"], surah_name_en=chapter["transliteration"],
        arabic=verse["text"].replace("۞", "").strip(), urdu=verse["translation"].strip(),
        roots=entry["roots"], reflection=entry["reflection"], lesson=entry["lesson"],
        theme=entry.get("theme", ""),
    )


def validate_curated() -> list[str]:
    """Check every curated verse exists and has the required notes."""
    problems, seen = [], set()
    for e in load_curated():
        ref = f"{e.get('surah')}:{e.get('ayah')}"
        try:
            get_text(e["surah"], e["ayah"])
        except (KeyError, ValueError) as err:
            problems.append(f"verse {ref}: {err}")
            continue
        if ref in seen:
            problems.append(f"verse {ref} is listed twice")
        seen.add(ref)
        if not e.get("reflection") or not e.get("lesson"):
            problems.append(f"verse {ref}: needs reflection and lesson")
        for r in e.get("roots", []):
            for k in ("letters", "word", "basic", "in_verse", "role"):
                if not r.get(k):
                    problems.append(f"verse {ref}: a root note is missing '{k}'")
    return problems


def verse_of_the_day(history: History, today: date, avoid_days: int) -> Verse:
    curated = load_curated()
    ids = [f"{e['surah']}:{e['ayah']}" for e in curated]
    chosen = history.pick("quran", ids, today, avoid_days)
    history.record("quran", chosen, today)
    return build_verse(curated[ids.index(chosen)])
