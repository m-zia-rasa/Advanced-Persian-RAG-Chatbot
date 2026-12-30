"""Character transforms (step 2.2) over offset-carrying cells (step 2.4).

A text is a list of cells. Each cell is one output character plus the half-open span of the
original text it came from, so every transform keeps the mapping back to the source.
"""

import re
import unicodedata
from collections.abc import Callable
from typing import NamedTuple

from persian_dari.spec import NormalizerSpec

ZWNJ = "\u200c"
TATWEEL = "\u0640"

INVISIBLE = frozenset(
    "\u00ad\u061c\u200b\u200d\u200e\u200f\u2060\ufeff"
    "\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"
)
DIACRITICS = frozenset(
    chr(code)
    for start, end in ((0x0610, 0x061A), (0x064B, 0x065F), (0x0670, 0x0670), (0x06D6, 0x06ED))
    for code in range(start, end + 1)
    if unicodedata.category(chr(code)) == "Mn"
)
DIGITS_TO_ASCII = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

# Spans that must reach the index character for character.
VERBATIM = re.compile(
    r"(?i:https?://|www\.)[^\s<>\"'«»،؛؟]*[^\s<>\"'«»،؛؟.,;:!?()\[\]{}]"
    r"|[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"
)


class Cell(NamedTuple):
    char: str
    start: int
    end: int
    locked: bool = False  # inside a URL or e-mail address


Cells = list[Cell]


def to_cells(text: str) -> Cells:
    return [Cell(char, index, index + 1) for index, char in enumerate(text)]


def to_text(cells: Cells) -> str:
    return "".join(cell.char for cell in cells)


def _expand(source: Cells, replacement: str) -> Cells:
    """Cells for `replacement`, all pointing at the full source span of `source`."""
    start, end = source[0].start, source[-1].end
    locked = any(cell.locked for cell in source)
    return [Cell(char, start, end, locked) for char in replacement]


def presentation_forms(cells: Cells) -> Cells:
    out: Cells = []
    for cell in cells:
        code = ord(cell.char)
        # Word ligatures such as U+FDF2 and U+FDFA are outside these ranges on purpose.
        if 0xFB50 <= code <= 0xFDCF or 0xFE70 <= code <= 0xFEFC:
            out.extend(_expand([cell], unicodedata.normalize("NFKC", cell.char)))
        else:
            out.append(cell)
    return out


def nfc(cells: Cells) -> Cells:
    if unicodedata.is_normalized("NFC", to_text(cells)):
        return cells
    out: Cells = []
    segment: Cells = []

    def flush() -> None:
        if not segment:
            return
        original = to_text(segment)
        composed = unicodedata.normalize("NFC", original)
        out.extend(segment if composed == original else _expand(segment, composed))
        segment.clear()

    for cell in cells:
        if segment and not unicodedata.combining(cell.char):
            previous = to_text(segment)
            apart = unicodedata.normalize("NFC", previous) + unicodedata.normalize("NFC", cell.char)
            if unicodedata.normalize("NFC", previous + cell.char) == apart:
                flush()
        segment.append(cell)
    flush()
    return out


def remove_invisible(cells: Cells) -> Cells:
    return [cell for cell in cells if cell.char not in INVISIBLE]


def unify_spaces(cells: Cells) -> Cells:
    """Every space becomes ' ' and every line break becomes '\\n'."""
    out: Cells = []
    for index, cell in enumerate(cells):
        char = cell.char
        if char == "\r":
            if index + 1 < len(cells) and cells[index + 1].char == "\n":
                continue
            char = "\n"
        elif char in "\u2028\u2029\x0b\x0c":
            char = "\n"
        elif char != "\n" and char.isspace():
            char = " "
        out.append(cell._replace(char=char))
    return out


def join_hyphenation(cells: Cells) -> Cells:
    pattern = re.compile(r"(?<=[A-Za-z])[-\u2010] *\n *(?=[a-z])")
    drop = {i for match in pattern.finditer(to_text(cells)) for i in range(*match.span())}
    return [cell for i, cell in enumerate(cells) if i not in drop or cell.locked]


def lock_verbatim(cells: Cells) -> Cells:
    out = list(cells)
    for match in VERBATIM.finditer(to_text(cells)):
        for i in range(*match.span()):
            out[i] = out[i]._replace(locked=True)
    return out


def _translate(table: dict[str, str]) -> Callable[[Cells], Cells]:
    def apply(cells: Cells) -> Cells:
        return [
            cell if cell.locked or cell.char not in table else cell._replace(char=table[cell.char])
            for cell in cells
        ]

    return apply


yeh = _translate({"\u064a": "\u06cc"})  # ي -> ی
kaf = _translate({"\u0643": "\u06a9"})  # ك -> ک
alef_maksura = _translate({"\u0649": "\u06cc"})  # ى -> ی
fold_digits = _translate({chr(k): chr(v) for k, v in DIGITS_TO_ASCII.items()})


def _is_arabic_letter(char: str) -> bool:
    return "\u0620" <= char <= "\u06ff" and unicodedata.category(char) in {"Lo", "Mn"}


def tatweel(cells: Cells) -> Cells:
    """Remove the stretching stroke only where it touches a letter (not used as a dash)."""
    text = to_text(cells)
    drop: set[int] = set()
    for match in re.finditer(f"{TATWEEL}+", text):
        start, end = match.span()
        before = start > 0 and _is_arabic_letter(text[start - 1])
        after = end < len(text) and _is_arabic_letter(text[end])
        if before or after:
            drop.update(range(start, end))
    return [cell for i, cell in enumerate(cells) if i not in drop or cell.locked]


def remove_diacritics(cells: Cells) -> Cells:
    return [cell for cell in cells if cell.locked or cell.char not in DIACRITICS]


def zwnj_cleanup(cells: Cells) -> Cells:
    out: Cells = []
    for i, cell in enumerate(cells):
        if cell.char == ZWNJ:
            following = cells[i + 1].char if i + 1 < len(cells) else " "
            previous = out[-1].char if out else " "
            if previous.isspace() or following.isspace() or following == ZWNJ:
                continue
        out.append(cell)
    return out


def collapse_whitespace(cells: Cells) -> Cells:
    """One space inside a line, at most one empty line between paragraphs, trimmed ends."""
    out: Cells = []
    run: Cells = []
    for cell in cells:
        if cell.char in " \n":
            run.append(cell)
            continue
        if run and out:
            breaks = sum(1 for space in run if space.char == "\n")
            out.extend(_expand(run, "\n" * min(breaks, 2) if breaks else " "))
        run = []
        out.append(cell)
    return out


def apply_transforms(text: str, spec: NormalizerSpec) -> Cells:
    cells = to_cells(text)
    steps: tuple[tuple[bool, Callable[[Cells], Cells]], ...] = (
        (spec.presentation_forms, presentation_forms),
        (spec.nfc, nfc),
        (spec.remove_invisible, remove_invisible),
        (spec.whitespace, unify_spaces),
        (spec.join_hyphenation, join_hyphenation),
        (True, lock_verbatim),
        (spec.yeh, yeh),
        (spec.kaf, kaf),
        (spec.alef_maksura, alef_maksura),
        (spec.tatweel, tatweel),
        (spec.remove_diacritics, remove_diacritics),
        (spec.fold_digits, fold_digits),
        (spec.zwnj_cleanup, zwnj_cleanup),
        (spec.whitespace, collapse_whitespace),
    )
    for enabled, step in steps:
        if enabled:
            cells = step(cells)
    return cells
