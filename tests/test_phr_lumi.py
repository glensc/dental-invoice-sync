from datetime import date
from decimal import Decimal
from pathlib import Path

from dental_invoice_sync.parsers.phr_lumi import PhrLumiParser

FIXTURE = Path(__file__).parent / "fixtures" / "phr_lumi_sample.txt"


def test_parse_phr_lumi_invoice():
    parser = PhrLumiParser()
    invoice = parser.parse(FIXTURE.read_text(encoding="utf-8"), Path("invoice.pdf"))

    assert invoice.invoice_number == "61098"
    assert invoice.invoice_date == date(2026, 11, 24)
    assert invoice.visit_date == date(2026, 11, 24)
    assert invoice.provider_name == "PHR OÜ"
    assert invoice.provider_address == "Narva mnt 1"
    assert invoice.dentist == "Dr Example (D00000)"
    assert invoice.issuer == "Example Clerk"
    assert invoice.total == Decimal("165.00")
    assert len(invoice.treatments) == 3

    first = invoice.treatments[0]
    assert first.tooth == "11,21,24"
    assert first.code == "P017"
    assert first.description == "Poleerimine"
    assert first.unit_price == Decimal("13.00")
    assert first.quantity == Decimal("2")
    assert first.line_total == Decimal("26.00")
    assert invoice.warnings == []


def test_parser_does_not_claim_other_clinic_invoice():
    assert not PhrLumiParser().can_parse("TASULISE TEENUSE ARVE NR. 1\nOther Clinic OÜ")
