from anvil import *

from ._anvil_designer import TakeOutTemplate


class TakeOut(TakeOutTemplate):
    """Something that may point to a client. item = {text, why}. Click -> the panel's x-out event with the text."""

    def __init__(self, **properties):
        super().__init__(**properties)
        b = self.dom_nodes["btn"]
        b.textContent = self.item["text"]
        b.setAttribute("title", self.item.get("why") or "")
        b.setAttribute("aria-label", "Take out %s. %s" % (self.item["text"], self.item.get("why") or ""))

    def out_click(self, event):
        self.parent.raise_event("x-out", text=self.item["text"])
