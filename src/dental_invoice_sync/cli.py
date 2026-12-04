from __future__ import annotations

import typer
from rich.console import Console

from . import __version__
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


def main() -> None:
    app()


if __name__ == "__main__":
    main()
