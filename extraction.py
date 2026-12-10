import os
import uuid
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from openai import OpenAI
from openpyxl import load_workbook
from pydantic import BaseModel, Field
from pypdf import PdfReader

MatchMethod = Literal["ridgeline_part_number", "cross_reference", "description", "llm"]


class RFQLine(BaseModel):
    line: int = Field(ge=1)
    as_written: str = Field(min_length=1)
    quantity: int | float | None = None
    unit: str | None = None
    ridgeline_part_number: str | None = None
    match_method: MatchMethod | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    needs_review: bool = False
    flags: list[str] = Field(default_factory=list)
    note: str | None = None


class RFQExtraction(BaseModel):
    rfq_id: str
    customer_id: str | None = None
    lines: list[RFQLine] = Field(default_factory=list)

    @classmethod
    def stub(
        cls,
        rfq_id: str,
        reason: str,
        customer_id: str | None = None,
        as_written: str = "entire RFQ",
    ) -> "RFQExtraction":
        return cls(
            rfq_id=rfq_id,
            customer_id=customer_id,
            lines=[
                RFQLine(
                    line=1,
                    as_written=as_written,
                    needs_review=True,
                    flags=["stub"],
                    note=reason,
                )
            ],
        )


def read_txt(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8")


def read_pdf(path: str | Path) -> str:
    reader = PdfReader(str(path))
    return "\n".join(page.extract_text() for page in reader.pages)


def read_xlsx(path: str | Path) -> str:
    workbook = load_workbook(str(path), read_only=True, data_only=True)
    lines = []
    for sheet in workbook.worksheets:
        for row in sheet.iter_rows(values_only=True):
            cells = ["" if value is None else str(value) for value in row]
            if any(cells):
                lines.append("\t".join(cells).rstrip("\t"))
    workbook.close()
    return "\n".join(lines)


OPENCODE_BASE_URL = "https://opencode.ai/inference/go/openai/v1"
DEFAULT_MODEL = "claude-haiku-5-5"
CUSTOMERS_CSV = Path(__file__).resolve().parent / "ridgeline-quote-desk-data-pack" / "customers.csv"

SYSTEM_PROMPT = """Extract the line items from a request-for-quotation (RFQ) and return them as JSON matching the provided schema.

Rules:
- One output line per requested item, numbered 1, 2, 3... in the order they appear in the document.
- as_written: the item text as it appears in the document, condensed to the relevant line.
- quantity and unit: only when the document states them, otherwise null.
- ridgeline_part_number and match_method: always null. Never fill them and never invent part numbers; part matching happens in a separate later step.
- needs_review: true whenever a line is vague, ambiguous, or refers to something not in the document (e.g. "same as last order", "a few boxes"); add a short snake_case flag describing the problem and put the reason in note.
- Ignore greetings, signatures, contact details and shipping instructions; they are not line items.
- rfq_id: exactly the id given in the user message. customer_id: identify the Ridgeline customer this RFQ comes from by matching the sender's company name, contact name or email domain against the known customers list given after these rules, and use their customer_id; null when no known customer matches."""


def extract_rfq(rfq_id: str, text: str, model: str = DEFAULT_MODEL) -> RFQExtraction:
    load_dotenv(Path(__file__).resolve().parent / ".env")
    api_key = os.environ.get("OPENCODE_API_KEY")
    if not api_key:
        raise RuntimeError("OPENCODE_API_KEY is not set (add it to .env)")
    client = OpenAI(
        api_key=api_key,
        base_url=OPENCODE_BASE_URL,
        default_headers={
            "User-Agent": "ridgeline-quote-desk/0.1",
            "x-opencode-session": uuid.uuid4().hex,
        },
    )
    completion = client.chat.completions.parse(
        model=model,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT
                + "\n\nKnown customers (customer_id,name,region,pricing_tier):\n"
                + CUSTOMERS_CSV.read_text(encoding="utf-8"),
            },
            {"role": "user", "content": f"RFQ ID: {rfq_id}\n\n{text}"},
        ],
        response_format=RFQExtraction,
    )
    parsed = completion.choices[0].message.parsed
    if parsed is None:
        raise RuntimeError(f"LLM returned no structured output: {completion.choices[0].message.refusal}")
    return parsed

RFQS_DIR = Path(__file__).resolve().parent / "ridgeline-quote-desk-data-pack" / "rfqs"

READERS = {
    ".txt": read_txt,
    ".pdf": read_pdf,
    ".xlsx": read_xlsx,
}


def read_rfq(path: str | Path) -> str | None:
    reader = READERS.get(Path(path).suffix.lower())
    return reader(path) if reader else None


def main() -> dict[Path, str | None]:
    return {path: read_rfq(path) for path in sorted(p for p in RFQS_DIR.iterdir() if p.is_file())}


if __name__ == "__main__":
    for rfq_path, text in main().items():
        print(f"===== {rfq_path.name} =====")
        if text is None:
            result = RFQExtraction.stub(
                rfq_path.stem,
                reason="no text extractor available for this file type",
            )
        else:
            result = extract_rfq(rfq_path.stem, text)
        print(result.model_dump_json(indent=2))
        print()
