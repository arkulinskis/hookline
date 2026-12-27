from anvil import *
from anvil.js import window

from ._anvil_designer import ShareRewriteTemplate
from ... import hl, state, write


def befores(post, posts):
    """The earlier texts this post really has: [(label, key, text)]. The server holds the same ones and only publishes those."""
    src = next((p for p in posts if p["id"] == post.get("source_id")), None)
    work = post.get("work") or {}
    rows = [("The draft before the rewrite", "before", work.get("before")), ("The older post it came from", "source", (src or {}).get("text")),
            ("What I said out loud", "raw", work.get("raw"))]
    return [r for r in rows if len((r[2] or "").strip()) >= 40 and r[2] != post.get("text")]


class ShareRewrite(ShareRewriteTemplate):
    """Opt-in, one post at a time: choose lines, see the exact page, tick the box, send it in. A person reads it before it appears;
    a client's post waits for the client's own yes. Closes with True when something changed."""

    def __init__(self, post=None, ws=None, **properties):
        super().__init__(**properties)
        self.post, self.ws = post or {}, ws or {}
        self.entry: dict = (self.ws.get("gallery") or {}).get(self.post.get("id")) or {}
        state.heading(self.title_label, 2)
        self.have = befores(self.post, self.ws.get("posts") or [])
        self.which_dd.items = [(n, k) for n, k, _t in self.have]
        if self.have:
            self.which_dd.selected_value = self.have[0][1]
        self.hide: dict = {"before": [], "after": []}
        state.set_control_attr(self.change_box, "maxlength", 120)
        state.set_control_attr(self.name_box, "maxlength", 60)
        state.set_control_attr(self.link_box, "readonly", "")
        self._lines()
        self._step("see" if self.entry else "pick")

    def _before(self):
        return next((t for _n, k, t in self.have if k == self.which_dd.selected_value), "")

    def _lines(self):
        for side, panel, text in (("before", self.before_panel, self._before()), ("after", self.after_panel, self.post.get("text") or "")):
            panel.items = [{"i": i, "text": x, "side": side, "off": i in self.hide[side], "host": self} for i, x in enumerate(text.split("\n")) if x.strip()]

    @handle("which_dd", "change")
    def which_dd_change(self, **event_args):
        self.hide["before"] = []
        self._lines()

    def toggle(self, side, i):   # called by Items/HideLine
        self.hide[side] = [x for x in self.hide[side] if x != i] if i in self.hide[side] else self.hide[side] + [i]
        return i in self.hide[side]

    def _step(self, step):
        e = self.entry
        self.pick_part.visible = self.next_button.visible = step == "pick"
        self.see_part.visible = step == "see"
        self.agree_part.visible = self.send_button.visible = self.back_button.visible = step == "see" and not e
        self.take_button.visible = bool(e)
        c = hl.client()
        if step != "see":
            self.link_part.visible = False
            return
        d = self.dom_nodes
        if e:
            self.seen = (e["before"], e["after"])
            title, by = e["change"], e["author"]
            d["see_note"].textContent = {"asking": "Waiting for %s to say yes. Send them the link: they see exactly this, and nothing appears without their yes." % (c["name"] if c else "your client"),
                                         "waiting": "Sent in. A person reads it before it appears.", "public": "This is public. Taking it back removes the page at once.",
                                         "refused": "It wasn't published: %s Take it back to try again." % (e["reason"].rstrip(".") + ".")}[e["state"]]
            base = str(window.location.origin) + str(window.location.pathname)
            self.link_part.visible = e["state"] in ("asking", "public")
            self.link_box.text = base + "#share/" + e["token"] if e["state"] == "asking" else str(window.location.origin) + "/linkedin-rewrites/" + e["slug"]
            d["link_head"].textContent = "The link for them" if e["state"] == "asking" else "The public page"
        else:
            self.seen = (write.without(self._before(), self.hide["before"]), write.without(self.post.get("text"), self.hide["after"]))
            title, by = (self.change_box.text or "").strip(), (self.name_box.text or "").strip()
            self.link_part.visible = False
            d["see_note"].textContent = "Exactly this becomes public, for anyone and for search engines. A person reads it first. You can take it back any time." + (
                " Because it was written for %s, they have to say yes themselves: you get a link for them." % c["name"] if c else "")
            self.agree_check.checked = False
            self.agree_check.text = "I may share both texts, nobody in them can be recognised who wouldn't want that, and it may go on a public page."
        d["p_title"].textContent = title
        d["p_by"].textContent = "Shared by %s" % (by or "the person who wrote it")
        d["p_before"].textContent, d["p_after"].textContent = self.seen

    @handle("next_button", "click")
    def next_button_click(self, **event_args):
        if len((self.change_box.text or "").strip()) < 8:
            state.toast("Say in one line what changed.", "error")
            self.change_box.focus()
            return
        self._step("see")

    @handle("back_button", "click")
    def back_button_click(self, **event_args):
        self._step("pick")

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        hl.copy(self.link_box.text, "Link copied")

    @handle("send_button", "click")
    def send_button_click(self, **event_args):
        if not self.agree_check.checked:
            state.toast("Tick the box first: it says what becomes public.", "error")
            return
        r = state.call("gallery_submit", self.post["id"], {
            "which": self.which_dd.selected_value, "hide_before": self.hide["before"], "hide_after": self.hide["after"], "change": self.change_box.text,
            "author": self.name_box.text or "", "lang": write.lang(self.post.get("text")), "agree": True, "seen_before": self.seen[0], "seen_after": self.seen[1]})
        if r:
            self.entry = r["entry"]
            self.ws.setdefault("gallery", {})[self.post["id"]] = r["entry"]
            self._step("see")

    @handle("take_button", "click")
    def take_button_click(self, **event_args):
        if state.call("gallery_withdraw", self.entry["id"]):
            (self.ws.get("gallery") or {}).pop(self.post["id"], None)
            state.toast("Taken back. The page and the copies are gone.", "ok")
            self.raise_event("x-close-alert", value=True)

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=True)
