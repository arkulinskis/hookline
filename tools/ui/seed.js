/* Sample data for the launch check: a new member with the example posts, a client workspace with one draft, an approval link
   and a rewrite of an old winner. Leaves the page signed in, in the member's own workspace. With the payment gate on, the
   client and the link are locked: those keys then point at #clients.
   window.SEED = {clients, review, original}: page addresses with ids in them. */
(async function () {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const $ = (s) => document.querySelector(s), $$ = (s) => Array.from(document.querySelectorAll(s));
  const seen = (e) => e && e.offsetParent !== null;
  async function until(fn, what, ms) {
    const end = Date.now() + (ms || 40000);
    while (Date.now() < end) { try { const v = fn(); if (v) return v; } catch (e) {} await sleep(150); }
    throw new Error('seed: timed out waiting for ' + what);
  }
  const button = (re) => $$('button').find((b) => re.test(b.textContent) && seen(b));
  function type(el, v) { el.focus(); el.value = v; el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); }
  async function open(h) { if (location.hash !== h) { window.UI_READY = false; location.hash = h; } await until(() => window.UI_READY && location.hash === h, h); await sleep(500); }
  const S = window.SEED = { clients: '#clients', review: '#clients', original: '#studio/new' };
  await open('#auth/signup');
  await until(() => $$('.au-card input').length >= 3, 'the sign-up form');
  const inp = $$('.au-card input[type=text], .au-card input[type=email], .au-card input[type=password]');
  type(inp[0], 'Camille Roy'); type(inp[1], 'seed' + Date.now() + Math.random().toString(36).slice(2, 6) + '@example.com'); type(inp[2], 'Hl-seed-' + Math.random().toString(36).slice(2) + '-Kq7');
  const tick = $('.au-card input[type=checkbox]'); if (tick && !tick.checked) tick.click();
  $$('.au-card .anvil-role-btn-block button').find((b) => /Create account/.test(b.textContent)).click();
  await until(() => location.hash.indexOf('#studio') === 0 && window.UI_READY, 'signed up');
  await open('#insights');
  (await until(() => button(/Try it with example posts/), 'the examples button')).click();
  await until(() => /Views over time/.test($('.ui-main').innerText) && button(/Run the luck check/), 'example posts');
  await open('#ideas');
  (await until(() => button(/Write it fresh/), 'an old winner')).click();
  await until(() => /^#studio\/new/.test(location.hash) && window.UI_READY && seen($('.orig')), 'the original panel');
  type($('.anvil-role-st-text'), 'A client let me go in 2021, by email, on a Friday.\n\nI read it four times looking for the part where I was wrong. It was the first line: I had never asked what they were afraid of.\n\nNow it is my first question. What is yours?');
  await sleep(400); button(/^\s*Save\s*$/).click();
  await until(() => /^#studio\/./.test(location.hash) && !/new/.test(location.hash), 'the saved rewrite');
  S.original = location.hash;
  await open('#clients');
  if (/part of lifetime/.test($('.ui-main').innerText)) return S;
  const c = $$('.cw-form input'); type(c[0], 'Dana Cole'); type(c[1], 'COO at a logistics firm');
  button(/Make the workspace/).click();
  await until(() => /^#voice/.test(location.hash) && window.UI_READY && seen($('.as-band')), 'the client workspace');
  await open('#studio/new');
  type($('.anvil-role-st-text'), 'We lost 40 pallets in March.\n\nNot stolen. Parked in the wrong bay, for nine days, with a perfect paper trail.\n\nWe fixed it with a colour on the floor. What is the cheapest fix you ever made?');
  await sleep(400); button(/^\s*Save\s*$/).click();
  await until(() => /^#studio\/./.test(location.hash) && !/new/.test(location.hash), 'the client draft');
  await open('#posts');
  button(/Ask someone to approve/).click();
  (await until(() => button(/Make the link/), 'the approval dialog')).click();
  const box = await until(() => $('.ask-link input'), 'the link');
  await until(() => /#review\//.test(box.value), 'the link text');
  S.review = box.value.slice(box.value.indexOf('#'));
  button(/^\s*Done\s*$/).click(); await sleep(500);
  button(/Back to my own posts/).click();
  await until(() => window.UI_READY && !seen($('.as-band')), 'my own workspace');
  await sleep(500);
  return S;
})();
