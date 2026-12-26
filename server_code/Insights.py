"""Analytics without scraping: people download their own analytics from LinkedIn (Analytics -> Export) and drop the
file into Hookline. The browser reads the XLSX/CSV (web/pages/insights.html) and sends a small summary here.
LinkedIn's member analytics API needs LinkedIn's approval for companies, so this is the honest route.
"""
import re

import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import Clients
from . import common as C

DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _n(v):
    try:
        return max(0, int(float(v)))
    except (TypeError, ValueError):
        return 0


def latest_for(user, client=None):
    rows = app_tables.imports.search(tables.order_by("created", ascending=False), owner=user, client=client, kind="linkedin_export")
    if not len(rows):
        return None
    r = rows[0]
    d = dict(r["data"] or {})
    d["imported"] = C.iso(r["created"])
    d["example"] = bool(r["is_demo"])
    return d


def clean_summary(data):
    data = data if isinstance(data, dict) else {}
    daily = []
    for x in (data.get("daily") or [])[:400]:
        if isinstance(x, dict) and DATE.match(str(x.get("date") or "")):
            daily.append({"date": x["date"], "impressions": _n(x.get("impressions")), "engagements": _n(x.get("engagements"))})
    top = []
    for x in (data.get("top") or [])[:100]:
        if not isinstance(x, dict):
            continue
        url = C.text(x.get("url"), 400)
        top.append({"url": url if url.startswith("https://") else "", "date": C.text(x.get("date"), 10),
                    "impressions": _n(x.get("impressions")), "engagements": _n(x.get("engagements"))})
    followers = []
    for x in (data.get("followers") or [])[:400]:
        if isinstance(x, dict) and DATE.match(str(x.get("date") or "")):
            followers.append({"date": x["date"], "new": _n(x.get("new"))})
    demo = []
    for x in (data.get("demographics") or [])[:60]:
        if isinstance(x, dict):
            try:
                pct = max(0.0, min(100.0, float(x.get("pct") or 0)))
            except (TypeError, ValueError):
                pct = 0.0
            demo.append({"category": C.text(x.get("category"), 40), "value": C.text(x.get("value"), 80), "pct": round(pct, 1)})
    return {"daily": sorted(daily, key=lambda x: x["date"]), "top": top, "followers": sorted(followers, key=lambda x: x["date"]),
            "followers_total": _n(data.get("followers_total")), "demographics": demo,
            "source": C.text(data.get("source"), 80)}


def fill_numbers(posts, top):
    """Put an export's numbers on posts: by link, else by day when exactly one post and one row share that day.
    Returns (matched by link, matched by day)."""
    by_link, left, used = 0, [], set()
    for t in top:
        key = _activity(t["url"]) if t["url"] else ""
        hit = [p for p in posts if key and p["url"] and _activity(p["url"]) == key]
        for p in hit:
            _raise(p, t)
            used.add(p.get_id())
            by_link += 1
        if not hit and t["date"]:
            left.append(t)
    days: dict = {}
    for p in posts:
        if p["posted_at"] is not None:
            days.setdefault(p["posted_at"].date().isoformat(), []).append(p)
    rows: dict = {}
    for t in left:
        rows.setdefault(t["date"], []).append(t)
    by_day = 0
    for day, ts in rows.items():
        ps = days.get(day) or []
        if len(ts) == 1 and len(ps) == 1 and ps[0].get_id() not in used and not (ps[0]["metrics"] or {}).get("impressions"):
            _raise(ps[0], ts[0])
            by_day += 1
    return by_link, by_day


def _raise(p, t):
    m = dict(p["metrics"] or {})
    m["impressions"] = max(m.get("impressions", 0), t["impressions"])
    if t["engagements"]:
        m["engagements"] = max(m.get("engagements", 0), t["engagements"])
    p["metrics"] = m


@anvil.server.callable(require_user=True)
def import_analytics(data, client_id=None):
    """Save a summary of a LinkedIn analytics export; fill in impressions on matching posts. Returns what matched."""
    me = C.require_user()
    client = Clients.scope(me, client_id)
    if client is False:
        return C.fail(Clients.GONE)
    if C.rate_limited("import", 20, 3600):
        return C.fail("Too many imports in an hour. Try again later.")
    s = clean_summary(data)
    if not s["daily"] and not s["top"]:
        return C.fail("That file had no impressions or posts in it. Use LinkedIn's Analytics -> Export (XLSX), or a CSV with dates and impressions.")
    app_tables.imports.add_row(owner=me, client=client, kind="linkedin_export", data=s, created=C.now(), is_demo=False)
    posts = [p for p in app_tables.posts.search(owner=me, client=client, status="posted") if not p["is_demo"]]
    by_link, by_day = fill_numbers(posts, s["top"])
    return C.ok(analytics=latest_for(me, client), matched=by_link + by_day, by_link=by_link, by_day=by_day)


MAX_IMPORT = 400


@anvil.server.callable(require_user=True)
def import_posts(items, client_id=None):
    """Past posts from LinkedIn's own data archive (Shares.csv, read in the browser): [{date, text, url}].
    Skips the ones already here, and fills in numbers from the latest analytics export."""
    me = C.require_user()
    client = Clients.scope(me, client_id)
    if client is False:
        return C.fail(Clients.GONE)
    if C.rate_limited("import_posts", 20, 3600):
        return C.fail("Too many imports in an hour. Try again later.")
    from . import Studio
    have = [p for p in app_tables.posts.search(owner=me, client=client) if not p["is_demo"]]
    links = {_activity(p["url"]) for p in have if p["url"]}
    texts = {_start(p["text"]) for p in have}
    rows, skipped, empty = [], 0, 0
    for x in (items if isinstance(items, list) else [])[:3000]:
        if not isinstance(x, dict):
            continue
        text, when = C.text(x.get("text"), 3000, multiline=True), Studio._dt(x.get("date"))
        if len(text) < 3 or when is None or when > C.now():
            empty += 1
            continue
        url = Studio._url(x.get("url"))
        if (url and _activity(url) in links) or _start(text) in texts:
            skipped += 1
            continue
        if len(rows) >= MAX_IMPORT:
            break
        if url:
            links.add(_activity(url))
        texts.add(_start(text))
        rows.append(dict(owner=me, client=client, text=text, first_comment="", pillar="", format="text", status="posted",
                         scheduled_at=None, posted_at=when, url=url, li_urn="", metrics={}, carousel=None, notes="", reminded=True,
                         created=C.now(), updated=C.now(), is_demo=False, source_id=""))
    if not rows and not skipped:
        return C.fail("No posts with text and a date in that file. It should be Shares.csv from LinkedIn's data archive.")
    if rows:
        app_tables.posts.add_rows(rows)
    an = latest_for(me, client)
    filled = 0
    if an and not an["example"]:
        posts = [p for p in app_tables.posts.search(owner=me, client=client, status="posted") if not p["is_demo"]]
        filled = sum(fill_numbers(posts, an.get("top") or []))
    return C.ok(added=len(rows), skipped=skipped, empty=empty, filled=filled)


def _start(text):
    return re.sub(r"\W+", "", (text or "").lower())[:80]


@anvil.server.callable(require_user=True)
def set_topics(choices, client_id=None):
    """Give posts a topic (pillar) several at a time: {post id: pillar id}."""
    me = C.require_user()
    client = Clients.scope(me, client_id)
    if client is False:
        return C.fail(Clients.GONE)
    n = 0
    for pid, pillar in list((choices if isinstance(choices, dict) else {}).items())[:MAX_IMPORT]:
        r = C.row_by_id(app_tables.posts, pid)
        if r is not None and r["owner"] == me and r["client"] == client:
            r["pillar"] = C.text(pillar, 40)
            n += 1
    return C.ok(saved=n)


def _activity(url):
    """The numeric activity id in a LinkedIn post URL (works for /feed/update/urn:li:activity:N and /posts/...-activity-N-xx)."""
    m = re.search(r"activity[:\-](\d{10,})", url or "")
    return m.group(1) if m else (url or "").split("?")[0].rstrip("/")


@anvil.server.callable(require_user=True)
def clear_analytics(client_id=None):
    me = C.require_user()
    client = Clients.scope(me, client_id)
    if client is False:
        return C.fail(Clients.GONE)
    for r in app_tables.imports.search(owner=me, client=client):
        r.delete()
    return C.ok()
