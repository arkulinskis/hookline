"""What belongs to a draft but isn't the post: sources behind its claims, lines kept on purpose, the words as they were spoken, the
text before a rewrite, prepared replies. Private to the workspace; an approval link or the gallery never shows any of it.

Saved apart from the text (posts.work), one key at a time, so an open editor and an open dialog never overwrite each other.
"""
import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import common as C

MAX_SOURCES, MAX_KEPT, MAX_REPLIES = 60, 60, 10


def _merge(work, change):
    """The post's work with one change applied. change may hold sources {claim: text or ""}, keep / unkeep [line], raw, before, replies."""
    work = dict(work or {})
    if isinstance(change.get("sources"), dict):
        have = dict(work.get("sources") or {})
        for k, v in list(change["sources"].items())[:MAX_SOURCES]:
            k, v = C.text(k, 200), C.text(v, 500)
            if v:
                have[k] = v
            else:
                have.pop(k, None)
        work["sources"] = dict(list(have.items())[-MAX_SOURCES:])
    if isinstance(change.get("keep"), str) and C.text(change["keep"], 300):
        k = C.text(change["keep"], 300)
        work["kept"] = ([x for x in work.get("kept") or [] if x != k] + [k])[-MAX_KEPT:]
    if isinstance(change.get("unkeep"), str):
        work["kept"] = [x for x in work.get("kept") or [] if x != C.text(change["unkeep"], 300)]
    if isinstance(change.get("raw"), str):
        work["raw"] = C.text(change["raw"], 12000, multiline=True)
    if isinstance(change.get("before"), str):
        work["before"] = C.text(change["before"], 3000, multiline=True)
    if isinstance(change.get("replies"), list):
        out = []
        for x in change["replies"][:MAX_REPLIES]:
            if isinstance(x, dict) and C.text(x.get("reply"), 600, multiline=True):
                out.append({"say": C.text(x.get("say"), 300), "reply": C.text(x.get("reply"), 600, multiline=True)})
        work["replies"] = out
    return work


@tables.in_transaction
def _save(me, post_id, change):
    r = C.row_by_id(app_tables.posts, post_id)
    if r is None or r["owner"] != me:
        return C.fail("That post no longer exists.")
    r["work"] = _merge(r["work"], change)
    return C.ok(work=r["work"])


@anvil.server.callable(require_user=True)
def save_work(post_id, change):
    me = C.require_user()
    if not isinstance(change, dict):
        return C.fail("Nothing to save.")
    return _save(me, post_id, change)
