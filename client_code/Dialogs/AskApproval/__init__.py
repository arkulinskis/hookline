from anvil import *
from anvil.js import window

from ._anvil_designer import AskApprovalTemplate
from ... import hl, state


class AskApproval(AskApprovalTemplate):
    """Pick drafts, get a private link where someone reads and answers them (server Reviews.py). Closes with True after a link."""

    def __init__(self, ws=None, **properties):
        super().__init__(**properties)
        ws = ws or {}
        states = ws.get("reviews") or {}
        lst = [p for p in ws.get("posts") or [] if p["status"] in ("draft", "scheduled") and (p.get("text") or "").strip()]
        lst.sort(key=lambda p: (p["status"] != "scheduled", p.get("scheduled_at") or ""))
        c = hl.client()
        self.title_label.text = "Ask %s to approve" % c["name"] if c else "Ask someone to approve"
        state.heading(self.title_label, 2)
        items = []
        for p in lst[:20]:
            st = states.get(p["id"]) or {}
            done = st.get("state") == "approved" and not st.get("stale")
            items.append({"post": p, "on": not done, "note": "Approved" if done else ""})
        self.rows_panel.items = items
        self.none_note.visible = not items
        self.make_button.visible = bool(items)
        self.link_part.visible = False
        self.made = False

    @handle("make_button", "click")
    def make_button_click(self, **event_args):
        ids = [it["post"]["id"] for it in self.rows_panel.items if it.get("form") and it["form"].checked()]
        if not ids:
            state.toast("Tick at least one post.", "error")
            return
        r = state.call("create_review", ids, hl.client_id())
        if not r:
            return
        self.made = True
        self.link_box.text = str(window.location.origin) + str(window.location.pathname) + "#review/" + r["token"]
        state.set_control_attr(self.link_box, "readonly", "")
        state.set_control_attr(self.link_box, "aria-label", "The link")
        self.pick_part.visible = self.make_button.visible = False
        self.link_part.visible = True
        self.close_button.text = "Done"

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        hl.copy(self.link_box.text, "Link copied. Send it any way you like.")

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=self.made)
