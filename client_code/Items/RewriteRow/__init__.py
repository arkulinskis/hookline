from anvil import *

from ._anvil_designer import RewriteRowTemplate
from ... import hl, router


class RewriteRow(RewriteRowTemplate):
    """A rewrite next to its original (Insights). item = {post, source, now, old} from hl.rewrites()."""

    def __init__(self, **properties):
        super().__init__(**properties)
        r, d = self.item, self.dom_nodes
        top = float(max(r["now"], r["old"]))
        for key, post, value in (("new", r["post"], r["now"]), ("old", r["source"], r["old"])):
            d[key + "_link"].textContent = hl.hook(post.get("text"))[:110]
            d[key + "_link"].setAttribute("href", router.href("studio", post["id"]))
            d[key + "_num"].textContent = "%s views, %s" % (hl.fmt_num(value), hl.fmt_date(post.get("posted_at")))
            d[key + "_bar"].style.width = "%.1f%%" % (100 * value / top)
