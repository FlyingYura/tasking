
import re

from parsers.doc_io import cleanup_temp, open_word_document
from parsers.students_parser import INSTITUTION_KEYWORDS, NAME_DASH, normalize_name_dashes

STOP = (
    "список викладач",
    "педагогічн",
    "наказ",
    "директор",
    "заступник",
    "навч. рік",
    "н.р.",
)


_ROLE_HINTS = (
    "викладач", "педагог", "вчител", "методист", "куратор", "майстер",
    "завідувач", "директор", "сумісн", "ставка", "годин", "посада",
)
_NAME_WORD = re.compile(r"^[А-ЯІЇЄҐа-яіїєґ'’\-]+$")


def _looks_like_full_name_relaxed(text):
    text = normalize_name_dashes(text)
    text = re.sub(r"\s+", " ", text.strip())
    text = re.sub(r"\.$", "", text)
    words = text.split()
    if len(words) < 2 or len(words) > 3:
        return False
    if not all(_NAME_WORD.match(word) for word in words):
        return False
    if any(len(word) < 2 for word in words):
        return False
    return True


def _capitalize_token(token):
    chunks = token.replace("’", "'").split("-")
    fixed = []
    for chunk in chunks:
        if not chunk:
            continue
        fixed.append(chunk[0].upper() + chunk[1:].lower())
    return "-".join(fixed)


def _normalize_name(text):
    if not text:
        return text
    text = normalize_name_dashes(text)
    text = re.sub(r"\.$", "", text.strip())
    return " ".join(_capitalize_token(word) for word in text.split())


def _join_double_name(candidate):
    """Не відрізає другу половину імені, якщо дефіс у документі з пробілами.

    «Марта - Марія Андріївна» лишається ім'ям, а «Анна - викладач» —
    як і раніше обрізається до ПІБ перед посадою.
    """
    for dash in re.finditer(rf"\s*{NAME_DASH}\s*", candidate):
        suffix = candidate[dash.end():].strip()
        if suffix.lower().startswith(_ROLE_HINTS) or (
            dash.group().startswith(" ") and len(suffix.split()) > 2
            and not re.search(NAME_DASH, suffix)
        ):
            candidate = candidate[:dash.start()].strip()
            break
    return normalize_name_dashes(candidate)


def parse_teachers_list(file_path):
    doc, temp_path = open_word_document(file_path)
    try:
        names = []
        seen = set()

        def consider(text):
            text = re.sub(r"\s+", " ", (text or "").strip())
            if not text:
                return
            candidate = _join_double_name(re.sub(r"^\d+[.)\s]+", "", text).strip())
            lower = candidate.lower()
            if any(s in lower for s in STOP):
                return
            if any(kw in lower for kw in INSTITUTION_KEYWORDS):
                return

            if not _looks_like_full_name_relaxed(candidate):
                return


            normalized = _normalize_name(candidate)
            key = normalized.lower()
            if key in seen:
                return
            seen.add(key)

            names.append({"full_name": normalized})

        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    consider(cell.text)
        for p in doc.paragraphs:
            consider(p.text)
        return names
    finally:
        cleanup_temp(temp_path)
