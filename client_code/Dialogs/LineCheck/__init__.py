from anvil import *

from ._anvil_designer import LineCheckTemplate
from ... import hl, state, write


class LineCheck(LineCheckTemplate):
    """Say it plainer, and the claim checker (theme/assets/hl-write.js; English and French, no AI).
    host (the Studio page) has post, set_text(text) and save_work(change); every edit goes straight into the draft."""

    def __init__(self, host=None, **properties):
        super().__init__(**properties)
        self.host = hl.loose(host)
        state.heading(self.title_label, 2)
        state.live(self.live_label)
        plain, claims, _open = write.review(self.text(), self.work())
        self.tab = "plain" if plain or not claims else "claims"
        self.tabs_panel.add_event_handler("x-seg", self._tab)
        self.draw()

    def text(self):
        return self.host.post.get("text") or ""

    def work(self):
        return self.host.post.get("work") or {}

    def draw(self):
        p = write.plainer(self.text(), self.work().get("kept") or [])
        lines: list = []
        for m in p["items"]:
            if not lines or lines[-1]["at"] != m["line_at"]:
                lines.append({"at": m["line_at"], "line": m["line"], "marks": [], "host": self})
            lines[-1]["marks"].append({"at": m["at"] - m["line_at"], "text": m["text"], "why": m["why"], "kind": m["kind"]})
        src = self.work().get("sources") or {}
        claims = [dict(c, source=src.get(c["key"]) or "", host=self) for c in write.claims(self.text())]
        self.tabs_panel.items = [{"key": "plain", "label": "Say it plainer (%d)" % len(lines), "on": self.tab == "plain"},
                                 {"key": "claims", "label": "Numbers and promises (%d)" % len(claims), "on": self.tab == "claims"}]
        self.plain_part.visible, self.claims_part.visible = self.tab == "plain", self.tab == "claims"
        self.plain_panel.items, self.claims_panel.items = lines, claims
        self.plain_none.visible, self.claims_none.visible = not lines, not claims
        kept = p["kept"]
        self.kept_part.visible = bool(kept)
        self.dom_nodes["kept_head"].textContent = "Lines you kept (%d)" % len(kept)
        self.kept_panel.items = [{"line": k["line"], "host": self} for k in kept]
        self.live_label.text = "%s to make plainer, %s" % (state.plural(len(lines), "line"), state.plural(len(claims), "claim"))

    def _tab(self, key=None, **event_args):
        self.tab = key
        k = state.focus_key()
        self.draw()
        state.refocus(self.tabs_panel, k)

    # ---- the rows call these
    def change(self, at, old, new):
        new = " ".join((new or "").split())
        got = write.swap(self.text(), at, old, new)
        if got is None:
            state.toast("The post changed meanwhile. Here is the new text.", "error")
        elif new != old:
            self.host.set_text(got)
        self.draw()

    def keep(self, line):
        if self.host.save_work({"keep": line}):
            self.draw()

    def unkeep(self, line):
        if self.host.save_work({"unkeep": line}):
            self.draw()

    def source(self, key, value):
        return self.host.save_work({"sources": {key: value}})

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)
