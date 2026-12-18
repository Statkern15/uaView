from textual.widgets import Select, Static

from uaView import ascii_mode


class ConnectionSelect(Select):
    CSS_PATH = "style.tcss"

    def __init__(self, settings: dict, **kwargs):
        super().__init__(
            options=[],  # start with no options; populate on_mount
            prompt="Select Connection",
            id="connection_select",
            **kwargs,
        )
        self.settings = settings

    def on_select_changed(self, event: Select.Changed) -> None:
        """Log selection changes."""
        self.log(f"Selected connection: {event.value}")

    def on_mount(self) -> None:
        """Load settings and populate the select with top-level keys."""
        keys = list(self.settings.keys())
        # Build (label, value) tuples from keys
        new_options = [(k, k) for k in keys]
        self.set_options(new_options)

        # Ensure the select is not focused so it starts closed
        if hasattr(self, "blur"):
            self.blur()

        # The dropdown arrows are hard-coded Unicode glyphs in Textual's Select
        if getattr(self.app, "ascii_mode", False):
            for selector, glyph in (
                (".down-arrow", ascii_mode.SELECT_DOWN_ARROW),
                (".up-arrow", ascii_mode.SELECT_UP_ARROW),
            ):
                for arrow in self.query(selector).results(Static):
                    arrow.update(glyph)
