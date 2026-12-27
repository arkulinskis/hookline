"""/linkedin-rewrites and /linkedin-rewrites/<slug>: before-and-after pages as plain HTML that search engines can read.

Shows entries an admin let through (Gallery.py) plus three samples written by Hookline, always labelled as samples. Everything a person
typed is escaped. Never cached: when somebody takes a rewrite back, its page is gone at the next visit. To list the pages in the
sitemap, add /linkedin-rewrites to seo/apps/hookline.json (generated file: don't edit seo_routes.py here).
"""
from html import escape

import anvil
import anvil.server

from . import Gallery

PATH = "/linkedin-rewrites"
SITE = "https://hookline.arvifun.com"
PAGE_SIZE = 60

# Written by Hookline to show what kind of change helps. Nobody's real post: every page and list row says so.
SAMPLES = [
    {"slug": "sample-start-with-the-moment", "change": "Start with the moment, not the announcement", "lang": "en",
     "before": "I'm thrilled to announce that our team has successfully completed a major warehouse project!\n\nIt was an incredible journey with many challenges along the way. I learned so much about the importance of communication.\n\nTeamwork makes the dream work!",
     "after": "The forklift driver raised his hand and said: \"Why don't you just turn the shelves around?\"\n\nWe had spent three weeks on a new floor plan. He had driven that floor for years.\n\nWe turned the shelves around.\n\nWho in your building already knows the answer to the thing you're planning?",
     "why": "The first version could be about any team. The second has a person, a sentence somebody said and one decision."},
    {"slug": "sample-say-what-you-mean", "change": "Swap the big words for what happened", "lang": "en",
     "before": "We leverage cutting-edge, data-driven solutions to empower stakeholders and unlock significant value across the entire customer journey.\n\nReach out to learn how we can help you take it to the next level.",
     "after": "Most of our work is boring: we call people who cancelled and ask why.\n\nThen we show the client the list, longest reason first.\n\nIt's rarely the price. It's usually an email nobody answered.",
     "why": "Six words that sound like work were hiding the work itself. The rewrite says what a day looks like."},
    {"slug": "sample-answer-one-question", "change": "Answer one question instead of listing ten tips", "lang": "en",
     "before": "10 tips for hiring your first employee:\n\n1. Know your needs\n2. Write a clear job description\n3. Be patient\n4. Trust your gut\n5. Check references\n\n(more in the comments)",
     "after": "\"Should my first hire be a junior or a senior?\"\n\nI get asked this a lot, and my answer is another question: who will explain the work?\n\nIf that's you, and you have an hour a day for it, a junior can be wonderful. If you're hiring because you have no hour left, you need somebody who brings their own.",
     "why": "Everybody has read the ten tips. One question, answered the way you'd answer it on a call, is harder to scroll past."},
]

CSS = """
.gp { max-width: 1040px; margin: 0 auto; padding: 28px 20px 72px; }
.gp-top { display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: clamp(28px, 6vw, 60px); }
.gp h1 { max-width: 17em; } .gp-lead { max-width: 40em; font-size: 1.1rem; color: var(--c-muted); }
.gp-list { list-style: none; padding: 0; margin: 36px 0 0; }
.gp-list li { border-top: 1px solid var(--c-line); padding: 18px 0; display: grid; gap: 4px; }
.gp-list a { font: 400 1.4rem/1.25 var(--font-display); color: var(--c-ink); }
.gp-list p { margin: 0; color: var(--c-muted); overflow-wrap: anywhere; }
.gp-tag { justify-self: start; display: inline-block; background: var(--c-accent-soft); color: var(--c-ink); border-radius: 6px; padding: 3px 9px; font-size: .86rem; font-weight: 600; }
.gp-two { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 24px clamp(24px, 5vw, 64px); margin: 32px 0; align-items: start; }
.gp-two h2 { font: 700 1rem/1.3 var(--font-body); margin: 0 0 10px; }
.gp-text { white-space: pre-wrap; overflow-wrap: anywhere; margin: 0; } .gp-old { color: var(--c-muted); }
.gp-new { background: var(--c-surface); border-radius: var(--radius); padding: 18px 20px; margin-top: -18px; }
.gp-foot { margin-top: 56px; padding-top: 18px; border-top: 1px solid var(--c-line); font-size: .9rem; color: var(--c-muted); display: flex; gap: 8px 20px; flex-wrap: wrap; }
@media (max-width: 760px) { .gp-two { grid-template-columns: minmax(0, 1fr); } .gp-new { margin-top: 0; } }
"""


def _page(title, desc, path, body, index=True):
    t, d, u = escape(title), escape(desc, quote=True), escape(SITE + path, quote=True)
    return ("""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<meta name="description" content="%s">
%s
<meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:type" content="website">
<link rel="icon" href="/_/theme/icon.svg">
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,400;9..40,600;9..40,700&family=DM+Serif+Display&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/_/theme/app.css">
<style>%s</style>
</head>
<body>
<div class="ui gp">
  <header class="gp-top"><a class="ui-brand" href="/"><img src="/_/theme/icon.svg" alt="" width="32" height="32"><span>Hookline</span></a>
    <a class="ui-btn" href="/#auth/signup">Write in Hookline</a></header>
  <main>
%s
  </main>
  <footer class="gp-foot"><a href="/">Hookline</a><a href="%s">All rewrites</a><a href="/linkedin-hook-checker">Hook checker</a><a href="https://arkvital.com">Contact developer: arkvital.com</a><span>Not affiliated with LinkedIn.</span></footer>
</div>
</body>
</html>""" % (t, d, ('<link rel="canonical" href="%s">' % u) if index else '<meta name="robots" content="noindex">', t, d, CSS, body, PATH))


def _first(text):
    return next((x.strip() for x in (text or "").split("\n") if x.strip()), "")[:140]


def index_html():
    rows = []
    real = Gallery.public_rows()[:PAGE_SIZE]
    for r in real:
        rows.append('<li><a href="%s/%s">%s</a><p>Was: \u201c%s\u201d</p></li>' % (PATH, escape(r["slug"], quote=True), escape(r["change"]), escape(_first(r["before"]))))
    for s in SAMPLES:
        rows.append('<li><span class="gp-tag">Sample written by Hookline</span><a href="%s/%s">%s</a><p>Was: \u201c%s\u201d</p></li>' % (
            PATH, s["slug"], escape(s["change"]), escape(_first(s["before"]))))
    intro = ("Shared by the people who wrote them, plus three samples we wrote ourselves, marked as samples." if real else
             "Nobody has shared a rewrite yet, so these are samples we wrote ourselves.")
    body = """    <h1>LinkedIn posts, before and after</h1>
    <p class="gp-lead">%s One change at a time, so you can try the same on your own draft. No view counts: a better text doesn't promise a bigger audience.</p>
    <ul class="gp-list">%s</ul>
    <p class="small muted">Share your own from the studio: open a post you rewrote, then \u201cShare before and after\u201d. You see exactly what becomes public and can take it back any time.</p>""" % (
        intro, "\n".join(rows))
    return _page("LinkedIn posts rewritten: before and after", "Before-and-after rewrites of LinkedIn posts, with the one change that made each clearer.", PATH, body)


def entry_html(slug):
    """The page, or None when there is no public entry with this address."""
    s = next((x for x in SAMPLES if x["slug"] == slug), None)
    if s is not None:
        e, by = s, '<p class="gp-tag">Sample written by Hookline. Not a real person\'s post.</p>'
        why = "<p>%s</p>" % escape(s["why"])
    else:
        e = Gallery.public_row(slug)
        if e is None:
            return None
        by = '<p class="muted">Shared by %s</p>' % (escape(e["author"]) if e["author"] else "the person who wrote it")
        why = ""
    lang = ' lang="fr"' if e["lang"] == "fr" else ""
    body = """    <h1%s>%s</h1>
    %s
    <div class="gp-two">
      <section><h2>Before</h2><p class="gp-text gp-old"%s>%s</p></section>
      <section class="gp-new"><h2>After</h2><p class="gp-text"%s>%s</p></section>
    </div>
    %s
    <p><a class="ui-btn primary" href="/linkedin-hook-checker">Check your own first line</a></p>""" % (
        lang, escape(e["change"]), by, lang, escape(e["before"]), lang, escape(e["after"]), why)
    return _page(e["change"] + ": a LinkedIn post before and after", "Before: \u201c%s\u201d After: \u201c%s\u201d" % (_first(e["before"])[:70], _first(e["after"])[:70]),
                 PATH + "/" + slug, body)


GONE = _page("This rewrite isn't here", "It was taken back, or the address is wrong.", PATH,
             '    <h1>This rewrite isn\'t here</h1>\n    <p class="gp-lead">The person who shared it may have taken it back. <a href="%s">See the others</a>.</p>' % PATH, index=False)


def _send(html, status=200):
    return anvil.server.HttpResponse(status, anvil.BlobMedia("text/html; charset=utf-8", html.encode("utf-8")), headers={"Cache-Control": "no-store"})


ROUTE = getattr(anvil.server, "route", None)
if ROUTE:  # the Python 3.10+ server runtimes have it (same rule as seo_routes.py)
    @ROUTE(PATH)
    def rewrites_index(**params):
        return _send(index_html())

    @ROUTE(PATH + "/:slug")
    def rewrites_entry(slug="", **params):
        html = entry_html(str(slug)[:90])
        return _send(html) if html else _send(GONE, 404)
