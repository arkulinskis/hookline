import json

from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import LandscapeTemplate
from ... import hl, router, state

MEASURES = [("views", "Views"), ("rate", "Engagement rate"), ("comments", "Comments")]


class Landscape(LandscapeTemplate):
    """Your posts as a landscape (theme/assets/hl-nd.js): one hill per post, height = a number you measured, colour = topic,
    left to right = time. A click on a hill, or Previous / Next, shows that post in the strip underneath.
    draw(data, example) takes hl.landscape(ws) or hl.landscape_example(). on_again(post id) runs for "Write it fresh"."""

    def __init__(self, **properties):
        self.on_again = None
        self.data: dict = {}
        self.example, self.view, self.cur, self._shown, self._tries = False, None, 0, False, 0
        super().__init__(**properties)
        self._picked = anvil.js.report_exceptions(self._pick)
        self.measure_panel.add_event_handler("x-seg", self._measure)
        state.live(self.say_label)

    def draw(self, data, example=False):
        self.data, self.example = data, example
        self.example_tag.visible = example
        self.key_panel.items = data["lanes"]
        posts = data["posts"]
        best = max(posts, key=lambda p: p["v"]["views"]) if posts else None
        self.cur = best["i"] if best else 0
        self._draw_measures()
        self._strip()
        self._mount()

    @handle("", "show")
    def form_show(self, **event_args):
        self._shown = True
        self._mount()

    @handle("", "hide")
    def form_hide(self, **event_args):
        self._shown = False
        if self.view is not None:
            self.view.dispose()
            self.view = None

    def _mount(self):
        if not self._shown or not self.data:
            return
        if not window.get("HLand"):  # the script is still loading
            self._tries += 1
            if self._tries < 40:
                window.setTimeout(self._mount, 150)
            return
        self.view = window.HLand.show(self.dom_nodes["stage"], json.dumps(self.data), self._picked)
        self.view.select(self.cur)
        self._scale()

    def _scale(self):
        step = float(window.HLand.step(json.dumps(self.data)))
        unit = {"views": "%s views" % hl.fmt_num(step), "rate": "%g%%" % step, "comments": "%s comments" % hl.fmt_num(step)}[self.data["measure"]]
        self.scale_label.text = "Each gold line is %s. Heights start at zero." % unit

    def _draw_measures(self):
        self.measure_panel.items = [{"key": k, "label": label, "on": k == self.data["measure"]} for k, label in MEASURES]

    def _measure(self, key=None, **event_args):
        self.data["measure"] = key
        k = state.focus_key()
        self._draw_measures()
        state.refocus(self.measure_panel, k)
        if self.view is not None:
            self.view.measure(key)
            self._scale()

    def _pick(self, i):
        self.cur = int(i)
        if self.view is not None:
            self.view.select(self.cur)
        self._strip()

    def _strip(self):
        posts = self.data["posts"]
        self.strip.visible = bool(posts)
        if not posts:
            return
        p, d = posts[self.cur], self.dom_nodes
        lane = self.data["lanes"][p["lane"]]
        d["dot"].style.background = lane["color"]
        when = window.Date(p["t"]).toISOString()
        d["meta"].textContent = "%s · %s · %s" % (lane["name"], p["format"], hl.fmt_date(when))
        self.say_label.text = p["h"] or "(no text)"
        v = p["v"]
        if v["views"]:
            bits = ["%s views" % hl.fmt_num(v["views"])]
            if v["rate"]:
                bits.append("%.1f%% engaged" % v["rate"])
            if v["comments"]:
                bits.append(state.plural(v["comments"], "comment"))
            if self.data["usual"]:
                bits.append("%.1f× the usual" % (v["views"] / float(self.data["usual"])))
            d["nums"].textContent = " · ".join(bits)
        else:
            d["nums"].textContent = "No numbers for this one yet, so it lies flat."
        self.open_link.visible = bool(p.get("id"))
        self.again_button.visible = bool(p.get("id"))
        if p.get("id"):
            state.set_attr(self.open_link, "href", router.href("studio", p["id"]))
        self.prev_button.enabled = self.cur > 0
        self.next_button.enabled = self.cur < len(posts) - 1

    @handle("prev_button", "click")
    def prev_button_click(self, **event_args):
        self._pick(max(0, self.cur - 1))

    @handle("next_button", "click")
    def next_button_click(self, **event_args):
        self._pick(min(len(self.data["posts"]) - 1, self.cur + 1))

    @handle("again_button", "click")
    def again_button_click(self, **event_args):
        if self.on_again:
            self.on_again(self.data["posts"][self.cur]["id"])
