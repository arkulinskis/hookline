"""The writing tools that work without AI (theme/assets/hl-write.js, window.HL.w), reached from Python.

    write.privacy(text, names)      a pasted question without names, companies, addresses and phone numbers
    write.angles / build            three ways into a post, and the draft made of the person's own answers
    write.plainer / claims          jargon, vague and generic lines; numbers and promises
    write.compare / added           the same numbers and names in two texts; what a text says that nobody told it
    write.tidy / french / openings / conversation / lang
    write.paint(node, text, spans)  a sentence with marked parts in a DOM node
"""
import json

from anvil.js import window

LANGS = [("English", "en"), ("French, Québec", "fr-CA"), ("French, France", "fr-FR")]


def _w(name, *args):
    return json.loads(str(window.HL.w.py(name, json.dumps(list(args)))))


def lang(text):
    return str(_w("lang", text or ""))


def lang_name(key):
    return dict((k, n) for n, k in LANGS).get(key, "")


def guess(post, ws):
    """The language of a post: what was chosen for it, else what the words look like (French: Québec unless the profile says France)."""
    if post.get("lang"):
        return post["lang"]
    if lang(post.get("text")) == "en":
        return "en"
    return "fr-FR" if "france" in str(((ws.get("profile") or {}).get("voice") or {}).get("language") or "").lower() else "fr-CA"


def privacy(text, names=()):
    return _w("privacy", text or "", list(names))


def core(question):
    return _w("core", question or "")


def angles(question):
    return _w("angles", question or "")


def build(angle, question, answers):
    return _w("build", angle, question or "", answers)


def plainer(text, kept=()):
    return _w("plainer", text or "", list(kept))


def claims(text):
    return _w("claims", text or "")


def compare(a, b):
    return _w("compare", a or "", b or "")


def added(output, inputs):
    return _w("added", output or "", [x or "" for x in inputs])


def openings(text):
    return _w("openings", text or "")


def tidy(raw):
    return _w("tidy", raw or "")


def french(text, target):
    return _w("french", text or "", target)


def conversation(text, sources):
    return _w("conversation", text or "", list(sources))


def without(text, hide):
    """The text with some lines (by number) replaced by "[left out]", the same way the server does it (Gallery.py)."""
    out = []
    for i, line in enumerate((text or "").split("\n")):
        line = "[left out]" if i in hide and line.strip() else line
        if line != "[left out]" or not out or out[-1] != "[left out]":
            out.append(line)
    return "\n".join(out).strip()


def swap(text, at, old, new):
    """The text with one line replaced (positions count like JavaScript does, emoji included), or None if the line isn't there anymore."""
    return _w("swap", text, at, old, new)


def paint(node, text, spans):
    window.HL.w.paint(node, text, json.dumps(spans))


def review(text, work):
    """What the line-by-line dialog would show: (lines to make plainer, claims, claims without a source)."""
    work = work or {}
    p = plainer(text, work.get("kept") or [])
    c = claims(text)
    src = work.get("sources") or {}
    return len({x["line"] for x in p["items"]}), len(c), len([x for x in c if not src.get(x["key"])])


def differences(a, b):
    """compare() in words, for two versions of one post; [] when every number and name is in both."""
    d = compare(a, b)
    out = []
    if d["missing"]:
        out.append("Numbers only in the first: " + ", ".join(d["missing"][:6]))
    if d["extra"]:
        out.append("Numbers only in the second: " + ", ".join(d["extra"][:6]))
    if d["names_missing"]:
        out.append("Names only in the first: " + ", ".join(d["names_missing"][:6]))
    if d["names_extra"]:
        out.append("Names only in the second: " + ", ".join(d["names_extra"][:6]))
    return out
