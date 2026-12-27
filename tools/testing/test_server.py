"""Server tests against the strict mock of Anvil (tools/testing/mock).

    python tools/testing/test_server.py          (no -I: reads anvil.yaml)          -> prints ALL OK, or the first failure

call(name, ...) runs a server function the way the browser does: by name, with require_user enforced,
and the reply must be JSON (a datetime or a row in a reply fails here, like it would break the page).
Add tests for every new server function: the happy path, bad input, and someone who isn't allowed.
"""
import datetime as dt
import importlib
import json
import os
import pathlib
import shutil
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
_tmp = pathlib.Path(tempfile.mkdtemp())
shutil.copytree(PROJECT / "server_code", _tmp / "app")
(_tmp / "app" / "__init__.py").write_text("")
os.environ["ANVIL_APP_YAML"] = str(PROJECT / "anvil.yaml")  # the mock's tables follow the app's own schema
sys.path[:0] = [str(HERE / "mock"), str(_tmp)]
import anvil.server  # noqa: E402
import anvil.users  # noqa: E402
import anvil.secrets  # noqa: E402
anvil.secrets.SECRETS["admin_emails"] = "admin@example.com"  # the App Secret, faked
import anvil.email  # noqa: E402
import anvil.http  # noqa: E402
import anvil.secrets  # noqa: E402
from anvil.tables import app_tables as T  # noqa: E402

M = {p.stem: importlib.import_module("app." + p.stem) for p in sorted((PROJECT / "server_code").glob("*.py"))}
now = dt.datetime.now(dt.timezone.utc)


def call(name, *args):
    r = anvil.server.call(name, *args)
    json.dumps(r)  # strict: must be JSON-able
    return r


def as_user(row):
    anvil.users.CURRENT[0] = row
    anvil.server.session.use(row.get_id() if row is not None else None)


def denied(name, *args):
    try:
        call(name, *args)
    except anvil.server.PermissionDenied:
        return True
    return False


def ok(r, msg=""):
    assert isinstance(r, dict) and r.get("ok"), (msg, r)
    return r


def bad(r, msg=""):
    assert isinstance(r, dict) and r.get("ok") is False and r.get("error"), (msg, r)
    return r


def person(email, name=None, **kw):
    return T.users.add_row(email=email, enabled=True, signed_up=now, display_name=name, **kw)


# ---------------------------------------------------------------------------------- accounts
admin = person("admin@example.com", "The Admin")
ana = person("ana@example.com", "Ana")
bob = person("bob@example.com")

as_user(None)
assert call("get_me") is None
assert denied("update_profile", "X")
as_user(admin)
assert call("get_me")["is_admin"] is True, "ADMIN_EMAILS become admins on first sign-in"
as_user(ana)
me = call("get_me")
assert me["name"] == "Ana" and me["is_admin"] is False
assert ana["last_seen"] is not None
as_user(bob)
assert call("get_me")["name"] == "Bob", "a name comes from the email when none is set"
bad(call("update_profile", " x "))
assert ok(call("update_profile", "  Bob   Stone "))["me"]["name"] == "Bob Stone"

# ---------------------------------------------------------------------------------- feedback
as_user(None)
bad(call("submit_feedback", "bug", "hi"))
ok(call("submit_feedback", "bug", "The button is broken", "guest@example.com", {"page": "#home", "evil": "x" * 9999}))
fb = T.feedback.search()[0]
assert fb["name"] == "Guest" and fb["email"] == "guest@example.com" and "evil" not in fb["context"] and fb["status"] == "new"
for i in range(4):
    ok(call("submit_feedback", "idea", "Idea number %d" % i))
bad(call("submit_feedback", "idea", "One too many this hour"), "rate limit")
as_user(ana)
ok(call("submit_feedback", "nonsense-kind", "Signed-in feedback"))
assert T.feedback.get(message="Signed-in feedback")["kind"] == "other"
assert denied("list_feedback")
as_user(admin)
lst = call("list_feedback")
assert lst["counts"]["new"] == 6 and len(lst["items"]) == 6
fid = lst["items"][0]["id"]
ok(call("set_feedback_status", fid, "done", "Fixed it"))
assert call("list_feedback", "done")["items"][0]["note"] == "Fixed it"
bad(call("set_feedback_status", fid, "weird"))
bad(call("set_feedback_status", "nope", "done"))
ok(call("delete_feedback", fid))
assert len(call("list_feedback")["items"]) == 5

# ---------------------------------------------------------------------------------- admin
as_user(ana)
for fn, args in [("admin_overview", ()), ("list_users", ()), ("set_admin", (bob.get_id(), True)), ("demo_load", ()), ("demo_remove", ())]:
    assert denied(fn, *args), fn
as_user(admin)
ov = call("admin_overview")
assert ov["users"] == 3 and ov["admins"] == 1 and ov["feedback_new"] == 5
assert len(call("list_users")["users"]) == 3 and len(call("list_users", "bob")["users"]) == 1
ok(call("set_admin", bob.get_id(), True))
assert bob["is_admin"] is True
bad(call("set_admin", admin.get_id(), False), "can't remove your own admin")
ok(call("set_enabled", bob.get_id(), False))
assert bob["enabled"] is False
bad(call("set_enabled", admin.get_id(), False))
ok(call("set_enabled", bob.get_id(), True))
ok(call("set_admin", bob.get_id(), False))
assert bob["is_admin"] is False

# ---------------------------------------------------------------------------------- the studio
as_user(None)
assert denied("get_workspace") and denied("save_post", {"text": "x"}) and denied("li_post", "x")
as_user(ana)
wsd = call("get_workspace")
assert len(wsd["posts"]) == 1 and wsd["posts"][0]["status"] == "draft", "a welcome draft on the first visit"
assert len(wsd["ideas"]) == 4 and len(wsd["profile"]["pillars"]) == 4 and wsd["profile"]["cadence"] == 3
assert wsd["linkedin"] == {"configured": False, "connected": False} and wsd["analytics"] is None
assert len(call("get_workspace")["posts"]) == 1, "the starter kit is added only once"
bad(call("save_post", {"text": "   ", "status": "draft"}))
bad(call("save_post", {"text": "Hello", "status": "scheduled"}), "scheduling needs a time")
p1 = ok(call("save_post", {"text": "My hook\n\nBody", "pillar": "story", "format": "weird", "status": "nonsense",
                           "metrics": {"impressions": "1200", "reactions": -5, "bogus": 3}, "url": "https://evil.example.com"}))["post"]
assert p1["format"] == "text" and p1["status"] == "draft" and p1["metrics"] == {"impressions": 1200, "reactions": 0} and p1["url"] == ""
when = (now + dt.timedelta(days=2)).isoformat()
p1 = ok(call("save_post", dict(p1, status="scheduled", scheduled_at=when)))["post"]
assert p1["status"] == "scheduled" and p1["scheduled_at"].startswith(when[:16])
bad(call("save_post", {"id": "nope", "text": "x"}))
as_user(bob)
bad(call("save_post", dict(p1, text="hijack")), "can't edit someone else's post")
bad(call("delete_post", p1["id"]))
bad(call("mark_posted", p1["id"]))
bad(call("save_metrics", p1["id"], {"impressions": 1}))
as_user(ana)
mp = ok(call("mark_posted", p1["id"], "https://www.linkedin.com/feed/update/urn:li:activity:7200000000000000999/"))["post"]
assert mp["status"] == "posted" and mp["posted_at"] and mp["url"].startswith("https://www.linkedin.com/")
mm = ok(call("save_metrics", p1["id"], {"impressions": 900, "comments": 4}))["post"]
assert mm["metrics"]["impressions"] == 900 and mm["metrics"]["comments"] == 4
big = ok(call("save_post", {"text": "x" * 5000}))["post"]
assert len(big["text"]) == 3000, "posts are capped at LinkedIn's 3,000 characters"
ok(call("delete_post", big["id"]))

# ideas
bad(call("save_idea", "x"))
idea = ok(call("save_idea", "A lesson from my first client", "lesson", "story"))["idea"]
assert idea["kind"] == "lesson" and not idea["used"]
assert ok(call("set_idea_used", idea["id"], True))["idea"]["used"]
assert len(ok(call("save_ideas", [{"text": "Idea one"}, {"text": "x"}, "junk", {"text": "Idea two", "kind": "story"}]))["ideas"]) == 2
as_user(bob)
bad(call("set_idea_used", idea["id"], False))
bad(call("delete_idea", idea["id"]))
as_user(ana)
ok(call("delete_idea", idea["id"]))

# voice, pillars, rhythm
pr = ok(call("save_profile", {"about": "UX designer", "samples": ["Post one is here", 7, "  "], "banned": ["synergy", ""], "tone": {"bold": 150, "evil": 3},
                              "card": {"summary": "Short and warm", "traits": ["direct", 5]}, "stats": {"chars": 600, "bad": "x"}},
                        [{"name": "Craft", "color": "#123456", "target": 60}, {"name": "Craft", "color": "red", "target": 400}, {"name": ""}], 30, False, "America/Toronto"))["profile"]
v = pr["voice"]
assert v["samples"] == ["Post one is here"] and v["banned"] == ["synergy"] and v["tone"] == {"bold": 100} and v["card"]["traits"] == ["direct"]
assert v["stats"] == {"chars": 600}
assert [x["id"] for x in pr["pillars"]] == ["craft", "craftx"] and pr["pillars"][1]["color"] == "#1e3a5f" and pr["pillars"][1]["target"] == 100
assert pr["cadence"] == 14 and pr["reminders"] is False and pr["timezone"] == "America/Toronto"
bad(call("save_profile", None, None, "lots"))

# ---------------------------------------------------------------------------------- reminders (never posts)
ok(call("save_profile", None, None, None, True))
due = ok(call("save_post", {"text": "Due soon hook\n\nbody", "status": "scheduled", "scheduled_at": (now + dt.timedelta(minutes=2)).isoformat()}))["post"]
later = ok(call("save_post", {"text": "Later hook", "status": "scheduled", "scheduled_at": (now + dt.timedelta(days=3)).isoformat()}))["post"]
anvil.email.OUTBOX[:] = []
sent = anvil.server.launch_background_task("send_reminders").get_return_value()
assert sent == 1 and anvil.email.OUTBOX[0]["to"] == "ana@example.com" and "Due soon hook" in anvil.email.OUTBOX[0]["text"]
assert anvil.server.launch_background_task("send_reminders").get_return_value() == 0, "one reminder per post"
assert T.posts.get_by_id(due["id"])["status"] == "scheduled", "reminders never post anything"
ok(call("save_post", dict(due, scheduled_at=(now + dt.timedelta(minutes=1)).isoformat())))
assert anvil.server.launch_background_task("send_reminders").get_return_value() == 1, "rescheduling re-arms the reminder"

# ---------------------------------------------------------------------------------- LinkedIn (official API, button only)
L = M["LinkedIn"]
bad(call("li_auth_url"), "not set up yet")
bad(call("li_post", later["id"]), "not connected")
anvil.secrets.SECRETS.update({"linkedin_client_id": "cid", "linkedin_client_secret": "csec"})
assert call("li_status")["configured"] is True
url = ok(call("li_auth_url"))["url"]
assert url.startswith(L.AUTH_URL) and "w_member_social" in anvil.http.url_encode(url) or "w_member_social" in url
state = T.li_links.get(user=ana)["state"]
assert L.li_callback(code="c", state="wrong").status == 200 and not T.li_links.get(user=ana)["token"]
anvil.http.REPLIES[L.TOKEN_URL] = {"access_token": "tok123", "expires_in": 5184000}
anvil.http.REPLIES[L.USERINFO_URL] = {"sub": "abc123", "name": "Ana Lima", "picture": "https://media.example.com/a.jpg"}
page = L.li_callback(code="c", state=state)
assert "Connected" in page.body and T.li_links.get(user=ana)["token"] == "tok123"
assert L.li_callback(code="c", state=state).body.find("expired") > 0, "a state works once"
st = call("li_status")
assert st["connected"] and st["name"] == "Ana Lima" and st["days_left"] >= 59
assert "token" not in json.dumps(st) or "tok123" not in json.dumps(st), "the token never goes to the browser"
assert L.little_text("Hi (you) #design_ops @x") == "Hi \\(you\\) {hashtag|\\#|design\\_ops} \\@x"
anvil.http.CALLS[:] = []
anvil.http.REPLIES[L.POSTS_URL] = ""
lp = ok(call("li_post", later["id"]))["post"]
assert lp["status"] == "posted" and lp["posted_via_api"]
sent_req = anvil.http.CALLS[-1]
body = json.loads(sent_req["data"])
assert body["author"] == "urn:li:person:abc123" and body["commentary"] == "Later hook" and sent_req["headers"]["LinkedIn-Version"] == L.api_version()
assert sent_req["headers"]["Authorization"] == "Bearer tok123"
bad(call("li_post", later["id"]), "can't post twice")
as_user(bob)
bad(call("li_post", due["id"]), "can't post someone else's post")
assert call("li_status")["connected"] is False
as_user(ana)
anvil.http.REPLIES[L.POSTS_URL] = lambda u, m, d: anvil.http.HttpError(401, "expired")
p3 = ok(call("save_post", {"text": "Another"}))["post"]
r401 = bad(call("li_post", p3["id"]))
assert "expired" in r401["error"] and call("li_status")["connected"] is False
ok(call("li_disconnect"))
assert T.li_links.get(user=ana) is None
assert denied("li_admin") and denied("li_set_version", "202609")
as_user(admin)
assert call("li_admin")["configured"] is True
bad(call("li_set_version", "nope"))
ok(call("li_set_version", "202609"))
assert L.api_version() == "202609"

# ---------------------------------------------------------------------------------- analytics import
as_user(ana)
bad(call("import_analytics", {"daily": [], "top": []}))
imp = ok(call("import_analytics", {"daily": [{"date": "2026-10-01", "impressions": "120", "engagements": 5}, {"date": "bad"}],
                                   "top": [{"url": "https://www.linkedin.com/posts/ana_ux-activity-7200000000000000999-abcd", "date": "2026-10-01", "impressions": 4321, "engagements": 99}],
                                   "followers": [{"date": "2026-10-01", "new": 3}], "followers_total": "5000",
                                   "demographics": [{"category": "Job titles", "value": "Designer", "pct": 140}]}))
assert imp["matched"] == 1, "export rows match posts by their activity id, whatever the URL shape"
assert T.posts.get_by_id(p1["id"])["metrics"]["impressions"] == 4321
an = call("get_workspace")["analytics"]
assert len(an["daily"]) == 1 and an["followers_total"] == 5000 and an["demographics"][0]["pct"] == 100.0
ok(call("clear_analytics"))
assert call("get_workspace")["analytics"] is None

# ---------------------------------------------------------------------------------- carousel as a PDF document post
import anvil  # noqa: E402
as_user(ana)
T.li_links.add_row(user=ana, sub="abc123", name="Ana Lima", picture="", token="tok456", expires_at=now + dt.timedelta(days=30), state="")
car = ok(call("save_post", {"text": "Good forms ask fewer questions.\n\nSwipe for the breakdown.", "format": "carousel",
                            "carousel": {"theme": "navy", "slides": [{"title": "Good forms", "body": "ask fewer questions"}]}}))["post"]
pdf = anvil.BlobMedia("application/pdf", b"%PDF-1.3 fake carousel", name="c.pdf")
bad(call("li_post_document", anvil.BlobMedia("text/plain", b"hello", name="x.txt"), car["id"]), "only PDFs")
bad(call("li_post_document", anvil.BlobMedia("application/pdf", b"%PDF" + b"x" * (21 * 1024 * 1024), name="big.pdf"), car["id"]), "size cap")
anvil.http.REPLIES["https://api.linkedin.com/rest/documents"] = {"value": {"uploadUrl": "https://www.linkedin.com/dms-uploads/abc", "document": "urn:li:document:D123"}}
anvil.http.REPLIES["https://www.linkedin.com/dms-uploads/"] = ""
anvil.http.REPLIES[L.POSTS_URL] = ""
anvil.http.CALLS[:] = []
as_user(bob)
bad(call("li_post_document", pdf, car["id"]), "can't post someone else's carousel")
as_user(ana)
done = ok(call("li_post_document", pdf, car["id"], "Good forms"))["post"]
assert done["status"] == "posted" and done["posted_via_api"] and done["format"] == "carousel"
init, put, post = anvil.http.CALLS[-3:]
assert init["url"] == L.DOCS_INIT_URL and json.loads(init["data"]) == {"initializeUploadRequest": {"owner": "urn:li:person:abc123"}}
assert put["method"] == "PUT" and put["url"] == "https://www.linkedin.com/dms-uploads/abc" and put["data"] is pdf and put["headers"]["Authorization"] == "Bearer tok456"
pb = json.loads(post["data"])
assert pb["content"] == {"media": {"title": "Good forms", "id": "urn:li:document:D123"}} and pb["commentary"].startswith("Good forms ask fewer")
bad(call("li_post_document", pdf, car["id"]), "already posted")
car2 = ok(call("save_post", {"text": "Another carousel", "format": "carousel"}))["post"]
anvil.http.REPLIES["https://www.linkedin.com/dms-uploads/"] = lambda u, m, d: anvil.http.HttpError(401, "expired")
r = bad(call("li_post_document", pdf, car2["id"]))
assert "expired" in r["error"] and call("li_status")["connected"] is False and T.posts.get_by_id(car2["id"])["status"] == "draft"
anvil.http.REPLIES["https://www.linkedin.com/dms-uploads/"] = ""
ok(call("li_disconnect"))

# ---------------------------------------------------------------------------------- examples in your own workspace
n_before = len(call("get_workspace")["posts"])
assert ok(call("add_examples", None, 300))["added"] == 26
hrs = {(p["posted_at"] - dt.timedelta(minutes=300)).hour for p in T.posts.search(is_demo=True) if p["posted_at"]}
assert hrs <= {8, 9, 12, 17}, hrs   # example posts go out in the member's own day, not at 3 in the morning
wsx = call("get_workspace")
assert wsx["has_examples"] and len(wsx["posts"]) == n_before + 26 and wsx["analytics"]["example"]
assert ok(call("add_examples"))["added"] == 0, "examples load once"
as_user(bob)
assert len(call("get_workspace")["posts"]) == 1, "examples stay in Ana's workspace"
as_user(ana)
ok(call("remove_examples"))
wsr = call("get_workspace")
assert not wsr["has_examples"] and len(wsr["posts"]) == n_before and wsr["analytics"] is None

# ---------------------------------------------------------------------------------- client workspaces
as_user(bob)
own_n = len(call("get_workspace")["posts"])
acme = ok(call("save_client", "Dana Cole", "COO at a logistics firm"))["client"]
other = ok(call("save_client", "Second Client"))["client"]
bad(call("save_client", " "))
cp = ok(call("save_post", {"text": "Dana's draft"}, acme["id"]))["post"]
assert [p["id"] for p in call("get_workspace", acme["id"])["posts"]] == [cp["id"]]
assert not call("get_workspace", other["id"])["posts"] and len(call("get_workspace")["posts"]) == own_n, "workspaces never mix"
ok(call("save_post", dict(cp, text="Dana's draft, edited"), other["id"]))
assert len(call("get_workspace", acme["id"])["posts"]) == 1, "an existing post stays in its own workspace"
ok(call("save_profile", {"about": "Dana voice"}, None, 5, None, None, acme["id"]))
assert call("get_workspace", acme["id"])["profile"]["voice"]["about"] == "Dana voice"
assert call("get_workspace")["profile"]["voice"].get("about") != "Dana voice"
ok(call("save_idea", "An idea for Dana", "", "", None, acme["id"]))
assert len(call("get_workspace", acme["id"])["ideas"]) == 1
assert bad(M["LinkedIn"].li_post(cp["id"])), "a client's post never goes out on my own LinkedIn"
as_user(ana)
for fn, args in (("get_workspace", (acme["id"],)), ("save_post", ({"text": "x"}, acme["id"])), ("save_client", ("Stolen", "", acme["id"])),
                 ("delete_client", (acme["id"],)), ("import_posts", ([], acme["id"])), ("luck_check", (acme["id"],)),
                 ("create_review", ([cp["id"]], None)), ("add_examples", (acme["id"],))):
    bad(call(fn, *args), fn)

# ---------------------------------------------------------------------------------- approval links
as_user(bob)
bad(call("create_review", [], acme["id"]))
tok = ok(call("create_review", [cp["id"], cp["id"]], acme["id"]))
assert tok["count"] == 1
as_user(None)
rv = ok(call("review_open", tok["token"]))
assert rv["name"] == "Dana Cole" and len(rv["items"]) == 1 and "bob@example.com" not in json.dumps(rv)
bad(call("review_open", "guess"))
it = rv["items"][0]
bad(call("review_answer", "wrong", it["id"], "approved", "", it["v"]))
bad(call("review_answer", tok["token"], it["id"], "changes", "", it["v"]))
anvil.email.OUTBOX[:] = []
ok(call("review_answer", tok["token"], it["id"], "approved", "", it["v"]))
assert len(anvil.email.OUTBOX) == 1 and "approved" in anvil.email.OUTBOX[0]["subject"], anvil.email.OUTBOX   # every post answered: one mail
ok(call("review_answer", tok["token"], it["id"], "changes", "Second thoughts", it["v"]))
assert len(anvil.email.OUTBOX) == 1   # same text, changed mind: no second mail
ok(call("review_answer", tok["token"], it["id"], "approved", "", it["v"]))
as_user(bob)
st = call("get_workspace", acme["id"])["reviews"][cp["id"]]
assert st["state"] == "approved" and not st["stale"]
ok(call("save_post", dict(cp, text="Changed after the yes")))
assert call("get_workspace", acme["id"])["reviews"][cp["id"]]["stale"], "an approval only counts for the text that was read"
# reminders follow the client workspace's own switch, not the writer's
as_user(bob)
soon = {"text": "Client post due", "status": "scheduled", "scheduled_at": (now + dt.timedelta(minutes=2)).isoformat()}
ok(call("save_profile", None, None, None, False, None, acme["id"]))
one = ok(call("save_post", dict(soon), acme["id"]))["post"]
anvil.email.OUTBOX[:] = []
assert anvil.server.launch_background_task("send_reminders").get_return_value() == 0 and not anvil.email.OUTBOX
ok(call("save_profile", None, None, None, True, None, acme["id"]))
two = ok(call("save_post", dict(soon), acme["id"]))["post"]
assert anvil.server.launch_background_task("send_reminders").get_return_value() == 1 and acme["name"] in anvil.email.OUTBOX[0]["subject"]
for x in (one, two):
    ok(call("delete_post", x["id"]))
# a correction becomes a standing rule of that client's voice, and only of theirs
rl = ok(call("keep_rule", "Say pallets, never units", acme["id"]))["profile"]["voice"]["rules"]
assert rl == ["Say pallets, never units"]
assert ok(call("keep_rule", "say PALLETS, never units", acme["id"]))["profile"]["voice"]["rules"] == rl   # no doubles
assert "rules" not in call("get_workspace")["profile"]["voice"] or not call("get_workspace")["profile"]["voice"]["rules"]
bad(call("keep_rule", " ", acme["id"]))
as_user(ana)
bad(call("keep_rule", "Not mine to set", acme["id"]))
as_user(None)
r = ok(call("review_answer", tok["token"], it["id"], "approved", "", it["v"]))
assert r["changed"] and r["item"]["text"] == "Changed after the yes"
as_user(ana)
assert call("close_review", tok["token"])["closed"] == 0
as_user(bob)
assert call("close_review", tok["token"])["closed"] == 1
bad(call("review_open", tok["token"]))

# ---------------------------------------------------------------------------------- past posts + numbers + luck check
past = [{"date": "2026-0%d-1%d 09:00:00" % (m, d), "text": "Post %d-%d about work%s" % (m, d, "?" if d % 2 else ""), "url": ""} for m in range(1, 6) for d in range(0, 5)]
r = ok(call("import_posts", past + [{"date": "nope", "text": "x"}], acme["id"]))
assert r["added"] == 25 and r["empty"] == 1, r
assert ok(call("import_posts", past, acme["id"]))["skipped"] == 25
top = [{"url": "https://www.linkedin.com/feed/update/urn:li:activity:71000000000000%05d" % i, "date": p["date"][:10], "impressions": 5000 if p["text"].endswith("?") else 500, "engagements": 9} for i, p in enumerate(past)]
r = ok(call("import_analytics", {"daily": [{"date": "2026-01-10", "impressions": 5}], "top": top}, acme["id"]))
assert r["by_day"] == 25 and r["by_link"] == 0, r
lk = ok(call("luck_check", acme["id"], 300))
q = next(x for x in lk["rows"] if x["label"] == "Ends with a question")
assert q["verdict"] == "clear" and q["ratio"] == 10.0, q
assert ok(call("set_topics", {cp["id"]: "story"}, acme["id"]))["saved"] == 1
src = call("get_workspace", acme["id"])["posts"][0]
assert ok(call("save_post", {"text": "A fresh take", "source_id": src["id"]}, acme["id"]))["post"]["source_id"] == src["id"]
assert ok(call("save_post", {"text": "A fresh take", "source_id": src["id"]}))["post"]["source_id"] == "", "no links across workspaces"
assert ok(call("list_clients"))["clients"][0]["counts"]["posted"] == 25
row = ok(call("list_clients"))["clients"][0]
assert row["last"] and "next" in row   # the overview knows the last post and the next one
ok(call("delete_client", acme["id"]))
assert not [p for p in T.posts.search(owner=bob) if p["client"] is not None]

# ---------------------------------------------------------------------------------- 2026-12-26: writing tools, enquiries, versions, gallery
as_user(bob)
clio = ok(call("save_client", "Clio Marsh"))["client"]
# two tabs on one post: the second save doesn't wipe the first one's words, and an open editor never wipes results
d1 = ok(call("save_post", {"text": "First version of a draft"}))["post"]
tab_a, tab_b = dict(d1, base=d1["rev"]), dict(d1, base=d1["rev"])
a1 = ok(call("save_post", dict(tab_a, text="Tab A was here")))["post"]
r = ok(call("save_post", dict(tab_b, text="Tab B overwrites?")))
assert r["conflict"] and r["post"]["text"] == "Tab A was here" and T.posts.get_by_id(d1["id"])["text"] == "Tab A was here"
r = ok(call("save_post", dict(tab_b, text="Tab B, on purpose", base=r["post"]["rev"])))
assert not r.get("conflict") and r["post"]["text"] == "Tab B, on purpose"
mp = ok(call("mark_posted", d1["id"], ""))["post"]
ok(call("save_metrics", d1["id"], {"impressions": 900}, ""))
r = ok(call("save_post", dict(mp, base=mp["rev"], text="Fixed a typo", metrics={})))
assert not r.get("conflict") and r["post"]["metrics"]["impressions"] == 900, r

# sources, kept lines, spoken words
ok(call("save_work", d1["id"], {"sources": {"40": "The stock list of March"}, "keep": "A line I like", "raw": "um forty pallets"}))
w = ok(call("save_work", d1["id"], {"sources": {"30%": "My own count"}, "before": "The older words"}))["work"]
assert w["sources"] == {"40": "The stock list of March", "30%": "My own count"} and w["kept"] == ["A line I like"] and w["raw"] and w["before"]
w = ok(call("save_work", d1["id"], {"sources": {"40": ""}, "unkeep": "A line I like", "replies": [{"say": "How?", "reply": "Slowly"}, "junk", {"reply": ""}]}))["work"]
assert w["sources"] == {"30%": "My own count"} and w["kept"] == [] and w["replies"] == [{"say": "How?", "reply": "Slowly"}]
bad(call("save_work", d1["id"], "junk"))
as_user(ana)
bad(call("save_work", d1["id"], {"keep": "mine now"}))
as_user(None)
assert denied("save_work", d1["id"], {}) and denied("save_enquiry", {}) and denied("make_version", d1["id"], "en", "fr-CA", "x") and denied("gallery_submit", d1["id"], {})
assert denied("delete_enquiry", "x") and denied("versions_match", d1["id"], {}) and denied("unlink_version", d1["id"]) and denied("gallery_withdraw", "x")
assert denied("gallery_queue") and denied("gallery_decide", "x", True)

# enquiries: tagged by hand, "don't know" is fine, never across workspaces
as_user(bob)
day = now.date().isoformat()
e1 = ok(call("save_enquiry", {"post_id": d1["id"], "day": day, "how": "message", "outcome": "none"}))["enquiry"]
e2 = ok(call("save_enquiry", {"post_id": "", "day": day, "how": "call", "outcome": "work"}))["enquiry"]
assert e1["post_id"] == d1["id"] and e2["post_id"] == "" and set(e1) == {"id", "post_id", "day", "how", "outcome", "example"}
assert ok(call("save_enquiry", {"id": e1["id"], "post_id": d1["id"], "day": day, "how": "message", "outcome": "talk"}))["enquiry"]["outcome"] == "talk"
for junk in ({"day": "soon", "how": "call", "outcome": "none"}, {"day": "2999-01-01", "how": "call", "outcome": "none"}, {"day": day, "how": "fax", "outcome": "none"}, {"day": day, "how": "call", "outcome": "none", "post_id": "nope"}, "junk"):
    bad(call("save_enquiry", junk))
draft = ok(call("save_post", {"text": "Never published"}))["post"]
bad(call("save_enquiry", {"post_id": draft["id"], "day": day, "how": "call", "outcome": "none"}))
bad(call("save_enquiry", {"post_id": d1["id"], "day": day, "how": "call", "outcome": "none"}, clio["id"]), "own post in a client workspace")
bad(call("save_enquiry", {"id": e1["id"], "day": day, "how": "call", "outcome": "none"}, clio["id"]), "own enquiry from a client workspace")
assert len(call("get_workspace")["enquiries"]) == 2 and call("get_workspace", clio["id"])["enquiries"] == []
as_user(ana)
bad(call("save_enquiry", {"post_id": d1["id"], "day": day, "how": "call", "outcome": "none"}))
bad(call("save_enquiry", {"id": e1["id"], "day": day, "how": "call", "outcome": "none"}))
bad(call("delete_enquiry", e1["id"]))
as_user(bob)
ok(call("delete_enquiry", e2["id"]))

# comments on single lines
cp2 = ok(call("save_post", {"text": "Line one\n\nLine two, 45 pallets"}, clio["id"]))["post"]
tk = ok(call("create_review", [cp2["id"]], clio["id"]))["token"]
as_user(None)
it = ok(call("review_open", tk))["items"][0]
r = ok(call("review_answer", tk, it["id"], "changes", "", it["v"], [{"line": 2, "note": "It was 40"}, {"line": 1, "note": "empty line"}, {"line": 99, "note": "gone"}, "junk"]))
assert r["item"]["lines"] == [{"line": 2, "text": "Line two, 45 pallets", "note": "It was 40"}], r
bad(call("review_answer", tk, it["id"], "changes", "", it["v"], [{"line": 99, "note": "gone"}]))
as_user(bob)
assert call("get_workspace", clio["id"])["reviews"][cp2["id"]]["lines"][0]["note"] == "It was 40"

# language versions
v = ok(call("make_version", draft["id"], "en", "fr-CA", "Jamais publié"))
assert not v["exists"] and v["post"]["lang"] == "fr-CA" and v["source"]["lang"] == "en" and v["post"]["pair"] == v["source"]["pair"] != ""
assert ok(call("make_version", draft["id"], "en", "fr-CA", "Encore"))["exists"]
bad(call("make_version", draft["id"], "en", "en", "Same"))
bad(call("make_version", draft["id"], "en", "de", "Nein"))
bad(call("make_version", draft["id"], "en", "fr-FR", " "))
marks = {v["post"]["id"]: v["post"]["mark"], v["source"]["id"]: v["source"]["mark"]}
r = ok(call("versions_match", draft["id"], marks))
assert not r["changed"] and all(p["pair_seen"] == marks for p in r["posts"])
fr = ok(call("save_post", dict(v["post"], base=r["posts"][0]["rev"] if r["posts"][0]["id"] == v["post"]["id"] else r["posts"][1]["rev"], text="Jamais publié, vraiment")))["post"]
assert fr["pair_seen"][fr["id"]] != fr["mark"], "a version that changed no longer matches its fingerprint"
assert ok(call("versions_match", draft["id"], marks))["changed"], "agreeing to words that changed meanwhile is refused"
as_user(ana)
bad(call("make_version", draft["id"], "en", "fr-FR", "Pas à moi"))
bad(call("versions_match", draft["id"], marks))
bad(call("unlink_version", draft["id"]))
as_user(bob)
assert all(p["pair"] == "" for p in ok(call("unlink_version", draft["id"]))["posts"])

# before and after gallery: own post
OLD, NEW = "We are thrilled to announce a great project with great results for all.", "The driver raised a hand.\n\nThe client was called Peter.\n\nWe turned the shelves around that night. <b>Done</b>"
g1 = ok(call("save_post", {"text": NEW}))["post"]
ok(call("save_work", g1["id"], {"before": OLD}))
shown = NEW.replace("The client was called Peter.", "[left out]")
give = {"which": "before", "hide_before": [], "hide_after": [2], "change": "Start with the <i>driver</i>", "author": "", "lang": "en", "agree": True, "seen_before": OLD, "seen_after": shown}
bad(call("gallery_submit", g1["id"], dict(give, agree=False)))
bad(call("gallery_submit", g1["id"], dict(give, change="short")))
bad(call("gallery_submit", g1["id"], dict(give, hide_after=[])), "the preview must be exactly what gets published")
bad(call("gallery_submit", g1["id"], dict(give, which="raw", seen_before="made up before text that is long enough to pass")), "a made-up before")
bad(call("gallery_submit", g1["id"], dict(give, author="call me at bob@example.com")))
en = ok(call("gallery_submit", g1["id"], give))["entry"]
G = M["GalleryPages"]
assert en["state"] == "waiting" and G.entry_html(en["slug"]) is None and en["slug"] not in G.index_html(), "nothing appears before an admin read it"
bad(call("gallery_client_open", ""))
as_user(ana)
bad(call("gallery_submit", g1["id"], give))
bad(call("gallery_withdraw", en["id"]))
assert denied("gallery_queue") and denied("gallery_decide", en["id"], True)
as_user(admin)
assert [x["id"] for x in ok(call("gallery_queue"))["waiting"]] == [en["id"]]
assert call("admin_overview")["to_read"] == 1
ok(call("gallery_decide", en["id"], True))
page = G.entry_html(en["slug"])
assert "Peter" not in page and "&lt;b&gt;Done" in page and "<b>Done" not in page and "&lt;i&gt;driver" in page and "bob@example.com" not in page
assert en["slug"] in G.index_html() and "marked as samples" in G.index_html()
ok(call("gallery_decide", en["id"], False, "Too thin"))
assert G.entry_html(en["slug"]) is None
as_user(bob)
assert call("get_workspace")["gallery"][g1["id"]]["reason"] == "Too thin"
en = ok(call("gallery_submit", g1["id"], give))["entry"]
as_user(admin)
ok(call("gallery_decide", en["id"], True))
as_user(bob)
ok(call("gallery_withdraw", en["id"]))
assert G.entry_html(en["slug"]) is None and not list(T.gallery.search())
# a client's post needs the client's own yes first
g2 = ok(call("save_post", {"text": NEW}, clio["id"]))["post"]
ok(call("save_work", g2["id"], {"before": OLD}))
en = ok(call("gallery_submit", g2["id"], give))["entry"]
assert en["state"] == "asking" and len(en["token"]) >= 20
as_user(admin)
assert not ok(call("gallery_queue"))["waiting"]
bad(call("gallery_decide", en["id"], True))
as_user(None)
seen = ok(call("gallery_client_open", en["token"]))
assert seen["before"] == OLD and "Peter" not in json.dumps(seen) and "bob@" not in json.dumps(seen)
bad(call("gallery_client_open", "guess"))
bad(call("gallery_client_answer", "guess", True))
ok(call("gallery_client_answer", en["token"], True))
as_user(admin)
q = ok(call("gallery_queue"))["waiting"]
assert len(q) == 1 and q[0]["from_client"] and q[0]["token"] == ""
ok(call("gallery_decide", en["id"], True))
assert G.entry_html(en["slug"])
as_user(None)
assert ok(call("gallery_client_answer", en["token"], False))["deleted"] and G.entry_html(en["slug"]) is None, "the client can change their mind"
for s in G.SAMPLES:
    assert "Sample written by Hookline" in G.entry_html(s["slug"])
assert "Nobody has shared a rewrite yet" in G.index_html() and G.entry_html("../x") is None
as_user(bob)
ok(call("gallery_submit", g1["id"], give))
ok(call("delete_post", g1["id"]))
assert not list(T.gallery.search())
ok(call("delete_post", d1["id"]))
assert [e["post_id"] for e in call("get_workspace")["enquiries"]] == [""], "the enquiry stays, without the post"
ok(call("delete_enquiry", e1["id"]))
ok(call("save_enquiry", {"day": day, "how": "call", "outcome": "none"}, clio["id"]))
ok(call("delete_client", clio["id"]))
assert not list(T.enquiries.search())

# ---------------------------------------------------------------------------------- admin demo data
as_user(admin)
ok(call("demo_load"))
ok(call("demo_load"))
assert M["DemoData"].counts()["posts"] == 26 and M["DemoData"].counts()["users"] == 1, "reloading replaces instead of doubling"
ov = call("admin_overview")
assert ov["posts"] >= 3 and ov["linkedin"] == 0
ok(call("demo_remove"))
assert M["DemoData"].state() == "removed" and not T.posts.search(is_demo=True) and not T.users.search(is_demo=True)
assert T.posts.get_by_id(p1["id"]) is not None, "removing demo data keeps real posts"

# ---------------------------------------------------------------------------------- Privacy & Terms
if "legal_server" in M:
    as_user(ana)
    st = call("legal_state")
    assert st["signedIn"] and st["accepted_version"] is None
    ok(call("legal_accept", st["version"], "signup"))
    assert ana["legal_source"] == "signup" and call("legal_state")["accepted_version"] == st["version"]

# ---------------------------------------------------------------------------------- every callable is covered by a permission check
# A callable that changes data without require_user / a C.require_* check is a security hole. List the public ones here.
PUBLIC = {"log_client_error", "session_ping", "get_me", "submit_feedback", "legal_state", "legal_accept", "lifetime_status", "lifetime_confirm",
          "review_open", "review_answer", "gallery_client_open", "gallery_client_answer"}
for name, (f, need) in sorted(anvil.server.CALLABLES.items()):
    if name in PUBLIC:
        continue
    assert need, "%s is callable by anyone: add require_user=True (or list it in PUBLIC in test_server.py)" % name

print("ALL OK (%d server functions)" % len(anvil.server.CALLABLES))
