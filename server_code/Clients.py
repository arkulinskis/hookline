"""Client workspaces: one person who writes for several people keeps each one apart (voice, topics, posts, ideas, numbers).

Every row of posts / ideas / imports has a `client` link: empty = your own workspace. The browser sends the workspace it
is showing with every call (never a "current client" kept on the server), so two tabs open on two clients can't mix them.
Making a workspace is part of lifetime access; the ones you already have always stay open and can be deleted.
"""
import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import common as C
from . import Lifetime

GONE = "That client workspace isn't here anymore. Switch back to your own."
COLORS = ("#1e3a5f", "#1f7a52", "#9a5f00", "#7a5cff", "#b9372b", "#0f6f86")
MAX_CLIENTS = 40


def scope(user, client_id):
    """None = your own workspace, a clients row you own, or False when the id isn't yours (or is gone)."""
    if not client_id:
        return None
    r = C.row_by_id(app_tables.clients, client_id)
    return r if r is not None and r["owner"] == user else False


def client_dict(r):
    return {"id": r.get_id(), "name": r["name"] or "", "headline": r["headline"] or "", "color": r["color"] or COLORS[0]}


def listing(user):
    return [client_dict(r) for r in app_tables.clients.search(tables.order_by("name"), owner=user)]


@anvil.server.callable(require_user=True)
def list_clients():
    """The Clients page: every workspace with what is waiting in it."""
    me = C.require_user()
    counts: dict = {}
    nxt: dict = {}
    last: dict = {}
    for p in app_tables.posts.search(owner=me):
        k = p["client"].get_id() if p["client"] is not None else ""
        c = counts.setdefault(k, {"draft": 0, "scheduled": 0, "posted": 0})
        if p["status"] in c:
            c[p["status"]] += 1
        if p["status"] == "scheduled" and p["scheduled_at"] is not None:
            nxt[k] = min(nxt.get(k, p["scheduled_at"]), p["scheduled_at"])
        elif p["status"] == "posted" and p["posted_at"] is not None:
            last[k] = max(last.get(k, p["posted_at"]), p["posted_at"])
    waiting: dict = {}
    for v in app_tables.reviews.search(owner=me, closed=False):
        if v["post"] is None or v["post"]["status"] == "posted":
            continue
        k = v["client"].get_id() if v["client"] is not None else ""
        w = waiting.setdefault(k, {"waiting": 0, "changes": 0, "approved": 0})
        if v["state"] in w:
            w[v["state"]] += 1
    none = {"draft": 0, "scheduled": 0, "posted": 0}
    rows = [dict(c, counts=counts.get(c["id"], none), reviews=waiting.get(c["id"], {}),
                 next=C.iso(nxt.get(c["id"])), last=C.iso(last.get(c["id"]))) for c in listing(me)]
    return C.ok(clients=rows, own={"counts": counts.get("", none), "reviews": waiting.get("", {}), "next": C.iso(nxt.get("")), "last": C.iso(last.get(""))},
                unlocked=Lifetime.unlocked(me))


@anvil.server.callable(require_user=True)
def save_client(name, headline="", client_id=None):
    """Make a client workspace, or rename one you have."""
    me = C.require_user()
    name = C.text(name, 60)
    if len(name) < 2:
        return C.fail("Give the workspace a name.")
    if client_id:
        r = scope(me, client_id)
        if not r:
            return C.fail(GONE)
        r.update(name=name, headline=C.text(headline, 120), updated=C.now())
        return C.ok(client=client_dict(r))
    if not Lifetime.unlocked(me):
        return C.fail(Lifetime.LOCKED_MESSAGE)
    have = len(app_tables.clients.search(owner=me))
    if have >= MAX_CLIENTS:
        return C.fail("That's %d workspaces, the most one account can have. Delete one you no longer need." % MAX_CLIENTS)
    from . import Studio
    r = app_tables.clients.add_row(owner=me, name=name, headline=C.text(headline, 120), color=COLORS[have % len(COLORS)],
                                   voice={"about": C.text(headline, 120)}, pillars=[dict(x) for x in Studio.DEFAULT_PILLARS],
                                   cadence=2, reminders=True, timezone="", created=C.now(), updated=C.now())
    return C.ok(client=client_dict(r))


@anvil.server.callable(require_user=True)
def delete_client(client_id):
    """Delete a client workspace with everything in it."""
    me = C.require_user()
    r = scope(me, client_id)
    if not r:
        return C.fail(GONE)
    n = 0
    for t in (app_tables.reviews, app_tables.enquiries, app_tables.gallery, app_tables.posts, app_tables.ideas, app_tables.imports):
        for x in t.search(owner=me, client=r):
            n += t is app_tables.posts
            x.delete()
    r.delete()
    return C.ok(posts=n)
