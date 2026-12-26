from anvil import *

from ._anvil_designer import LandKeyTemplate


class LandKey(LandKeyTemplate):
    """A topic's colour under the landscape. item = {name, color}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.dom_nodes["dot"].style.background = self.item["color"]
        self.dom_nodes["name"].textContent = self.item["name"]
