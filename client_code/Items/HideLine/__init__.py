from anvil import *

from ._anvil_designer import HideLineTemplate


class HideLine(HideLineTemplate):
    """A line that can be left out of the public page. item = {i, text, side, off, host (Dialogs/ShareRewrite)}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self._draw(self.item["off"])

    def _draw(self, off):
        b = self.dom_nodes["btn"]
        b.textContent = self.item["text"]
        b.setAttribute("aria-pressed", "true" if off else "false")
        b.setAttribute("title", "Left out. Press to put it back." if off else "Press to leave it out")

    def flip_click(self, event):
        self._draw(self.item["host"].toggle(self.item["side"], self.item["i"]))
