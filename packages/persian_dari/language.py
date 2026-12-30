"""Scripts in mixed text and a cautious language guess (step 2.7).

The guess is advisory. It never blocks a question: an explicit choice wins, and Arabic-script
text without a clear sign of another language is treated as Persian. Dari and Iranian Persian
are not told apart by guessing; that comes from the configured locale (step 2.6).
"""

import re
import unicodedata
from dataclasses import dataclass

from persian_dari.transforms import DIACRITICS

_WORD = re.compile(r"[^\W\d_]+(?:[\u0610-\u061a\u064b-\u065f\u0670\u200c]+[^\W\d_]*)*")
_PASHTO_LETTERS = frozenset("ټډړږښڼۍېځڅ")
_PERSIAN_LETTERS = frozenset("پچژگ")
# Function words that Arabic does not use (Persian keheh and yeh, or Arabic-keyboard forms).
_PERSIAN_WORDS = frozenset(
    """است نیست را که كه چه چند آیا آيا برای براي این اين آن از تا
    کجا كجا چطور دارد دارید داريد""".split()  # noqa: SIM905
)
_ARABIC_WORDS = frozenset("""في إلى على هذا هذه الذي التي إن أن كان ليس لا عن مع ما هو""".split())  # noqa: SIM905


@dataclass(frozen=True, slots=True)
class ScriptRun:
    script: str  # "arabic" | "latin" | "other"
    start: int  # offsets in the given text
    end: int


@dataclass(frozen=True, slots=True)
class LanguageGuess:
    language: str  # "fa" | "ar" | "ps" | "en" | "unknown"
    confident: bool
    mixed: bool  # letters from more than one script


def _script(char: str) -> str | None:
    """Script of a letter or mark; None for digits, spaces and punctuation."""
    if not unicodedata.category(char).startswith(("L", "M")):
        return None
    name = unicodedata.name(char, "")
    if name.startswith("ARABIC"):
        return "arabic"
    if name.startswith("LATIN"):
        return "latin"
    return "other"


def script_runs(text: str) -> tuple[ScriptRun, ...]:
    """Stretches of one script. Neutral characters stay inside the run around them."""
    runs: list[ScriptRun] = []
    for index, char in enumerate(text):
        script = _script(char)
        if script is None:
            continue
        if runs and runs[-1].script == script:
            runs[-1] = ScriptRun(script, runs[-1].start, index + 1)
        else:
            runs.append(ScriptRun(script, index, index + 1))
    return tuple(runs)


def detect_language(text: str) -> LanguageGuess:
    scripts = {run.script for run in script_runs(text)}
    mixed = len(scripts) > 1
    if "arabic" not in scripts:
        english = "latin" in scripts
        return LanguageGuess("en" if english else "unknown", english, mixed)
    if _PASHTO_LETTERS.intersection(text):
        return LanguageGuess("ps", True, mixed)

    words = ["".join(c for c in word if c not in DIACRITICS) for word in _WORD.findall(text)]
    if _PERSIAN_LETTERS.intersection(text) or _PERSIAN_WORDS.intersection(words):
        return LanguageGuess("fa", True, mixed)
    markers = sum(word in _ARABIC_WORDS for word in words)
    if markers >= 2 or (markers and any(word.startswith("ال") for word in words)):
        return LanguageGuess("ar", True, mixed)
    return LanguageGuess("fa", False, mixed)
