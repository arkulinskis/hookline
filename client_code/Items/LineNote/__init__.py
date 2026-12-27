from anvil import *

from ._anvil_designer import LineNoteTemplate
from ... import state


class LineNote(LineNoteTemplate):
    """One line of a post on the approval page, with a comment of its own. item = {line, text, note}; the note is kept in the item."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        self.dom_nodes["btn"].textContent = it["text"]
        self.note_box.text = it["note"]
        state.set_control_attr(self.note_box, "aria-label", "Comment on: " + it["text"][:80])
        state.set_control_attr(self.note_box, "maxlength", 500)
        self._open(bool(it["note"]))

    def _open(self, on):
        self.note_part.visible = on
        self.dom_nodes["btn"].setAttribute("aria-expanded", "true" if on else "false")

    def open_click(self, event):
        self._open(not self.note_part.visible or bool(self.item["note"]))
        if self.note_part.visible:
            self.note_box.focus()

    @handle("note_box", "change")
    def note_box_change(self, **event_args):
        self.item["note"] = (self.note_box.text or "").strip()
