from anvil import *

from ._anvil_designer import ClientRowTemplate
from ... import state


class ClientRow(ClientRowTemplate):
    """A workspace on #clients. item = {client (None = your own), name, sub, color, on, counts, reviews, host}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it, d = self.item, self.dom_nodes
        d["mark"].textContent = state.initials(it["name"])
        d["mark"].style.background = it["color"] or "var(--c-brand)"
        d["mark"].style.color = "#fff" if it["color"] else "var(--c-brand-ink)"
        d["name"].textContent = it["name"]
        d["sub"].textContent = it["sub"] or ""
        c, r = it["counts"], it["reviews"]
        bits = [state.plural(c["draft"], "draft"), "%d scheduled" % c["scheduled"], "%d posted" % c["posted"]]
        if r.get("changes"):
            bits.append("%d to change" % r["changes"])
        if r.get("waiting"):
            bits.append("%d waiting for an answer" % r["waiting"])
        d["counts"].textContent = " · ".join(bits)
        self.open_button.text = "Open now" if it["on"] else "Open"
        own = it["client"] is None
        self.edit_button.visible = self.del_button.visible = not own
        for b, what in ((self.edit_button, "Rename "), (self.del_button, "Delete "), (self.open_button, "Open ")):
            state.set_control_attr(b, "aria-label", what + it["name"])

    @handle("open_button", "click")
    def open_button_click(self, **event_args):
        self.item["host"].open(self.item["client"])

    @handle("edit_button", "click")
    def edit_button_click(self, **event_args):
        self.item["host"].rename(self.item["client"])

    @handle("del_button", "click")
    def del_button_click(self, **event_args):
        self.item["host"].delete(self.item["client"], self.item["counts"])
