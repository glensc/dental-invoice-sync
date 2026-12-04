class DentalInvoiceError(Exception):
    """Base exception for expected application errors."""


class InvoiceParseError(DentalInvoiceError):
    """Raised when a parser plugin is invalid or cannot read an invoice."""
