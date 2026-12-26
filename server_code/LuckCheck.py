"""The luck check (lifetime access): is a pattern in your results real, or could it be chance?

For each habit (short first line, a question at the end, a number in the hook, each format and topic ...) your posts are
split in two groups. A shuffle test then asks: if the views were dealt out to the same posts at random, how often would a
gap this big turn up? Views are compared on a log scale, so one runaway post can't carry a whole group. The answer is
corrected for the number of habits checked (Holm). It says "goes together", never "causes".
Worked out on the server from your saved posts, so this gate is a real one.
"""
import datetime as dt
import math
import random
import re

import anvil.server
from anvil.tables import app_tables

from . import Clients
from . import common as C
from . import Lifetime

MIN_GROUP = 4     # posts on each side before a habit is looked at
SHUFFLES = 2000
MAX_POSTS = 300
FORMATS = {"text": "Text posts", "image": "Image posts", "carousel": "Carousels", "video": "Videos", "poll": "Polls", "article": "Article posts"}


def _median(a):
    a = sorted(a)
    n = len(a)
    return (a[n // 2] if n % 2 else (a[n // 2 - 1] + a[n // 2]) / 2.0) if n else 0


def _hook(t):
    return (t or "").strip().split("\n")[0].strip()


def habits(posts, pillars, offset):
    """[(label, what to try, test function)] for these posts. offset = the browser's minutes from UTC."""
    out = [("First line of 60 characters or less", "Keep the first line short", lambda p: len(_hook(p["text"])) <= 60),
           ("A number in the first line", "Open with a true number", lambda p: bool(re.search(r"\d", _hook(p["text"])))),
           ("First line about you (I, my, we)", "Open with your own moment", lambda p: bool(re.search(r"(?i)\b(i|my|me|we|our)\b", _hook(p["text"])))),
           ("First line is a question", "Open with a question", lambda p: _hook(p["text"]).endswith("?")),
           ("Ends with a question", "Close with one specific question", lambda p: (p["text"] or "").strip().endswith("?")),
           ("Longer than 900 characters", "Give a post more room", lambda p: len(p["text"] or "") > 900),
           ("A numbered or bulleted list", "Lay the point out as a list", lambda p: bool(re.search(r"(?m)^\s*(\d+[.)]|[-\u2022\u2192])\s", p["text"] or ""))),
           ("Posted Tuesday to Thursday", "Post mid-week", lambda p: (p["posted_at"] - dt.timedelta(minutes=offset)).weekday() in (1, 2, 3))]
    for k in sorted({p["format"] or "text" for p in posts}):
        out.append((FORMATS.get(k, k), "Make it: " + FORMATS.get(k, k).lower(), lambda p, k=k: (p["format"] or "text") == k))
    for pl in pillars:
        out.append(("Topic: " + pl["name"], "Write about " + pl["name"].lower(), lambda p, k=pl["id"]: p["pillar"] == k))
    return out


def shuffle_test(yes, no, rnd):
    """How often a random split of the same numbers gives a gap at least this big (two-sided)."""
    everything = yes + no
    n, total = len(yes), sum(yes) + sum(no)
    m = len(no)
    gap = abs(sum(yes) / n - sum(no) / m)
    hits = 0
    small, k = (n, m) if n <= m else (m, n)
    for _ in range(SHUFFLES):
        s = sum(rnd.sample(everything, small))
        if abs(s / small - (total - s) / k) >= gap - 1e-12:
            hits += 1
    return (hits + 1) / float(SHUFFLES + 1)


def analyse(posts, pillars, offset=0):
    rnd = random.Random(7)   # the same posts always give the same answer
    found: list = []
    for label, tip, test in habits(posts, pillars, offset):
        yes = [p["metrics"]["impressions"] for p in posts if test(p)]
        no = [p["metrics"]["impressions"] for p in posts if not test(p)]
        if len(yes) < MIN_GROUP or len(no) < MIN_GROUP:
            continue
        p = shuffle_test([math.log(v + 1) for v in yes], [math.log(v + 1) for v in no], rnd)
        a, b = _median(yes), _median(no)
        row: dict = {"label": label, "tip": tip, "n_with": len(yes), "n_without": len(no), "with": int(a), "without": int(b),
                      "ratio": round(a / b, 2) if b else None, "chance": round(100 * p, 1), "_p": p}
        found.append(row)
    found.sort(key=lambda r: r["_p"])
    worst = 0.0
    for i, r in enumerate(found):   # Holm: the more habits you look at, the stronger each one has to be
        worst = max(worst, min(1.0, r["_p"] * (len(found) - i)))
        r["verdict"] = "clear" if worst <= 0.05 else "test" if r["_p"] <= 0.15 else "luck"
        del r["_p"]
    return found


@anvil.server.callable(require_user=True)
def luck_check(client_id=None, offset=0):
    me = C.require_user()
    client = Clients.scope(me, client_id)
    if client is False:
        return C.fail(Clients.GONE)
    if not Lifetime.unlocked(me):
        return C.fail(Lifetime.LOCKED_MESSAGE)
    if C.rate_limited("luck_check", 60, 3600):
        return C.fail("Give it a few minutes: that's a lot of checks in an hour.")
    from . import Studio
    posts = [p for p in app_tables.posts.search(owner=me, client=client, status="posted")
             if (p["metrics"] or {}).get("impressions") and p["posted_at"] is not None]
    posts.sort(key=lambda p: p["posted_at"], reverse=True)
    posts = [{k: p[k] for k in ("text", "format", "pillar", "metrics", "posted_at")} for p in posts[:MAX_POSTS]]
    try:
        offset = max(-900, min(900, int(offset)))
    except (TypeError, ValueError):
        offset = 0
    prof = client if client is not None else Studio.profile_for(me)
    return C.ok(posts=len(posts), needed=2 * MIN_GROUP, rows=analyse(posts, prof["pillars"] or [], offset))
