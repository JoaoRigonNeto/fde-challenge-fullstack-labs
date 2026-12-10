# Ridgeline Quote Desk

Turns incoming RFQs (email text, PDF, Excel, photo) into structured quote-request JSON with matched Ridgeline part numbers.

## Repository

https://github.com/JoaoRigonNeto/fde-challenge-fullstack-labs

## How to Run

Requires Python 3.12+, [uv](https://docs.astral.sh/uv/), and an OpenCode API key.

```bash
cp .env.example .env       # then set OPENCODE_API_KEY=...
uv sync
uv run python pipeline.py     # extract + match all RFQs, writes outputs/*.json
uv run python evaluation.py  # scores outputs/ vs answer keys, writes evaluation/results.json
```

## Approach

- **Extraction** (`extraction.py`): format readers (`read_txt`, `read_pdf`, `read_xlsx`) feed `extract_rfq`, a structured-output LLM call (Claude Haiku via OpenCode) parsed into the `RFQExtraction` pydantic model. Lines are numbered in order of appearance, unknown values are `null`, vague or unverifiable lines get `needs_review` plus flags, and image-only RFQs become single-line stubs.
- **Matching** (`part_matching.py`): three ordered stages per line — exact Ridgeline part number, competitor cross-reference, then a token-overlap fuzzy match against product descriptions. Exact and cross-reference matches carry confidence 1.0; fuzzy confidence is the score/100, accepted above `FUZZY_THRESHOLD`.
- **Pipeline** (`pipeline.py`): runs every RFQ through extraction and matching, writes `outputs/<rfq_id>.json`, and prints per-RFQ timing with token estimates.

## Evaluation

`evaluation.py` compares `outputs/` against the answer keys for `rfq_01` to `rfq_03` (the only RFQs with keys) and writes `evaluation/results.json`:

- `threshold` — the fuzzy matching threshold used by `part_matching.py`
- `extraction_accuracy` — answer-key lines with matching quantity and unit
- `match_precision` — correct parts among the matches the pipeline claims
- `match_recall` — expected parts the pipeline matched correctly

## Production

In production the same flow runs as a service: RFQs arrive by email or portal, extraction and matching run as workers, and every line flagged `needs_review` waits in a human review queue before quoting.

```mermaid
flowchart LR
    A[RFQ intake] --> B[Format reader]
    B --> C[LLM extraction]
    C --> D[Part matching]
    D --> E{needs_review?}
    E -->|yes| F[Human review queue]
    E -->|no| G[Quoting / ERP]
    F --> G
    G --> H[(outputs + audit log)]
```
