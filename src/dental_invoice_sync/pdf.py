from pathlib import Path

import pdfplumber

from .errors import InvoiceParseError


def extract_pdf_text(path: Path) -> str:
    """Extract selectable text from every page, retaining one row per text line."""
    if not path.is_file():
        raise InvoiceParseError(f"PDF does not exist: {path}")

    try:
        with pdfplumber.open(path) as pdf:
            text = "\n".join(page.extract_text(layout=False) or "" for page in pdf.pages)
    except Exception as exc:  # pdfminer has several low-level exception types
        raise InvoiceParseError(f"Could not read PDF {path.name}: {exc}") from exc

    text = text.strip()
    if not text:
        raise InvoiceParseError(
            f"{path.name} contains no selectable text. It may be a scanned PDF; "
            "OCR support is not enabled in this starter project."
        )
    return text
