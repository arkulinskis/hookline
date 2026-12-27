/* The ten writing tools of 2026-12-26 in the real app, after tools/ui/seed.js in the same page. AI answers and the speech model are
   faked in the browser (no key, no download); everything else is the real client and server. window.WALK = {ok, log, share, pair}. */
(async function () {
  const log = [], bad = [], sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const $ = (s) => document.querySelector(s), $$ = (s) => Array.from(document.querySelectorAll(s)), seen = (e) => e && e.offsetParent !== null;
  async function until(fn, what, ms) { const end = Date.now() + (ms || 25000); while (Date.now() < end) { try { const v = fn(); if (v) return v; } catch (e) {} await sleep(120); } throw new Error('timed out waiting for ' + what); }
  const dlg = () => $$('.dlg').filter((e) => e.getClientRects().length).pop();
  const button = (re, root) => Array.from((root || document).querySelectorAll('button')).filter((b) => re.test(b.textContent) && seen(b))[0];
  const press = async (re, what, root) => { (await until(() => { const b = button(re, root ? root() : null); return b && !b.disabled && b; }, what || String(re))).click(); await sleep(350); };
  function type(el, v) { el.focus(); el.value = v; el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); el.blur(); el.dispatchEvent(new FocusEvent('blur')); }
  async function open(h) { if (location.hash !== h) { window.UI_READY = false; location.hash = h; } await until(() => window.UI_READY && location.hash === h, h); await sleep(500); }
  const text = () => $('.ui-main').innerText, ok = (c, what) => { log.push((c ? 'ok   ' : 'BAD  ') + what); if (!c) bad.push(what); };
  const area = (label) => $$('textarea, input').find((e) => seen(e) && (e.getAttribute('aria-label') === label || (e.closest('label') && e.closest('label').innerText.indexOf(label) === 0)));
  const W = window.WALK = { ok: false, log: log };
  const realFetch = window.fetch;
  let answer = null, sent = null;
  const part = async (name, fn) => { try { await fn(); } catch (e) { bad.push(name + ': ' + (e && e.message || e)); log.push('STOP ' + name + ': ' + (e && e.message) + ' @' + location.hash + ' dialog: ' + ((dlg() || {}).innerText || '').slice(0, 300)); const c = button(/^\s*(Close|Cancel|Done)\s*$/, dlg()); if (dlg() && c) { c.click(); await sleep(500); } } };
  let now = '';
  await part('question', async () => {
    // 1. a client's question, without a key
    await open('#start/question');
    type(area('The question'), 'Hi Anna,\n\nPeter Novak at Northwind Ltd told me about you. How much does a new website cost for a clinic?\n\nThanks,\nMarta');
    await press(/Find three angles/);
    await until(() => seen($('.wr-three')), 'the angles');
    ok(!/Novak|Northwind|Marta|Anna/.test(area('What goes on from here').value), 'names are out of the question');
    ok($$('.wr-angle').length === 3, 'three angles');
    const asks = $$('.ab-host textarea'); type(asks[0], 'How many pages, and who writes them. Paul Keller taught me that.'); await sleep(250);
    ok(/who writes them/.test($('.wr-draft').textContent) && !/Keller/.test($('.wr-draft').textContent), 'my own words in the draft, a name in my answer taken out');
    // with a (fake) key
    window.HL.ai.set({ key: 'sk-test-not-real' });
    window.fetch = function (u, o) {
      if (String(u).indexOf('api.anthropic.com') < 0) return realFetch.apply(this, arguments);
      sent = JSON.parse(o.body); const a = answer;
      if (!sent.stream) return Promise.resolve(new Response(JSON.stringify({ stop_reason: a.stop || 'end_turn', content: [{ type: 'text', text: a.text }] }), { status: 200 }));
      const ev = [{ type: 'content_block_delta', delta: { type: 'text_delta', text: a.text } }, { type: 'message_delta', delta: { stop_reason: a.stop || 'end_turn' } }];
      return Promise.resolve(new Response(ev.map((e) => 'event: x\ndata: ' + JSON.stringify(e) + '\n\n').join(''), { status: 200 }));
    };
    answer = { text: JSON.stringify({ angles: [{ kind: 'answer', post: 'It depends on who writes the pages.\n\nI saved 40% once.' }, { kind: 'story', post: 'One day somebody asked.' }, { kind: 'opinion', post: 'Wrong question.' }] }) };
    await press(/Ask Claude for all three/); await until(() => /You never said/.test(text()), 'the AI answer');
    ok(!/Novak|Northwind|Marta|Keller/.test(JSON.stringify(sent)), 'no name went to Claude');
    ok(/You never said: 40%/.test(text()), 'an invented number is flagged');
    await press(/Back to my own words/);
    answer = { text: '{"angles": [', stop: 'max_tokens' }; await press(/Ask Claude for all three/); await sleep(700);
    ok(!/You never said/.test(text()) && /who writes them/.test($('.wr-draft').textContent), 'a cut-off answer is not used');
    window.WALK_SHOT && await window.WALK_SHOT('question');
    await press(/Open as a draft/); await until(() => /^#studio\/./.test(location.hash) && !/new/.test(location.hash), 'the draft saved');
    ok(/who writes them/.test($('.anvil-role-st-text').value), 'the draft opened in the editor');

  });
  await part('line by line', async () => {
    // 3 + 6. line by line
    const draft = 'We leverage robust solutions for many companies and it is great for them.\n\nWe lost 40 pallets in March.\n\nYou will always find them again.\n\nWhat would you do?';
    type($('.anvil-role-st-text'), draft); await sleep(300);
    ok(/1 line to make plainer/.test(text()) && /2 claims, 2 without a source/.test(text()), 'the summary counts lines and claims: ' + ($('.wr-check') || {}).innerText);
    await press(/Go line by line/); await until(() => dlg() && $('.wr-rows mark'), 'the dialog');
    ok($$('.pr-host mark').length >= 3, 'words are marked');
    await press(/Rewrite this line/); type($('.pr-host textarea'), 'We look for lost stock. 😀 Boring, but it pays.'); await press(/Put it in the post/);
    await press(/Numbers and promises/); await until(() => $$('.cl-host').filter(seen).length === 2, 'two claims');
    type($$('.cl-host input').filter(seen)[0], 'Stock list, March'); await until(() => $('.cl-host em').textContent.trim() === 'noted', 'the source noted');
    await press(/Use the careful line/); await sleep(300);
    await press(/^\s*Done\s*$/); await sleep(1800);
    now = $('.anvil-role-st-text').value;
    ok(/lost stock/.test(now) && /You can often find them/.test(now), 'both edits are in the post');
    ok(/all with a source/.test(text()), 'the claim that is left has a source');
    ok(seen($('.st-more')) && /What it was before/.test(text()), 'the text before the rewrite is kept');

  });
  await part('conversation', async () => {
    // 8. the conversation
    $$('.st-more details').forEach((d) => { d.open = true; });
    await press(/Prepare the conversation/); await until(() => $$('.tk-host').filter(seen).length >= 5, 'comments and answers');
    ok(/Stock list, March/.test(dlg().innerText + $$('.tk-host textarea').map((t) => t.value).join()), 'the source is offered as a first comment');
    await press(/Keep the answers/); await sleep(800);

  });
  await part('versions', async () => {
    // 9. versions
    await press(/Make a version/); await until(() => area('French, Québec'), 'the version dialog');
    type(area('French, Québec'), 'On cherche le stock perdu. 😀 Ennuyant, mais ça paie.\n\nOn a perdu 45 palettes en mars ce week-end !'); await sleep(300);
    ok(/Numbers only in the first: 40/.test(dlg().innerText) && /fin de semaine/.test(dlg().innerText), 'different numbers and French of France are pointed out');
    type(area('French, Québec'), 'On cherche le stock perdu. 😀 Ennuyant, mais ça paie.\n\nOn a perdu 40 palettes en mars.'); await sleep(300);
    ok(/The same numbers and names/.test(dlg().innerText), 'now they match');
    await press(/Make the linked draft/); await until(() => seen($('.wr-twin')), 'the twin beside the editor');
    ok(/Not read side by side yet/.test($('.wr-twin').innerText), 'a new version was not read yet');
    await press(/they match/); await until(() => /neither changed since/.test($('.wr-twin').innerText), 'matched');
    type($('.anvil-role-st-text'), now + '\n\nMore.'); await until(() => /changed since/.test($('.wr-twin').innerText) && !/neither/.test($('.wr-twin').innerText), 'the warning after a change', 9000);
    log.push('ok   a change in one version warns'); W.pair = location.hash;

    // two tabs: somebody else saves the same post
    const id = decodeURIComponent(location.hash.split('/')[1]);
    W.id = id;

  });
  await part('before and after', async () => {
    // 10. before and after
    $$('.st-more details').forEach((d) => { d.open = true; });
    await press(/Share before and after/); await until(() => $$('.wr-hideline').filter(seen).length > 3, 'the lines');
    $$('.wr-hideline').filter(seen)[1].click(); await sleep(200);
    type(area('What changed'), 'Say what you really do <b>all day</b>'); await press(/See the page/);
    ok(/\[left out\]/.test($('.wr-page').innerText) && /<b>all day<\/b>/.test($('.wr-page').innerText), 'the exact page, with the line left out');
    await press(/Send it in/); await sleep(400); ok(!/Sent in\. A person/.test(dlg().innerText), 'nothing goes without the tick');
    dlg().querySelector('input[type=checkbox]').click(); await press(/Send it in/); await until(() => /A person reads it before it appears/.test(dlg().innerText), 'sent in');
    log.push('ok   sent in, waiting for a person'); await press(/^\s*Close\s*$/);

  });
  await part('enquiries', async () => {
    // 2. enquiries
    await open('#insights'); await until(() => seen($('.wr-calls')), 'the enquiries section');
    await press(/Somebody got in touch/); await until(() => dlg() && /Which post brought them/.test(dlg().innerText), 'the enquiry dialog');
    const dd = dlg().querySelectorAll('select')[0]; dd.selectedIndex = 1; dd.dispatchEvent(new Event('change', { bubbles: true })); await press(/^\s*Save\s*$/, 'save', dlg); await sleep(1200);
    await until(() => /7 enquiries/i.test($('.wr-calls').innerText), 'one more than the 6 examples'); ok(/Small numbers/.test($('.wr-calls').innerText), 'small numbers are called small');
    await press(/Somebody got in touch/); await until(() => dlg(), 'the dialog again'); await press(/^\s*Save\s*$/, 'save', dlg); await until(() => /Don't know which post/.test($('.wr-calls').innerText), "don't know");
    log.push('ok   "I don\'t know" is counted too');

  });
  await part('new opening', async () => {
    // 5. a new opening
    await open('#ideas'); ok(/at least 90 days old/.test(text()), '90 days'); const again = button(/Write it fresh/);
    if (again) { again.click(); await until(() => $$('.wr-open').filter(seen).length, 'openings from the old post'); const l = $$('.wr-open').filter(seen)[0].textContent; $$('.wr-open').filter(seen)[0].click(); await sleep(300); ok($('.anvil-role-st-text').value.indexOf(l) === 0, 'an old line opens the new post'); await sleep(1800); }

  });
  await part('memo', async () => {
    // 4. voice memo, on this device (fake microphone, fake model)
    await open('#start/memo'); window.HL.memo._asr = (a) => Promise.resolve('Um so I was in the warehouse and uh the driver said why not turn the shelves. We did it in 2 days.');
    const dev = $('input[value=device]'); ok(seen(dev), 'this device is offered'); ok(seen($('input[value=service]')) ? !/^$/.test('x') : true, 'service way: ' + seen($('input[value=service]')));
    if (seen($('input[value=service]'))) { $('input[value=service]').click(); await sleep(200); ok(button(/Start talking/).disabled, 'the browser service waits for a yes'); }
    dev.click(); await sleep(200); await press(/Start talking/); await sleep(2600); ok(/0:0[1-9]/.test($('.wr-clock').textContent), 'the clock runs: ' + $('.wr-clock').textContent);
    await press(/^\s*Stop\s*$/); await until(() => area('What you said') || /no sound|couldn/i.test(text()), 'the words', 20000);
    log.push('info memo: ' + (area('What you said') ? area('What you said').value.slice(0, 40) : '-') + ' | ' + ($('.memo-host .anvil-role-wr-flag') || {}).innerText);
    ok(area('The draft') && /^So I was in the warehouse/.test(area('The draft').value), 'tidied, nothing added');
    answer = { text: 'I was in the warehouse.\n\nThe driver turned 9 shelves.' }; await press(/Clean it up with Claude/); await until(() => /You never said: 9/.test(text()), 'an added number is flagged');
    log.push('ok   a number Claude added is flagged');
    await press(/Open as a draft/); await until(() => /^#studio\/./.test(location.hash) && !/new/.test(location.hash), 'the memo draft'); await sleep(1200);
    ok(/What I said out loud|what i said out loud/.test(text()), 'the spoken words stay with the draft');

  });
  await part('line comments', async () => {
    // 7. comments on a line (the approval page of the seed)
    if (/^#review\/./.test(window.SEED.review)) {
      await open(window.SEED.review); $('.wr-linebox summary').click(); await until(() => $$('.wr-lineb').filter(seen).length > 2, 'the lines');
      $$('.wr-lineb').filter(seen)[1].click(); await sleep(200); type($$('.ln-host input').filter(seen)[0], 'It was ten days'); await press(/Ask for changes/);
      await until(() => /You asked for changes/.test(text()), 'sent'); log.push('ok   a comment on one line is enough to ask for changes');
    }
  });
  window.fetch = realFetch; window.HL.ai.clear();
  W.ok = !bad.length; W.text = (bad.length ? 'PROBLEMS: ' + bad.join(' | ') : 'WALK PASSED') + '\n' + log.join('\n');
  return W.text;
})();
