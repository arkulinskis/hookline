from anvil import *

from ._anvil_designer import TopicRowTemplate
from ... import hl, state


class TopicRow(TopicRowTemplate):
    """A past post without a topic. item = {post, options, form}; the dialog reads item["form"].choice()."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.item["form"] = self
        p = self.item["post"]
        hook = hl.hook(p.get("text"))[:120]
        self.dom_nodes["hook"].textContent = hook
        v = (p.get("metrics") or {}).get("impressions")
        self.dom_nodes["meta"].textContent = hl.fmt_date(p.get("posted_at")) + (" · %s views" % hl.fmt_num(v) if v else "")
        self.topic_dd.items = self.item["options"]
        self.topic_dd.selected_value = ""
        state.set_control_attr(self.topic_dd, "aria-label", "Topic for: " + hook[:60])

    def choice(self):
        return self.topic_dd.selected_value or ""
