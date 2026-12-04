from __future__ import annotations

from importlib.metadata import entry_points
from pathlib import Path
from typing import Protocol

from .errors import InvoiceParseError
from .models import Invoice

PLUGIN_GROUP = "dental_invoice_sync.parsers"


class ParserPlugin(Protocol):
    """Contract a parser plugin must satisfy to be listed by the registry."""

    name: str

    def can_parse(self, text: str) -> bool: ...

    def parse(self, text: str, source_file: Path) -> Invoice: ...


class ParserRegistry:
    def __init__(self) -> None:
        self._parsers: dict[str, ParserPlugin] = {}
        self._load_entry_points()

    def _load_entry_points(self) -> None:
        discovered = entry_points()
        plugins = (
            discovered.select(group=PLUGIN_GROUP)
            if hasattr(discovered, "select")
            else discovered.get(PLUGIN_GROUP, [])
        )
        for entry_point in plugins:
            try:
                factory = entry_point.load()
            except Exception as exc:
                raise InvoiceParseError(
                    f"Could not load parser plugin {entry_point.name!r}: {exc}"
                ) from exc
            if not callable(factory):
                raise InvoiceParseError(f"Parser plugin {entry_point.name!r} is not callable")
            try:
                plugin = factory()
            except Exception as exc:
                raise InvoiceParseError(
                    f"Could not instantiate parser plugin {entry_point.name!r}: {exc}"
                ) from exc
            name = getattr(plugin, "name", None)
            if not isinstance(name, str) or not name:
                raise InvoiceParseError(f"Parser plugin {entry_point.name!r} has no valid .name")
            self._parsers[name] = plugin

    def names(self) -> list[str]:
        return sorted(self._parsers)
