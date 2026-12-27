# Hookline

A free LinkedIn writing studio, built to beat Taplio on the things that matter without the risks: write posts in your
own voice, get the hook past the "see more" fold, check readability and AI-sounding phrases, plan a calm rhythm, post
through LinkedIn's official API (only when you press the button), and learn from your own analytics export. AI is
optional and runs on each user's own Anthropic API key, straight from their browser. Built on [Anvil](https://anvil.works).

- **App repo:** github.com/arkulinskis/hookline (branch `master`). Anvil pulls `master`.
- **Live:** https://hookline.arvifun.com

## What it does

**For members** (everything is private to its owner):
- **Write** (`#studio[/id]`, home): editor with autosave; live feed preview (desktop/phone) cut where "see more" cuts
  (~210 / ~140 characters, 3 lines); **post check** with a 0-100 score: Unicode "bold" (one-click fix), hook length at
  the phone fold, gap after the hook, links in the body (one click moves them to the first comment), hashtag walls,
  long paragraphs, emoji walls, AI clichés, engagement bait, em-dash overuse, shouting, reading grade, "lots of I",
  closing question; **hook lab** (20 formulas filled with your topic and scored, or 6 AI hooks); **structures**
  (story, list, opinion, how-to, before/after, behind the scenes); **AI** (draft from idea, in my voice, shorter,
  clearer, as a story, stronger hook, end with a question); first comment; notes; pillar; format; schedule (reminder,
  never auto-posts, and a soft note when it's within 12 hours of another post); **post** (official "Post now" when
  LinkedIn is connected, else copy and open LinkedIn's share box), mark as posted with the link, log results, carousel,
  delete. **Sounds like you** card: the draft compared with your pasted past posts (sentence length, emoji, hashtags,
  hook length, "I", reading grade) and your banned words, plus patterns readers link with AI ("it's not X, it's Y",
  "Here's why:", lists of three, every sentence the same length); without 3+ samples it checks the AI patterns only.
- **First hour** (`#launch/<post id>`, opens after posting): time since the post went out (0-60-90 min), a checklist
  kept in this browser (first comment, keep it open, reply to every comment, comment on 3 posts, log results), reply
  starters to copy. Guidance for a human, never automation.
- **Posts** (`#posts`): drafts, scheduled and posted columns, pillar filter, search, due-now banner, results on cards.
- **Calendar** (`#calendar[/YYYY-MM]`): month grid, drag drafts (or scheduled posts) onto days, weekly count vs your
  target, pillar mix vs targets, best days and hours from your own results (after 8 posts). **Your rhythm**: weeks in a
  row on target (one missed week in four is a free rest week), the last 8 weeks as dots, and **Month recap**: a
  1080x1350 card of the month (posts, weeks on target, views, best opener, top pillar) to download as PNG, with a caption.
- **Ideas** (`#ideas`): quick capture, guided questions by kind (story, lesson, opinion, how-to, behind the scenes,
  numbers), AI suggestions from your pillars and top posts, "Draft it" (AI or a structure) into the studio.
- **Insights** (`#insights`): **your posts as a landscape** (3D, `theme/assets/hl-nd.js`): one hill per post, height = views,
  engagement rate or comments (from zero), colour = topic, left to right = time; click a hill (or Previous / Next) to open
  the post or write it fresh; a labelled fictional example until there are numbers. Import LinkedIn's analytics export
  (XLSX/CSV, read in the browser; posts matched by link, else by a day with one post) and **past posts from LinkedIn's own
  data archive** (Shares.csv); sort past posts into topics; what stands out (middle post of each group, at least 3 a side,
  gaps of 20% or more); **Pattern or luck?** (a shuffle test on the server, `LuckCheck.py`); views by format, topic, weekday;
  views over time; top posts; audience; load/remove 24 example posts.
- **Rules to keep**: `voice["rules"]` per workspace (`Studio.keep_rule`, dialog `KeepRule`), often from a reviewer's note; shown in the
  Studio, edited in Voice, part of the AI prompt (`hl-ai.js`). `Reviews._tell_writer` mails once a link is fully answered.
- **Second time around** (Insights): `hl.rewrites`, a rewrite (`source_id`) against its original.
- **Start** (`#start/question`, `#start/memo`; from an empty draft or Ideas): **a client's question** loses its names, companies, email addresses
  and phone numbers in the browser, then three angles (answer, story, opinion) ask three questions each and the draft is your own
  answers; with your Claude key three full drafts, and every number or name you never gave is flagged. **A voice memo** (3 minutes)
  is written down on this device (Whisper, about 80 MB once) or, after a clear yes, by the browser's speech service; tidied without
  adding anything, with the spoken words kept beside the draft. The recording isn't kept.
- **Line by line** (Studio, under the post check): jargon, vague claims and generic lines with the reason (English and French, no AI), each
  one can be rewritten or kept; every number and promise asks for its source (private note) or offers a more careful line.
- **The conversation** (Studio, First comment): first comments and answers to likely replies, to copy by hand; kept answers show on First hour.
- **Another language** (Studio): a linked draft for English, Québec or France; numbers and names are compared, and once you said "they
  match" any change in one version warns on both.
- **Which posts brought calls** (Insights, or Results on a post): enquiries tagged by hand: day, how, what came of it, "I don't know"
  allowed. Nothing about the person. Counts only.
- **Before and after** (Studio, "What it was before"): one rewrite, by choice, to `/linkedin-rewrites` (plain HTML, `GalleryPages.py`):
  exact preview, lines can be left out, a client's post waits for the client's yes (`#share/<token>`), an admin reads it first
  (`#admin/gallery`), taken back any time. Three samples in the code are labelled as samples.
- **Two tabs**: a save carries the `rev` it started from; when the post changed elsewhere you choose, nothing is overwritten silently.
- **Worth writing again** (Ideas, Insights): your posts at least 90 days old with 1.25 times your usual views. **Write it
  fresh** opens a blank draft with the original beside it, four angles, and a meter for how much is still the old text; after
  posting, old against new.
- **People you write for** (`#clients`): a workspace per client (voice, topics, ideas, posts, numbers, reminders). A band says
  who you're writing as. Client posts are copied and handed over: the server refuses to publish them on your LinkedIn.
- **Approval links** (Posts, "Ask someone to approve"): a private page `#review/<token>` where someone without an account
  approves each draft, comments on single lines or says what to change. An answer to a text that changed meanwhile is refused and the new text shown.
- **Lab** (`#lab/...`): hooks (scored, previewed at the phone fold), repurpose (AI angles, or the strongest sentences
  without a key), comment helper (AI drafts or 5 frameworks; you post it), Unicode clean-up.
- **Carousel** (`#carousel/<post id>`): slides from the post (or AI), 4 themes, 1080x1350 canvas, PDF via jsPDF.
  With LinkedIn connected, **Post on LinkedIn** (here, or "Post with the carousel" in the studio's post dialog) makes the
  PDF in the browser, uploads it, and publishes a document post through LinkedIn's official Documents + Posts APIs.
- **Voice & settings** (`#voice/...`): about, audience, language, pasted past posts → style statistics and an AI
  voice card, banned words, tone; pillars with target mix, posts per week, reminder emails; AI key + model (Claude
  Opus 5.6 default, Sonnet 5.6, Opus 5.5 for organisations with zero data retention, Haiku 5.5; key kept in this browser only; test button); LinkedIn connect/disconnect
  with the 60-day countdown.

**Never:** scraping, a browser extension, auto-posting on a timer, auto-comments/DMs, viral-post libraries, storing a
LinkedIn password.

**One-time payment** (off until the App Secret `stripe_secret_key` exists; until then everything is free): $49 once for client
workspaces, approval links and the luck check. The server checks it (`Lifetime.unlocked`). Words and price:
`server_code/lifetime_config.py`. Admin, Overview, "Lifetime sales" lists purchases.

**For everyone:** `/linkedin-hook-checker` (plain HTML page for search engines, `server_code/HookChecker.py`, no account needed), a
landing page with the example landscape and a live fold tester, sign-up with email and password or Google, a feedback form ("Send
feedback" in the footer and menu), and the Privacy & Terms page (footer link, `#legal`).

**For admins** (`#admin`; your admin email (App Secret `admin_emails`) becomes an admin on first sign-in):
- **Overview:** people, posts (posted), ideas, LinkedIn connections, new feedback.
- **LinkedIn:** setup steps with the exact redirect URL, status, number connected, and the LinkedIn-Version header (YYYYMM).
- **Feedback inbox**, **Users**, **Demo data** (a demo person with the examples; "Remove" deletes every example row).

## Setting it up in Anvil (once)

1. In the Anvil editor: **Create app → Clone from GitHub**, and paste `https://github.com/arkulinskis/hookline`.
2. **Users** service: email + password and "Continue with Google", sign-up allowed (already set in `anvil.yaml`; check it).
3. **Email** service (reminders) and **App Secrets** service: check they're there.
4. Open the app in the editor. If it shows a **Schema Mismatch** alert, choose **"The schema of the source code is correct"** so Anvil creates the tables.
5. **Scheduled Tasks**: `send_reminders` every 15 minutes is in `anvil.yaml` (needs a paid Anvil plan; without one, reminders still show in the app as a "due now" banner).
6. **Run** it and sign up with **your admin email** (App Secret `admin_emails`) straight away (that account becomes the admin).
7. **Publish**. Optional one-click posting: follow Admin → LinkedIn (a LinkedIn developer app with "Sign In with LinkedIn using OpenID Connect" + "Share on LinkedIn", the redirect URL, and App Secrets `linkedin_client_id` / `linkedin_client_secret`).

<!-- libraries:start -->
## Libraries and outside services

What this project uses besides its own code. Generated by `APP_MAKER/tools/libraries.py`; to change it, edit `APP_MAKER/libraries/catalog.py` and re-run the script.

| Name | How it gets in | Used here for |
|---|---|---|
| [jsPDF](https://github.com/parallax/jsPDF) | Copied into the app | Makes PDF files in the browser. |
| [SheetJS (xlsx)](https://sheetjs.com) | Copied into the app | Reads and writes Excel spreadsheets (.xlsx, .xls, .csv) in the browser. |
| [Claude API](https://docs.anthropic.com) | Outside web service | Anthropic's API for Claude models. |
| [YouTube embeds](https://developers.google.com/youtube/player_parameters) | Outside web service | Plays a YouTube video inside the page (the privacy-friendlier youtube-nocookie address). |
| [Google Fonts](https://fonts.google.com) | Loaded from a CDN | DM Sans, DM Serif Display |

**Built into the browser:** Canvas 2D, localStorage, Clipboard, File downloads (Blob).

**Anvil platform:** Anvil, Anvil Data Tables, Anvil JS bridge (anvil.js), Anvil Secrets, Anvil Users, Anvil Email, Anvil Google service, Anvil HTTP, Anvil timezones (anvil.tz).

**Build and test tools (not shipped):** axe-core, Node.js, Headless Chrome (DevTools Protocol), PyYAML.

<!-- libraries:end -->

## Working on it

Native Anvil Forms (branch `forms`): this folder is the Anvil app (git layout); pushing is the deploy. Code map: `APP_MAP.md`.

```
python tools/check.py                            # Anvil's validator, JS syntax, asset hashes, server tests -> ALL CHECKS PASSED
python -I tools/ui_test.py                       # smoke test in the Anvil App Server (Docker): every page, signed out / member / admin
git push origin forms                            # deploy the branch (master only after the user approves)
```

## Project layout

```
client_code/    startup.py, router.py (addresses), state.py, auth.py, hl.py (Python side of the engines), legal.py
  Layouts/Shell   header (seven pages), account menu, footer, phone tab bar (4 + More)
  Pages/          Landing, Auth, Studio, Posts, Calendar, Insights, Ideas, Lab, Voice, Carousel, Profile, Admin
  Dialogs/        HookLab, Structures, AiWrite, AiNudge, Schedule, PostIt, MarkPosted, Metrics, DayPick, PickTime, DraftIdea, More
  Items/          list rows (PostCard, IdeaRow, Check, CalWeek/CalDay/CalPost, LabCard, SlideEdit, Bar, ...)
  Components/     FeedPreview, ScoreRing, AiNudge, DropFile
server_code/    common.py, Accounts.py, Feedback.py, Admin.py, DemoData.py (examples), legal_server.py, seo_routes.py,
                Studio.py (workspace, posts, ideas, voice, reminders task), LinkedIn.py (OAuth, Post now, admin), Insights.py (imports)
theme/assets/   app.css, icons.css, app-kit.js; engines: hl.js (post check, fold, formulas, voice stats), hl-ai.js (bring-your-own-key
                Claude from the browser), hl-media.js (carousel canvas + PDF, analytics reader + line chart); xlsx.full.min.js, jspdf.umd.min.js
tools/          check.py, assets.py, build_icons.py, make_icons.py, ui_test.py + ui/smoke.js, live/drive.mjs, testing/ (server tests)
```
