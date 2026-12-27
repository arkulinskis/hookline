from anvil import *
from anvil.js import window

from ._anvil_designer import TwinTemplate
from ... import router, state, write


class Twin(TwinTemplate):
    """The linked version of the open post in another language, beside the editor. "They match" is the person's own judgement: it
    remembers the words they read (posts.pair_seen), and any later change to either version shows here on both.
    draw(post, posts); on_same(other), on_unlink() are set by the Studio page."""

    def __init__(self, **properties):
        self.post, self.others = {}, []
        self.on_same = self.on_unlink = None
        super().__init__(**properties)
        state.live(self.state_label)
        state.set_control_attr(self.which_dd, "aria-label", "Which version")

    def draw(self, post, posts):
        self.post = post
        self.others = [p for p in posts if post.get("pair") and p.get("pair") == post["pair"] and p["id"] != post.get("id")]
        self.box.visible = bool(self.others)
        if not self.others:
            return
        keep = self.which_dd.selected_value
        self.which_dd.items = [(write.lang_name(p["lang"]), p["id"]) for p in self.others]
        self.which_dd.selected_value = keep if keep in [p["id"] for p in self.others] else self.others[0]["id"]
        self.which_dd.visible = len(self.others) > 1
        self._show()

    def other(self):
        return next((p for p in self.others if p["id"] == self.which_dd.selected_value), self.others[0])

    @handle("which_dd", "change")
    def which_dd_change(self, **event_args):
        self._show()

    def status(self, me, o):
        """(matched, what to say)."""
        seen, name, mine = me.get("pair_seen") or {}, write.lang_name(o["lang"]), write.lang_name(me["lang"])
        if me["id"] in seen and o["id"] in seen:
            a, b = seen[me["id"]] != me["mark"], seen[o["id"]] != o["mark"]
            if not a and not b:
                return True, "You read both, and neither changed since."
            return False, "Both changed since you last read them side by side." if a and b else "%s changed since. Does %s still say the same?" % ((mine, name) if a else (name, mine))
        for x, y in ((me, o), (o, me)):   # x was written from y, and y changed after that
            s = (x.get("pair_seen") or {}).get(y["id"])
            if s and s != y["mark"]:
                return False, "%s changed after %s was written." % (write.lang_name(y["lang"]), write.lang_name(x["lang"]))
        return False, "Not read side by side yet."

    def _show(self):
        o, d = self.other(), self.dom_nodes
        d["head"].textContent = write.lang_name(o["lang"])
        d["link"].setAttribute("href", router.href("studio", o["id"]))
        d["text"].textContent = o["text"]
        d["text"].setAttribute("lang", (o["lang"] or "en")[:5])
        same, say = self.status(self.post, o)
        self.state_label.text = say
        self.state_label.role = ["wr-twin-state", "ok" if same else "wait"]
        self.same_button.visible = not same
        d["diffs"].textContent = ""
        full = lambda p: (p.get("text") or "") + "\n" + (p.get("first_comment") or "")
        for x in write.differences(full(self.post), full(o)) or ["The same numbers and names in both."]:
            li = window.document.createElement("li")
            li.textContent = x.replace("the first", mine_name(self.post)).replace("the second", write.lang_name(o["lang"]))
            d["diffs"].appendChild(li)

    @handle("same_button", "click")
    def same_button_click(self, **event_args):
        if self.on_same:
            self.on_same()

    @handle("unlink_button", "click")
    def unlink_button_click(self, **event_args):
        if self.on_unlink:
            self.on_unlink()


def mine_name(post):
    return write.lang_name(post.get("lang")) or "this one"
