from anvil import *

from ._anvil_designer import OpenLineTemplate


class OpenLine(OpenLineTemplate):
    """A line of the old post that could open the new one. item = {text}. Click -> x-line with the text."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.dom_nodes["btn"].textContent = self.item["text"]

    def line_click(self, event):
        self.parent.raise_event("x-line", text=self.item["text"])
