from anvil import *

from ._anvil_designer import GalleryRowTemplate
from ... import hl, state


class GalleryRow(GalleryRowTemplate):
    """A before-and-after to read, or one that is public (Admin, Gallery). item = the entry; x-changed after a decision."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it, d = self.item, self.dom_nodes
        d["title"].textContent, d["before"].textContent, d["after"].textContent = it["change"], it["before"], it["after"]
        d["meta"].textContent = "%s, %s%s" % (it["author"] or "no name", hl.ago(it["created"]), ", the client said yes" if it.get("from_client") else "")
        public = it["state"] == "public"
        self.yes_button.visible = not public
        self.no_button.text = "Take it down" if public else "Don't publish"
        state.set_control_attr(self.why_box, "aria-label", "Reason")
        state.set_control_attr(self.why_box, "maxlength", 300)

    def _decide(self, yes):
        if state.call("gallery_decide", self.item["id"], yes, self.why_box.text or ""):
            state.toast("Published" if yes else "Done", "ok")
            self.parent.raise_event("x-changed")

    @handle("yes_button", "click")
    def yes_button_click(self, **event_args):
        self._decide(True)

    @handle("no_button", "click")
    def no_button_click(self, **event_args):
        self._decide(False)
