from anvil import *

from ._anvil_designer import AskRowTemplate
from ... import hl


class AskRow(AskRowTemplate):
    """A draft to tick in "Ask to approve". item = {post, on, note, form}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.item["form"] = self
        p = self.item["post"]
        self.tick.text = hl.hook(p.get("text"))[:110]
        self.tick.checked = self.item["on"]
        self.dom_nodes["note"].textContent = self.item["note"] or (hl.fmt_datetime(p["scheduled_at"]) if p.get("scheduled_at") else "Draft")

    def checked(self):
        return bool(self.tick.checked)
