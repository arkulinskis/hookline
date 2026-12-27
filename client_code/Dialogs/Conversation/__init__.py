from anvil import *

from ._anvil_designer import ConversationTemplate
from ... import hl, state, write


class Conversation(ConversationTemplate):
    """First comment and replies, prepared before the post goes out. Templates without a key, drafts with one; copy only.
    Closes with {"first": text} (put it in the first comment), {"replies": [{say, reply}]} (shown on the First hour page) or None."""

    def __init__(self, post=None, **properties):
        super().__init__(**properties)
        self.post = post or {}
        state.heading(self.title_label, 2)
        state.live(self.note_label)
        work = self.post.get("work") or {}
        self.sources = [v for v in (work.get("sources") or {}).values() if v]
        c = write.conversation(self.post.get("text"), self.sources)
        self._fill(c["firsts"], work.get("replies") or c["replies"])
        self.note_label.text = "The brackets are yours to fill in."

    def _fill(self, firsts, replies):
        self.firsts_panel.items = [{"head": f["name"], "note": f.get("note") or "", "text": f["text"], "first": True, "host": self} for f in firsts]
        self.replies_panel.items = [{"head": r["say"], "note": "", "text": r["reply"], "first": False, "host": self} for r in replies]

    def use(self, text):
        self.raise_event("x-close-alert", value={"first": text})

    @handle("ai_button", "click")
    def ai_button_click(self, **event_args):
        if not hl.ai_has():
            hl.ai_nudge("draft comments and answers that fit this post", "The starters here work without a key.")
            return
        self.ai_button.enabled = False
        self.note_label.text = "Claude is reading the post…"
        try:
            r = hl.ai_call("conversation", self.post.get("text") or "", "\n".join("- " + s for s in self.sources))
            self._fill(r["firsts"][:4], r["replies"][:8])
            new = write.added("\n".join([f["text"] for f in r["firsts"]] + [x["reply"] for x in r["replies"]]), [self.post.get("text")] + self.sources)
            self.note_label.text = "Not in your post or notes: %s. Check or take out." % ", ".join(new[:6]) if new else "The brackets are yours to fill in."
        except Exception as e:
            self.note_label.text = hl.ai_error(e)
        finally:
            self.ai_button.enabled = True

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        out = [{"say": it["head"], "reply": it["text"].strip()} for it in self.replies_panel.items if it["text"].strip()]
        self.raise_event("x-close-alert", value={"replies": out})

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)
