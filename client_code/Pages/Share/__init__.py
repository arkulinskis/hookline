import anvil.server
from anvil import *

from ._anvil_designer import ShareTemplate
from ... import state


class Share(ShareTemplate):
    """#share/<token> (public): a client says yes or no to a before-and-after page made from a post written for them."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.token = args[0] if args else ""
        state.live(self.state_label)
        self._load()

    def _load(self):
        r = anvil.server.call("gallery_client_open", self.token)
        self.open_part.visible, self.closed_part.visible = bool(r.get("ok")), not r.get("ok")
        if not r.get("ok"):
            self.closed_label.text = r.get("error") or "This link doesn't work."
            return
        d = self.dom_nodes
        d["lead"].textContent = "The person who writes for you would like to show this rewrite on Hookline's public page of examples, for anyone to read. It shows exactly the text below. If you say yes, someone at Hookline reads it before it appears."
        d["p_title"].textContent, d["p_before"].textContent, d["p_after"].textContent = r["change"], r["before"], r["after"]
        d["p_by"].textContent = "Shared by %s" % (r["author"] or "the person who wrote it")
        self.yes_button.visible = not r["said_yes"]
        self.no_button.text = "Take my yes back and delete it" if r["said_yes"] else "No, delete it"
        self.state_label.text = "It is public now." if r["public"] else "It wasn't published in the end." if r["refused"] else "You said yes. It appears once it has been read." if r["said_yes"] else ""
        self.state_label.visible = bool(self.state_label.text)

    @handle("yes_button", "click")
    def yes_button_click(self, **event_args):
        if state.call("gallery_client_answer", self.token, True):
            self._load()

    @handle("no_button", "click")
    def no_button_click(self, **event_args):
        if confirm("The page and both texts are deleted. Your posts stay as they are.", title="Delete it?", buttons=[("Cancel", False), ("Delete it", True)], role="app-dialog"):
            if state.call("gallery_client_answer", self.token, False):
                self.open_part.visible, self.closed_part.visible = False, True
                self.closed_label.text = "Deleted. Nothing from it is public."
