from anvil import *

from ._anvil_designer import ClientEditTemplate


class ClientEdit(ClientEditTemplate):
    """Rename a client workspace. Closes with {name, headline} or None."""

    def __init__(self, client=None, **properties):
        super().__init__(**properties)
        self.name_box.text = (client or {}).get("name") or ""
        self.role_box.text = (client or {}).get("headline") or ""

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        self.raise_event("x-close-alert", value={"name": self.name_box.text or "", "headline": self.role_box.text or ""})

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)
