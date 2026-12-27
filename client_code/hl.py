"""Hookline's engine, reached from Python.

    window.HL       theme/assets/hl.js: the post checker, hook score, "see more" fold, formulas, structures, prompts,
                    voice statistics (unchanged from the JavaScript version). HL.py = JSON text in/out, so Python gets dicts.
    window.HL.ai    theme/assets/hl-ai.js: AI with the person's OWN Claude API key. The browser calls Anthropic directly;
                    the key stays only in this browser's localStorage ("hookline.ai") and never reaches our server.
                    Python only passes prompts' inputs in and gets the text back. Never print, log or store the key.
    window.HLC/HLI  theme/assets/hl-media.js: carousel canvas + PDF, analytics file reader + line chart.
Also the workspace cache (get_workspace: one call for every page), copy-to-clipboard and dates in the browser's locale.
"""
import json

import anvil.js
from anvil.js import window

from . import state

_c: dict = {}


def js(value):
    """A Python dict/list as a plain JS object (for the engines)."""
    return window.JSON.parse(json.dumps(value))


def py(value):
    """A JS object/array from an engine as Python dicts/lists."""
    return json.loads(window.JSON.stringify(value))


def loose(x):
    return x


# ---------------------------------------------------------------- constants (formats, structures, prompts ...)
def consts():
    if "consts" not in _c:
        _c["consts"] = json.loads(window.HL.py.consts())
    return _c["consts"]


def formats():
    return consts()["FORMATS"]


def format_label(key):
    return (formats().get(key) or [key or "Text"])[0]


def status_label(key):
    return consts()["STATUS"].get(key, key or "")


# ---------------------------------------------------------------- text analysis
def hook(text):
    t = (text or "").strip()
    return t.split("\n")[0].strip() if t else ""


def short(text, n):
    """The first line, cut with an ellipsis when it is longer than n characters."""
    t = hook(text)
    return t if len(t) <= n else t[:n - 1].rstrip() + "…"


def check(text, first_comment=""):
    return json.loads(window.HL.py.check(text or "", first_comment or ""))


def hook_score(line):
    return json.loads(window.HL.py.hookScore(line or ""))


def fold_cut(text, mode="mobile"):
    return json.loads(window.HL.py.foldCut(text or "", mode))


def plain(text):
    return str(window.HL.plain(text or ""))


def structure_text(key):
    return str(window.HL.structureText(key))


def sentences(text):
    return json.loads(window.HL.py.sentences(text or ""))


def fancy_count(text):
    return int(window.HL.py.fancyCount(text or ""))


def voice_stats(samples):
    return json.loads(window.HL.py.voiceStats(json.dumps(samples or [])))


def voice_summary(stats):
    return str(window.HL.py.voiceSummary(json.dumps(stats))) if stats else ""


def fresh(text, original):
    """How much of a draft is lifted from the old post it started from: {pct, words, hook, runs}."""
    return json.loads(window.HL.py.fresh(text or "", original or ""))


def voice_match(text, voice):
    """'Sounds like you': the draft against the person's past posts and banned words, plus AI-ish patterns.
    {score, ready (3+ samples saved), samples, items: [{level, title, text}]}"""
    return json.loads(window.HL.py.voiceMatch(text or "", json.dumps(voice or {})))


# ---------------------------------------------------------------- numbers and dates (browser locale, like before)
def fmt_num(n):
    return str(window.HL.fmtNum(n or 0))


def engagements(m):
    m = m or {}
    return m.get("engagements") or ((m.get("reactions") or 0) + (m.get("comments") or 0) + (m.get("reposts") or 0))


def rate(m):
    m = m or {}
    return 100.0 * engagements(m) / m["impressions"] if m.get("impressions") else None


def when(p):
    return p.get("posted_at") if p.get("status") == "posted" else p.get("scheduled_at")


def fmt_date(iso, opts=None):
    return str(window.HL.py.fmtDate(iso or "", json.dumps(opts) if opts else ""))


def fmt_datetime(iso):
    return str(window.HL.py.fmtDateTime(iso or ""))


def ago(iso):
    return str(window.HL.py.ago(iso or ""))


def local_input(iso):
    """ISO -> 'YYYY-MM-DDTHH:MM' for a datetime-local input, in the browser's time zone."""
    return str(window.HL.py.localInput(iso)) if iso else ""


def from_local(value):
    return str(window.HL.py.fromLocal(value)) if value else None


def day_key(iso):
    return str(window.HL.py.dayKey(iso))


def time_ms(iso):
    return float(window.Date.parse(iso)) if iso else 0.0


def now_ms():
    return float(window.Date.now())


def iso_now():
    return str(window.Date().toISOString())


HOW = [("message", "A message on LinkedIn"), ("comment", "A comment"), ("email", "An email"), ("call", "A phone call"), ("form", "My website"),
       ("person", "In person"), ("other", "Another way")]
OUTCOME = [("none", "Nothing yet"), ("talk", "It led to a talk"), ("work", "It became work")]


def add_enquiry(post_id=""):
    """The "Somebody got in touch" dialog for a post. True when one was saved."""
    from anvil import alert
    from .Dialogs.Enquiry import Enquiry
    return bool(alert(Enquiry(ws=ws(), post_id=post_id), buttons=[], role="app-dialog"))


def due(ws, but=None):
    """Scheduled posts due now (or within 15 minutes)."""
    limit = now_ms() + 15 * 60000
    return [p for p in ws["posts"] if p.get("status") == "scheduled" and p.get("scheduled_at")
            and time_ms(p["scheduled_at"]) <= limit and p.get("id") != but]


def week_key(iso):
    """The Monday (local, 'YYYY-MM-DD') of the week an ISO time falls in."""
    d = window.Date(iso)
    monday = window.Date(d.getFullYear(), d.getMonth(), int(d.getDate()) - (int(d.getDay()) + 6) % 7, 12)
    return day_key(monday.toISOString())


def rhythm(ws_):
    """The weekly rhythm (2026-11-20): weeks in a row that hit the posting target, where one missed week in any four
    is a free rest week (daily streaks burn people out). The current week never breaks it: it isn't over yet.
    {streak, rests, target, this_week, any, counts: {monday: n}, dots: [{key, state: on|rest|off|now}] oldest first}"""
    target = max(1, int((ws_.get("profile") or {}).get("cadence") or 3))
    counts: dict = {}
    first = None
    for p in ws_.get("posts") or []:
        if p.get("status") == "posted" and p.get("posted_at"):
            k = week_key(p["posted_at"])
            counts[k] = counts.get(k, 0) + 1
            first = k if first is None or k < first else first
    now = window.Date()
    start = window.Date(now.getFullYear(), now.getMonth(), int(now.getDate()) - (int(now.getDay()) + 6) % 7, 12)

    def key(i):
        return day_key(window.Date(start.getFullYear(), start.getMonth(), int(start.getDate()) - 7 * i, 12).toISOString())

    streak, rest_weeks, pending, last_rest = 0, [], None, None
    for i in range(104):
        k = key(i)
        if counts.get(k, 0) >= target:
            streak += 1
            if pending is not None:
                rest_weeks.append(pending)
                last_rest, pending = pending, None
            continue
        if i == 0:
            continue
        if pending is not None or first is None or k < first:
            break
        if last_rest is None or i - last_rest >= 4:
            pending = i
            continue
        break
    dots = []
    for i in range(7, -1, -1):
        k = key(i)
        met = counts.get(k, 0) >= target
        state_ = "on" if met else "now" if i == 0 else "rest" if i in rest_weeks else "off"
        dots.append({"key": k, "state": state_, "n": counts.get(k, 0)})
    return {"streak": streak, "rests": len(rest_weeks), "target": target, "this_week": counts.get(key(0), 0),
            "any": first is not None, "counts": counts, "dots": dots}


def pillar(ws, pid):
    p: dict
    for p in (ws.get("profile") or {}).get("pillars") or []:
        if p.get("id") == pid:
            return p
    return None


def readable_color(color):
    """A pillar colour used as text: mixed toward the ink so it stays readable on light and dark."""
    return "color-mix(in srgb, %s 65%%, var(--c-ink))" % (color or "var(--c-brand)")


# ---------------------------------------------------------------- the workspace (profile, posts, ideas, analytics, linkedin)
# Which workspace this browser tab shows: your own, or one of your clients'. Kept per tab (sessionStorage), and sent with
# every server call, so two tabs on two clients never mix.
def client():
    """{id, name, headline, color} of the open client workspace, or None for your own."""
    if "client" not in _c:
        raw = window.sessionStorage.getItem("hookline.client")
        _c["client"] = json.loads(raw) if raw else None
    return _c["client"]


def client_id():
    c = client()
    return c["id"] if c else None


def set_client(c):
    _c["client"] = c or None
    _c.pop("ws", None)
    if c:
        window.sessionStorage.setItem("hookline.client", json.dumps(c))
    else:
        window.sessionStorage.removeItem("hookline.client")


def author():
    """Who the posts here are by: {name}. The client in a client workspace, you otherwise."""
    return client() or state.me() or {}


def load():
    # `got`, never `ws: dict`: the browser's Python treats a hinted local as a module name, and ws() below stopped working
    got = loose(state.call("get_workspace", client_id())) or {}
    if not got and client_id():  # the client was deleted in another tab, or someone else signed in here
        set_client(None)
        got = loose(state.call("get_workspace", None)) or {}
    if got:
        _c["ws"] = got
        if client_id() and got.get("client"):
            _c["client"] = got["client"]
    return got


def ws():
    w: dict = _c.get("ws") or {}
    return w


def put_post(post):
    """Keep the cached workspace in step after a save."""
    w = _c.get("ws")
    if not w or not post:
        return
    for i, p in enumerate(w["posts"]):
        if p["id"] == post["id"]:
            w["posts"][i] = post
            return
    w["posts"].insert(0, post)


# ---------------------------------------------------------------- results: the landscape, old winners
def median(a):
    a = sorted(a)
    n = len(a)
    return 0 if not n else a[n // 2] if n % 2 else (a[n // 2 - 1] + a[n // 2]) / 2.0


def measured(ws_):
    return [p for p in ws_.get("posts") or [] if p["status"] == "posted" and p.get("posted_at")
            and (p.get("metrics") or {}).get("impressions")]


def usual(ws_):
    """Your usual views: the middle post (median), so one runaway hit doesn't move it."""
    return median([p["metrics"]["impressions"] for p in measured(ws_)])


WINNER_DAYS = 90     # three months, the app's own rule of thumb; LinkedIn publishes none
WINNER_TIMES = 1.25


def winners(ws_):
    """Old posts worth writing again: at least 90 days old, at least 1.25 times your usual views, not already
    rewritten since. [{post, times, days}] best first. Needs 6 posts with numbers."""
    lst = measured(ws_)
    mid = usual(ws_)
    if len(lst) < 6 or not mid:
        return []
    again = {p.get("source_id") for p in ws_.get("posts") or [] if p.get("source_id")}
    out = []
    for p in lst:
        days = int((now_ms() - time_ms(p["posted_at"])) / 864e5)
        times = p["metrics"]["impressions"] / float(mid)
        if days >= WINNER_DAYS and times >= WINNER_TIMES and p["id"] not in again:
            out.append({"post": p, "times": times, "days": days})
    return sorted(out, key=lambda w: -w["times"])


def rewrites(ws_):
    """Posts written from an old one, both with numbers: [{post, source, now, old}] newest first."""
    by_id = {p["id"]: p for p in ws_.get("posts") or []}
    out = []
    for p in measured(ws_):
        src = by_id.get(p.get("source_id"))
        old = ((src or {}).get("metrics") or {}).get("impressions")
        if src and old:
            out.append({"post": p, "source": src, "now": p["metrics"]["impressions"], "old": old})
    return sorted(out, key=lambda r: -time_ms(r["post"]["posted_at"]))


def save_over(base, fields, quiet=False):
    """Save what a page other than the editor changed (slides, a date) on top of the freshest copy of the post. When another
    tab saved in between, its words stay and only these fields go on top. Returns the reply or None."""
    import anvil.server
    body = dict(base)
    for _ in range(3):
        body.update(fields)
        send = dict(body, base=body.get("rev"))
        r: dict = anvil.server.call_s("save_post", send, client_id()) if quiet else state.call("save_post", send, client_id())
        if not r or r.get("ok") is False or not r.get("conflict"):
            return r
        body = dict(r["post"])
    if not quiet:
        state.toast("This post keeps changing somewhere else. Try again in a moment.", "error")
    return None


def write_again(post):
    """Open an empty draft with the old post beside it (Studio's "The original" panel)."""
    from . import router
    state.store_set("seed", {"text": "", "pillar": post.get("pillar"), "source": post["id"]})
    router.go("studio", "new")


def review_text(r):
    """An approval link's answer for a post -> (kind, text) or None. r = ws["reviews"][post id]."""
    if not r:
        return None
    if r.get("stale"):
        return "wait", "Edited since the answer"
    return {"approved": ("ok", "Approved"), "changes": ("todo", "Changes asked"), "waiting": ("wait", "Waiting for an answer")}.get(r.get("state"))


NO_TOPIC = "#7b8798"
LAND_MONTHS = 12


def landscape(ws_):
    """The last 12 months of posts for Components/Landscape."""
    now = now_ms()
    posts = [p for p in ws_.get("posts") or [] if p["status"] == "posted" and p.get("posted_at")
             and 0 <= now - time_ms(p["posted_at"]) < LAND_MONTHS * 30.5 * 864e5]
    lanes, at = [], {}
    for pl in (ws_.get("profile") or {}).get("pillars") or []:
        if any(p.get("pillar") == pl["id"] for p in posts):
            at[pl["id"]] = len(lanes)
            lanes.append({"name": pl["name"], "color": pl.get("color") or NO_TOPIC})
    if any(p.get("pillar") not in at for p in posts):
        at[None] = len(lanes)
        lanes.append({"name": "No topic yet", "color": NO_TOPIC})
    mid, items = usual(ws_), []
    for p in sorted(posts, key=lambda p: time_ms(p["posted_at"])):
        m = p.get("metrics") or {}
        items.append({"i": len(items), "id": p["id"], "t": time_ms(p["posted_at"]), "lane": at.get(p.get("pillar"), at.get(None, 0)),
                      "h": hook(p.get("text")), "format": format_label(p.get("format")),
                      "v": {"views": m.get("impressions") or 0, "rate": rate(m) or 0, "comments": m.get("comments") or 0}})
    first = min([x["t"] for x in items] + [now - 60 * 864e5])
    return {"posts": items, "lanes": lanes, "from": first - 4 * 864e5, "to": now, "usual": mid, "measure": "views"}


# The landing page's example: the same fictional UX designer as "Load example posts" (invented numbers, labelled so).
# (days ago, topic, format, first line, views, engagement rate, comments)
EXAMPLE = [
    (149, 0, "carousel", "Your onboarding has 7 screens.", 8090, 5.2, 71),
    (148, 1, "text", "A client fired me in 2021.", 14624, 3.8, 93),
    (146, 2, "text", "Unpopular opinion: most design systems are too big.", 11185, 3.5, 67),
    (143, 0, "image", "The fastest usability test I know takes 5 minutes and costs a coffee.", 6905, 2.7, 31),
    (134, 3, "text", "I have two spots open in January for UX audits.", 3659, 2.7, 16),
    (133, 1, "text", "My worst design review lasted 11 minutes.", 14708, 3.6, 90),
    (124, 0, "carousel", "Empty states are the most ignored screens in your product.", 11761, 4.6, 91),
    (122, 2, "poll", "Dark patterns aren't a design problem. They're a business model problem.", 10052, 4.2, 71),
    (118, 0, "text", "3 words I deleted from every interface this year:", 9632, 3.8, 61),
    (117, 1, "video", "I recorded myself doing my own client's checkout. It took 4 minutes and 3 sighs.", 6123, 2.1, 21),
    (109, 0, "text", "How I run a 30-minute user interview (the template I've used 200+ times):", 13551, 2.9, 66),
    (104, 3, "article", "I wrote down everything I know about accessible forms. It's free.", 2382, 1.1, 4),
    (80, 2, "text", "Your users don't hate change.", 8526, 2.7, 39),
    (70, 1, "text", "Ten years ago I printed my portfolio and walked into 14 agencies in Old Montréal.", 19948, 3.0, 102),
    (51, 0, "carousel", "Most error messages fail the same 3 tests.", 12634, 3.7, 79),
    (50, 0, "image", "A trick for prioritising UX fixes when everything feels urgent:", 7989, 3.3, 44),
    (43, 2, "text", "AI won't replace designers.", 15029, 3.5, 89),
    (39, 1, "text", "The best feedback I ever got came from my 9-year-old niece.", 12642, 3.6, 78),
    (27, 3, "text", "Next Thursday I'm running a free 45-minute session: \"Fix your signup form in an afternoon\".", 2948, 3.1, 15),
    (26, 0, "text", "Before you redesign anything, collect 3 numbers:", 6152, 3.3, 34),
    (13, 2, "text", "\"Make it pop\" is a valid piece of feedback.", 14198, 2.9, 70),
    (11, 0, "carousel", "Good forms ask fewer questions.", 11576, 3.6, 71),
    (10, 1, "text", "I said yes to a project I knew was wrong for me.", 9004, 3.4, 51),
    (6, 0, "text", "One thing I check on every product: can you use it with a keyboard only?", 9175, 3.0, 46),
]
EXAMPLE_LANES = [("Expertise", "#2f5f9e"), ("Stories", "#c9a227"), ("Opinions", "#7a5cff"), ("Offers", "#1f7a52")]


def landscape_example():
    now = now_ms()
    items = [{"i": i, "id": None, "t": now - x[0] * 864e5, "lane": x[1], "h": x[3], "format": format_label(x[2]),
              "v": {"views": x[4], "rate": x[5], "comments": x[6]}} for i, x in enumerate(EXAMPLE)]
    return {"posts": items, "lanes": [{"name": n, "color": c} for n, c in EXAMPLE_LANES], "from": now - 154 * 864e5, "to": now,
            "usual": median([x[4] for x in EXAMPLE]), "measure": "views"}


def headline(ws_):
    v = (ws_.get("profile") or {}).get("voice") or {}
    text = v.get("about") or "Your headline"
    for sep in (".", "\n"):
        text = text.split(sep)[0]
    return text[:70]


# ---------------------------------------------------------------- copy and open LinkedIn (the no-API route)
def copy(text, msg="Copied"):
    try:
        window.navigator.clipboard.writeText(text)
        state.toast(msg, "ok")
    except Exception:
        window.prompt("Copy this:", text)


def open_linkedin(text):
    copy(text, "Copied. Paste it into LinkedIn (Ctrl+V).")
    window.open("https://www.linkedin.com/feed/?shareActive=true&text=" + str(window.encodeURIComponent(text)), "_blank", "noopener")


# ---------------------------------------------------------------- AI with the person's own key (hl-ai.js does the work)
def ai_has():
    return bool(window.HL.ai.has())


def ai_model_name():
    return str(window.HL.ai.modelName())


def ai_model():
    return str(window.HL.ai.model())


def ai_models():
    return py(window.HL.ai.MODELS)


def ai_settings():
    """{key, model} as saved in this browser (shown back in the Voice > AI form, nowhere else)."""
    return py(window.HL.ai.get())


def ai_nudge(what, note=""):
    """The "add your own key" dialog, for a button that needs one."""
    from anvil import alert
    from .Dialogs.AiNudge import AiNudge
    alert(AiNudge(title="With your own Claude key", what=what, note=note), buttons=[], role="app-dialog")


def ai_save(key, model):
    window.HL.ai.set(js({"key": key, "model": model}))


def ai_clear():
    window.HL.ai.clear()


def ai_error(e):
    """The friendly message hl-ai.js put on a failed request."""
    try:
        return str(loose(e).original_error.message)
    except Exception:
        return str(e) or "The AI request failed."


def ai_call(name, *args, on_text=None):
    """Run HL.ai.<name>(ws, me, ...) and return Python values. Raises with the engine's friendly message."""
    fn = window.HL.ai[name]
    w = ws() or {"profile": {}, "posts": []}
    full = [js(w), js(author())] + [a for a in args]
    if on_text is not None:
        full.append(on_text)
    r = fn(*full)
    if isinstance(r, str):
        return r
    return py(r)


# ---------------------------------------------------------------- carousel as a LinkedIn document post (asks first)
def carousel_for(post):
    """The saved carousel, or slides made from the post's paragraphs."""
    car = post.get("carousel") or {}
    if car.get("slides"):
        return car
    return {"theme": "navy", "handle": "", "slides": json.loads(window.HLC.fromPost(post.get("text") or ""))}


def post_carousel(post, car=None):
    """Make the PDF in the browser (hl-media.js) and post it through LinkedIn's official Documents API, only after
    the person says yes. Returns the posted post, or None."""
    from anvil import confirm
    car = car or carousel_for(post)
    n = len(car.get("slides") or [])
    if not confirm("Hookline makes the %d-slide PDF and posts it on LinkedIn as a document, with your post text above it. "
                   "This publishes right away." % n, title="Post with the carousel?",
                   buttons=[("Cancel", False), ("Post now", True)], role="app-dialog"):
        return None
    state.toast("Making the PDF and uploading it to LinkedIn…")
    me = state.me() or {}
    f = window.HLC.pdf(json.dumps(post), json.dumps(car), me.get("name") or "")
    media = anvil.js.to_media(f)
    r = state.call("li_post_document", media, post["id"], hook(post.get("text"))[:120])
    if not r:
        return None
    state.toast("Posted on LinkedIn, with the carousel.", "ok")
    if post.get("first_comment"):
        copy(post["first_comment"], "First comment copied: paste it under your post.")
    put_post(r["post"])
    return r["post"]
