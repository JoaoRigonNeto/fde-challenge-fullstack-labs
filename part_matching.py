import re
from csv import DictReader
from pathlib import Path

from extraction import RFQExtraction, RFQLine

DATA_PACK_DIR = Path(__file__).resolve().parent / "ridgeline-quote-desk-data-pack"
FUZZY_THRESHOLD = 0.8

_RL_NUMBER = re.compile(r"\bRL\d{6}\b")


def load_products() -> dict[str, dict[str, str]]:
    with open(DATA_PACK_DIR / "products.csv", newline="", encoding="utf-8") as file:
        return {row["part_number"]: row for row in DictReader(file)}


def load_cross_reference() -> dict[str, str]:
    with open(DATA_PACK_DIR / "cross_reference.csv", newline="", encoding="utf-8") as file:
        return {row["competitor_part_number"]: row["ridgeline_part_number"] for row in DictReader(file)}


def _tokens(text: str) -> set[str]:
    tokens = set()
    for chunk in re.findall(r"[a-z0-9/]+", text.lower()):
        tokens.add(chunk)
        if len(chunk) > 3 and chunk.endswith("es"):
            tokens.add(chunk[:-2])
        if len(chunk) > 3 and chunk.endswith("s"):
            tokens.add(chunk[:-1])
    return tokens


def fuzzy_score(as_written: str, description: str) -> float:
    probe = _tokens(as_written)
    if not probe:
        return 0.0
    return 100 * len(probe & _tokens(description)) / len(probe)


def _matched(line: RFQLine, part_number: str, method: str, confidence: float) -> RFQLine:
    return line.model_copy(
        update={
            "ridgeline_part_number": part_number,
            "match_method": method,
            "confidence": confidence,
        }
    )


def match_line(line: RFQLine, products: dict[str, dict[str, str]], cross_reference: dict[str, str]) -> RFQLine:
    text = line.as_written
    for part_number in _RL_NUMBER.findall(text):
        if part_number in products:
            return _matched(line, part_number, "ridgeline_part_number", 1.0)
    for competitor_number, ridgeline_number in cross_reference.items():
        pattern = rf"(?<![A-Za-z0-9-]){re.escape(competitor_number)}(?![A-Za-z0-9-])"
        if re.search(pattern, text):
            return _matched(line, ridgeline_number, "cross_reference", 1.0)
    best_number, best_score = None, 0.0
    for part_number, row in products.items():
        score = fuzzy_score(text, row["description"])
        if score > best_score:
            best_number, best_score = part_number, score
    if best_number is not None and best_score / 100 >= FUZZY_THRESHOLD:
        return _matched(line, best_number, "description", best_score / 100)
    return line


def match_rfq(rfq: RFQExtraction) -> RFQExtraction:
    products = load_products()
    cross_reference = load_cross_reference()
    lines = [match_line(line, products, cross_reference) for line in rfq.lines]
    return rfq.model_copy(update={"lines": lines})
