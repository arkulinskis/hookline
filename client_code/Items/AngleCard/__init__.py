from anvil import *

from ._anvil_designer import AngleCardTemplate


class AngleCard(AngleCardTemplate):
    """One way into a client's question. item = {key, name, line, start (first line), on, ai}. Click -> x-angle with the key."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it, d = self.item, self.dom_nodes
        d["name"].textContent, d["line"].textContent = it["name"], it["line"]
        d["start"].textContent = it["start"]
        d["btn"].setAttribute("data-key", it["key"])
        d["btn"].setAttribute("aria-pressed", "true" if it["on"] else "false")

    def pick_click(self, event):
        self.parent.raise_event("x-angle", key=self.item["key"])
