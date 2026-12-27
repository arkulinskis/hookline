"""What lifetime access means in THIS app (Lifetime.py is the same in every app; this file is the app's own).

    APP_NAME   shown on the offer and on the Stripe receipt
    FREE       what everyone gets (shown on the offer, so people see what they keep)
    PAID       what the one-time price unlocks (shown on the offer); keep each line short
    PRICE      the one-time price in US dollars
    CAPS       fair-use limits for lifetime buyers per month, e.g. {"scans": 20} (check with Lifetime.within_cap)
    FREE_CAPS  the same limits for free users, e.g. {"scans": 3}
Nothing here costs money per use: AI runs on each person's own key.
"""
APP_NAME = "Hookline"
FREE = [
    "Writing, every check, the calendar and reminders",
    "A client's question or a voice memo to a draft, line by line checks, linked French and English",
    "Your posts as a landscape, old winners to write again, and which posts brought calls",
    "Importing your own posts and numbers",
]
PAID = [
    "Client workspaces: a separate voice, topics and numbers for each person you write for",
    "Approval links: people read drafts, comment on a line and answer without an account",
    "The luck check: which of your patterns are real and which could be chance",
]
PRICE = 49
CAPS = {}
FREE_CAPS = {}
