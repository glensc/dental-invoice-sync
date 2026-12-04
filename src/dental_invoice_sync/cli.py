from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from . import __version__
from .errors import DentalInvoiceError
from .importer import parse_pdf
from .models import Invoice
from .registry import ParserRegistry

app = typer.Typer(
    name="dental-invoice-sync",
    help="Import dental invoice PDF line items into a Google Sheet.",
    no_args_is_help=True,
)
console = Console()


@app.callback()
def _root() -> None:
    """Import dental invoice PDF line items into a Google Sheet."""


@app.command()
def version() -> None:
    """Show installed version."""
    console.print(__version__)


@app.command()
def parsers() -> None:
    """List built-in and installed parser plugins."""
    for name in ParserRegistry().names():
        console.print(name)


def _print_invoice(invoice: Invoice) -> None:
    table = Table(title=f"Invoice {invoice.invoice_number} - {invoice.source_file.name}")
    table.add_column("Tooth")
    table.add_column("Code")
    table.add_column("Description")
    table.add_column("Unit price", justify="right")
    table.add_column("Quantity", justify="right")
    table.add_column("Price / total", justify="right")
    for line in invoice.treatments:
        table.add_row(
            line.tooth,
            line.code,
            line.description,
            f"{line.unit_price:.2f}" if line.unit_price is not None else "-",
            str(line.quantity),
            f"{line.line_total:.2f} {invoice.currency}",
        )
    console.print(table)
    console.print(
        f"Provider: {invoice.provider_name}, {invoice.provider_address} | "
        f"Visit: {invoice.visit_date.isoformat()} | Dentist: {invoice.dentist or '-'}"
    )
    if invoice.total is not None:
        console.print(f"Invoice total: {invoice.total:.2f} {invoice.currency}")
    for warning in invoice.warnings:
        console.print(f"[yellow]Warning:[/yellow] {warning}")


@app.command("preview")
def preview_pdf(
    pdf: Annotated[Path, typer.Argument(exists=True, dir_okay=False, readable=True)],
    parser: Annotated[str, typer.Option(help="Parser name, or 'auto'.")] = "auto",
) -> None:
    """Parse one PDF and show the extracted treatment rows; does not touch Google Sheets."""
    try:
        _print_invoice(parse_pdf(pdf, parser))
    except DentalInvoiceError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(1) from exc


def main() -> None:
    app()


if __name__ == "__main__":
    main()
