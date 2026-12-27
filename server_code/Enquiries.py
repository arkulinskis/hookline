"""Which posts brought calls: enquiries the member tags to a post by hand (Insights, "Which posts brought calls").

As little as possible about the person who got in touch: a day, how they came, what came of it. No name, no message, no field to
type one in. post = None means "I don't know", which is a normal answer.
"""
import datetime as dt

import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import Clients
from . import common as C

HOW = ("message", "comment", "email", "call", "form", "person", "other")
OUTCOME = ("none", "talk", "work")
MAX_ROWS = 2000


def enquiry_dict(r):
    return {"id": r.get_id(), "post_id": r["post"].get_id() if r["post"] is not None else "", "day": r["day"] or "", "how": r["how"] or "other",
            "outcome": r["outcome"] or "none", "example": bool(r["is_demo"])}


def listing(user, client):
    return [enquiry_dict(r) for r in app_tables.enquiries.search(tables.order_by("day", ascending=False), owner=user, client=client)]


@anvil.server.callable(require_user=True)
def save_enquiry(data, client_id=None):
    """Add one (no id) or change one. data = {id, post_id ("" = don't know), day, how, outcome}."""
    me = C.require_user()
    client = Clients.scope(me, client_id)
    if client is False:
        return C.fail(Clients.GONE)
    data = data if isinstance(data, dict) else {}
    try:
        day = dt.date.fromisoformat(str(data.get("day") or "")[:10])
    except ValueError:
        return C.fail("Pick the day they got in touch.")
    if day > (C.now() + dt.timedelta(days=1)).date() or day.year < 2003:
        return C.fail("That day can't be right.")
    if data.get("how") not in HOW or data.get("outcome") not in OUTCOME:
        return C.fail("Say how they got in touch and what came of it.")
    post = C.row_by_id(app_tables.posts, data["post_id"]) if data.get("post_id") else None
    if data.get("post_id"):
        if post is None or post["owner"] != me or post["client"] != client:
            return C.fail("That post isn't in this workspace anymore.")
        if post["status"] != "posted":
            return C.fail("Only a published post can bring an enquiry.")
    fields = dict(post=post, day=day.isoformat(), how=data["how"], outcome=data["outcome"])
    if data.get("id"):
        r = C.row_by_id(app_tables.enquiries, data["id"])
        if r is None or r["owner"] != me or r["client"] != client:
            return C.fail("That enquiry isn't here anymore.")
        r.update(**fields)
    else:
        if len(app_tables.enquiries.search(owner=me)) >= MAX_ROWS:
            return C.fail("That's %d enquiries, the most one account can keep. Delete old ones first." % MAX_ROWS)
        r = app_tables.enquiries.add_row(owner=me, client=client, post=post, day=fields["day"], how=str(data["how"]), outcome=str(data["outcome"]),
                                          created=C.now(), is_demo=False)
    return C.ok(enquiry=enquiry_dict(r))


@anvil.server.callable(require_user=True)
def delete_enquiry(enquiry_id):
    me = C.require_user()
    r = C.row_by_id(app_tables.enquiries, enquiry_id)
    if r is not None and r["owner"] != me:
        return C.fail("You can only delete your own.")
    if r is not None:
        r.delete()
    return C.ok()
