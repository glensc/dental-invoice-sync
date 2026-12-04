from __future__ import annotations

import typer

app = typer.Typer(
    name="dental-invoice-sync",
    help="Import dental invoice PDF line items into a Google Sheet.",
    no_args_is_help=True,
)


@app.callback()
def _root() -> None:
    """Import dental invoice PDF line items into a Google Sheet."""


def main() -> None:
    app()


if __name__ == "__main__":
    main()
