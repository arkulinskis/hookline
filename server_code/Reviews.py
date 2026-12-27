"""Approval links: send someone a private page with drafts to read. They approve a post or ask for changes, without an account.

One row per post (so two answers at the same moment never overwrite each other); the rows of one link share a token.
An answer counts for the exact text the reader saw (`seen` = its fingerprint): edit the post afterwards and the answer
shows as out of date. Approving never posts anything. Making a link is part of lifetime access.
"""
import secrets

import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import Clients
from . import common as C
from . import Lifetime

MAX_POSTS = 20
CLOSED = "This link is closed. Ask the person who sent it for a new one."


MAX_LINES = 40   # comments on single lines, per post
mark = C.mark


def _lines(value, text):
    """Comments on single lines: [{line: number, text: the line as the reader saw it, note}]. Only lines that exist in the text."""
    rows, out, seen = (text or "").split("\n"), [], set()
    for x in value if isinstance(value, list) else []:
        if not isinstance(x, dict) or not isinstance(x.get("line"), (int, float)):
            continue
        n, note = int(x["line"]), C.text(x.get("note"), 500, multiline=True)
        if 0 <= n < len(rows) and rows[n].strip() and note and n not in seen:
            seen.add(n)
            out.append({"line": n, "text": rows[n].strip()[:300], "note": note})
    return sorted(out, key=lambda x: x["line"])[:MAX_LINES]


def states(user, client):
    """{post id: the latest open review of that post} for one workspace."""
    out: dict = {}
    for v in app_tables.reviews.search(tables.order_by("created"), owner=user, client=client, closed=False):
        p = v["post"]
        if p is None:
            continue
        out[p.get_id()] = {"state": v["state"], "note": v["note"] or "", "answered": C.iso(v["answered"]), "token": v["token"], "lines": v["lines"] or [],
                           "stale": bool(v["answered"]) and v["seen"] != mark(p)}
    return out


@anvil.server.callable(require_user=True)
def create_review(post_ids, client_id=None):
    """A new approval link for these drafts. Earlier open requests for the same posts are closed."""
    me = C.require_user()
    client = Clients.scope(me, client_id)
    if client is False:
        return C.fail(Clients.GONE)
    if not Lifetime.unlocked(me):
        return C.fail(Lifetime.LOCKED_MESSAGE)
    if C.rate_limited("create_review", 40, 3600):
        return C.fail("That's a lot of links in an hour. Try again later.")
    rows = []
    for pid in (post_ids if isinstance(post_ids, list) else [])[:MAX_POSTS]:
        r = C.row_by_id(app_tables.posts, pid)
        if r is not None and r["owner"] == me and r["client"] == client and r["status"] in ("draft", "scheduled") and r not in rows:
            rows.append(r)
    if not rows:
        return C.fail("Pick at least one draft or scheduled post.")
    token = secrets.token_urlsafe(18)
    _make(me, client, rows, token)
    return C.ok(token=token, count=len(rows))


@tables.in_transaction
def _make(me, client, rows, token):
    for i, r in enumerate(rows):
        for old in app_tables.reviews.search(owner=me, post=r, closed=False):
            old["closed"] = True
        app_tables.reviews.add_row(token=token, owner=me, client=client, post=r, order=i, state="waiting", note="", seen="",
                                   lines=[], closed=False, created=C.now(), answered=None)


@anvil.server.callable(require_user=True)
def close_review(token):
    me = C.require_user()
    n = 0
    for v in app_tables.reviews.search(token=C.text(token, 60), owner=me, closed=False):
        v["closed"] = True
        n += 1
    return C.ok(closed=n)


def _item(v):
    p = v["post"]
    return {"id": v.get_id(), "text": p["text"] or "", "first_comment": p["first_comment"] or "", "format": p["format"] or "text",
            "state": v["state"], "note": v["note"] or "", "lines": v["lines"] or [], "v": mark(p), "stale": bool(v["answered"]) and v["seen"] != mark(p),
            "posted": p["status"] == "posted"}


@anvil.server.callable
def review_open(token):
    """The page behind an approval link. Public: whoever has the link may read these drafts, and nothing else."""
    if C.rate_limited("review_open", 120, 3600):
        return C.fail("Too many tries. Wait a little and open the link again.")
    token = C.text(token, 60)
    rows = [v for v in app_tables.reviews.search(tables.order_by("order"), token=token, closed=False) if v["post"] is not None] if len(token) >= 20 else []
    if not rows:
        return C.fail(CLOSED)
    first = rows[0]
    client = first["client"]
    return C.ok(by=first["owner"]["display_name"] or "Your writer", name=client["name"] if client is not None else "",
                headline=(client["headline"] or "") if client is not None else "", items=[_item(v) for v in rows])


@anvil.server.callable
def review_answer(token, item_id, state, note="", v="", lines=None):
    """Approve one post or ask for changes, with comments on single lines if they like. Refused (with the new text) if the
    post was edited after the page was opened."""
    if C.rate_limited("review_answer", 120, 3600):
        return C.fail("Too many answers in an hour. Try again later.")
    reply, tell = _answer(token, item_id, state, note, v, lines)
    if tell is not None:
        _tell_writer(tell)
    return reply


@tables.in_transaction
def _answer(token, item_id, state, note, v, lines):
    """(the reply, the row to mail the writer about or None). In a transaction: the text can't change between check and save."""
    row = C.row_by_id(app_tables.reviews, item_id)
    if row is None or row["closed"] or not token or row["token"] != token or row["post"] is None:
        return C.fail(CLOSED), None
    if state not in ("approved", "changes"):
        return C.fail("Choose Approve or Ask for changes."), None
    note = C.text(note, 1500, multiline=True)
    lines = _lines(lines, row["post"]["text"])
    if state == "changes" and len(note) < 2 and not lines:
        return C.fail("Say in a few words what should change."), None
    if row["post"]["status"] == "posted":
        return C.fail("This post is already published."), None
    now = mark(row["post"])
    if v != now:
        return C.ok(changed=True, item=_item(row)), None
    fresh = not row["answered"] or row["seen"] != now   # changing your mind about the same text sends no second mail
    row.update(state=state, note=note, lines=lines, seen=now, answered=C.now())
    return C.ok(changed=False, item=_item(row)), (row if fresh else None)


def _tell_writer(row):
    """One mail when nothing on the link is waiting any more. Follows the workspace's reminder switch."""
    import anvil.email
    open_rows = [v for v in app_tables.reviews.search(token=row["token"], closed=False)
                 if v["post"] is not None and v["post"]["status"] != "posted"]
    if any(not v["answered"] or v["seen"] != mark(v["post"]) for v in open_rows):
        return
    owner, client = row["owner"], row["client"]
    prefs = client if client is not None else app_tables.profiles.get(user=owner)
    if prefs is not None and prefs["reminders"] is False:
        return
    changes = [v for v in open_rows if v["state"] == "changes"]
    who = client["name"] if client is not None else "Your reader"
    lines = ["%s answered every post on your approval link: %d approved, %d to change." % (who, len(open_rows) - len(changes), len(changes)), ""]
    for v in changes:
        first = (v["post"]["text"] or "").strip().split("\n")[0][:100]
        lines += ["\"%s\"" % first] + (["To change: " + v["note"][:400]] if v["note"] else [])
        lines += ["On \"%s\": %s" % (x["text"][:80], x["note"][:200]) for x in (v["lines"] or [])[:10]] + [""]
    lines.append("Open Hookline, Posts, to see the answers. Turn these mails off in Voice & settings, Pillars & rhythm.")
    try:
        anvil.email.send(to=owner["email"], subject="%s answered: %s" % (who, "%d to change" % len(changes) if changes else "all approved"),
                         text="\n".join(lines))
    except Exception as e:   # the answer is saved and shows in the app; only the mail is missing
        print("approval mail failed: %r" % e)
