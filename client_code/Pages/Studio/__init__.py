import re
import time

from anvil import *
import anvil.js
import anvil.server
from anvil.js import window

from ._anvil_designer import StudioTemplate
from ... import hl, router, state, write


def blank():
    return {"id": None, "text": "", "first_comment": "", "pillar": "", "format": "text", "status": "draft",
            "scheduled_at": None, "notes": "", "metrics": {}}


class Studio(StudioTemplate):
    """#studio[/<post id>|new] (Operate; the home page): the editor with a live feed preview cut at the "see more" fold
    (desktop/phone), the post check with fixes, hook lab, structures, AI with the person's own key, first comment,
    notes, pillar and format; autosave, schedule (a reminder: it never posts by itself), post (official API button
    when LinkedIn is connected, else copy and open LinkedIn), mark as posted, results, carousel, delete.
    A new post can be seeded from Ideas, Lab or Start: state.store_set("seed", {text, pillar, idea, source, lang, raw}).
    What isn't the post itself (sources, kept lines, spoken words, the text before a rewrite) goes through save_work.
    Saves carry the `rev` they started from: another tab's words are never overwritten without asking."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.mode, self.expanded, self.dirty, self._timer = "desktop", False, False, None
        self._saving, self._pending = False, {}   # work that waits for the post to have an id
        self.ws: dict = hl.load() or {"profile": {}, "posts": [], "ideas": [], "linkedin": {}}
        pid = args[0] if args else None
        post = None
        if pid and pid != "new":
            post = next((p for p in self.ws["posts"] if p["id"] == pid), None)
            if post is None:
                state.toast("That post isn't here anymore.", "error")
        elif not pid:
            post = next((p for p in self.ws["posts"] if p["status"] == "draft"), None)
        self.post = dict(post) if post else blank()
        seed = state.store_get("seed", None)
        if seed and (not pid or pid == "new"):
            state.store_set("seed", None)
            self.post = blank()
            self.post["text"] = seed.get("text") or ""
            self.post["pillar"] = seed.get("pillar") or ""
            self.post["source_id"] = seed.get("source")
            self.post["lang"] = seed.get("lang") or ""
            if seed.get("raw"):
                self._pending["raw"] = seed["raw"]
            if seed.get("idea"):
                state.store_set("seedIdea", seed.get("idea"))
        self.checks_panel.add_event_handler("x-fix", self._fix)
        self.preview.on_expand = self._expanded
        self.original.on_line = self._starter
        self.original.on_ai = self._ai_fresh
        self.twin.on_same, self.twin.on_unlink = self._same, self._unlink
        state.set_control_attr(self.text_box, "aria-label", "Your post")
        state.set_control_attr(self.fc_box, "aria-label", "First comment")
        state.set_control_attr(self.notes_box, "aria-label", "Notes")
        state.set_control_attr(self.fc_box, "rows", 2)
        state.set_control_attr(self.notes_box, "rows", 2)
        self._keys = anvil.js.report_exceptions(self._key)
        window.document.addEventListener("keydown", self._keys)
        self.draw()
        if self.post["text"] and not self.post["id"]:
            self._queue_save()

    # ---------------------------------------------------------------- drawing
    def draw(self):
        p, ws = self.post, self.ws
        li = ws.get("linkedin") or {}
        due = hl.due(ws, but=p.get("id"))
        self.due_bar.visible = bool(due)
        if due:
            self.due_text.text = "%s due now: “%s”" % (state.plural(len(due), "post"), hl.hook(due[0]["text"])[:70])
            state.set_attr(self.due_link, "href", router.href("studio", due[0]["id"]))
        rv = ((ws.get("reviews") or {}).get(p.get("id")) or {}) if p.get("status") != "posted" else {}
        said = hl.review_text(rv)
        self.review_bar.visible = bool(said)
        if said:
            self.review_label.text = said[1] + ((": “%s”" % rv["note"]) if rv.get("note") else ".")
        said_ul = self.dom_nodes["said"]
        said_ul.textContent = ""
        for x in rv.get("lines") or []:
            row = window.document.createElement("li")
            row.textContent = "“%s” %s" % (x["text"][:120], x["note"])
            said_ul.appendChild(row)
        self.rule_button.visible = rv.get("state") == "changes" and bool(rv.get("note") or rv.get("lines"))
        self._draw_rules()
        src = next((x for x in ws["posts"] if x["id"] == p.get("source_id")), None) if p.get("source_id") else None
        self.original.draw(src, p)
        self._draw_more()
        self.page_title.text = "Edit your post" if p.get("id") else "Write a post"
        self.status_line.text = hl.status_label(p.get("status")) if p.get("id") else "New post"
        pillars = (ws.get("profile") or {}).get("pillars") or []
        self.pillar_dd.items = [("No pillar", "")] + [(x["name"], x["id"]) for x in pillars]
        self.pillar_dd.selected_value = p.get("pillar") if any(x["id"] == p.get("pillar") for x in pillars) else ""
        self.format_dd.items = [(v[0], k) for k, v in hl.formats().items()]
        self.format_dd.selected_value = p.get("format") or "text"
        state.set_control_attr(self.pillar_dd, "aria-label", "Content pillar")
        state.set_control_attr(self.format_dd, "aria-label", "Format")
        self.when_label.visible = p.get("status") == "scheduled"
        self.when_label.text = "⏰ " + hl.fmt_datetime(p.get("scheduled_at")) if p.get("scheduled_at") else ""
        self.posted_badge.visible = p.get("status") == "posted"
        self.posted_badge.text = "✓ Posted " + hl.fmt_date(p.get("posted_at")) if p.get("posted_at") else "✓ Posted"
        self.save_label.text = "Saved" if p.get("id") else "Not saved yet"
        self.ai_button.text = "AI" if hl.ai_has() else "AI (add key)"
        self.text_box.text = p.get("text") or ""
        self.fc_box.text = p.get("first_comment") or ""
        self.notes_box.text = p.get("notes") or ""
        if p.get("first_comment"):
            self.dom_nodes["fc_details"].setAttribute("open", "")
        if p.get("notes"):
            self.dom_nodes["notes_details"].setAttribute("open", "")
        posted = p.get("status") == "posted"
        self.schedule_button.text = "Reschedule" if p.get("status") == "scheduled" else "Schedule"
        self.post_button.visible = not posted
        c = hl.client()
        self.post_button.text = "Copy for %s" % c["name"].split(" ")[0] if c else "Post now" if li.get("connected") else "Post on LinkedIn"
        self.metrics_button.visible = posted
        fresh = posted and bool(p.get("posted_at")) and hl.now_ms() - hl.time_ms(p.get("posted_at")) < 24 * 3600 * 1000
        self.launch_button.visible = bool(fresh)
        self.markposted_button.visible = not posted and bool(p.get("id"))
        self.delete_button.visible = bool(p.get("id"))
        self.update()

    def update(self):
        t = self.post.get("text") or ""
        c = hl.check(t, self.post.get("first_comment") or "")
        n = len(t)
        self.count_label.text = "{:,} / 3,000".format(n)
        self.bar.classes["over"] = n > 3000
        self.dom_nodes["bar_fill"].style.width = "%.1f%%" % min(100, 100.0 * n / 3000)
        words = c.get("words") or 0
        self.readtime_label.text = ("%s · ~%d s read" % (state.plural(words, "word"), max(1, round(words / 230.0 * 60)))) if words else ""
        self.original.update(t)
        self.start_hint.visible = not t.strip() and not self.post.get("source_id")
        self.struct_button.visible = len(t.strip()) < 200   # an outline is for an empty page
        me = hl.author()
        self.mode_desktop.classes["on"] = self.mode == "desktop"
        self.mode_mobile.classes["on"] = self.mode == "mobile"
        self.preview.draw(t, {"name": me.get("name"), "headline": hl.headline(self.ws), "mode": self.mode,
                              "expanded": self.expanded, "format": self.post.get("format")})
        has = bool(t.strip())
        self.score_ring.visible = has
        if has:
            self.score_ring.set(c["score"])
            s = c["score"]
            self.score_title.text = "Ready to go" if s >= 80 else "Nearly there" if s >= 55 else "Needs work"
            todo = len([i for i in c["items"] if i["level"] != "good"])
            self.score_text.text = "%s This rates the writing. It can't predict reach." % (state.plural(todo, "suggestion") + "." if todo else "Nothing to fix.")
            self.checks_panel.items = c["items"]
            plain, claims, open_ = write.review(t, self.post.get("work"))
            say = ([state.plural(plain, "line") + " to make plainer"] if plain else []) + (
                ["%s, %s" % (state.plural(claims, "claim"), "all with a source" if not open_ else "%d without a source" % open_)] if claims else [])
            self.lines_part.visible = bool(say)
            self.lines_label.text = (". ".join(say) + ".") if say else ""
        else:
            self.lines_part.visible = False
            self.score_title.text = "Post check"
            self.score_text.text = ("Write a few lines and Hookline checks the hook, the fold, readability, links, "
                                    "hashtags and AI-sounding phrases.")
            self.checks_panel.items = []
        self._update_voice(t)

    def _draw_more(self):
        """The other-language band, the languages row and the row with the earlier text."""
        p = self.post
        self.twin.draw(p, self.ws["posts"])
        n = len(self.twin.others)
        self.dom_nodes["lang_note"].textContent = "%s linked" % state.plural(n, "version") if n else "English, Québec, France"
        self.version_button.visible = n < 2
        from ...Dialogs.ShareRewrite import befores
        have = befores(p, self.ws["posts"]) if p.get("id") else []
        self.was_part.visible = bool(have)
        entry = (self.ws.get("gallery") or {}).get(p.get("id"))
        if have:
            self.dom_nodes["was"].textContent = have[0][2]
            self.dom_nodes["was_note"].textContent = {"asking": "waiting for your client's yes", "waiting": "sent in, not public yet", "public": "public",
                                                      "refused": "not published"}.get((entry or {}).get("state"), have[0][0].lower())
        self.share_button.visible = bool(have) and not p.get("is_demo")
        self.share_button.text = "See what you shared" if entry else "Share before and after"

    # ---------------------------------------------------------------- work beside the post
    def save_work(self, change):
        """Sources, kept lines, spoken words, the text before a rewrite. Returns True when it is stored (or waits for the first save)."""
        if not self.post.get("id"):
            if not self.save():
                self._pending.update(change)
                return False
        if not self.post.get("id"):
            return False
        r = state.call("save_work", self.post["id"], change)
        if not r:
            return False
        self.post["work"] = r["work"]
        for x in self.ws["posts"]:
            if x["id"] == self.post["id"]:
                x["work"] = r["work"]
        self.update()
        return True

    def _keep_before(self, old):
        """The first text before any rewrite is worth keeping: it is the "before" of a before-and-after."""
        if len((old or "").strip()) >= 40 and not (self.post.get("work") or {}).get("before") and self.save_work({"before": old}):
            self._draw_more()

    def _same(self):
        self.save()
        marks = {p["id"]: p["mark"] for p in self.twin.others}
        marks[self.post["id"]] = self.post["mark"]
        r = state.call("versions_match", self.post["id"], marks)
        if r:
            self._took(r["posts"])
            state.toast("One of them changed a moment ago. Read them again." if r["changed"] else "Noted. You hear about it when one of them changes.",
                        "error" if r["changed"] else "ok")

    def _unlink(self):
        if confirm("Both posts stay. They just stop warning each other.", title="Unlink the versions?", buttons=[("Cancel", False), ("Unlink", True)], role="app-dialog"):
            r = state.call("unlink_version", self.post["id"])
            if r:
                self._took(r["posts"])

    def _took(self, posts):
        """Fresh copies of linked posts from the server; the words being typed here stay."""
        for p in posts:
            hl.put_post(p)
            self.ws["posts"] = [p if x["id"] == p["id"] else x for x in self.ws["posts"]]
            if p["id"] == self.post.get("id"):
                for k in ("pair", "pair_seen", "lang", "rev", "mark"):
                    self.post[k] = p[k]
        self._draw_more()

    def _update_voice(self, t):
        """The "Sounds like you" card: the draft against your past posts and banned words, plus AI-ish patterns."""
        voice = (self.ws.get("profile") or {}).get("voice") or {}
        try:
            vm: dict = hl.voice_match(t, voice)
        except Exception as e:  # the check must never stop the editor
            print("voice match failed: %r" % e)
            vm = {"score": 0, "ready": False, "samples": 0, "items": []}
        has = bool(t.strip())
        self.voice_note.visible = not vm.get("ready")
        self.voice_ring.visible = has
        self.voice_title.text = "Sounds like you" if vm.get("ready") else "Sounds human"
        if has:
            self.voice_ring.set(vm["score"], "Sounds like you" if vm.get("ready") else "Sounds human")
            todo = len([i for i in vm["items"] if i["level"] != "good"])
            base = ("Compared with your %s." % state.plural(vm.get("samples") or 0, "past post")) if vm.get("ready") \
                else "Checked for patterns readers link with AI."
            self.voice_text.text = base + ((" %s to look at." % state.plural(todo, "thing")) if todo else " Nothing to change.")
            self.voice_panel.items = vm["items"]
        else:
            self.voice_text.text = ("LinkedIn shows generic, AI-sounding posts to fewer people. This card checks that your "
                                    "draft still sounds like a person: you.")
            self.voice_panel.items = []

    def _expanded(self):
        self.expanded = True

    def mode_desktop_click(self, event):
        self.mode, self.expanded = "desktop", False
        self.update()

    def mode_mobile_click(self, event):
        self.mode, self.expanded = "mobile", False
        self.update()

    # ---------------------------------------------------------------- editing + autosave
    def _read_fields(self):
        self.post["text"] = self.text_box.text or ""
        self.post["first_comment"] = self.fc_box.text or ""
        self.post["notes"] = self.notes_box.text or ""
        self.post["pillar"] = self.pillar_dd.selected_value or ""
        self.post["format"] = self.format_dd.selected_value or "text"

    @handle("text_box", "change")
    def text_box_change(self, **event_args):
        self._read_fields()
        self.update()
        self._queue_save()

    @handle("fc_box", "change")
    def fc_box_change(self, **event_args):
        self._read_fields()
        self.update()
        self._queue_save()

    @handle("notes_box", "change")
    def notes_box_change(self, **event_args):
        self._read_fields()
        self._queue_save()

    @handle("pillar_dd", "change")
    def pillar_dd_change(self, **event_args):
        self._read_fields()
        self._queue_save()

    @handle("format_dd", "change")
    def format_dd_change(self, **event_args):
        self._read_fields()
        self.update()
        self._queue_save()

    def _queue_save(self):
        self.dirty = True
        self.save_label.text = "Editing…"
        if self._timer is not None:
            window.clearTimeout(self._timer)
        self._timer = window.setTimeout(self._autosave, 1400)

    def _autosave(self):
        self._timer = None
        self.save()

    def save(self, extra=None, loud=False):
        """Save the post (quietly unless loud). Returns the server reply, or None. One save at a time: a timer that fires while
        another save is on its way waits for it, so a new post is never created twice."""
        while self._saving:
            time.sleep(0.05)
        self._saving = True
        try:
            return self._save(extra, loud)
        finally:
            self._saving = False

    def _two_versions(self, theirs):
        """Another tab or device saved this post meanwhile. True = keep what is here."""
        same = all((self.post.get(k) or "") == (theirs.get(k) or "") for k in ("text", "first_comment", "notes", "pillar", "format"))
        return True if same else confirm("It was changed in another tab or on another device after you opened it here.\n\nThe other one starts: “%s”\n\nYours starts: “%s”" % (
            hl.hook(theirs["text"])[:120], hl.hook(self.post["text"])[:120]), title="Two versions of this post",
            buttons=[("Take the other one", False), ("Keep mine", True)], role="app-dialog")

    def _save(self, extra, loud):
        if self._timer is not None:
            window.clearTimeout(self._timer)
            self._timer = None
        self._read_fields()
        if not self.post["text"].strip() and not self.post.get("id"):
            return {"post": self.post}
        body = dict(self.post)
        body.update(extra or {})
        body["base"] = self.post.get("rev")
        if not body.get("status") or body.get("status") == "idea":
            body["status"] = "draft"
        self.save_label.text = "Saving…"
        try:
            r = state.call("save_post", body, hl.client_id()) if loud else anvil.server.call_s("save_post", body, hl.client_id())
        except Exception:
            self.save_label.text = "Not saved"
            if loud:
                raise
            return None
        if not r or r.get("ok") is False:
            self.save_label.text = "Not saved"
            return None
        if r.get("conflict"):
            keep = self._two_versions(r["post"])
            if keep is None:
                self.save_label.text = "Not saved: two versions"
                return None
            theirs = r["post"]
            if keep:
                self.post["rev"] = theirs["rev"]
                return self._save(extra, loud)
            mine = self.post["text"]
            self.post, self.dirty = dict(theirs), False
            hl.put_post(theirs)
            self.draw()
            hl.copy(mine, "Yours is on the clipboard, in case you want a line from it.")
            return None
        is_new = not self.post.get("id")
        keys = ("text", "first_comment", "notes", "pillar", "format")
        local = {k: self.post.get(k) for k in keys}
        self.dirty = any((local[k] or "") != (r["post"].get(k) or "") for k in keys)
        self.post = dict(r["post"])
        self.post.update(local)
        self.save_label.text = "Editing…" if self.dirty else "Saved"
        if is_new:
            router.replace("studio", self.post["id"])
            self.page_title.text, self.status_line.text = "Edit your post", hl.status_label(self.post.get("status"))
            self.delete_button.visible = self.markposted_button.visible = True
            seed = state.store_get("seedIdea", None)
            if seed:
                state.store_set("seedIdea", None)
                try:
                    anvil.server.call_s("set_idea_used", seed, True)
                except Exception:
                    pass
        hl.put_post(r["post"])
        self.ws["posts"] = [r["post"] if x["id"] == r["post"]["id"] else x for x in self.ws["posts"]] if not is_new else [r["post"]] + [
            x for x in self.ws["posts"] if x["id"] != r["post"]["id"]]
        if self._pending:
            change, self._pending = self._pending, {}
            w = anvil.server.call_s("save_work", self.post["id"], change)
            if w and w.get("ok"):
                self.post["work"] = r["post"]["work"] = w["work"]
            self._draw_more()
        elif self.twin.others:
            self._draw_more()
        return r

    def set_text(self, text, focus=False):
        self.post["text"] = text
        self.text_box.text = text
        self.update()
        self._queue_save()
        if focus:
            self.text_box.focus()

    def _starter(self, line):
        """A starter line from "The original": into an empty draft, or under what's there."""
        t = self.post.get("text") or ""
        self.set_text(t.rstrip() + "\n\n" + line if t.strip() else line + "\n\n", True)

    def _ai_fresh(self, source):
        if not hl.ai_has():
            self.ai_button_click()
            return
        from ...Dialogs.AiWrite import AiWrite
        result = alert(AiWrite(text=self.post.get("text") or "", source=source), buttons=[], role=["app-dialog", "wide"], large=True)
        if result:
            old = self.post.get("text")
            self.set_text(result, True)
            self._keep_before(old)

    def _draw_rules(self):
        rules = ((self.ws.get("profile") or {}).get("voice") or {}).get("rules") or []
        self.rules_part.visible = bool(rules)
        ul = self.dom_nodes["rules_list"]
        ul.textContent = ""
        for r in rules:
            li = window.document.createElement("li")
            li.textContent = r
            ul.appendChild(li)

    @handle("rule_button", "click")
    def rule_button_click(self, **event_args):
        from ...Dialogs.KeepRule import KeepRule
        rv = (self.ws.get("reviews") or {}).get(self.post.get("id")) or {}
        prof = alert(KeepRule(note=rv.get("note") or (rv.get("lines") or [{}])[0].get("note") or "", who=(self.ws.get("client") or {}).get("name") or ""), buttons=[], role="app-dialog")
        if prof:
            self.ws["profile"] = prof
            self._draw_rules()
            state.toast("Kept. It shows next to every draft now.", "ok")

    @handle("stop_button", "click")
    def stop_button_click(self, **event_args):
        rv = (self.ws.get("reviews") or {}).get(self.post.get("id")) or {}
        if rv.get("token") and confirm("The link stops working for every post in it. Answers you already have go away.", title="Stop sharing?",
                                       buttons=[("Cancel", False), ("Stop sharing", True)], role="app-dialog"):
            if state.call("close_review", rv["token"]) is not None:
                state.toast("The link is closed", "ok")
                self.save()
                self.ws = hl.load() or self.ws
                self.draw()

    def replace_hook(self, line):
        t = self.post.get("text") or ""
        if not t.strip():
            self.set_text(line + "\n\n", True)
        else:
            lines = t.split("\n")
            lines[0] = line
            self.set_text("\n".join(lines), True)

    def _fix(self, fix=None, **event_args):
        t = self.post.get("text") or ""
        if fix == "plain":
            self.set_text(hl.plain(t))
        elif fix == "link":
            links = re.findall(r"https?://\S+", t)
            fc = self.post.get("first_comment") or ""
            self.post["first_comment"] = (fc + "\n" if fc else "") + "\n".join(links)
            self.fc_box.text = self.post["first_comment"]
            self.dom_nodes["fc_details"].setAttribute("open", "")
            body = re.sub(r"[ \t]+\n", "\n", re.sub(r"\s*https?://\S+", "", t))
            if not re.search(r"(?i)(link|comment)", t):
                body += "\n\n(Link in the first comment.)"
            self.set_text(body)
            state.toast("Moved to the first comment", "ok")

    def _key(self, event):
        if (getattr(event, "ctrlKey", False) or getattr(event, "metaKey", False)) and str(getattr(event, "key", None)).lower() == "s":
            node = anvil.js.get_dom_node(self)
            if node.contains(window.document.activeElement):
                event.preventDefault()
                if self.save(None, True):
                    state.toast("Saved", "ok")

    def leave(self):
        window.document.removeEventListener("keydown", self._keys)
        if self.dirty:
            self.save()

    # ---------------------------------------------------------------- buttons
    @handle("new_button", "click")
    def new_button_click(self, **event_args):
        self.save()
        router.go("studio", "new")

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        if not (self.text_box.text or "").strip():
            state.toast("Write something first.", "error")
            return
        if self.save(None, True):
            state.toast("Saved", "ok")
            self.draw()

    @handle("hooklab_button", "click")
    def hooklab_button_click(self, **event_args):
        from ...Dialogs.HookLab import HookLab
        line = alert(HookLab(text=self.post.get("text") or ""), buttons=[], role=["app-dialog", "wide"], large=True)
        if line:
            self.replace_hook(line)
            state.toast("First line replaced. Ctrl+Z undoes it.", "ok")

    @handle("struct_button", "click")
    def struct_button_click(self, **event_args):
        from ...Dialogs.Structures import Structures
        key = alert(Structures(), buttons=[], role="app-dialog")
        if key:
            sk = hl.structure_text(key)
            t = self.post.get("text") or ""
            self.set_text(t.rstrip() + "\n\n" + sk if t.strip() else sk, True)

    @handle("ai_button", "click")
    def ai_button_click(self, **event_args):
        if not hl.ai_has():
            from ...Dialogs.AiNudge import AiNudge
            alert(AiNudge(title="AI writing, with your own key", what="draft posts, rewrite in your voice and write hooks",
                          note="Why your own key? It keeps Hookline free for everyone, your drafts go straight from your "
                               "browser to Anthropic, and you only pay for what you use (usually under a cent per post)."),
                  buttons=[], role="app-dialog")
            return
        from ...Dialogs.AiWrite import AiWrite
        result = alert(AiWrite(text=self.post.get("text") or ""), buttons=[], role=["app-dialog", "wide"], large=True)
        if result:
            old = self.post.get("text")
            self.set_text(result, True)
            self._keep_before(old)
            state.toast("Done. Ctrl+Z in the editor brings back your version.", "ok")

    @handle("lines_button", "click")
    def lines_button_click(self, **event_args):
        from ...Dialogs.LineCheck import LineCheck
        old = self.post.get("text")
        if not self.post.get("id") and not self.save():
            return
        alert(LineCheck(host=self), buttons=[], role=["app-dialog", "wide"], large=True)
        if self.post.get("text") != old:
            self._keep_before(old)

    @handle("talk_button", "click")
    def talk_button_click(self, **event_args):
        if not (self.text_box.text or "").strip():
            state.toast("Write the post first: the conversation starts from it.", "error")
            return
        from ...Dialogs.Conversation import Conversation
        r = alert(Conversation(post=self.post), buttons=[], role=["app-dialog", "wide"], large=True)
        if r and r.get("first"):
            fc = (self.fc_box.text or "").rstrip()
            self.fc_box.text = fc + "\n" + r["first"] if fc else r["first"]
            self.fc_box_change()
        elif r and "replies" in r and self.save_work({"replies": r["replies"]}):
            state.toast("Kept. You'll find them on the First hour page once the post is out.", "ok")

    @handle("version_button", "click")
    def version_button_click(self, **event_args):
        if not (self.text_box.text or "").strip():
            state.toast("Write the post first.", "error")
            return
        if not self.save(None, True):
            return
        from ...Dialogs.Versions import Versions
        v = alert(Versions(post=self.post, ws=self.ws, taken=[p["lang"] for p in self.twin.others]), buttons=[], role=["app-dialog", "wide"], large=True)
        if not v:
            return
        r = state.call("make_version", self.post["id"], v["own_lang"], v["lang"], v["text"], v["first_comment"])
        if r:
            self.ws["posts"] = [r["post"]] + [p for p in self.ws["posts"] if p["id"] != r["post"]["id"]]
            self._took([r["source"], r["post"]])
            state.toast("You already had one in that language. Here it is." if r["exists"] else "Made, as its own draft. Read them side by side once.", "ok")

    @handle("share_button", "click")
    def share_button_click(self, **event_args):
        if not self.save(None, True):
            return
        from ...Dialogs.ShareRewrite import ShareRewrite
        alert(ShareRewrite(post=self.post, ws=self.ws), buttons=[], role=["app-dialog", "wide"], large=True)
        self._draw_more()

    @handle("carousel_button", "click")
    def carousel_button_click(self, **event_args):
        if not (self.text_box.text or "").strip():
            state.toast("Write the post first: slides start from it.", "error")
            return
        if self.save(None, True):
            router.go("carousel", self.post["id"])

    @handle("schedule_button", "click")
    def schedule_button_click(self, **event_args):
        if not (self.text_box.text or "").strip():
            state.toast("Write something first.", "error")
            return
        from ...Dialogs.Schedule import Schedule
        r = alert(Schedule(post=self.post, posts=self.ws["posts"]), buttons=[], role="app-dialog")
        if not r:
            return
        if r.get("action") == "unschedule":
            if self.save({"status": "draft", "scheduled_at": None}, True):
                state.toast("Back to drafts")
                self.draw()
        elif r.get("when"):
            if self.save({"status": "scheduled", "scheduled_at": r["when"]}, True):
                state.toast("Scheduled for %s. We'll remind you." % hl.fmt_datetime(self.post.get("scheduled_at")), "ok")
                self.draw()

    @handle("post_button", "click")
    def post_button_click(self, **event_args):
        if not (self.text_box.text or "").strip():
            state.toast("Write something first.", "error")
            return
        from ...Dialogs.PostIt import PostIt
        action = alert(PostIt(post=self.post, ws=self.ws), buttons=[], role=["app-dialog", "wide"], large=True)
        if action == "copyclient":
            if self.save() is not None:
                hl.copy(self.post["text"], "Copied. Send it to them, then mark it as posted once it's up.")
        elif action == "copyopen":
            if self.save() is not None:
                hl.open_linkedin(self.post["text"])
                window.setTimeout(self._ask_posted, 600)
        elif action == "api":
            if self.save() is None:
                return
            r = state.call("li_post", self.post["id"])
            if r:
                self.post = dict(r["post"])
                hl.put_post(r["post"])
                state.toast("Posted on LinkedIn.", "ok")
                if self.post.get("first_comment"):
                    hl.copy(self.post["first_comment"], "First comment copied: paste it under your post.")
                self.dirty = False
                router.go("launch", self.post["id"])
        elif action == "apicar":
            if self.save() is None:
                return
            p2 = hl.post_carousel(self.post)
            if p2:
                self.post = dict(p2)
                self.dirty = False
                router.go("launch", self.post["id"])

    def _ask_posted(self):
        self.markposted_button_click()

    @handle("markposted_button", "click")
    def markposted_button_click(self, **event_args):
        from ...Dialogs.MarkPosted import MarkPosted
        url = alert(MarkPosted(post=self.post), buttons=[], role="app-dialog")
        if url is None:
            return
        if self.save() is None:
            return
        r = state.call("mark_posted", self.post["id"], url)
        if r:
            self.post = dict(r["post"])
            hl.put_post(r["post"])
            state.toast("Nice. Now the first hour: replies count most.", "ok")
            self.dirty = False
            router.go("launch", self.post["id"])

    @handle("launch_button", "click")
    def launch_button_click(self, **event_args):
        if self.post.get("id"):
            router.go("launch", self.post["id"])

    @handle("metrics_button", "click")
    def metrics_button_click(self, **event_args):
        from ...Dialogs.Metrics import Metrics
        v = alert(Metrics(post=self.post), buttons=[], role="app-dialog")
        if not v:
            return
        if v.get("enquiry"):
            hl.add_enquiry(self.post["id"])
            return
        r = state.call("save_metrics", self.post["id"], v, v.get("url"))
        if r:
            self.post = dict(r["post"])
            hl.put_post(r["post"])
            state.toast("Saved", "ok")

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("This can't be undone.", title="Delete this post?", buttons=[("Cancel", False), ("Delete", True)],
                   role="app-dialog"):
            self.dirty = False
            if state.call("delete_post", self.post["id"]) is not None:
                state.toast("Deleted")
                router.go("posts")
