import anvil.server
from anvil import *

from ._anvil_designer import ReviewTemplate
from ... import state


class Review(ReviewTemplate):
    """#review/<token> (public): the page behind an approval link. Read each post as it will look, approve it or ask for changes."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.token = args[0] if args else ""
        r = anvil.server.call("review_open", self.token)
        self.closed_part.visible = not r.get("ok")
        self.open_part.visible = bool(r.get("ok"))
        if not r.get("ok"):
            self.closed_label.text = r.get("error") or "This link doesn't work."
            return
        self.name, self.headline = r["name"] or r["by"], r["headline"]
        self.title_label.text = "%s, here %s to read" % (r["name"], "is a post" if len(r["items"]) == 1 else "are %d posts" % len(r["items"])) if r["name"] \
            else ("A post to read" if len(r["items"]) == 1 else "%d posts to read" % len(r["items"]))
        state.heading(self.title_label, 1)
        self.by_label.text = "%s wrote %s. Approve what is right, or say what to change. Nothing is published from this page." % (
            r["by"], "it" if len(r["items"]) == 1 else "them")
        self.items_panel.items = [{"it": it, "host": self} for it in r["items"]]
        self.progress()

    def progress(self):
        its = [x["it"] for x in self.items_panel.items or []]
        left = len([i for i in its if (i["state"] == "waiting" or i["stale"]) and not i["posted"]])
        self.left_label.text = "All answered. %s You can close this page." % "Thank you." if not left else "%s to answer" % state.plural(left, "post")

    def answer(self, row, value, note, lines=None):
        """Send one answer; row = Items/ReviewItem. Returns the reply or None."""
        r = state.call("review_answer", self.token, row.item["it"]["id"], value, note, row.item["it"]["v"], lines or [])
        if r:
            row.item["it"] = r["item"]
            if r["changed"]:
                state.toast("This post was edited a moment ago. Here is the new text: please read it again.", "error")
            else:
                state.toast("Approved" if value == "approved" else "Sent", "ok")
        return r
