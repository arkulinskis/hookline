import json

from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import MemoTemplate
from ... import hl, router, state, write


class Memo(MemoTemplate):
    """Voice memo to draft. The recorder and the on-device speech model are HL.memo (theme/assets/hl-write.js); this shows
    where the sound goes, asks before the browser's own service hears anything, and puts the raw words beside the draft."""

    def __init__(self, **properties):
        self.active, self.ws, self.way, self.talking = False, {}, "", False
        super().__init__(**properties)
        self.lang_dd.items = write.LANGS
        for box, label in ((self.raw_box, "What you said"), (self.clean_box, "The draft")):
            state.set_control_attr(box, "aria-label", label)
            state.set_control_attr(box, "rows", 14)
        state.set_control_attr(self.raw_box, "maxlength", 12000)
        state.set_control_attr(self.clean_box, "maxlength", 3000)
        state.set_control_attr(self.lang_dd, "aria-label", "I'm talking in")
        state.live(self.say_label)
        state.live(self.note_label)
        self.cancel_button.visible = self.text_part.visible = self.ok_part.visible = False

    def setup(self, ws):
        self.ws = ws
        lang = str(((ws.get("profile") or {}).get("voice") or {}).get("language") or "").lower()
        fr = lang.startswith("fr")
        self.lang_dd.selected_value = ("fr-FR" if "france" in lang else "fr-CA") if fr else "en"
        self._ways()

    def _ways(self):
        """Only ways this browser really has; the first one that keeps the sound here is chosen."""
        can = json.loads(str(window.HL.memo.support(self.lang_dd.selected_value)))
        nodes: dict = hl.loose(self.dom_nodes)
        for k in ("device", "local", "service"):
            nodes["way_" + k].style.display = "" if can[k] else "none"
        first = self.way if self.way and can.get(self.way) else "local" if can["local"] else "device" if can["device"] else "type"
        nodes["r_" + first].checked = True
        self._set_way(first)

    def way_change(self, event):
        self._set_way(str(event.target.value))

    def _set_way(self, way):
        self.way = way
        self.ok_part.visible = way == "service"
        self.rec_button.text = "Type or paste it" if way == "type" else "Start talking"
        self.rec_button.enabled = way != "service" or bool(self.ok_check.checked)
        self.say_label.text = {"service": "Tick the box first, then start."}.get(way, "") if not self.rec_button.enabled else \
            "" if way == "type" else "A minute is plenty. One thing that happened, and what you make of it."

    @handle("ok_check", "change")
    def ok_check_change(self, **event_args):
        self._set_way(self.way)

    @handle("lang_dd", "change")
    def lang_dd_change(self, **event_args):
        self._ways()

    # ---------------------------------------------------------------- recording
    @handle("rec_button", "click")
    def rec_button_click(self, **event_args):
        if self.way == "type":
            self._show("")
            self.raw_box.focus()
            return
        if self.talking:
            self.rec_button.enabled = False
            self.say_label.text = "One moment…"
            window.HL.memo.stop()
            return
        self.dom_nodes["live"].textContent = ""
        self.where_part.visible = False
        self._busy(True)
        self.say_label.text = "Listening. Stop when you're done."
        window.HL.memo.start(self.way, self.lang_dd.selected_value, anvil.js.report_exceptions(self._on))

    def _busy(self, on):
        self.talking = on
        self.rec_button.enabled = True
        self.rec_button.text = "Stop" if on else "Start talking"
        self.cancel_button.visible = on
        self.dom_nodes["clock"].classList.toggle("on", on)

    def _on(self, kind, text):
        text = str(text or "")
        if kind == "time":
            s = int(text)
            self.dom_nodes["clock"].textContent = "%d:%02d" % (s // 60, s % 60)
        elif kind == "live":
            self.dom_nodes["live"].textContent = text
        elif kind == "work":
            self.dom_nodes["clock"].classList.remove("on")
            self.rec_button.enabled = False
            self.say_label.text = text
        elif kind == "done":
            self._busy(False)
            if text.strip():
                self._show(text)
            else:
                self._back("Nothing was heard. Is the right microphone on?")
        elif kind == "error":
            has = bool(window.HL.memo.hasFile())
            self._back(text)
            if has:
                self._show("")
                self.note_label.text = text

    def _back(self, say):
        self._busy(False)
        self.where_part.visible = True
        self._set_way(self.way)
        self.dom_nodes["clock"].textContent = "0:00"
        self.say_label.text = say

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        window.HL.memo.cancel()
        self.dom_nodes["live"].textContent = ""
        self._back("Thrown away. Nothing was kept.")

    # ---------------------------------------------------------------- the words
    def _show(self, raw):
        self.talk_part.visible, self.text_part.visible = False, True
        self.raw_box.text = raw
        self.file_button.visible = bool(window.HL.memo.hasFile())
        self._tidy()

    def _tidy(self):
        raw = self.raw_box.text or ""
        r = write.tidy(raw)
        self.clean_box.text = r["text"]
        self.note_label.text = "" if not raw.strip() else "%s taken out, nothing added.%s" % (
            state.plural(r["removed"], "filler or repeat", "fillers and repeats") if r["removed"] else "Only capitals and full stops changed; no words",
            " It was longer than a post can be, so the end is missing here." if r["cut"] else "")

    @handle("tidy_button", "click")
    def tidy_button_click(self, **event_args):
        self._tidy()

    @handle("raw_box", "change")
    def raw_box_change(self, **event_args):
        if not (self.clean_box.text or "").strip():
            self._tidy()

    @handle("file_button", "click")
    def file_button_click(self, **event_args):
        window.HL.memo.saveFile()

    @handle("again_button", "click")
    def again_button_click(self, **event_args):
        window.HL.memo.cancel()
        self.talk_part.visible, self.text_part.visible = True, False
        self._back("")
        self._ways()

    @handle("ai_button", "click")
    def ai_button_click(self, **event_args):
        raw = (self.raw_box.text or "").strip()
        if not raw:
            state.toast("There are no words to clean up yet.", "error")
            return
        if not hl.ai_has():
            hl.ai_nudge("turn spoken words into a clean draft", "Only the written words go to Claude, never the sound.")
            return
        self.ai_button.enabled = self.open_button.enabled = False
        mine = self.clean_box.text
        try:
            txt = hl.plain(str(hl.ai_call("memo", raw, on_text=self._typing)).strip())
            self.clean_box.text = txt[:3000]
            new = write.added(txt, [raw])
            self.note_label.text = "You never said: %s. Check or take out." % ", ".join(new[:6]) if new else "No number or name in it that you didn't say. Check the rest against your words."
        except Exception as e:
            self.clean_box.text = mine
            self.note_label.text = hl.ai_error(e)
        finally:
            self.ai_button.enabled = self.open_button.enabled = True

    def _typing(self, full, delta=None):
        self.clean_box.text = str(full)

    @handle("open_button", "click")
    def open_button_click(self, **event_args):
        text = (self.clean_box.text or "").strip() or (self.raw_box.text or "").strip()
        if not text:
            state.toast("There are no words yet.", "error")
            return
        window.HL.memo.cancel()
        state.store_set("seed", {"text": text[:3000], "raw": self.raw_box.text or "", "lang": self.lang_dd.selected_value})
        router.go("studio", "new")

    def leave(self):
        if self.active:
            window.HL.memo.cancel()
