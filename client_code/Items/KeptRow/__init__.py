from anvil import *

from ._anvil_designer import KeptRowTemplate


class KeptRow(KeptRowTemplate):
    """A line kept on purpose. item = {line, host (Dialogs/LineCheck)}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.dom_nodes["line"].textContent = self.item["line"]

    @handle("again_button", "click")
    def again_button_click(self, **event_args):
        self.item["host"].unkeep(self.item["line"])
