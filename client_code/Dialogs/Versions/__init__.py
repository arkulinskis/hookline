from anvil import *
from anvil.js import window

from ._anvil_designer import VersionsTemplate
from ... import hl, state, write


class Versions(VersionsTemplate):
    """The same post in English, French for Québec or French for France. With a Claude key it is rewritten for those readers;
    without one the person writes it here beside the original. Either way numbers and names are compared, and French is checked
    for words and punctuation of the other side. Closes with {own_lang, lang, text, first_comment} or None."""

    def __init__(self, post=None, ws=None, taken=(), **properties):
        super().__init__(**properties)
        self.post, self.taken = post or {}, list(taken)
        state.heading(self.title_label, 2)
        own = write.guess(self.post, ws or {})
        self.own_dd.items = write.LANGS
        self.own_dd.selected_value = own
        self.dom_nodes["own"].textContent = self.post.get("text") or ""
        self.fc_part.visible = bool((self.post.get("first_comment") or "").strip())
        state.set_control_attr(self.new_box, "rows", 14)
        state.set_control_attr(self.new_box, "maxlength", 3000)
        state.set_control_attr(self.fc_box, "maxlength", 1250)
        self.self_made = False
        self._targets()

    def _targets(self):
        own = self.own_dd.selected_value
        left = [(n, k) for n, k in write.LANGS if k != own and k not in self.taken]
        keep = self.to_dd.selected_value
        self.to_dd.items = left
        self.to_dd.selected_value = keep if keep in [k for _n, k in left] else (left[0][1] if left else None)
        self.make_button.enabled = self.ai_button.enabled = bool(left)
        self._check()

    @handle("own_dd", "change")
    def own_dd_change(self, **event_args):
        self._targets()

    @handle("to_dd", "change")
    def to_dd_change(self, **event_args):
        self._check()

    @handle("new_box", "change")
    def new_box_change(self, **event_args):
        self._check()

    @handle("fc_box", "change")
    def fc_box_change(self, **event_args):
        self._check()

    def _check(self):
        to = self.to_dd.selected_value
        self.dom_nodes["new_head"].textContent = write.lang_name(to) or "You have all three versions"
        new = (self.new_box.text or "").strip()
        ul = self.dom_nodes["diffs"]
        ul.textContent = ""
        if not new:
            lines = ["Write it here yourself, or let Claude do a first version with your own key."] if to else []
        else:
            lines = write.differences((self.post.get("text") or "") + "\n" + (self.post.get("first_comment") or ""), new + "\n" + (self.fc_box.text or ""))
            lines = lines or ["The same numbers and names in both."]
            if to != "en":
                lines += ["“%s”: %s" % (x["text"], x["why"]) for x in write.french(new, to)[:6]]
        for x in lines:
            li = window.document.createElement("li")
            li.textContent = x
            ul.appendChild(li)

    @handle("ai_button", "click")
    def ai_button_click(self, **event_args):
        if not hl.ai_has():
            hl.ai_nudge("rewrite this post for readers of another language", "Without a key, write it yourself beside the original: numbers and names are still checked.")
            return
        self.ai_button.enabled = self.make_button.enabled = False
        self.ai_button.text = "Writing…"
        try:
            r = hl.ai_call("version", self.post.get("text") or "", self.post.get("first_comment") or "", self.to_dd.selected_value)
            self.new_box.text = hl.plain(r["text"]).strip()[:3000]
            self.fc_box.text = (r.get("first_comment") or "").strip()[:1250]
        except Exception as e:
            state.toast(hl.ai_error(e), "error")
        finally:
            self.ai_button.enabled = self.make_button.enabled = True
            self.ai_button.text = "Write it with Claude"
        self._check()

    @handle("make_button", "click")
    def make_button_click(self, **event_args):
        if not (self.new_box.text or "").strip():
            state.toast("The other version is still empty.", "error")
            self.new_box.focus()
            return
        self.raise_event("x-close-alert", value={"own_lang": self.own_dd.selected_value, "lang": self.to_dd.selected_value,
                                                 "text": self.new_box.text, "first_comment": self.fc_box.text or ""})

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)
