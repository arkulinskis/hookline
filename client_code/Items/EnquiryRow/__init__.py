from anvil import *

from ._anvil_designer import EnquiryRowTemplate
from ... import hl, state


class EnquiryRow(EnquiryRowTemplate):
    """One enquiry. item = {e, post or None, host (Components/Calls)}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        e, p = self.item["e"], self.item["post"]
        self.dom_nodes["text"].textContent = "%s. %s, %s. %s%s" % (hl.fmt_date(e["day"] + "T12:00:00"), dict(hl.HOW)[e["how"]], dict(hl.OUTCOME)[e["outcome"]].lower(),
                                                                 "“%s”" % hl.short(p["text"], 60) if p else "Post not known.", " (example)" if e["example"] else "")
        state.set_control_attr(self.edit_button, "aria-label", "Change the enquiry of " + e["day"])

    @handle("edit_button", "click")
    def edit_button_click(self, **event_args):
        self.item["host"].edit(self.item["e"])
