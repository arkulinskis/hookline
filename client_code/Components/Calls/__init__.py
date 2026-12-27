from anvil import *

from ._anvil_designer import CallsTemplate
from ... import hl, state


class Calls(CallsTemplate):
    """Which posts brought calls: counts only, "don't know" included, next to what the most viewed posts did. No rates, no scores:
    these numbers are small and the page says so."""

    def __init__(self, **properties):
        self.ws, self.on_change = {}, None
        super().__init__(**properties)

    def draw(self, ws):
        self.ws = ws
        posts = {p["id"]: p for p in ws.get("posts") or []}
        posted = [p for p in posts.values() if p["status"] == "posted"]
        lst = ws.get("enquiries") or []
        self.box.visible = bool(posted or lst)
        d = self.dom_nodes
        groups = {}   # no type hint: in the browser's Python a hinted local can't be used inside a comprehension
        for e in lst:
            groups.setdefault(e["post_id"], []).append(e)
        rows = sorted([(k, v) for k, v in groups.items() if k in posts], key=lambda x: (-len(x[1]), -hl.time_ms(posts[x[0]].get("posted_at"))))
        lost = [e for k, v in groups.items() if k not in posts for e in v]
        self.rows_panel.items = [{"post": posts[k], "list": v} for k, v in rows[:8]] + ([{"post": None, "list": lost}] if lost else [])
        d["sub"].textContent = "Tag it when somebody writes or calls because of a post. Likes can't tell you this." if not lst else \
            "%s, %s of them became a talk or work." % (state.plural(len(lst), "enquiry", "enquiries").capitalize(), len([e for e in lst if e["outcome"] != "none"]) or "none")
        top = sorted([p for p in posted if (p.get("metrics") or {}).get("impressions")], key=lambda p: -p["metrics"]["impressions"])[:3]
        note = ""
        if lst and len(top) == 3:
            note = "Your three most viewed posts brought %d of these %d. " % (sum(len(groups.get(p["id"], [])) for p in top), len(lst))
        if lst and len(lst) < 30:
            note += "Small numbers: they show what happened, they don't prove what works."
        demo = len([e for e in lst if e["example"]])
        if demo:
            note = "%s made up, like the example posts. " % ("All of these are" if demo == len(lst) else "%d of these are" % demo if demo > 1 else "One of these is") + note
        d["note"].textContent = note
        self.all_part.visible = bool(lst)
        d["all_head"].textContent = "Every enquiry (%d)" % len(lst)
        self.all_panel.items = [{"e": e, "post": posts.get(e["post_id"]), "host": self} for e in lst]

    def edit(self, e=None):
        from ...Dialogs.Enquiry import Enquiry
        if alert(Enquiry(ws=self.ws, enquiry=e), buttons=[], role="app-dialog") and self.on_change:
            self.on_change()

    @handle("add_button", "click")
    def add_button_click(self, **event_args):
        self.edit()
