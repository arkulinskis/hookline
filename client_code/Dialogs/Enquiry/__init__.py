from anvil import *

from ._anvil_designer import EnquiryTemplate
from ... import hl, state


class Enquiry(EnquiryTemplate):
    """Tag one enquiry to a post by hand; "I don't know" is an answer. Closes with True when something was saved."""

    def __init__(self, ws=None, enquiry=None, post_id="", **properties):
        super().__init__(**properties)
        e = enquiry or {"id": "", "post_id": post_id, "day": hl.day_key(hl.iso_now()), "how": "message", "outcome": "none"}
        self.eid = e["id"]
        self.title_label.text = "Change this enquiry" if self.eid else "Somebody got in touch"
        state.heading(self.title_label, 2)
        posts = sorted([p for p in (ws or {}).get("posts") or [] if p["status"] == "posted"], key=lambda p: -hl.time_ms(p.get("posted_at")))
        self.post_dd.items = [("I don't know", "")] + [("%s: %s" % (hl.fmt_date(p.get("posted_at")), hl.hook(p["text"])[:60]), p["id"]) for p in posts]
        self.post_dd.selected_value = e["post_id"] if any(p["id"] == e["post_id"] for p in posts) else ""
        self.how_dd.items = [(n, k) for k, n in hl.HOW]
        self.how_dd.selected_value = e["how"]
        self.out_dd.items = [(n, k) for k, n in hl.OUTCOME]
        self.out_dd.selected_value = e["outcome"]
        state.set_control_attr(self.day_box, "type", "date")
        self.day_box.text = e["day"]
        self.del_button.visible = bool(self.eid)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        r = state.call("save_enquiry", {"id": self.eid, "post_id": self.post_dd.selected_value or "", "day": self.day_box.text or "",
                                        "how": self.how_dd.selected_value, "outcome": self.out_dd.selected_value}, hl.client_id())
        if r:
            state.toast("Saved", "ok")
            self.raise_event("x-close-alert", value=True)

    @handle("del_button", "click")
    def del_button_click(self, **event_args):
        if state.call("delete_enquiry", self.eid):
            state.toast("Deleted")
            self.raise_event("x-close-alert", value=True)

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)
