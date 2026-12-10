import json
from pathlib import Path

from part_matching import FUZZY_THRESHOLD

REPO_DIR = Path(__file__).resolve().parent
ANSWER_KEY_DIR = REPO_DIR / "ridgeline-quote-desk-data-pack" / "answer_key"
OUTPUTS_DIR = REPO_DIR / "outputs"
RESULTS_PATH = REPO_DIR / "evaluation" / "results.json"

EVALUATED_RFQS = ("rfq_01_email", "rfq_02_clearwater", "rfq_03_tricounty")


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def evaluate() -> dict:
    answer_lines = 0
    extraction_correct = 0
    quantity_correct = 0
    claimed = 0
    claimed_correct = 0
    expected_matches = 0
    recalled = 0
    for rfq_id in EVALUATED_RFQS:
        answer = _load_json(ANSWER_KEY_DIR / f"{rfq_id}.json")
        output = _load_json(OUTPUTS_DIR / f"{rfq_id}.json")
        output_lines = {line["line"]: line for line in output["lines"]}
        for expected in answer["lines"]:
            answer_lines += 1
            produced = output_lines.get(expected["line"])
            if produced is None:
                continue
            if produced.get("quantity") == expected.get("quantity"):
                quantity_correct += 1
                if (produced.get("unit") or "").casefold() == (expected.get("unit") or "").casefold():
                    extraction_correct += 1
            part = produced.get("ridgeline_part_number")
            expected_part = expected.get("expected_part_number")
            if part is not None:
                claimed += 1
                if part == expected_part:
                    claimed_correct += 1
            if expected_part is not None:
                expected_matches += 1
                if part == expected_part:
                    recalled += 1

    def _ratio(numerator: int, denominator: int) -> float:
        return round(numerator / denominator, 3) if denominator else 0.0

    return {
        "threshold": FUZZY_THRESHOLD,
        "extraction_accuracy": _ratio(extraction_correct, answer_lines),
        "match_precision": _ratio(claimed_correct, claimed),
        "match_recall": _ratio(recalled, expected_matches),
        "additional_metrics": {
            "evaluated_rfqs": list(EVALUATED_RFQS),
            "answer_lines": answer_lines,
            "quantity_accuracy": _ratio(quantity_correct, answer_lines),
            "claimed_matches": claimed,
        },
    }


def main() -> dict:
    results = evaluate()
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    return results


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
