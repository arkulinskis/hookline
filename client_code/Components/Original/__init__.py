from anvil import *

from ._anvil_designer import OriginalTemplate
from ... import hl, router, state, write


class Original(OriginalTemplate):
    """The old post a draft was started from, beside the editor: its text and numbers, four ways to come at it again, a meter
    for how much is still copied, and old against new once both have numbers.
    draw(source post or None, draft), update(text). on_line(text) = put a starter line in the draft; on_ai(source)."""

    def __init__(self, **properties):
        self.on_line = self.on_ai = None
        self.src, self.post = {}, {}
        super().__init__(**properties)
        state.live(self.fresh_label)
        self.open_panel.add_event_handler("x-line", self._opening)

    def draw(self, src, post):
        self.src, self.post = src or {}, post
        self.box.visible = bool(src)
        if not src:
            return
        m, d = src.get("metrics") or {}, self.dom_nodes
        d["text"].textContent = src.get("text") or ""
        d["link"].setAttribute("href", router.href("studio", src["id"]))
        d["meta"].textContent = "Posted %s%s" % (hl.fmt_date(src.get("posted_at")), ", %s views" % hl.fmt_num(m["impressions"]) if m.get("impressions") else "")
        posted = post.get("status") == "posted"
        self.angles.visible = self.meter.visible = not posted
        self.result_label.visible = posted
        self.open_panel.items = [] if posted else [{"text": x} for x in write.openings(src.get("text"))]
        self.open_part.visible = bool(self.open_panel.items)
        if posted:
            now, old = (post.get("metrics") or {}).get("impressions"), m.get("impressions")
            if now and old:
                self.result_label.text = "The rewrite: %s views. The original: %s. One pair is a story, not proof." % (hl.fmt_num(now), hl.fmt_num(old))
            else:
                self.result_label.text = "Log results for this post and you'll see it next to the original."
        self.update(post.get("text") or "")

    def update(self, text):
        if not self.src or not self.meter.visible:
            return
        if len((text or "").split()) < 8:
            pct, kind, say = 0, "", "Write a few lines and this shows how much is still the old post."
        else:
            f = hl.fresh(text, self.src.get("text") or "")
            pct = int(f["pct"])
            kind = "bad" if pct > 45 else "mid" if pct > 15 else "ok"
            say = "%d%% of these words sit in the same order as in the old post. " % pct + {
                "bad": "That's a repost. Tell it again from memory.", "mid": "Getting there. Change the opening and the example.",
                "ok": "This is a new post on an old idea."}[kind]
            if f.get("hook") and kind != "bad":
                say += " The first line is still the same, though."
        self.dom_nodes["fill"].style.width = "%d%%" % pct
        self.dom_nodes["bar"].className = "orig-bar " + kind
        self.fresh_label.text = say

    def _line(self, text):
        if self.on_line:
            self.on_line(text)

    def _opening(self, text="", **event_args):
        """A stronger line of the old post on top; what follows is theirs to tell again."""
        self._line(text + "\n\n[Tell the rest again, starting from here.]")

    def _old_hook(self):
        return hl.hook(self.src.get("text")).rstrip()

    @handle("since_button", "click")
    def since_button_click(self, **event_args):
        months = max(1, int(round((hl.now_ms() - hl.time_ms(self.src.get("posted_at"))) / (30.4 * 864e5))))
        self._line("%s ago I wrote: “%s” Here's what I'd change today: [what happened since]" % (state.plural(months, "month").capitalize(), self._old_hook()))

    @handle("moment_button", "click")
    def moment_button_click(self, **event_args):
        self._line("[Where you were when you learned this. Who was in the room, what they said.]")

    @handle("against_button", "click")
    def against_button_click(self, **event_args):
        self._line("Someone disagreed with me about this, and they had a point: [their best argument]")

    @handle("zoom_button", "click")
    def zoom_button_click(self, **event_args):
        self._line("[One line or number from the old post. This whole post is about that one thing.]")

    @handle("ai_button", "click")
    def ai_button_click(self, **event_args):
        if self.on_ai:
            self.on_ai(self.src)
