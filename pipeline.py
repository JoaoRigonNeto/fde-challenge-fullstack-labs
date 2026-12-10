import time
from pathlib import Path

from extraction import (
    CUSTOMERS_CSV,
    RFQExtraction,
    SYSTEM_PROMPT,
    extract_rfq,
    main as read_rfq_texts,
)
from part_matching import match_rfq

OUTPUTS_DIR = Path(__file__).resolve().parent / "outputs"


def run_pipeline() -> list[RFQExtraction]:
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    customers = CUSTOMERS_CSV.read_text(encoding="utf-8")
    responses = []
    started = time.perf_counter()
    total_input_tokens = 0
    total_output_tokens = 0
    for rfq_path, text in read_rfq_texts().items():
        rfq_started = time.perf_counter()
        if text is None:
            rfq = RFQExtraction.stub(
                rfq_path.stem,
                reason="no text extractor available for this file type",
            )
            input_tokens = output_tokens = 0
        else:
            rfq = extract_rfq(rfq_path.stem, text)
            input_tokens = (len(SYSTEM_PROMPT) + len(customers) + len(rfq_path.stem) + len(text)) // 4
            output_tokens = len(rfq.model_dump_json()) // 4
        matched = match_rfq(rfq)
        (OUTPUTS_DIR / f"{rfq_path.stem}.json").write_text(
            matched.model_dump_json(indent=2) + "\n", encoding="utf-8"
        )
        responses.append(matched)
        total_input_tokens += input_tokens
        total_output_tokens += output_tokens
        elapsed = time.perf_counter() - rfq_started
        suffix = " (stub)" if text is None else ""
        print(f"{rfq_path.stem}: {elapsed:.1f}s{suffix}, ~{input_tokens} in / ~{output_tokens} out tokens")
    elapsed = time.perf_counter() - started
    print(f"total: {elapsed:.1f}s, ~{total_input_tokens} in / ~{total_output_tokens} out tokens")
    return responses


if __name__ == "__main__":
    for response in run_pipeline():
        print(response.model_dump_json(indent=2))
        print()
