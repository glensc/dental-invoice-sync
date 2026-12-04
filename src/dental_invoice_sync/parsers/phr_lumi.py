from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from ..errors import InvoiceParseError
from ..models import Invoice, TreatmentLine

_DATE = r"\d{2}\.\d{2}\.\d{4}"
_AMOUNT = r"\d+(?: \d{3})*(?:[.,]\d{2})"
_TOOTH = r"(?:\d{1,2}(?:\s*,\s*\d{1,2})*|--|—)"
_CODE = r"[A-Z]?\d{3,6}"
_TREATMENT_RE = re.compile(
    rf"^\s*(?P<tooth>{_TOOTH})\s+(?P<code>{_CODE})\s+"
    rf"(?P<description>.+?)\s+(?P<unit_price>{_AMOUNT})\s+"
    rf"(?P<quantity>\d+(?:[.,]\d+)?)\s+(?P<line_total>{_AMOUNT})\s*$"
)


class PhrLumiParser:
    name = "phr-lumi"

    def can_parse(self, text: str) -> bool:
        upper = text.upper()
        return "PHR OÜ" in upper and "TASULISE TEENUSE ARVE" in upper

    def parse(self, text: str, source_file: Path) -> Invoice:
        if not self.can_parse(text):
            raise InvoiceParseError("This does not look like a PHR/Lumi invoice.")

        invoice_number = _capture(
            text,
            r"TASULISE\s+TEENUSE\s+ARVE\s+NR\.?\s*([A-Z0-9-]+)",
            "invoice number",
        )
        invoice_date = _parse_date(
            _capture(text, rf"Arve\s+kuupäev\s*:\s*({_DATE})", "invoice date")
        )

        visit_match = re.search(rf"Visiidid\s*:\s*({_DATE})", text, re.IGNORECASE)
        warnings: list[str] = []
        if visit_match:
            visit_date = _parse_date(visit_match.group(1))
        else:
            visit_date = invoice_date
            warnings.append("No 'Visiidid' date found; used invoice date for the Kuupäev column.")

        provider_name, provider_address = _provider(text)
        dentist = _capture(text, r"Raviarst\s*:\s*([^\r\n]+)", "dentist", required=False)
        issuer = _capture(
            text,
            r"Arve\s+väljastas(?:\s*\([^)]*\))?\s*:\s*([^\r\n]+)",
            "issuer",
            required=False,
        )

        total_match = re.search(
            rf"\bSumma\s*:\s*({_AMOUNT})\s*([A-Z]{3})?", text, re.IGNORECASE
        )
        invoice_total = _decimal(total_match.group(1)) if total_match else None
        currency = total_match.group(2).upper() if total_match and total_match.group(2) else "EUR"

        treatments: list[TreatmentLine] = []
        for line in text.splitlines():
            match = _TREATMENT_RE.match(line)
            if not match:
                continue
            values = match.groupdict()
            unit_price = _decimal(values["unit_price"])
            quantity = _decimal(values["quantity"])
            line_total = _decimal(values["line_total"])
            treatments.append(
                TreatmentLine(
                    tooth=re.sub(r"\s+", "", values["tooth"]),
                    code=values["code"].strip(),
                    description=values["description"].strip(),
                    unit_price=unit_price,
                    quantity=quantity,
                    line_total=line_total,
                )
            )

        if not treatments:
            raise InvoiceParseError(
                "Recognized PHR/Lumi invoice, but no treatment rows matched. "
                "The invoice table layout may have changed; add/update a parser and keep this PDF for a test."
            )

        if invoice_total is not None:
            calculated = sum((line.line_total for line in treatments), Decimal("0.00"))
            if abs(calculated - invoice_total) > Decimal("0.02"):
                warnings.append(
                    f"Treatment line totals add up to {calculated}, but invoice total is {invoice_total}."
                )

        return Invoice(
            invoice_number=invoice_number,
            invoice_date=invoice_date,
            visit_date=visit_date,
            provider_name=provider_name,
            provider_address=provider_address,
            dentist=dentist.strip(),
            issuer=issuer.strip(),
            total=invoice_total,
            currency=currency,
            treatments=treatments,
            source_file=source_file,
            parser=self.name,
            warnings=warnings,
        )


def _capture(text: str, pattern: str, label: str, required: bool = True) -> str:
    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    if not match:
        if required:
            raise InvoiceParseError(f"Could not find {label} in the PHR/Lumi invoice.")
        return ""
    return match.group(1).strip()


def _parse_date(value: str):
    try:
        return datetime.strptime(value, "%d.%m.%Y").date()
    except ValueError as exc:
        raise InvoiceParseError(f"Invalid invoice date: {value}") from exc


def _decimal(value: str) -> Decimal:
    try:
        return Decimal(value.replace(" ", "").replace(",", "."))
    except InvalidOperation as exc:
        raise InvoiceParseError(f"Invalid number in invoice: {value}") from exc


def _provider(text: str) -> tuple[str, str]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for index, line in enumerate(lines):
        provider_match = re.match(r"^(PHR\s+OÜ)(?:\s+.*)?$", line, re.IGNORECASE)
        if provider_match:
            address = ""
            if index + 1 < len(lines):
                candidate = lines[index + 1]
                # The first line below the provider is the street address on this layout.
                if re.search(r"\b(?:mnt|tn|tee|väljak|põik|tänav)\b|\bt\.(?=\s|$)", candidate, re.IGNORECASE):
                    # Text extraction joins the left provider column and right customer
                    # column on the same line (e.g. "Narva mnt. 1 nimi: ...").
                    candidate = re.split(
                        r"\s+(?:nimi|isikukood|aadress|telefon|tingimused)\s*:",
                        candidate,
                        maxsplit=1,
                        flags=re.IGNORECASE,
                    )[0]
                    address = candidate.replace("mnt.", "mnt").strip()
            return provider_match.group(1), address
    raise InvoiceParseError("Could not find provider name (PHR OÜ).")
