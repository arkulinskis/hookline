import anvil.js
from anvil import *

from ._anvil_designer import ClientsTemplate
from ... import hl, lifetime, router, state


class Clients(ClientsTemplate):
    """#clients (Operate): one workspace per person you write for. Open, rename, delete; new ones are part of lifetime access."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.set_control_attr(self.name_box, "maxlength", 60)
        state.set_control_attr(self.role_box, "maxlength", 120)
        self.reload()

    def reload(self):
        r = state.call("list_clients")
        if not r:
            return
        me = state.me() or {}
        cur = hl.client_id()
        rows = [{"client": None, "name": me.get("name") or "You", "sub": "Your own posts", "color": "", "on": not cur, "host": self,
                 "counts": r["own"]["counts"], "reviews": r["own"]["reviews"],
                 "next": r["own"]["next"], "last": r["own"]["last"]}]
        rows += [{"client": c, "name": c["name"], "sub": c["headline"], "color": c["color"], "on": c["id"] == cur, "host": self,
                  "counts": c["counts"], "reviews": c["reviews"], "next": c["next"], "last": c["last"]} for c in r["clients"]]
        self.rows_panel.items = rows
        locked = not r["unlocked"]
        self.lock_note.visible = locked
        if locked:
            self.lock_note.text = "Client workspaces are part of lifetime access: $%s once, no subscription." % lifetime.status().get("price", 49)

    def open(self, client):
        hl.set_client(client)
        router.go("posts")

    @handle("add_button", "click")
    def add_button_click(self, **event_args):
        name = (self.name_box.text or "").strip()
        if not name:
            state.toast("Who do you write for? Type a name first.", "error")
            return
        if not lifetime.gate("A client workspace"):
            return
        r = state.call("save_client", name, self.role_box.text or "")
        if r:
            self.name_box.text = self.role_box.text = ""
            state.toast("%s has a workspace. Start with their voice." % r["client"]["name"], "ok")
            hl.set_client(r["client"])
            router.go("voice")

    @handle("name_box", "pressed_enter")
    def name_box_pressed_enter(self, **event_args):
        self.add_button_click()

    def rename(self, client):
        from ...Dialogs.ClientEdit import ClientEdit
        v = alert(ClientEdit(client=client), buttons=[], role="app-dialog")
        if v:
            r = state.call("save_client", v["name"], v["headline"], client["id"])
            if r:
                if hl.client_id() == client["id"]:
                    hl.set_client(r["client"])
                router.show()

    def delete(self, client, counts):
        n = sum(counts.values())
        if confirm("This deletes %s's voice, ideas, numbers and %s for good. Posts already on LinkedIn stay there." % (client["name"], state.plural(n, "post")),
                   title="Delete %s?" % client["name"], buttons=[("Cancel", False), ("Delete workspace", True)], role="app-dialog"):
            if state.call("delete_client", client["id"]):
                if hl.client_id() == client["id"]:
                    hl.set_client(None)
                state.toast("Deleted")
                router.show()
