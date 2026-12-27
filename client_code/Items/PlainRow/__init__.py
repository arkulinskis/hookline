from anvil import *
from anvil.js import window

from ._anvil_designer import PlainRowTemplate
from ... import state, write

KIND = {"jargon": "Jargon", "vague": "Vague", "generic": "Anyone could write this"}


class PlainRow(PlainRowTemplate):
    """One line with words to look at. item = {at, line, marks [{at, text, why, kind}], host (Dialogs/LineCheck)}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        whole = it["marks"][0]["kind"] == "generic"
        write.paint(self.dom_nodes["line"], it["line"], [] if whole else it["marks"])
        for m in it["marks"]:
            li = window.document.createElement("li")
            b = window.document.createElement("b")
            b.textContent = KIND[m["kind"]] if whole else m["text"]
            li.appendChild(b)
            li.appendChild(window.document.createTextNode(" " + (m["why"] if whole or m["kind"] == "vague" else "Plainer: " + m["why"])))
            self.dom_nodes["why"].appendChild(li)
        self.edit_part.visible = False
        state.set_control_attr(self.edit_box, "aria-label", "This line, in plainer words")
        state.set_control_attr(self.edit_box, "rows", 2)

    @handle("edit_button", "click")
    def edit_button_click(self, **event_args):
        if not self.edit_part.visible:
            self.edit_part.visible = True
            self.edit_box.text = self.item["line"]
            self.edit_button.text = "Put it in the post"
            self.edit_box.focus()
            return
        self.item["host"].change(self.item["at"], self.item["line"], self.edit_box.text)

    @handle("keep_button", "click")
    def keep_button_click(self, **event_args):
        self.item["host"].keep(self.item["line"])
