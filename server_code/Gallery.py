"""Before-and-after gallery: a member shows one real rewrite on a public page (GalleryPages.py), by choice, one post at a time.

    asking   a client workspace's post: the client has to say yes first, on their own private page (#share/<token>)
    waiting  the owner agreed; an admin reads it before it appears
    public   on /linkedin-rewrites
    refused  an admin said no (reason shown to the owner)
Both texts are copies taken from the saved post on the server; the owner may leave lines out. The draft kept as "before" is still
something the member typed, so whoever reads the entry has to judge whether it looks made up.
Taking it back deletes the row, in any state.
"""
import re
import secrets
import unicodedata

import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import Clients
from . import common as C

SHOWN = ("asking", "waiting", "public", "refused")
LEFT_OUT = "[left out]"
PRIVATE = re.compile(r"[\w.+-]+@[\w-]+\.\w+|(?<!\d)(?:\+?\d[\s().-]?){9,14}\d(?!\d)")
NOT_HERE = "That entry isn't here anymore."


def entry_dict(r):
    return {"id": r.get_id(), "post_id": r["post"].get_id() if r["post"] is not None else "", "before": r["before"], "after": r["after"],
            "change": r["change"], "author": r["author"] or "", "state": r["state"], "slug": r["slug"], "token": r["token"] or "",
            "client_ok": C.iso(r["client_ok"]), "reason": r["reason"] or "", "created": C.iso(r["created"])}


def states(user, client):
    """{post id: its gallery entry} for one workspace."""
    return {r["post"].get_id(): entry_dict(r) for r in app_tables.gallery.search(owner=user, client=client) if r["post"] is not None}


def _without(text, hide):
    hide = {int(x) for x in hide if isinstance(x, (int, float))} if isinstance(hide, list) else set()
    out = []
    for i, line in enumerate((text or "").split("\n")):
        line = LEFT_OUT if i in hide and line.strip() else line
        if line != LEFT_OUT or not out or out[-1] != LEFT_OUT:
            out.append(line)
    return "\n".join(out).strip()


def before_text(post, which):
    """The earlier text the server itself holds: the old post it was rewritten from, the draft before a rewrite, or what was said."""
    if which == "source":
        src = C.row_by_id(app_tables.posts, post["source_id"])
        return src["text"] if src is not None and src["owner"] == post["owner"] and src["client"] == post["client"] else ""
    return ((post["work"] or {}).get(which) or "") if which in ("before", "raw") else ""


def _slug(change):
    s = unicodedata.normalize("NFKD", change).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60].strip("-")
    return (s or "rewrite") + "-" + secrets.token_hex(3)


@anvil.server.callable(require_user=True)
def gallery_submit(post_id, data):
    """data = {which, hide_before, hide_after, change, author, lang, agree, seen_before, seen_after}: exactly what the preview showed."""
    me = C.require_user()
    data = data if isinstance(data, dict) else {}
    if data.get("agree") is not True:
        return C.fail("Tick the box first: it says what becomes public.")
    change = C.text(data.get("change"), 120)
    if len(change) < 8:
        return C.fail("Say in one line what changed. It becomes the title of the page.")
    if C.rate_limited("gallery_submit", 20, 3600):
        return C.fail("That's a lot of tries in an hour. Try again later.")
    return _submit(me, post_id, data, change)


@tables.in_transaction
def _submit(me, post_id, data, change):
    r = C.row_by_id(app_tables.posts, post_id)
    if r is None or r["owner"] != me:
        return C.fail("That post no longer exists.")
    if r["is_demo"]:
        return C.fail("Example posts are fictional, so they can't be shared as a real rewrite.")
    before = _without(before_text(r, data.get("which")), data.get("hide_before"))
    after = _without(r["text"], data.get("hide_after"))
    if before != data.get("seen_before") or after != data.get("seen_after"):
        return C.fail("The post changed since this preview. Close it and open it again.")
    if len(before.replace(LEFT_OUT, "").strip()) < 40 or len(after.replace(LEFT_OUT, "").strip()) < 40 or before == after:
        return C.fail("There has to be a real before and a real after, a few lines each.")
    author = C.text(data.get("author"), 60)
    if PRIVATE.search("\n".join([before, after, change, author])):
        return C.fail("There's an email address or phone number in there. Leave that line out, or take it out of the post.")
    for old in app_tables.gallery.search(post=r):
        old.delete()
    client = r["client"]
    g = app_tables.gallery.add_row(owner=me, client=client, post=r, before=before, after=after, change=change, author=author,
                                   lang="fr" if data.get("lang") == "fr" else "en", state="asking" if client is not None else "waiting",
                                   slug=_slug(change), token=secrets.token_urlsafe(18) if client is not None else "", client_ok=None, reason="",
                                   created=C.now(), decided=None)
    return C.ok(entry=entry_dict(g))


@anvil.server.callable(require_user=True)
def gallery_withdraw(entry_id):
    """Take it back: the page is gone at once and the copies are deleted."""
    me = C.require_user()
    g = C.row_by_id(app_tables.gallery, entry_id)
    if g is not None and g["owner"] != me:
        return C.fail("You can only take back your own.")
    if g is not None:
        g.delete()
    return C.ok()


# ------------------------------------------------------------------------------------------- the client's own yes (public link)
def _by_token(token):
    token = C.text(token, 60)
    return app_tables.gallery.get(token=token) if len(token) >= 20 else None


@anvil.server.callable
def gallery_client_open(token):
    """The page a client gets: exactly what would become public. Whoever holds the link can read it, and nothing else."""
    if C.rate_limited("gallery_client", 120, 3600):
        return C.fail("Too many tries. Wait a little and open the link again.")
    g = _by_token(token)
    if g is None:
        return C.fail("There is nothing to answer here. It may have been taken back.")
    return C.ok(before=g["before"], after=g["after"], change=g["change"], author=g["author"] or "", said_yes=g["client_ok"] is not None,
                public=g["state"] == "public", refused=g["state"] == "refused")


@anvil.server.callable
def gallery_client_answer(token, yes):
    """Yes sends it on to be read by an admin. No, also later, deletes it."""
    if C.rate_limited("gallery_client", 120, 3600):
        return C.fail("Too many tries. Wait a little and open the link again.")
    return _client_answer(token, yes is True)


@tables.in_transaction
def _client_answer(token, yes):
    g = _by_token(token)
    if g is None:
        return C.fail("There is nothing to answer here. It may have been taken back.")
    if not yes:
        g.delete()
        return C.ok(deleted=True)
    if g["state"] == "asking":
        g.update(state="waiting", client_ok=C.now())
    return C.ok(deleted=False)


# ------------------------------------------------------------------------------------------- admin
@anvil.server.callable(require_user=True)
def gallery_queue():
    """Entries to read before they appear, then what is public. Nothing that still waits for a client's yes."""
    C.require_admin()
    rows = [r for r in app_tables.gallery.search(tables.order_by("created", ascending=False)) if r["state"] in ("waiting", "public")]
    out = [dict(entry_dict(r), token="", from_client=r["client"] is not None) for r in rows]
    return C.ok(waiting=[x for x in out if x["state"] == "waiting"], public=[x for x in out if x["state"] == "public"])


@anvil.server.callable(require_user=True)
def gallery_decide(entry_id, publish, reason=""):
    C.require_admin()
    return _decide(entry_id, publish is True, C.text(reason, 300))


@tables.in_transaction
def _decide(entry_id, publish, reason):
    g = C.row_by_id(app_tables.gallery, entry_id)
    if g is None or g["state"] not in ("waiting", "public"):
        return C.fail(NOT_HERE)
    if g["client"] is not None and g["client_ok"] is None:
        return C.fail("The client hasn't said yes.")
    g.update(state="public" if publish else "refused", reason="" if publish else (reason or "It didn't fit the gallery."), decided=C.now())
    return C.ok()


def public_rows():
    return list(app_tables.gallery.search(tables.order_by("decided", ascending=False), state="public"))


def public_row(slug):
    g = app_tables.gallery.get(slug=C.text(slug, 90))
    return g if g is not None and g["state"] == "public" else None
