from anvil import *

from ._anvil_designer import LuckRowTemplate
from ... import hl

WORDS = {"clear": "Clear pattern", "test": "Worth testing", "luck": "Could be chance"}


class LuckRow(LuckRowTemplate):
    """One habit from the luck check (server LuckCheck.py). item = {label, tip, n_with, n_without, with, without, ratio, chance, verdict}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        r, d = self.item, self.dom_nodes
        d["row"].classList.add(r["verdict"])
        d["label"].textContent = r["label"]
        d["verdict"].textContent = WORDS[r["verdict"]]
        d["nums"].textContent = "Middle post: %s views with it (%d posts), %s without (%d posts)." % (
            hl.fmt_num(r["with"]), r["n_with"], hl.fmt_num(r["without"]), r["n_without"])
        ch = "less than 1" if r["chance"] < 1 else "%d" % round(r["chance"])
        text = "Shuffling your views at random gives a gap this big %s time%s in 100." % (ch, "" if ch in ("1", "less than 1") else "s")
        if r["verdict"] == "test" and (r["ratio"] or 0) > 1:
            text += " To find out: %s in your next four posts, and check again." % (r["tip"][0].lower() + r["tip"][1:])
        d["text"].textContent = text
