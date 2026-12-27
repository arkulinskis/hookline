from anvil import *

from ._anvil_designer import ReviewItemTemplate
from ... import state


class ReviewItem(ReviewItemTemplate):
    """One post on the approval page. item = {it: {id, text, first_comment, state, note, lines, v, stale, posted}, host}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        state.set_control_attr(self.note_box, "rows", 3)
        state.live(self.state_label)
        self.draw()

    def draw(self):
        it, host = self.item["it"], self.item["host"]
        self.preview.draw(it["text"], {"name": host.name, "headline": host.headline or " ", "mode": "desktop", "expanded": True, "format": it["format"]})
        self.comment_part.visible = bool(it["first_comment"])
        self.dom_nodes["comment"].textContent = it["first_comment"]
        answered = it["state"] != "waiting" and not it["stale"]
        if it["posted"]:
            text = "Already published."
        elif it["stale"]:
            text = "Edited since you answered. Please read it again."
        elif it["state"] == "approved":
            text = "You approved this post."
        elif it["state"] == "changes":
            text = "You asked for changes."
        else:
            text = ""
        self.state_label.text = text
        self.state_label.visible = bool(text)
        self.answer_part.visible = not it["posted"]
        self.note_box.text = "" if it["stale"] else it["note"]
        notes = {} if it["stale"] else {x["line"]: x["note"] for x in it.get("lines") or []}
        self.lines_panel.items = [{"line": i, "text": x, "note": notes.get(i) or ""} for i, x in enumerate(it["text"].split("\n")) if x.strip()]
        if notes:
            self.dom_nodes["lines_box"].setAttribute("open", "")
        self.ok_button.text = "Approved" if answered and it["state"] == "approved" else "Approve"
        self.change_button.text = "Send new changes" if answered and it["state"] == "changes" else "Ask for changes"

    def _notes(self):
        return [{"line": x["line"], "note": x["note"]} for x in self.lines_panel.items if x["note"]]

    def _send(self, value):
        for b in (self.ok_button, self.change_button):
            b.enabled = False
        try:
            if self.item["host"].answer(self, value, self.note_box.text or "", self._notes()):
                self.draw()
                self.item["host"].progress()
        finally:
            for b in (self.ok_button, self.change_button):
                b.enabled = True

    @handle("ok_button", "click")
    def ok_button_click(self, **event_args):
        self._send("approved")

    @handle("change_button", "click")
    def change_button_click(self, **event_args):
        if len((self.note_box.text or "").strip()) < 2 and not self._notes():
            self.state_label.text = "What should change? One line is enough, then send it."
            self.state_label.visible = True
            self.change_button.text = "Send the changes"
            self.note_box.focus()
            return
        self._send("changes")
