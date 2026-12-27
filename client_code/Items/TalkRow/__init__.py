from anvil import *

from ._anvil_designer import TalkRowTemplate
from ... import hl, state


class TalkRow(TalkRowTemplate):
    """A prepared comment or answer. item = {head, note, text, first, host (Dialogs/Conversation)}; edits land in item["text"]."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        self.dom_nodes["head"].textContent = it["head"]
        self.dom_nodes["note"].textContent = it["note"]
        self.note_part.visible = bool(it["note"])
        self.box.text = it["text"]
        state.set_control_attr(self.box, "rows", 2)
        state.set_control_attr(self.box, "maxlength", 1200 if it["first"] else 600)
        self.use_button.visible = it["first"]
        state.set_control_attr(self.copy_button, "aria-label", "Copy: " + it["head"])

    @handle("box", "change")
    def box_change(self, **event_args):
        self.item["text"] = self.box.text or ""

    @handle("use_button", "click")
    def use_button_click(self, **event_args):
        self.item["host"].use(self.item["text"])

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        hl.copy(self.item["text"], "Copied. Fill in the brackets before you post it.")
