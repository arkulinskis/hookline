"""One post in English and French: each version is its own draft, linked to the others by posts.pair.

"They match" is a person's judgement: it stores the fingerprint of every version (posts.pair_seen), and from then on a version that
changes shows a warning on all of them. A new version starts as "not read against each other yet".
"""
import secrets

import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import common as C
from . import Studio

LANGS = ("en", "fr-CA", "fr-FR")


def _group(me, r):
    if not r["pair"]:
        return [r]
    return [x for x in app_tables.posts.search(owner=me, pair=r["pair"]) if x["client"] == r["client"]]


@anvil.server.callable(require_user=True)
def make_version(post_id, own_lang, lang, text, first_comment=""):
    """A draft in another language, linked to this post. One per language: asking again opens the one that exists."""
    me = C.require_user()
    if own_lang not in LANGS or lang not in LANGS or own_lang == lang:
        return C.fail("Pick two different languages.")
    if not C.text(text, 3000, multiline=True):
        return C.fail("Write something first.")
    if C.rate_limited("save_post", 200, 3600):
        return C.fail("That's a lot of new posts in an hour. Take a breath and try again soon.")
    return _make(me, post_id, own_lang, lang, C.text(text, 3000, multiline=True), C.text(first_comment, 1250, multiline=True))


@tables.in_transaction
def _make(me, post_id, own_lang, lang, text, first_comment):
    r = C.row_by_id(app_tables.posts, post_id)
    if r is None or r["owner"] != me:
        return C.fail("That post no longer exists.")
    group = _group(me, r)
    for x in group:
        if x["lang"] == lang and x != r:
            return C.ok(exists=True, post=Studio.post_dict(x), source=Studio.post_dict(r))
    pair = r["pair"] or secrets.token_urlsafe(9)
    r.update(pair=pair, lang=own_lang)
    now = C.now()
    new = app_tables.posts.add_row(owner=me, client=r["client"], text=text, first_comment=first_comment, pillar=r["pillar"], format=r["format"],
                                   status="draft", notes="", metrics={}, url="", li_urn="", source_id="", reminded=False, is_demo=False,
                                   created=now, updated=now, lang=lang, pair=pair, pair_seen={r.get_id(): C.mark(r)}, work={})
    return C.ok(exists=False, post=Studio.post_dict(new), source=Studio.post_dict(r))


@anvil.server.callable(require_user=True)
def versions_match(post_id, marks):
    """"I read them side by side: they say the same." marks = {post id: the fingerprint the person was looking at}."""
    return _match(C.require_user(), post_id, marks if isinstance(marks, dict) else {})


@tables.in_transaction
def _match(me, post_id, marks):
    r = C.row_by_id(app_tables.posts, post_id)
    if r is None or r["owner"] != me:
        return C.fail("That post no longer exists.")
    group = _group(me, r)
    seen = {x.get_id(): C.mark(x) for x in group}
    if any(marks.get(k) != v for k, v in seen.items()):
        return C.ok(changed=True, posts=[Studio.post_dict(x) for x in group])
    for x in group:
        x["pair_seen"] = seen
    return C.ok(changed=False, posts=[Studio.post_dict(x) for x in group])


@anvil.server.callable(require_user=True)
def unlink_version(post_id):
    """Both posts stay; they just stop watching each other."""
    return _unlink(C.require_user(), post_id)


@tables.in_transaction
def _unlink(me, post_id):
    r = C.row_by_id(app_tables.posts, post_id)
    if r is None or r["owner"] != me:
        return C.fail("That post no longer exists.")
    rest = [x for x in _group(me, r) if x != r]
    for x in [r] + (rest if len(rest) == 1 else []):
        x.update(pair="", pair_seen={})
    return C.ok(posts=[Studio.post_dict(x) for x in [r] + rest])
