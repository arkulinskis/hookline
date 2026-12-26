from anvil import *

from ._anvil_designer import TopicsTemplate
from ... import hl, state

SHOW = 20


class Topics(TopicsTemplate):
    """Give past posts a topic, the ones with most views first. Closes with True when something was saved."""

    def __init__(self, ws=None, **properties):
        super().__init__(**properties)
        ws = ws or {}
        pillars = (ws.get("profile") or {}).get("pillars") or []
        ids = {p["id"] for p in pillars}
        lst = [p for p in ws.get("posts") or [] if p["status"] == "posted" and p.get("pillar") not in ids]
        lst.sort(key=lambda p: -((p.get("metrics") or {}).get("impressions") or 0))
        self.left_label.text = "%s without a topic. Here are the first %d, most views first. Leave any you're not sure about." % (
            state.plural(len(lst), "post"), min(SHOW, len(lst)))
        options = [("No topic", "")] + [(p["name"], p["id"]) for p in pillars]
        self.rows_panel.items = [{"post": p, "options": options} for p in lst[:SHOW]]

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        picks = {it["post"]["id"]: it["form"].choice() for it in self.rows_panel.items if it.get("form") and it["form"].choice()}
        if not picks:
            state.toast("Pick a topic for at least one post.", "error")
            return
        r = state.call("set_topics", picks, hl.client_id())
        if r:
            state.toast(state.plural(r["saved"], "post") + " sorted", "ok")
            self.raise_event("x-close-alert", value=True)

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)
