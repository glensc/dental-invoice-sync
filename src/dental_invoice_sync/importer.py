from pathlib import Path

from .pdf import extract_pdf_text
from .registry import ParserRegistry


def parse_pdf(path: Path, parser_name: str = "auto"):
    text = extract_pdf_text(path)
    return ParserRegistry().parse(text, path, parser_name)
