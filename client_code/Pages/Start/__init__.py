import json

from anvil import *
from anvil.js import window

from ._anvil_designer import StartTemplate
from ... import hl, router, state, write


class Start(StartTemplate):
    """#start/question and #start/memo (Operate): two ways past the empty page.

    A client's question: names and private details are taken out in the browser (write.privacy), then three angles, each with
    three questions that draw out the person's own words; the draft is their answers in order, [brackets] where they said
    nothing. With their Claude key: three full drafts from the same answers, and every number or name they didn't give is flagged.
    Nothing typed here is saved until "Open as a draft", and then only the cleaned draft.
    A voice memo: Components/Memo."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        memo = bool(args) and args[0] == "memo"
        self.ws: dict = hl.ws() or hl.load() or {"profile": {}, "posts": []}
        self.page_title.text = "Start by talking" if memo else "Start from a question"
        self.page_sub.text = "Say it the way you'd tell a colleague. You get your own words back, tidied." if memo else \
            "If one client asked, others are wondering. Paste it, then answer in your own words."
        state.heading(self.page_title, 1)
        for el, on in ((self.tab_question, not memo), (self.tab_memo, memo)):
            el.classes["on"] = on
            if on:
                state.set_attr(el, "aria-current", "page")
        self.question_part.visible, self.memo_part.visible = not memo, memo
        self.memo.active = memo
        self.angles_part.visible = False
        self.names, self.answers, self.ai_posts = [], {"answer": ["", "", ""], "story": ["", "", ""], "opinion": ["", "", ""]}, {}
        self.angle, self.list, self.found = "answer", [], []
        for box, label, rows in ((self.ask_box, "The question", 5), (self.clean_box, "What goes on from here", 4)):
            state.set_control_attr(box, "aria-label", label)
            state.set_control_attr(box, "rows", rows)
            state.set_control_attr(box, "maxlength", 4000)
        state.live(self.flag_label)
        self.maybe_panel.add_event_handler("x-out", self._take_out)
        self.angles_panel.add_event_handler("x-angle", self._pick)
        if memo:
            self.memo.setup(self.ws)

    # ---------------------------------------------------------------- the question
    def _known(self):
        """Names that never pass: this person's client workspaces and the client whose workspace is open."""
        r = state.call_quiet("list_clients")
        names = [c.get("name") or "" for c in (r or {}).get("clients") or []]
        c = hl.client()
        return names + ([c["name"]] if c else [])

    @handle("find_button", "click")
    def find_button_click(self, **event_args):
        text = (self.ask_box.text or "").strip()
        if len(text) < 8:
            state.toast("Paste the question first.", "error")
            self.ask_box.focus()
            return
        self.names = self._known()
        p = write.privacy(text, self.names)
        self.clean_box.text = p["clean"]
        self.ask_box.text = ""   # the original goes: from here on only the cleaned text exists
        self.found = p["found"]
        self._taken(p["maybe"])
        self.paste_part.visible, self.angles_part.visible = False, True
        self.ai_posts = {}
        self._angles()
        self.clean_box.scroll_into_view()

    def _taken(self, maybe):
        kinds = {"name": "a name or place", "company": "a company", "email": "an email address", "phone": "a phone number", "link": "a link", "handle": "a profile name"}
        n = len(self.found)
        self.taken_label.text = "Taken out: %s. Check that nothing else points to them." % state.plural(n, "detail") if n else \
            "No names or email addresses found. Check it yourself too: a job title or a town can point to one person."
        ul = self.dom_nodes["taken_list"]
        ul.textContent = ""
        for f in self.found:
            li = window.document.createElement("li")
            li.textContent = "%s (%s)" % (f["text"], kinds.get(f["kind"], "private"))
            ul.appendChild(li)
        self.maybe_part.visible = bool(maybe)
        self.maybe_panel.items = maybe

    def _take_out(self, text="", **event_args):
        self.clean_box.text = (self.clean_box.text or "").replace(text, "[…]")
        self.maybe_panel.items = [m for m in self.maybe_panel.items if m["text"] != text]
        self.maybe_part.visible = bool(self.maybe_panel.items)
        self._angles()

    @handle("clean_box", "change")
    def clean_box_change(self, **event_args):
        self._angles()

    def again_click(self, event):
        self.paste_part.visible, self.angles_part.visible = True, False
        self.answers = {k: ["", "", ""] for k in self.answers}
        self.ai_posts = {}
        self.ask_box.focus()

    # ---------------------------------------------------------------- the angles
    def _question(self):
        return self.clean_box.text or ""

    def _angles(self):
        self.list = write.angles(self._question())
        self._cards()
        self._work()

    def _cards(self):
        self.angles_panel.items = [dict(a, on=a["key"] == self.angle, start=hl.hook(self.ai_posts.get(a["key"]) or a["start"]), ai=bool(self.ai_posts.get(a["key"])))
                                   for a in self.list]

    def _pick(self, key="answer", **event_args):
        self.angle = key
        k = state.focus_key()
        self._cards()
        state.refocus(self.angles_panel, k)
        self._work()

    def _work(self):
        a = next((x for x in self.list if x["key"] == self.angle), None)
        if not a:
            return
        self.angle_label.text = a["name"]
        state.heading(self.angle_label, 2)
        self.asks_panel.items = [{"ask": q, "text": self.answers[self.angle][i], "i": i, "host": self} for i, q in enumerate(a["asks"])]
        self.update()

    def answered(self, i, text):   # called by Items/AskBox
        self.answers[self.angle][i] = text
        self.update()

    def _answers(self, key):
        """The person's answers, without the names they typed (unless they untick the box)."""
        out = self.answers[key]
        return [write.privacy(x, self.names)["clean"] if x and self.names_check.checked else x for x in out]

    def _named(self):
        seen = []
        for lst in self.answers.values():
            for x in lst:
                for f in (write.privacy(x, self.names)["found"] if x else []):
                    if f["text"] not in seen:
                        seen.append(f["text"])
        return seen

    def text(self):
        ai = self.ai_posts.get(self.angle)
        return ai if ai else write.build(self.angle, self._question(), self._answers(self.angle))

    def update(self):
        named = self._named()
        self.names_part.visible = bool(named)
        self.names_check.text = "Take these out of my answers too: %s" % ", ".join(named[:5])
        ai = self.ai_posts.get(self.angle)
        t = self.text()
        self.dom_nodes["draft"].textContent = t
        self.dom_nodes["paper_head"].textContent = "Claude's draft" if ai else "Your draft so far"
        gaps = t.count("[")
        if ai:
            new = write.added(ai, [self._question()] + [x for lst in self.answers.values() for x in lst])
            self.flag_label.text = "You never said: %s. Check or take out." % ", ".join(new[:6]) if new else \
                "No number or name in it that you didn't give. %s" % ("%s still to fill in." % state.plural(gaps, "bracket") if gaps else "Read it as if a client wrote it about you.")
        else:
            done = len([x for x in self.answers[self.angle] if x.strip()])
            self.flag_label.text = "Every word here is yours or theirs." if done == 3 else \
                "%d of 3 answered. A few words each is enough; the brackets wait for you in the editor." % done
        self.mine_button.visible = bool(ai)
        self.ai_button.text = "Ask Claude again" if self.ai_posts else "Ask Claude for all three"
        self.dom_nodes["sent"].textContent = self._sent()

    def _sent(self):
        out = ["The question:", self._question().strip()]
        for a in self.list:
            out += ["", a["name"] + ":"] + (["- " + x for x in self._answers(a["key"]) if x.strip()] or ["- (nothing yet)"])
        return "\n".join(out)

    @handle("names_check", "change")
    def names_check_change(self, **event_args):
        self.update()

    @handle("mine_button", "click")
    def mine_button_click(self, **event_args):
        self.ai_posts = {}
        self._cards()
        self.update()

    @handle("ai_button", "click")
    def ai_button_click(self, **event_args):
        if not hl.ai_has():
            hl.ai_nudge("write three full drafts from your answers", "The three angles and your own words work without a key.")
            return
        if not any(x.strip() for lst in self.answers.values() for x in lst):
            state.toast("Answer at least one of the questions first. Without your words, it would be anybody's post.", "error")
            return
        self.ai_button.enabled = False
        self.flag_label.text = "Claude is writing three drafts…"
        try:
            got = hl.ai_call("question", self._question(), json.dumps({k: self._answers(k) for k in self.answers}))
            self.ai_posts = {x["kind"]: hl.plain(x["post"]).strip() for x in got if x.get("kind") in self.answers and (x.get("post") or "").strip()}
        except Exception as e:
            state.toast(hl.ai_error(e), "error")
        finally:
            self.ai_button.enabled = True
        self._cards()
        self.update()

    @handle("open_button", "click")
    def open_button_click(self, **event_args):
        state.store_set("seed", {"text": self.text()[:3000], "lang": ""})
        router.go("studio", "new")

    def leave(self):
        self.memo.leave()
