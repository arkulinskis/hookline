from anvil import *

from ._anvil_designer import KeepRuleTemplate
from ... import hl, state


class KeepRule(KeepRuleTemplate):
    """Turn a reviewer's note into a standing rule of this voice. Closes with the updated profile or None."""

    def __init__(self, note="", who="", **properties):
        super().__init__(**properties)
        self.title_label.text = "A rule for %s" % who if who else "A rule for your voice"
        self.note_label.text = "They said: \u201c%s\u201d" % note
        self.note_label.visible = bool(note)
        self.rule_box.text = note[:240]
        state.set_control_attr(self.rule_box, "maxlength", 240)
        state.set_control_attr(self.rule_box, "rows", 3)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        r = state.call("keep_rule", self.rule_box.text or "", hl.client_id())
        if r:
            self.raise_event("x-close-alert", value=r["profile"])

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)
