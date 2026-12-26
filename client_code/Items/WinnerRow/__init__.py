from anvil import *

from ._anvil_designer import WinnerRowTemplate
from ... import hl, router, state


class WinnerRow(WinnerRowTemplate):
    """An old post worth writing again. item = {post, times, days} from hl.winners()."""

    def __init__(self, **properties):
        super().__init__(**properties)
        w, d = self.item, self.dom_nodes
        d["link"].textContent = hl.hook(w["post"].get("text"))[:140]
        d["link"].setAttribute("href", router.href("studio", w["post"]["id"]))
        d["times"].textContent = "%.1f×" % w["times"]
        d["meta"].textContent = "your usual views. Posted %s ago." % state.plural(int(round(w["days"] / 30.4)), "month")

    @handle("again_button", "click")
    def again_button_click(self, **event_args):
        hl.write_again(self.item["post"])
