"""/linkedin-hook-checker: the hook checker as a plain page search engines can read. No sign-in, nothing sent anywhere:
the same engine as the app (theme/assets/hl.js) runs in the browser. "Finish it in Hookline" hands the text to the Studio
through this browser's storage (the seed Pages/Studio reads).

anvil.server.route serves it at the root of the app's domain, like seo_routes.py. To list it in the sitemap, add it to
seo/apps/hookline.json (generated file: don't edit seo_routes.py here).
"""
import anvil
import anvil.server

PATH = "/linkedin-hook-checker"
SITE = "https://hookline.arvifun.com"
TITLE = "LinkedIn hook checker: see where \u201csee more\u201d cuts your post"
DESC = ("Paste a LinkedIn post and see the first lines as phones and desktops cut them, with a score for the opening line "
        "and the reasons behind it. Free, no account, nothing leaves your browser.")

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<link rel="canonical" href="%(site)s%(path)s">
<meta property="og:title" content="%(title)s"><meta property="og:description" content="%(desc)s">
<meta property="og:url" content="%(site)s%(path)s"><meta property="og:type" content="website">
<link rel="icon" href="/_/theme/icon.svg">
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,400;9..40,600;9..40,700&family=DM+Serif+Display&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/_/theme/app.css">
<style>
.hc { max-width: 1080px; margin: 0 auto; padding: 28px 20px 72px; }
.hc-top { display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: clamp(28px, 6vw, 64px); }
.hc h1 { max-width: 15em; }
.hc-lead { max-width: 38em; font-size: 1.1rem; color: var(--c-muted); }
.hc-tool { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 20px clamp(24px, 5vw, 64px); margin: 32px 0 20px; align-items: start; }
.hc textarea { min-height: 260px; }
.hc-num { display: flex; align-items: baseline; gap: 12px; margin: 20px 0 6px; }
.hc-num b { font: 400 3rem/1 var(--font-display); color: var(--c-brand); font-variant-numeric: tabular-nums; }
.hc-why { margin: 0; padding-left: 1.1em; }
.hc-why li { margin: 4px 0; }
.hc-views { display: grid; gap: 8px; }
.hc-views h2 { font: 700 .95rem/1.3 var(--font-body); margin: 12px 0 0; }
.hc-text { max-width: 42em; margin-top: clamp(40px, 7vw, 88px); }
.hc-foot { margin-top: 56px; padding-top: 18px; border-top: 1px solid var(--c-line); font-size: .9rem; color: var(--c-muted); display: flex; gap: 8px 20px; flex-wrap: wrap; }
@media (max-width: 800px) { .hc-tool { grid-template-columns: minmax(0, 1fr); } }
</style>
</head>
<body>
<div class="ui hc">
  <header class="hc-top"><a class="ui-brand" href="/"><img src="/_/theme/icon.svg" alt="" width="32" height="32"><span>Hookline</span></a>
    <a class="ui-btn" href="/#auth/signup">Write in Hookline</a></header>
  <main>
    <h1>Does your first line survive \u201csee more\u201d?</h1>
    <p class="hc-lead">Paste a LinkedIn post. You see what a reader sees before they tap, on a phone and on a desktop, and what your opening line does well or badly. It runs in your browser: nothing is sent or saved.</p>
    <div class="hc-tool">
      <div>
        <label class="ui-field"><span>Your post</span><textarea id="hc-in" maxlength="3000" rows="11">I almost didn't post this.

For two years I wrote LinkedIn posts in my head and never pressed Publish.

What changed wasn't confidence. It was a system: one idea a day, a hook I'd stop for, and a fixed day to post.

What's the post you keep not writing?</textarea></label>
        <div aria-live="polite"><p class="hc-num"><b id="hc-score">0</b><span>out of 100 for the first line. This rates the writing. It can't predict reach.</span></p>
        <ul class="hc-why" id="hc-why"></ul></div>
        <p style="margin-top:20px"><a class="ui-btn primary" id="hc-go" href="/#studio/new">Finish it in Hookline</a></p>
        <p class="small muted">Needs a free account. Your text comes along.</p>
      </div>
      <div class="hc-views"><h2>On a phone</h2><div id="hc-m"></div><h2>On a desktop</h2><div id="hc-d"></div></div>
    </div>
    <noscript><p>The checker needs JavaScript. The advice below works without it.</p></noscript>
    <section class="hc-text">
      <h2>Where LinkedIn cuts a post</h2>
      <p>The feed shows the start of a post, then \u201csee more\u201d. LinkedIn doesn't publish the exact spot. This page uses about 140 characters on phones and 210 on desktop, or three lines, whichever comes first. Font size and screen width move it a little, so keep the point well before the cut.</p>
      <h2>What the score looks at</h2>
      <p>Length of the first line, a concrete number, a personal moment, tension or contrast. It takes points away for greetings, worn-out phrases, fancy Unicode letters, a pile of emoji and all caps. These are rules of thumb about clear writing. Nobody outside LinkedIn can tell you how far a post will travel.</p>
      <h2>Three openings to try</h2>
      <p>Start with the moment (\u201cThe client closed her laptop halfway through my demo.\u201d), with the number you'd tell a friend, or with the thing you changed your mind about. Then cut the first sentence and see whether the second one was the real start.</p>
      <p>More examples: <a href="/linkedin-hook-examples">10 first lines that earn a click</a>.</p>
    </section>
  </main>
  <footer class="hc-foot"><a href="/">Hookline</a><a href="/about">About</a><a href="https://arkvital.com">Contact developer: arkvital.com</a><span>Not affiliated with LinkedIn.</span></footer>
</div>
<script src="/_/theme/app-kit.js"></script>
<script src="/_/theme/hl.js"></script>
<script>
(function () {
  var $ = function (i) { return document.getElementById(i); }, box = $("hc-in");
  function draw() {
    var t = box.value, h = HL.hookScore(HL.hook(t));
    $("hc-score").textContent = h.score;
    $("hc-why").textContent = "";
    (h.why.length ? h.why : ["Nothing wrong with it, nothing that pulls either. Try the most surprising part first."]).forEach(function (w) {
      var li = document.createElement("li"); li.textContent = w; $("hc-why").appendChild(li);
    });
    ["mobile", "desktop"].forEach(function (m) {
      var el = $(m === "mobile" ? "hc-m" : "hc-d"), o = { name: "You", headline: "Your headline", mode: m };
      HL.py.feed(el, t, JSON.stringify(o), function () { o.expanded = true; HL.py.feed(el, box.value, JSON.stringify(o), function () {}); });
    });
  }
  box.addEventListener("input", draw);
  $("hc-go").addEventListener("click", function () { UI.store.set("seed", { text: box.value, pillar: "" }); });
  draw();
})();
</script>
</body>
</html>"""


def page():
    out = PAGE
    for k, v in {"title": TITLE, "desc": DESC, "site": SITE, "path": PATH}.items():
        out = out.replace("%(" + k + ")s", v)
    return out


ROUTE = getattr(anvil.server, "route", None)
if ROUTE:  # the Python 3.10+ server runtimes have it (same rule as seo_routes.py)
    @ROUTE(PATH)
    def hook_checker(**params):
        return anvil.server.HttpResponse(200, anvil.BlobMedia("text/html; charset=utf-8", page().encode("utf-8")),
                                         headers={"Cache-Control": "public, max-age=3600"})
