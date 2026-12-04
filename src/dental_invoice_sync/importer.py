from pathlib import Path

from pydantic import ValidationError

from .errors import InvoiceParseError
from .pdf import extract_pdf_text
from .registry import ParserRegistry


def parse_pdf(path: Path, parser_name: str = "auto"):
    text = extract_pdf_text(path)
    try:
        return ParserRegistry().parse(text, path, parser_name)
    except ValidationError as exc:
        raise InvoiceParseError(f"Invalid invoice data: {exc}") from exc
