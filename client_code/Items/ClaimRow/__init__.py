from anvil import *

from ._anvil_designer import ClaimRowTemplate
from ... import state, write


class ClaimRow(ClaimRowTemplate):
    """One sentence with numbers or promises. item = {key, at, sentence, spans, soft, source, host (Dialogs/LineCheck)}.
    The source is a private note; it is never called true or false."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        write.paint(self.dom_nodes["line"], it["sentence"], [dict(s, at=s["at"] - it["at"]) for s in it["spans"]])
        self.source_box.text = it["source"]
        state.set_control_attr(self.source_box, "maxlength", 500)
        state.set_control_attr(self.source_box, "placeholder", "My own invoices of 2024, a link, who told me…")
        state.set_control_attr(self.edit_box, "aria-label", "This line, reworded")
        state.set_control_attr(self.edit_box, "rows", 2)
        self.dom_nodes["soft"].textContent = it["soft"]
        self.soft_part.visible = self.soft_button.visible = bool(it["soft"])
        self.edit_part.visible = False
        self._state()

    def _state(self):
        self.dom_nodes["state"].textContent = "noted" if self.item["source"] else "not noted yet"

    @handle("source_box", "lost_focus")
    def source_box_lost_focus(self, **event_args):
        v = (self.source_box.text or "").strip()
        if v != self.item["source"] and self.item["host"].source(self.item["key"], v):
            self.item["source"] = v
            self._state()

    @handle("source_box", "pressed_enter")
    def source_box_pressed_enter(self, **event_args):
        self.source_box_lost_focus()

    @handle("soft_button", "click")
    def soft_button_click(self, **event_args):
        self.item["host"].change(self.item["at"], self.item["sentence"], self.item["soft"])

    @handle("edit_button", "click")
    def edit_button_click(self, **event_args):
        if not self.edit_part.visible:
            self.edit_part.visible = True
            self.edit_box.text = self.item["sentence"]
            self.edit_button.text = "Put it in the post"
            self.edit_box.focus()
            return
        self.item["host"].change(self.item["at"], self.item["sentence"], self.edit_box.text)
