import json

from anvil import *
from anvil.js import window

from ._anvil_designer import BringPostsTemplate
from ... import hl, state


class BringPosts(BringPostsTemplate):
    """Bring in your own past posts from LinkedIn's data archive (Shares.csv, read in the browser by hl-media.js).
    Closes with True when posts were added."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.drop.set_text("Drop Shares.csv here", "It's read in your browser. Only the text, date and link of your posts are saved.", ".csv")
        self.drop.on_file = self._file
        self.done = False
        c = hl.client()
        self.client_note.visible = bool(c)
        if c:
            self.client_note.text = "%s has to ask LinkedIn for the archive from their own account and send you Shares.csv." % c["name"]
        state.live(self.result_label)
        self.result_label.visible = False

    def _say(self, text, good):
        self.result_label.visible = True
        self.result_label.role = ["msg-note"] if good else ["msg-error"]
        self.result_label.text = text

    def _file(self, f):
        try:
            posts = json.loads(window.HLI.readShares(f))
        except Exception as e:
            print("Shares.csv not read: %r" % (e,))
            posts = None
        if posts is None:
            self._say("That doesn't look like Shares.csv. Unzip LinkedIn's archive first, then pick the file with that name.", False)
            return
        if not posts:
            self._say("The file opened, but there are no posts with text in it.", False)
            return
        r = state.call("import_posts", posts, hl.client_id())
        if not r:
            return
        self.done = self.done or r["added"] > 0
        bits = ["%s added." % state.plural(r["added"], "post")]
        if r["skipped"]:
            bits.append("%d you already had." % r["skipped"])
        if r["added"] >= 400:
            bits.append("That's the most in one go: drop the file again for the next ones.")
        if r["filled"]:
            bits.append("%d got their numbers from your analytics export." % r["filled"])
        elif r["added"]:
            bits.append("LinkedIn leaves the numbers out of this file, so import your analytics export next: Hookline matches the two.")
        self._say(" ".join(bits), True)

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=self.done)
