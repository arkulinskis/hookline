import json

from anvil import *
from anvil.js import window

from ._anvil_designer import InsightsTemplate
from ... import hl, lifetime, state

DOW = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]


def avg(a):
    return sum(a) / float(len(a)) if a else 0.0


def groups(posts, key_fn, label_fn):
    """[(label, the middle post's views, posts)] best first. Medians, so one runaway hit doesn't crown a whole group."""
    g: dict = {}
    for p in posts:
        k = key_fn(p)
        if k is None or k == "":
            continue
        g.setdefault(k, []).append(p["metrics"]["impressions"])
    return sorted([(label_fn(k), hl.median(v), len(v)) for k, v in g.items()], key=lambda r: -r[1])


def bars(rows, unit="views", small=None):
    if not rows:
        return []
    mx = max([r[1] for r in rows] + [1])
    best = max(r[1] for r in rows)
    return [{"label": r[0], "value": r[1], "n": r[2], "pct": 100.0 * r[1] / mx, "top": r[1] == best and len(rows) > 1,
             "unit": unit, "small": small if small is not None else "· %d" % r[2]} for r in rows]


def F(pre, b="", post=""):
    return {"pre": pre, "b": b, "post": post}


def findings(ws, posts):
    """What stands out in the posts with results. Middle posts, at least 3 on each side, and only gaps of 20% or more."""
    if len(posts) < 6:
        return [F("Log results for at least 6 posts and Hookline starts comparing them.")]
    out = []

    def split(test, key="impressions"):
        yes = [p["metrics"].get(key) or 0 for p in posts if test(p)]
        no = [p["metrics"].get(key) or 0 for p in posts if not test(p)]
        if len(yes) < 3 or len(no) < 3:
            return None
        a, b = hl.median(yes), hl.median(no)
        return (a, b, len(yes), len(no)) if a and b and max(a, b) >= 1.2 * min(a, b) else None

    for rows, pre in ((groups(posts, lambda p: p.get("format"), hl.format_label), ""),
                      (groups(posts, lambda p: p.get("pillar"), lambda k: (hl.pillar(ws, k) or {}).get("name") or k), "Your ")):
        rows = [r for r in rows if r[2] >= 3]
        if len(rows) >= 2 and rows[-1][1] and rows[0][1] >= 1.2 * rows[-1][1]:
            out.append(F(pre, "%s posts" % rows[0][0], ": %s views on the middle one (%d posts), against %s for %s (%d posts)." % (
                hl.fmt_num(rows[0][1]), rows[0][2], hl.fmt_num(rows[-1][1]), rows[-1][0].lower() if not pre else rows[-1][0], rows[-1][2])))
    tests = [("First lines of 60 characters or fewer", "longer ones", lambda p: len(hl.hook(p.get("text"))) <= 60, "impressions", "views"),
             ("Posts with a link in the text", "posts without", lambda p: "http://" in (p.get("text") or "") or "https://" in (p.get("text") or ""), "impressions", "views"),
             ("Posts that end on a question", "the others", lambda p: (p.get("text") or "").strip().endswith("?"), "comments", "comments")]
    for label, other, test, key, unit in tests:
        r = split(test, key)
        if r:
            out.append(F("", label, ": %s %s on the middle one (%d posts), against %s for %s (%d posts)." % (hl.fmt_num(r[0]), unit, r[2], hl.fmt_num(r[1]), other, r[3])))
    if not out:
        return [F("No gap of 20% or more between your groups yet. Keep your rhythm and look again next month.")]
    return out + [F("A gap this size can still be chance. The luck check below tells them apart.")]


class Insights(InsightsTemplate):
    """#insights (Operate): KPIs, impressions over time (SVG line chart engine, hl-media.js), findings, views by
    format / pillar / weekday, top posts, demographics, and the import of LinkedIn's own analytics export (read in the
    browser; only the numbers are saved). Example posts can be loaded and removed."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self._shown = False
        self.drop_empty.on_file = self.import_file
        self.drop_data.on_file = self.import_file
        self.land.on_again = self._again
        self.calls.on_change = self.reload
        self.reload()

    @handle("", "show")
    def form_show(self, **event_args):
        self._shown = True
        self._chart()

    def reload(self):
        self.ws: dict = hl.load() or {"profile": {}, "posts": []}
        self.draw()

    def draw(self):
        ws = self.ws
        an = ws.get("analytics")
        posted = [p for p in ws["posts"] if p["status"] == "posted" and p.get("posted_at")]
        for p in posted:
            p["_dow"] = int(window.Date(p["posted_at"]).getDay())
        with_m = [p for p in posted if (p.get("metrics") or {}).get("impressions")]
        has = bool(an or with_m)
        if with_m:
            self.land.draw(hl.landscape(ws))
        else:
            self.land.draw(hl.landscape_example(), example=True)
        self.calls.draw(ws)
        self.rmex_button.visible = bool(ws.get("has_examples"))
        self.empty_part.visible = not has
        self.data_part.visible = has
        if not has:
            return
        d = self.dom_nodes
        self.example_note.visible = bool((an and an.get("example")) or ws.get("has_examples"))
        now = hl.now_ms()
        last30 = [p for p in posted if now - hl.time_ms(p["posted_at"]) < 30 * 864e5]
        recent = sorted(with_m, key=lambda p: -hl.time_ms(p["posted_at"]))[:20]
        rates = [r for r in (hl.rate(p["metrics"]) for p in with_m) if r is not None]
        fol = sum(x.get("new") or 0 for x in (an.get("followers") or [])[-30:]) if an and an.get("followers") else None
        cad = (ws.get("profile") or {}).get("cadence") or 3
        d["k_posts"].textContent = str(len(last30))
        d["k_target"].textContent = " / %d" % round(cad * 30 / 7.0)
        d["k_posts_sub"].textContent = "Your target: %s a week" % cad
        d["k_views"].textContent = hl.fmt_num(hl.median([p["metrics"]["impressions"] for p in recent]))
        d["k_views_sub"].textContent = "The middle of your last %d" % min(20, len(with_m))
        d["k_rate"].textContent = "%.1f%%" % avg(rates) if rates else "–"
        total = an.get("followers_total") if an else None
        d["k_fol"].textContent = ("+%d" % fol) if fol is not None else (hl.fmt_num(total) if total else "–")
        d["k_fol_label"].textContent = "new followers, 30 days" if fol is not None else "followers"
        d["k_fol_sub"].textContent = (hl.fmt_num(total) + " total") if total else "From your export"
        d["chart_sub"].textContent = ("From your LinkedIn export, imported " + hl.ago(an.get("imported"))) if an else "Import your export to see daily numbers"
        d["find_sub"].textContent = "Patterns in your %s with results" % state.plural(len(with_m), "post")
        self.find_panel.items = findings(ws, with_m)
        wins = hl.winners(ws)[:4]
        self.win_part.visible = bool(wins)
        self.win_panel.items = wins
        again = hl.rewrites(ws)
        self.again_part.visible = bool(again)
        self.again_panel.items = again[:6]
        better = len([r for r in again if r["now"] > r["old"]])
        lead = "%d of %d rewrites got more views than the original." % (better, len(again)) if len(again) >= 3 \
            else "Too few pairs to say anything yet."
        d["again_sub"].textContent = lead + " The originals were picked because they did well, so expect most rewrites to land lower."
        ids = {p["id"] for p in (ws.get("profile") or {}).get("pillars") or []}
        self.topics_button.visible = bool(ids) and any(p.get("pillar") not in ids for p in posted)
        self.luck_label.visible = False
        self.luck_panel.items = []
        for rows, panel, empty in ((groups(with_m, lambda p: p.get("format"), hl.format_label), self.fmt_panel, self.fmt_empty),
                                   (groups(with_m, lambda p: p.get("pillar"), lambda k: (hl.pillar(ws, k) or {}).get("name") or k), self.pil_panel, self.pil_empty),
                                   (groups(with_m, lambda p: p.get("_dow"), lambda k: DOW[k]), self.day_panel, self.day_empty)):
            panel.items = bars(rows)
            empty.visible = not rows
        self.top_panel.items = sorted(with_m, key=lambda p: -p["metrics"]["impressions"])[:8]
        demo = (an or {}).get("demographics") or []
        self.demo_card.visible = bool(demo)
        self.demo_panel.items = bars([(x["value"], x["pct"], x["category"]) for x in demo[:8]], "%", "%")
        self._chart()

    def _chart(self):
        if not self._shown or not self.data_part.visible:
            return
        an = self.ws.get("analytics")
        box = self.dom_nodes["chart"]
        days = {}
        for p in self.ws["posts"]:
            if p["status"] == "posted" and p.get("posted_at"):
                days[hl.day_key(p["posted_at"])] = 1
        width = int(box.clientWidth or 0) or 760
        window.HLI.chart(box, json.dumps((an or {}).get("daily", [])[-90:] if an else []), json.dumps(days), width)

    def import_file(self, f):
        state.toast("Reading %s…" % window.HLI.fileName(f))
        try:
            summary = json.loads(window.HLI.readFile(f))
        except Exception:
            state.toast("Couldn't read that file. Is it the .xlsx from LinkedIn?", "error")
            return
        if not summary.get("daily") and not summary.get("top"):
            state.toast("That file had no dates with impressions, or post links. Use LinkedIn's Analytics → Export.", "error")
            return
        r = state.call("import_analytics", summary, hl.client_id())
        if r:
            state.toast("Imported %s and %s%s" % (state.plural(len(summary.get("daily") or []), "day"),
                                                  state.plural(len(summary.get("top") or []), "post"),
                                                  " (%d matched your posts)" % r["matched"] if r.get("matched") else ""), "ok")
            self.reload()

    @handle("import_button", "click")
    def import_button_click(self, **event_args):
        (self.drop_data if self.data_part.visible else self.drop_empty).open()

    @handle("examples_button", "click")
    def examples_button_click(self, **event_args):
        if state.call("add_examples", hl.client_id(), int(window.Date().getTimezoneOffset())):
            state.toast("Example posts loaded", "ok")
            self.reload()

    @handle("rmex_button", "click")
    def rmex_button_click(self, **event_args):
        if confirm("Your own posts, ideas and imports stay.", title="Remove the example posts?",
                   buttons=[("Cancel", False), ("Remove", True)], role="app-dialog"):
            if state.call("remove_examples", hl.client_id()) is not None:
                state.toast("Examples removed")
                self.reload()

    def _again(self, post_id):
        post = next((p for p in self.ws["posts"] if p["id"] == post_id), None)
        if post:
            hl.write_again(post)

    @handle("past_button", "click")
    def past_button_click(self, **event_args):
        from ...Dialogs.BringPosts import BringPosts
        if alert(BringPosts(), buttons=[], role="app-dialog"):
            self.reload()

    @handle("past_empty_button", "click")
    def past_empty_button_click(self, **event_args):
        self.past_button_click()

    @handle("topics_button", "click")
    def topics_button_click(self, **event_args):
        from ...Dialogs.Topics import Topics
        if alert(Topics(ws=self.ws), buttons=[], role="app-dialog"):
            self.reload()

    @handle("luck_button", "click")
    def luck_button_click(self, **event_args):
        if not lifetime.gate("The luck check"):
            return
        r = state.call("luck_check", hl.client_id(), int(window.Date().getTimezoneOffset()))
        if not r:
            return
        rows = r["rows"]
        self.luck_label.visible = True
        if r["posts"] < r["needed"]:
            self.luck_label.text = "It needs %d posts with numbers. You have %d." % (r["needed"], r["posts"])
        elif not rows:
            self.luck_label.text = "Your posts are too alike to compare: every habit needs at least a few posts with it and without it."
        else:
            clear = len([x for x in rows if x["verdict"] == "clear"])
            self.luck_label.text = "%s checked on %d posts. %s A pattern is still not a cause: topic and timing play in." % (
                state.plural(len(rows), "habit"), r["posts"], "%d held up." % clear if clear else "None held up yet, which is normal under about 40 posts.")
        self.luck_panel.items = rows
