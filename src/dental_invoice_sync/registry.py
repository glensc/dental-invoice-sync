from __future__ import annotations

from importlib.metadata import entry_points
from pathlib import Path
from typing import Protocol

from .errors import InvoiceParseError
from .models import Invoice
from .parsers.phr_lumi import PhrLumiParser

PLUGIN_GROUP = "dental_invoice_sync.parsers"


def _require_parser_methods(parser: object, label: str) -> None:
    for method in ("can_parse", "parse"):
        if not callable(getattr(parser, method, None)):
            raise InvoiceParseError(f"Parser {label} has no callable .{method}")


class ParserPlugin(Protocol):
    """Contract a parser plugin must satisfy to be listed by the registry."""

    name: str

    def can_parse(self, text: str) -> bool: ...

    def parse(self, text: str, source_file: Path) -> Invoice: ...


class ParserRegistry:
    def __init__(self) -> None:
        self._parsers: dict[str, ParserPlugin] = {"phr-lumi": PhrLumiParser()}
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
            _require_parser_methods(plugin, f"plugin {entry_point.name!r}")
            self._parsers[name] = plugin

    def names(self) -> list[str]:
        return sorted(self._parsers)

    def parse(self, text: str, source_file: Path, parser_name: str = "auto") -> Invoice:
        if parser_name != "auto":
            parser = self._parsers.get(parser_name)
            if parser is None:
                raise InvoiceParseError(
                    f"Unknown parser {parser_name!r}. Available parsers: {', '.join(self.names())}"
                )
            _require_parser_methods(parser, repr(parser_name))
            return parser.parse(text, source_file)

        matches = [parser for parser in self._parsers.values() if parser.can_parse(text)]
        if not matches:
            raise InvoiceParseError(
                "No parser recognized this invoice. Available parsers: "
                + ", ".join(self.names())
                + ". Add a plugin for this clinic/invoice layout."
            )
        if len(matches) > 1:
            names = ", ".join(parser.name for parser in matches)
            raise InvoiceParseError(
                f"More than one parser matched ({names}); choose one explicitly."
            )
        return matches[0].parse(text, source_file)
