from anvil import *

from ._anvil_designer import AskBoxTemplate
from ... import state


class AskBox(AskBoxTemplate):
    """One question that draws out the person's own words. item = {ask, text, i, host}; host.answered(i, text) on every change."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.dom_nodes["ask"].textContent = self.item["ask"]
        self.box.text = self.item["text"]
        state.set_control_attr(self.box, "rows", 2)
        state.set_control_attr(self.box, "maxlength", 900)

    @handle("box", "change")
    def box_change(self, **event_args):
        self.item["text"] = self.box.text or ""
        self.item["host"].answered(self.item["i"], self.item["text"])
