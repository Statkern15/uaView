"""ASCII-only rendering for terminals that can't display Unicode box/block characters.

Enable with the ``--ascii`` command-line flag or by setting ``UAVIEW_ASCII=1``.
This swaps panel borders, buttons, the connection dropdown, tree icons/guides,
scrollbars and the header icon for plain ASCII equivalents (see ascii.tcss for the CSS part).
"""

import os
from pathlib import Path

from textual.scrollbar import ScrollBar, ScrollBarRender

ENV_VAR = "UAVIEW_ASCII"
CSS_PATH = Path(__file__).parent / "ascii.tcss"

HEADER_ICON = "*"
TREE_ICON_NODE = "+ "
TREE_ICON_NODE_EXPANDED = "- "
# Tree guide lines: (space, vertical, last-branch, branch); same set for all guide styles
_TREE_GUIDES = ("  ", "| ", "`-", "|-")
TREE_LINES = {"default": _TREE_GUIDES, "bold": _TREE_GUIDES, "double": _TREE_GUIDES}
SELECT_DOWN_ARROW = "v"
SELECT_UP_ARROW = "^"


def enabled_from_env() -> bool:
    """Return True if UAVIEW_ASCII is set to a truthy value (1, true, yes, on)."""
    return os.environ.get(ENV_VAR, "").strip().lower() in {"1", "true", "yes", "on"}


class AsciiScrollBarRender(ScrollBarRender):
    """Scrollbar renderer that draws the thumb with background colour only (no partial block glyphs)."""

    VERTICAL_BARS = [" "] * 8
    HORIZONTAL_BARS = [" "] * 8


def apply_global() -> None:
    """Apply app-wide ASCII overrides that can't be expressed in CSS."""
    ScrollBar.renderer = AsciiScrollBarRender
