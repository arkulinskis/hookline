from anvil import *
from anvil.js import window

from ._anvil_designer import CallRowTemplate
from ... import hl, router, state


class CallRow(CallRowTemplate):
    """One post and the enquiries it brought. item = {post or None (don't know), list}. One dot per enquiry, gold = became work."""

    def __init__(self, **properties):
        super().__init__(**properties)
        p, lst, d = self.item["post"], self.item["list"], self.dom_nodes
        d["n"].textContent = str(len(lst))
        d["hook"].textContent = hl.hook(p["text"])[:110] if p else "Don't know which post"
        if p:
            d["hook"].setAttribute("href", router.href("studio", p["id"]))
        bits = ["%d %s" % (len([e for e in lst if e["outcome"] == k]), label) for k, label in (("work", "became work"), ("talk", "led to a talk"), ("none", "nothing yet"))
                if any(e["outcome"] == k for e in lst)]
        views = ((p or {}).get("metrics") or {}).get("impressions")
        d["sub"].textContent = ", ".join(bits) + (". %s views" % hl.fmt_num(views) if views else "")
        for e in lst[:24]:
            i = window.document.createElement("i")
            i.className = e["outcome"]
            d["dots"].appendChild(i)
