from textual.app import ComposeResult
from textual.containers import Container
from textual.screen import Screen
from textual.widgets import Button, Footer, Pretty

from uaView.utils import mask_sensitive


class SettingsScreen(Screen):
    """Modal screen to display the connection settings in a styled modal."""

    BINDINGS = [("escape", "dismiss", "Close"), ("q", "dismiss", "Close")]

    def __init__(self, config: dict, connection_name: str):
        super().__init__(id="settings_screen")
        self.config = config
        self.connection_name = connection_name

    def compose(self) -> ComposeResult:
        # Mask sensitive fields before rendering
        masked = mask_sensitive(self.config)

        with Container():
            yield Pretty(masked)
            # Close button in the modal footer
            yield Container(Button("Close", id="settings_close", classes="close-button"), classes="button-container")
        yield Footer()

    def action_dismiss(self) -> None:
        """Close the settings screen and return to main app."""
        self.app.pop_screen()

    async def on_button_pressed(self, event) -> None:
        """Handle the Close button in the modal."""
        if getattr(event, "button", None) is not None and event.button.id == "settings_close":
            self.action_dismiss()
