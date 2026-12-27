/* hl-write.js: the writing tools of 2026-12-26 that work without AI (window.HL.w), and the voice memo recorder (HL.memo).
   Word lists in English and French. Python reaches them through client_code/write.py: every function takes and returns JSON text.
     w.lang(text)                    'en' | 'fr' (counted small words)
     w.privacy(text, names)          a pasted question with names, companies, addresses and numbers to call taken out
     w.angles(question)              three ways into a post, each with three questions that draw out the person's own words
     w.build(angle, question, answers)   their words in order, [brackets] where they said nothing
     w.plainer(text, kept) · w.claims(text) · w.soften(sentence)
     w.facts(text) · w.compare(a, b) · w.added(output, inputs)   numbers and names: what is missing, what came from nowhere
     w.openings(text) · w.tidy(raw) · w.french(text, target) · w.conversation(text, sources) */
(function () {
  'use strict';
  var HL = window.HL = window.HL || {}, W = HL.w = {};
  var L = '(?<![\\p{L}\\p{N}])', R = '(?![\\p{L}\\p{N}])';
  function word(src, flags) { return new RegExp(L + '(?:' + src + ')' + R, flags || 'giu'); }
  function esc(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/['’]/g, "['’]").replace(/ /g, '\\s+'); }
  function norm(s) { return String(s || '').toLowerCase().replace(/[’]/g, "'").replace(/\s+/g, ' ').trim(); }
  function bare(s) { return norm(s).normalize('NFD').replace(/[\u0300-\u036f]/g, ''); }

  W.lang = function (text) {
    var t = ' ' + norm(text).replace(/[^\p{L}' ]/gu, ' ') + ' ';
    var fr = (t.match(/ (?:le|la|les|des|une?|du|et|est|pour|dans|que|qui|je|vous|nous|pas|avec|sur|mon|ma|mes|votre|combien|comment|pourquoi|faut-il|quand|ça|on) /g) || []).length + (t.match(/ (?:l|d|j|c|qu|n|s)'/g) || []).length;
    var en = (t.match(/ (?:the|and|of|to|is|are|for|with|that|you|we|my|your|it|do|does|how|what|why|should|i|in|on|when) /g) || []).length;
    return fr > en ? 'fr' : 'en';
  };

  /* ---------------------------------------------------------------- a client's question, without the client */
  var SAFE = {};
  ('i,monday,tuesday,wednesday,thursday,friday,saturday,sunday,january,february,march,april,may,june,july,august,september,october,november,december,christmas,easter,' +
   'english,french,german,spanish,italian,european,american,canadian,british,québec,quebec,canada,europe,france,usa,uk,us,eu,montréal,montreal,' +
   'linkedin,excel,word,powerpoint,outlook,google,microsoft,apple,windows,mac,iphone,android,slack,teams,zoom,notion,claude,chatgpt,instagram,facebook,youtube,tiktok,whatsapp,' +
   'wordpress,shopify,salesforce,hubspot,stripe,figma,canva,jira,trello,airtable,amazon,internet,' +
   'ai,crm,erp,hr,it,kpi,kpis,roi,seo,saas,b2b,b2c,ceo,cfo,coo,cto,pdf,vat,gst,pst,tvq,tps,tva,rgpd,gdpr,ok,faq,iso,diy,ui,ux,api,rh,ia,pme,obnl').split(',').forEach(function (w) { SAFE[w] = 1; });
  var OPENERS = {};
  ('a,an,the,this,that,these,those,it,he,she,we,you,they,my,our,your,their,his,her,is,are,was,were,do,does,did,can,could,should,would,will,have,has,had,how,what,why,when,where,who,which,if,and,or,but,so,also,as,at,for,from,in,on,with,to,of,not,no,yes,there,here,please,thanks,thank,just,any,all,some,one,two,three,since,because,before,after,once,hi,hello,hey,dear,call,tell,send,let,ask,do,see,does,best,kind,regards,cheers,our,we\'re,i\'m,right,last,next,every,most,many,much,more,maybe,sorry,quick,question,hope,hoping,wondering,curious,let,let\'s,regarding,re,looking,given,today,yesterday,tomorrow,' +
   'le,la,les,un,une,des,ce,cette,ces,il,elle,on,nous,vous,ils,elles,je,tu,mon,ma,mes,notre,nos,votre,vos,est,sont,combien,comment,pourquoi,quand,où,qui,quel,quelle,quels,quelles,que,quoi,faut,devrais,dois,peut,pouvez,avez,avons,êtes,si,et,ou,mais,donc,aussi,pour,dans,avec,sur,sans,merci,oui,non,avant,après,depuis,parce,est-ce,y,bonjour,bonsoir,salut,allo,cher,chère,cordialement,bonne,appelez,dites,voici,petite,juste,désolé,désolée').split(',').forEach(function (w) { OPENERS[w] = 1; });
  var CAP = '\\p{Lu}[\\p{L}\\p{N}’\'&.-]*[\\p{L}\\p{N}]|\\p{Lu}';
  W.privacy = function (text, names) {
    var out = String(text || ''), found = [], maybe = [];
    function take(re, kind, label, pick) {
      out = out.replace(re, function () {
        var m = arguments, whole = m[0], hit = pick ? m[pick] : whole;
        if (!hit || /^\[/.test(hit)) return whole;
        if (kind === 'name' && SAFE[hit.toLowerCase()]) return whole;
        if (!found.some(function (f) { return f.text === hit; })) found.push({ kind: kind, text: hit, as: '[' + label + ']' });
        return whole.replace(hit, '[' + label + ']');
      });
    }
    take(/[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g, 'email', 'email');
    take(/\b(?:https?:\/\/|www\.)\S+[^\s.,;:!?)]/gi, 'link', 'link');
    take(/(?<![\w/])@[\w.-]{2,}/g, 'handle', 'name');
    take(/(?<![\d])(?:\+?\d[\s().-]?){9,14}\d(?!\d)/g, 'phone', 'phone');
    (names || []).filter(function (n) { return String(n || '').trim().length > 2; }).sort(function (a, b) { return b.length - a.length; }).forEach(function (n) {
      take(word(esc(n.trim())), 'name', 'name');
      n.trim().split(/\s+/).filter(function (p) { return p.length > 2; }).forEach(function (p) { take(word(esc(p), 'gu'), 'name', 'name'); });
    });
    take(new RegExp('(?:' + CAP + ')(?:\\s+(?:' + CAP + '))*\\s+(?:Inc|Ltd|Ltée|Llc|LLC|GmbH|SARL|SAS|SA|Corp|SIA)\\b\\.?', 'gu'), 'company', 'company');
    take(new RegExp('(?<![\\p{L}])(?:[Hh]i|[Hh]ello|[Hh]ey|[Dd]ear|[Bb]onjour|[Bb]onsoir|[Ss]alut|[Aa]llo|[Cc]her|[Cc]hère|Mr|Mrs|Ms|Mx|Dr|Mme|Mlle|M)\\.?\\s+((?:' + CAP + ')(?:\\s+(?:' + CAP + '))?)', 'gu'), 'name', 'name', 1);
    take(new RegExp('(?:[Mm]y name is|[Tt]his is|[Jj]e m[\'’]appelle|[Ii]ci)\\s+((?:' + CAP + ')(?:\\s+(?:' + CAP + '))?)', 'gu'), 'name', 'name', 1);
    out = out.replace(new RegExp('(?:^|\\n)[ \\t]*((?:' + CAP + ')(?:[ \\t]+(?:' + CAP + ')){0,2})[ \\t]*[.,]?[ \\t]*$', 'u'), function (all, n) {   // the sign-off
      if (OPENERS[n.toLowerCase()] || SAFE[n.toLowerCase()]) return all;
      found.push({ kind: 'name', text: n, as: '[name]' });
      return all.replace(n, '[name]');
    });
    out = out.replace(new RegExp('(' + CAP + ')(?:[ \\t]+(?:' + CAP + '))*', 'gu'), function (hit, first, at, whole) {
      var before = whole.slice(0, at), start = !before.trim() || /[.!?:\n“"«\]]\s*$/.test(before), words = hit.split(/\s+/);
      if (whole[at - 1] === '[' || /[\p{L}\p{N}'’]$/u.test(before)) return hit;
      var lead = '', core = words.slice();
      while (core.length && (SAFE[core[0].toLowerCase().replace(/['’].*$/, '')] || (start && OPENERS[core[0].toLowerCase().replace(/['’].*$/, '')]))) { lead += core.shift() + ' '; start = false; }
      core = core.join(' ');
      if (!core || SAFE[core.toLowerCase()]) return hit;
      if (start && words.length === 1) { if (maybe.length < 5) maybe.push({ text: core, why: 'It could be a name.' }); return hit; }
      if (/^\p{Lu}{2,5}s?$/u.test(core)) { if (maybe.length < 5) maybe.push({ text: core, why: 'It could be a company.' }); return hit; }
      if (!found.some(function (f) { return f.text === core; })) found.push({ kind: 'name', text: core, as: '[name]' });
      return lead + '[name]';
    });
    (out.match(/(?:[$€£]\s?\d[\d\s.,]*\d?\s?(?:k|m)?\b|\d[\d\s.,]*\s?(?:[$€£]|k\$|dollars|euros|CAD|USD|EUR))/gi) || []).slice(0, 3).forEach(function (m) { maybe.push({ text: m.trim().replace(/[.,]$/, ''), why: 'An exact amount can point to one client.' }); });
    return { clean: out, found: found, maybe: maybe };
  };

  /* ---------------------------------------------------------------- three angles */
  var KIND = [['price', word('how much|cost|costs|price|prices|pricing|fees?|budget|combien ça|co[uû]te?|prix|tarifs?|honoraires')],
    ['time', word('how long|how soon|how many (?:weeks|months|days)|when will|combien de temps|quand|délais?')],
    ['choice', word('should (?:i|we)|vs|versus|rather than|better|devrais-je|devrait-on|faut-il|vaut-il mieux|plutôt|ou bien')],
    ['worth', word('worth|really need|do (?:i|we) need|necessary|vaut la peine|vraiment besoin|nécessaire|utile')],
    ['why', word('why|pourquoi')], ['how', word('how|comment')]];
  var ASK = {
    price: ['What moves the price most? Name two things.', 'What range have you really seen? Skip it if it is private.', 'What should they sort out before asking anybody for a quote?'],
    time: ['What do you tell people on a call: how long, counted from when?', 'What makes it longer almost every time?', 'What can they do on day one to save time?'],
    choice: ['Which one do you usually say, and to whom?', 'When do you say the opposite?', 'Which single question settles it?'],
    worth: ['When is it worth it? Describe that kind of client, no name.', 'When do you tell people not to bother?', 'What is the smallest version they could try?'],
    how: ['What do you do first, before anything else?', 'Which step do people skip?', 'How do you know it worked?'],
    why: ['What is the real reason, in one plain sentence?', 'What do people usually blame instead?', 'What would you check first?'],
    other: ['What do you say in the first minute when somebody asks this?', 'What do people get wrong about it?', 'What should they do this week?']
  };
  W.kind = function (q) { for (var i = 0; i < KIND.length; i++) { KIND[i][1].lastIndex = 0; if (KIND[i][1].test(q)) return KIND[i][0]; } return 'other'; };
  W.core = function (q) {   // the question itself, out of a longer message
    var s = String(q || '').replace(/\s+/g, ' ').trim(), qs = s.match(/[^.!?]*\?/g);
    s = qs ? qs.sort(function (a, b) { return b.length - a.length; })[0].trim() : s;
    s = s.replace(/^(?:(?:hi|hello|hey|dear|bonjour|salut)\s+(?:\[name\])?\s*,?\s*)/i, '').trim();
    if (s.length > 200) s = s.slice(0, 197).replace(/\s+\S*$/, '') + '…';
    return s ? s[0].toUpperCase() + s.slice(1) : '';
  };
  W.angles = function (q) {
    var k = W.kind(q);
    return [
      { key: 'answer', name: 'Answer it', line: 'Say in public what you would say on a call.', asks: ASK[k] },
      { key: 'story', name: 'Tell the time it came up', line: 'One moment from your own work, then what it taught you.',
        asks: ['When did this last come up in your work? Where were you? Leave names out.', 'What did you do, and what did not go to plan?', 'What do you do differently since then?'] },
      { key: 'opinion', name: 'Question the question', line: 'What it takes for granted, and why you see it another way.',
        asks: ['What does this question take for granted that you disagree with?', 'What is the best argument against you?', 'What should they ask instead?'] }
    ].map(function (a) { a.start = W.build(a.key, q, []).split('\n\n').slice(0, 2).join('\n\n'); return a; });
  };
  var SAY = {
    en: { asked: 'Somebody asked me: “%s”', from: 'It comes from a question I was asked: “%s”', other: 'The other side has a point: ', better: 'What I would ask instead: ', q: '“%s”' },
    fr: { asked: 'On m’a demandé : « %s »', from: 'Ça vient d’une question qu’on m’a posée : « %s »', other: 'L’autre côté n’a pas tort : ', better: 'Ce que je demanderais plutôt : ', q: '« %s »' }
  };
  W.build = function (angle, q, answers) {
    var core = W.core(q), s = SAY[W.lang(q)], asks = angle === 'answer' ? ASK[W.kind(q)] : null, a = answers || [];
    if (!asks) asks = angle === 'story' ? ['The moment: where you were, what was said', 'What you did, and what did not go to plan', 'What you do differently since'] : ['What this question takes for granted, and why you disagree', 'The best argument against you', 'The question they should ask'];
    function ans(i, pre) { var t = String(a[i] || '').trim(); return t ? (pre || '') + t : '[' + asks[i] + ']'; }
    if (angle === 'story') return [ans(0), s.asked.replace('%s', core), ans(1), ans(2)].join('\n\n');
    if (angle === 'opinion') return [ans(0), s.from.replace('%s', core), ans(1, s.other), ans(2, s.better)].join('\n\n');
    return [s.q.replace('%s', core), ans(0), ans(1), ans(2)].join('\n\n');
  };

  /* ---------------------------------------------------------------- say it plainer */
  var JARGON = {
    en: { 'leverage|leveraging|leveraged': 'use', 'utili[sz]e|utili[sz]ing': 'use', 'synergy|synergies': 'say what the two do together', 'holistic': 'say what is included', 'robust': 'say what it survives', 'scalable': 'say from how many to how many',
      'stakeholders?': 'name them: the owner, the nurses, the bank', 'ecosystem': 'say who is in it', 'best[- ]in[- ]class|world[- ]class': 'say what is better, and than what', 'cutting[- ]edge|state[- ]of[- ]the[- ]art': 'say what it does that the old one did not', 'innovative|disruptive|game[- ]chang(?:er|ing)': 'say what is new about it',
      'value[- ]add(?:ed)?': 'say what they get', 'bandwidth': 'time', 'deep dive': 'a close look', 'low[- ]hanging fruit': 'the easy part', 'move the needle': 'say which number changed', 'circle back|touch base': 'talk again', 'learnings': 'what we learned', 'operationali[sz]e': 'start doing', 'streamlined?|streamlining': 'say which step went away',
      'empower(?:s|ed|ing)?': 'let, help', 'unlock(?:s|ed|ing)?': 'say what became possible', 'turnkey|end[- ]to[- ]end': 'say where it starts and stops', 'paradigm(?: shift)?': 'change', 'thought leader(?:ship)?': 'say what you know', 'actionable insights?|insights': 'say what you found', 'deliverables?': 'say what you hand over', 'ideate|ideation': 'think of ideas', 'impactful': 'say what it changed',
      'key takeaways?': 'the point', 'core competenc(?:y|ies)': 'what you are good at', 'drill down': 'look closer', 'going forward': 'from now on', 'in order to': 'to', 'at this point in time': 'now', 'due to the fact that': 'because', 'data[- ]driven': 'say which numbers you looked at', 'solutions?': 'say what the thing is', 'seamless(?:ly)?': 'say what no longer goes wrong', 'customer journey': 'say which step' },
    fr: { 'synergies?': 'dites ce que les deux font ensemble', 'holistique': 'dites ce qui est compris', 'optimis(?:er|ation|ons|ez)': 'dites ce qui a changé', 'solutions?': 'dites ce que c’est', 'écosystème': 'dites qui en fait partie', 'parties prenantes': 'nommez-les', 'à forte valeur ajoutée|valeur ajoutée': 'dites ce qu’on y gagne', 'innovante?s?|disruptifs?|disruptive': 'dites ce qui est nouveau', 'de pointe': 'dites ce que ça fait de plus',
      'clés? en main': 'dites où ça commence et où ça finit', 'accompagn(?:er|ement|ons)': 'dites ce que vous faites', 'impact(?:er|ant|ante)': 'dites ce que ça a changé', 'livrables?': 'dites ce que vous remettez', 'au niveau de': 'pour, dans', 'en termes de': 'pour', 'afin de': 'pour', 'dans le cadre de': 'pendant, pour', 'monter en compétences?': 'apprendre', 'leviers?': 'moyens', 'problématiques?': 'problème', 'adresser (?:un|une|le|la|les|des)': 'traiter', 'faire du sens': 'avoir du sens', 'best[- ]practices?': 'ce qui marche', 'proactifs?|proactive': 'dites ce que vous faites avant qu’on demande', 'expertise reconnue': 'dites par qui' }
  };
  var VAGUE = {
    en: { 'many (?:companies|businesses|people|clients|leaders|teams)|most (?:companies|businesses|people|leaders)|a lot of (?:companies|people|clients)': 'How many, or which kind? “Four of my last ten clients” beats “many”.', 'significant(?:ly)?|substantial(?:ly)?|dramatic(?:ally)?|considerabl[ey]|huge(?:ly)?|massive(?:ly)?': 'How much? A number, or what it looked like.', '(?:great|amazing|incredible|excellent|fantastic|better|real) results': 'Which result? Say what somebody could see.',
      'experts (?:say|agree)|studies (?:show|suggest|prove)|research (?:shows|suggests|proves)|statistics show': 'Which one? Name it or leave it out.', 'everyone knows|it is well known|it\'s no secret|as we all know': 'If everyone knows, skip it. If not, say how you know.', 'various|numerous|countless': 'Pick one and describe it.', 'add(?:s|ing)? value|make(?:s)? a difference|(?:to|at) the next level': 'What is different on Monday morning?', 'really|very|truly|extremely|incredibly': 'The sentence is usually stronger without it.', 'things|stuff': 'Which ones?', 'soon|recently|in recent years|these days|nowadays': 'When? A month or a year is enough.' },
    fr: { '(?:beaucoup|plein|énormément) d(?:e |\')\\p{L}+|de nombreu(?:x|ses) \\p{L}+|la plupart des \\p{L}+': 'Combien, ou lesquels ? « Quatre de mes dix derniers clients », c’est plus fort.', 'significati(?:f|ve)(?:ment|s)?|considérable(?:ment)?|énorm(?:e|es|ément)|majeure?s?': 'De combien ? Un chiffre, ou ce qu’on voyait.', '(?:excellents|bons|vrais|meilleurs|super) résultats': 'Quel résultat ? Ce que quelqu’un pouvait voir.', 'les experts|des études (?:montrent|prouvent)|les études (?:montrent|prouvent)|la recherche montre': 'Laquelle ? Nommez-la ou laissez tomber.', 'tout le monde sait|c\'est bien connu|on le sait tous': 'Si tout le monde le sait, passez. Sinon, dites comment vous le savez.', 'divers(?:es)?|plusieurs|différent(?:s|es)': 'Choisissez-en un et décrivez-le.', 'faire (?:la|une) différence|au niveau supérieur|créer de la valeur': 'Qu’est-ce qui change lundi matin ?', 'vraiment|très|extrêmement|réellement': 'La phrase est souvent plus forte sans.', 'récemment|bientôt|de nos jours|ces dernières années': 'Quand ? Un mois ou une année suffit.' }
  };
  var GENERIC = {
    en: /consistency is (?:the )?key|hard work (?:always )?pays off|teamwork makes|never stop (?:learning|growing)|believe in yourself|communication is (?:the )?(?:key|everything)|it['’]?s all about (?:the )?(?:people|mindset)|be authentic|the future is (?:now|here|bright)|change is (?:hard|inevitable|the only constant)|focus on what matters|work smarter|trust the process|less is more|(?:content|cash|the customer) is king|step out(?:side)? (?:of )?your comfort zone|failure is (?:not|just|part)|people (?:buy from|do business with) people|(?:success|growth) (?:is|doesn['’]t|does not|takes)|dream big|stay curious|the sky is the limit|incredible journey|learned so much|importance of (?:communication|teamwork|leadership|trust)|let['’]s connect/i,
    fr: /la (?:constance|communication|clé|régularité) (?:est|du succès)|le travail (?:finit par )?pa(?:ye|ie)|croyez en vous|sort(?:ir|ez) de (?:sa|votre) zone de confort|l['’]humain (?:est )?au (?:cœur|centre)|soyez authentiques?|l['’]avenir est|le changement est|ensemble,? (?:on va|nous allons|tout)|le client est roi|ne jamais (?:arrêter|cesser) d['’]apprendre|belle aventure|j['’]ai (?:tant|beaucoup|énormément) appris|l['’]importance (?:de la|du) (?:communication|travail|confiance)|osez/i
  };
  var ABSTRACT = word('success|growth|mindset|leadership|innovation|value|impact|journey|passion|excellence|potential|culture|quality|vision|purpose|transformation|trust|collaboration|succès|réussite|croissance|valeurs?|excellence|qualité|potentiel|confiance|bienveillance|engagement|parcours');
  W.lines = function (text) { var at = 0; return String(text || '').split('\n').map(function (l) { var o = { at: at, text: l }; at += l.length + 1; return o; }); };
  W.sentencesAt = function (text) {
    var out = [];
    W.lines(text).forEach(function (l) {
      var re = /[^.!?…]+(?:[.!?…]+(?=\s|$|["”»])["”»]?|$|[.!?…]+)/g, m, cur = null;
      while ((m = re.exec(l.text))) {
        if (cur && /[\d\p{L}]$/u.test(cur.text) === false && !/[.!?…]["”»]?$/.test(cur.text)) { cur.text += m[0]; continue; }
        if (cur && !/\s$/.test(l.text.slice(0, m.index)) && !/^\s/.test(m[0])) { cur.text += m[0]; continue; }   // 3.5, hookline.com
        cur = { at: l.at + m.index, text: m[0] }; out.push(cur);
      }
    });
    return out.map(function (s) { var lead = s.text.length - s.text.trimStart().length; return { at: s.at + lead, text: s.text.trim() }; }).filter(function (s) { return /[\p{L}\p{N}]/u.test(s.text); });
  };
  function scan(sent, table, kind, out) {
    Object.keys(table).forEach(function (k) {
      var re = word(k.replace(/'/g, "['’]").replace(/ /g, '\\s+')), m;
      while ((m = re.exec(sent.text))) out.push({ at: sent.at + m.index, text: m[0], kind: kind, why: table[k] });
    });
  }
  W.plainer = function (text, kept) {
    var lang = W.lang(text), hold = {}, out = [], held = [];
    (kept || []).forEach(function (k) { hold[norm(k)] = 1; });
    W.sentencesAt(text).forEach(function (s) {
      var marks = [];
      scan(s, JARGON[lang], 'jargon', marks); scan(s, VAGUE[lang], 'vague', marks);
      ABSTRACT.lastIndex = 0;
      var concrete = /\d|["“«]|\[/.test(s.text) || word("i|i'm|i've|my|we|our|he|she|je|j|mon|ma|mes|nous|notre|nos|on|il|elle").test(s.text.replace(/['’]/g, "'")) || /\S\s+\p{Lu}\p{Ll}/u.test(s.text);
      if (GENERIC[lang].test(s.text)) marks = [{ at: s.at, text: s.text, kind: 'generic', why: 'You have read this line before, and so have they. What did you see that makes you say it?' }];
      else if (!concrete && (s.text.match(ABSTRACT) || []).length >= 2) marks = [{ at: s.at, text: s.text, kind: 'generic', why: 'No person, place, number or moment in it, so anyone could have written it. Put one in.' }];
      if (!marks.length) return;
      marks.forEach(function (m) { m.line = s.text; m.line_at = s.at; });
      if (hold[norm(s.text)]) held.push({ line: s.text }); else out = out.concat(marks);
    });
    out.sort(function (a, b) { return a.at - b.at || b.text.length - a.text.length; });
    var end = -1;
    return { lang: lang, items: out.filter(function (m) { if (m.at < end) return false; end = m.at + m.text.length; return true; }).slice(0, 60), kept: held };
  };

  /* ---------------------------------------------------------------- numbers and promises */
  var NUM = /(?:[$€£]\s?)?\d+(?:[\u00a0\u202f ,.]\d+)*(?:\s?(?:%|[$€£]|k\b|x\b|×|percent\b|pour cent\b))?/g;
  var NUMWORD = word('half|twice|double[ds]?|triple[ds]?|dozens?|hundreds?|thousands?|millions?|a third|a quarter|moitié|deux fois|trois fois|doubl(?:e|é|er)|tripl(?:e|é|er)|dizaines?|centaines?|milliers?|un tiers|un quart');
  var PROMISE = word("you will|you'll|will (?:get|save|double|grow|make|give|help|change)|guarantees?d?|always|never|every (?:time|client|company)|everyone|nobody|no one|the best|the only|the first|the fastest|the most \\p{L}+|proven|works for|results in|without (?:any )?(?:risk|effort)|risk[- ]free|free|vous (?:allez|aurez|serez|pourrez|gagnerez)|garanti(?:e|es|s|r)?|toujours|jamais|tout le monde|personne ne|le meilleur|la meilleure|les meilleurs|le seul|la seule|le premier|la première|prouvée?s?|sans (?:risque|effort)|gratuite?s?");
  W.claims = function (text) {
    var out = [];
    W.sentencesAt(text).forEach(function (s) {
      if (/^\[.*\]$/.test(s.text)) return;
      var spans = [], body = s.text, skip = (body.match(/^\s*\d+\s*[.)/]\s*$|^\s*\d+[.)]\s+/) || [''])[0].length;   // "1." at the start of a list line
      if (skip >= body.length) return;
      [[NUM, 'number'], [NUMWORD, 'number'], [PROMISE, 'promise']].forEach(function (p) {
        p[0].lastIndex = 0; var m;
        while ((m = p[0].exec(body))) { if (m.index >= skip) spans.push({ at: s.at + m.index, text: m[0].trim(), kind: p[1] }); if (!m[0]) p[0].lastIndex++; }
      });
      spans.sort(function (a, b) { return a.at - b.at || b.text.length - a.text.length; });
      var end = -1; spans = spans.filter(function (x) { if (x.at < end) return false; end = x.at + x.text.length; return true; });
      if (/\?["”»]?$/.test(body)) spans = spans.filter(function (x) { return x.kind === 'number'; });   // a question promises nothing
      if (!spans.length) return;
      var key = norm(spans.map(function (x) { return x.text; }).join(' + ')).slice(0, 200), twin = out.some(function (c) { return c.key === key; });
      if (twin) key = (key + ' | ' + norm(body)).slice(0, 200);
      out.push({ key: key, at: s.at, sentence: body, spans: spans, soft: W.soften(body) });
    });
    return out;
  };
  var SOFT = [["you['’]ll|you will", 'you can'], ['will', 'can'], ['always', 'often'], ['never', 'rarely'], ['every time', 'most times'], ['guaranteed', 'likely'], ['guarantees?', 'helps'], ['the best', 'one of the best'], ['the only', 'one of the few'], ['the fastest', 'one of the fastest'], ['proven', 'tested'], ['everyone', 'most people'], ['nobody|no one', 'hardly anyone'], ['results in', 'can lead to'],
    ['vous allez', 'vous pouvez'], ['toujours', 'souvent'], ['tout le monde', 'beaucoup de gens'], ['le meilleur', 'un des meilleurs'], ['la meilleure', 'une des meilleures'], ['prouvé', 'testé'], ['prouvée', 'testée']];
  W.soften = function (sentence) {   // a careful wording, or '' when no word swap helps
    var t = sentence;
    SOFT.forEach(function (p) { t = t.replace(word(p[0]), function (m) { return m[0] === m[0].toUpperCase() && /\p{L}/u.test(m[0]) ? p[1][0].toUpperCase() + p[1].slice(1) : p[1]; }); });
    t = t.replace(/\bcan not\b/gi, 'may not');
    return t === sentence ? '' : t;
  };

  /* ---------------------------------------------------------------- the same numbers and names in two texts */
  var CAL = {};
  ('monday,tuesday,wednesday,thursday,friday,saturday,sunday,january,february,march,april,may,june,july,august,september,october,november,december,english,french,german,spanish,italian,european,american,canadian,british,i').split(',').forEach(function (w) { CAL[w] = 1; });
  W.numbers = function (text) {
    var out = {}, re = /(?<!\d)\d{1,3}(?:[\u00a0\u202f ,.]\d{3})+(?!\d)(?:[.,]\d+)?|\d+(?:[.,]\d+)?/g, m, t = String(text || '');
    while ((m = re.exec(t))) {
      var s = m[0], rest = t.slice(m.index + s.length);
      if (/^\d{1,3}(?:[\u00a0\u202f ,.]\d{3})+(?:[.,]\d+)?$/.test(s)) s = s.replace(/[\u00a0\u202f ]/g, '').replace(/[,.](?=\d{3}(?:\D|$))/g, '');
      s = String(parseFloat(s.replace(',', '.')));
      if (/^\s?k(?:\b|\$)/i.test(rest)) s = String(parseFloat(s) * 1000);
      if (/^\s?(?:%|percent|per cent|pour cent)/i.test(rest)) s += '%';
      out[s] = 1;
    }
    return Object.keys(out);
  };
  W.names = function (text) {
    var out = {}, re = new RegExp('(?:' + CAP + ')', 'gu'), m, t = String(text || '');
    while ((m = re.exec(t))) {
      var w = m[0].replace(/['’]s$/, ''), before = t.slice(0, m.index);
      if (!before.trim() || /[^\p{L}\p{N}\s,;)’']\s*$|\n\s*$/u.test(before) || /[\p{L}\p{N}]$/u.test(before) || before.slice(-1) === '[' || w.length < 2 || CAL[w.toLowerCase()] || /^I['’]/.test(w)) continue;
      out[w] = 1;
    }
    return Object.keys(out);
  };
  function lacking(list, text, fold) { var t = fold ? bare(text) : null; return list.filter(function (x) { return fold ? t.indexOf(bare(x)) < 0 : true; }); }
  W.compare = function (a, b) {
    var na = W.numbers(a), nb = W.numbers(b);
    return { missing: na.filter(function (x) { return nb.indexOf(x) < 0; }), extra: nb.filter(function (x) { return na.indexOf(x) < 0; }),
      names_missing: lacking(W.names(a), b, true), names_extra: lacking(W.names(b), a, true) };
  };
  W.added = function (output, inputs) {   // numbers and names in a text that none of the person's own words contain
    var c = W.compare(inputs.join('\n'), String(output || '').replace(/\[[^\]]*\]/g, ' '));
    return c.extra.concat(c.names_extra);
  };

  /* ---------------------------------------------------------------- a new opening out of the old post itself */
  W.openings = function (text) {
    var first = norm(HL.hook(text)), seen = {};
    return W.sentencesAt(text).filter(function (s) { var n = norm(s.text); if (seen[n] || !n || first.indexOf(n) >= 0) return false; seen[n] = 1; return s.text.length >= 18 && s.text.length <= 140 && !/^\d+[.)]|^[→•-]|https?:|#/.test(s.text); })
      .map(function (s) { var x = s.text; return { text: x, score: (/\d/.test(x) ? 3 : 0) + (/[“"«]/.test(x) ? 3 : 0) + (word('but|never|wrong|mistake|nobody|not|instead|mais|jamais|erreur|personne|pas').test(x) ? 2 : 0) + (x.length < 80 ? 2 : 0) + (/\?$/.test(x) ? 1 : 0) }; })
      .sort(function (a, b) { return b.score - a.score; }).slice(0, 3).map(function (x) { return x.text; });
  };

  /* ---------------------------------------------------------------- spoken words, tidied and nothing else */
  W.tidy = function (raw) {
    var t = String(raw || '').replace(/\r/g, ''), lang = W.lang(t), n = 0;
    function drop(re, by) { t = t.replace(re, function (m, a) { n++; return by === 1 ? a : ''; }); }
    drop(word(lang === 'fr' ? 'euh+|heu+|hum+|bah|ben' : 'um+|uh+|erm?|hmm+|mhm'));
    drop(lang === 'fr' ? /,\s*(?:tu vois|vous voyez|tu sais|genre|en fait|disons)(?=\s*[,.])/gi : /,\s*(?:you know|i mean|like|sort of|kind of|basically)(?=\s*[,.])/gi);
    t = t.replace(new RegExp(L + '([\\p{L}\'’]+)((?:[ ,]+\\1)+)' + R, 'giu'), function (m, w) { if (/^(?:nous|vous|very|très|that|had|no|non|oui|yes|bye)$/i.test(w)) return m; n++; return w; });
    t = t.replace(new RegExp(L + '([\\p{L}\'’]+ [\\p{L}\'’]+)[ ,]+\\1' + R, 'giu'), function (m, w) { n++; return w; });
    t = t.replace(/^[ \t,]+/gm, '').replace(/[ \t]*,(?:[ \t]*,)+/g, ',').replace(/[ \t]{2,}/g, ' ').replace(/[ \t]+([,.])/g, '$1').replace(/([.!?])\s*,/g, '$1');
    var lines = t.split('\n').map(function (l) { l = l.trim(); if (!l) return ''; l = l[0].toUpperCase() + l.slice(1); return /[.!?…:]["”»]?$/.test(l) ? l : l + '.'; }).filter(Boolean);
    var s = lines.join(' ').replace(/([.!?]\s+)(\p{Ll})/gu, function (m, a, b) { return a + b.toUpperCase(); });
    if (lang === 'en') s = s.replace(/\bi\b(?=['’\s])/g, 'I');
    var parts = W.sentencesAt(s).map(function (x) { return x.text; }), out = [];
    for (var i = 0; i < parts.length; i += 2) out.push(parts.slice(i, i + 2).join(' '));
    if (parts.length > 1 && out.length) out.splice(0, 1, parts[0], parts[1]);   // the first sentence stands alone, like a first line
    return { text: out.join('\n\n').slice(0, 3000), removed: n, cut: out.join('\n\n').length > 3000, lang: lang };
  };

  /* ---------------------------------------------------------------- French for Québec, French for France */
  var FR = [['courriels?', 'e-mails?|mails?', 'courriel', 'e-mail'], ['fins? de semaine', 'week-?ends?', 'fin de semaine', 'week-end'], ['magasiner|magasinage', 'shopping', 'magasiner', 'faire du shopping'], ['stationnements?', 'parkings?', 'stationnement', 'parking'],
    ['clavard(?:er|age)', 'chat(?:ter)?', 'clavarder', 'discuter en ligne'], ['infolettres?', 'newsletters?', 'infolettre', 'newsletter'], ['cellulaires?', 'smartphones?', 'cellulaire', 'portable'], ['balados?', 'podcasts?', 'balado', 'podcast'], ['rétroactions?', 'feedbacks?', 'rétroaction', 'retour'],
    ['commandites?', 'sponsors?', 'commandite', 'sponsor'], ['PME et OBNL|OBNL', 'associations? loi 1901', 'OBNL', 'association'], ['gestionnaires?', 'managers?', 'gestionnaire', 'manager'], ['défis?', 'challenges?', 'défi', 'défi, challenge'], ['rencontres? d\'équipe', 'meetings?', 'rencontre', 'réunion'], ['travailleurs? autonomes?', 'freelances?', 'travailleur autonome', 'indépendant, freelance'], ['présentement', 'actuellement', 'présentement', 'actuellement']];
  W.french = function (text, target) {
    var out = [], here = target === 'fr-CA' ? 1 : 0, t = String(text || '');
    FR.forEach(function (r) { var m = t.match(word(r[here])); if (m && !(target === 'fr-FR' && r[0].indexOf('défi') === 0) && r[3] !== r[2]) out.push({ text: m[0], why: target === 'fr-CA' ? 'In Québec, usually: ' + r[2] : 'In France, usually: ' + r[3] }); });
    if (target === 'fr-FR' && /[\p{L}»][?!;]/u.test(t)) out.push({ text: '? ! ;', why: 'In France a space goes before these signs.' });
    if (target === 'fr-CA' && /[ \u00a0\u202f][?!;]/.test(t)) out.push({ text: '? ! ;', why: 'In Québec there is usually no space before these signs.' });
    if (/"/.test(t)) out.push({ text: '"', why: 'French quotation marks are « ».' });
    return out;
  };

  /* ---------------------------------------------------------------- the conversation after the post */
  W.conversation = function (text, sources) {
    var fr = W.lang(text) === 'fr', q = (W.sentencesAt(text).filter(function (s) { return /\?["”»]?$/.test(s.text); }).pop() || {}).text || '', num = W.claims(text).filter(function (c) { return c.spans.some(function (s) { return s.kind === 'number'; }); })[0];
    var src = (sources || []).filter(Boolean), firsts = [];
    if (src.length) firsts.push({ name: 'Where the numbers come from', note: 'This makes the sources you wrote down public. Read them first.', text: (fr ? 'D’où viennent les chiffres : ' : 'Where the numbers come from: ') + src.slice(0, 3).join(' · ') });
    firsts.push({ name: 'What you left out', note: '', text: fr ? 'Une chose que j’ai laissée de côté : [le détail qui n’entrait pas dans le texte]' : 'One thing I left out: [the detail that didn’t fit the post]' });
    firsts.push({ name: 'A link, with a reason to click', note: '', text: fr ? '[Ce que la personne y trouvera, en une ligne] : [lien]' : '[What they will find there, in one line]: [link]' });
    var r = fr ? [
      ['Quelqu’un répond à votre question' + (q ? ' (' + q + ')' : ''), 'Merci. [Reprenez un mot de sa réponse] : c’était pareil avant ou après [détail] ?'],
      ['« Comment vous y êtes-vous pris ? »', 'En premier : [la première étape]. Ce qui a pris le plus de temps : [l’étape].'],
      ['« Pas d’accord. »', 'Vous avez raison pour [le cas où c’est vrai]. Chez moi, c’était [votre situation], et là [ce que vous avez vu].'],
      num ? ['« D’où sort ce chiffre ? »', '« ' + num.sentence + ' » : ça vient de [votre source]. Ça ne couvre pas [la limite].'] : ['« Un exemple ? »', 'Oui : [un cas, sans nom]. Ce qui m’a surpris, c’est [détail].'],
      ['« Vous pouvez nous aider ? »', 'Peut-être. Dites-moi en message [la chose à savoir avant de répondre], et je vous dis franchement si c’est pour moi.']
    ] : [
      ['Somebody answers your question' + (q ? ' (' + q + ')' : ''), 'Thank you. [Pick up one word of their answer]: was that before or after [detail]?'],
      ['“How did you do it?”', 'First: [the first step]. What took longest: [the step].'],
      ['“I disagree.”', 'You’re right about [the case where they are]. Mine was [your situation], and there [what you saw].'],
      num ? ['“Where does that number come from?”', '“' + num.sentence + '” That comes from [your source]. It doesn’t cover [the limit].'] : ['“Do you have an example?”', 'Yes: [one case, no names]. What surprised me was [detail].'],
      ['“Can you help us with this?”', 'Maybe. Send me [the one thing you need to know first] in a message and I’ll tell you honestly if it’s for me.']
    ];
    return { firsts: firsts, replies: r.map(function (x) { return { say: x[0], reply: x[1] }; }) };
  };

  W.swap = function (text, at, old, neu) { return text.slice(at, at + old.length) === old ? text.slice(0, at) + neu + text.slice(at + old.length) : null; };

  /* A sentence in a DOM node with parts marked: spans = JSON [{at, text}] counted from the start of the sentence. */
  W.paint = function (node, text, spans) {
    node.textContent = '';
    var at = 0;
    JSON.parse(spans).forEach(function (s) {
      if (s.at > at) node.appendChild(document.createTextNode(text.slice(at, s.at)));
      var m = document.createElement('mark'); m.textContent = text.slice(s.at, s.at + s.text.length); node.appendChild(m); at = s.at + s.text.length;
    });
    node.appendChild(document.createTextNode(text.slice(at)));
  };

  /* JSON in, JSON out, for client_code/write.py */
  HL.w.py = function (name, argsJson) { return JSON.stringify(W[name].apply(null, JSON.parse(argsJson))); };

  /* ================================================================ the voice memo
     Three routes, always chosen by the person:
       device   recorded here, written down here by Whisper in a worker. Only the speech model is downloaded (about 80 MB, once).
       local    the browser's own recogniser, required to run on this device (processLocally).
       service  the browser's own recogniser, which may send the sound to the browser maker. Only after a yes.
     The recording lives in this page's memory and goes when it is written down, unless the person asks to save the file. */
  var M = HL.memo = { MAX: 180, _asr: null }, now = null, worker = null, jobs = {}, seq = 0;
  var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  var BCP = { en: 'en-US', 'fr-CA': 'fr-CA', 'fr-FR': 'fr-FR' };
  M.support = function (lang) {   // -> Promise of JSON {device, local, service}
    var o = { device: !!(window.MediaRecorder && navigator.mediaDevices && navigator.mediaDevices.getUserMedia && window.Worker), local: false, service: !!SR };
    if (!SR || !SR.available || !('processLocally' in SR.prototype)) return Promise.resolve(JSON.stringify(o));
    var wait = new Promise(function (r) { setTimeout(function () { r('late'); }, 1500); });
    return Promise.race([SR.available({ langs: [BCP[lang] || 'en-US'], processLocally: true }), wait]).then(function (s) { o.local = s === 'available'; return JSON.stringify(o); }, function () { return JSON.stringify(o); });
  };
  /* on(type, text): 'time' seconds · 'live' words so far · 'work' progress · 'done' raw text · 'error' message */
  M.start = function (route, lang, on) {
    M.cancel();
    var me = now = { route: route, lang: lang, on: on, t0: Date.now(), parts: [], blob: null }, said = false;
    me.fail = function (msg) { if (said || me !== now) return; said = true; tidyUp(me); on('error', msg); };
    me.tick = setInterval(function () { var s = Math.floor((Date.now() - me.t0) / 1000); on('time', String(s)); if (s >= M.MAX) M.stop(); }, 500);
    if (route === 'device') {
      return navigator.mediaDevices.getUserMedia({ audio: true }).then(function (stream) {
        if (me !== now) { stream.getTracks().forEach(function (t) { t.stop(); }); return false; }
        me.stream = stream; me.t0 = Date.now(); me.rec = new MediaRecorder(stream);
        me.rec.ondataavailable = function (e) { if (e.data && e.data.size) me.parts.push(e.data); };
        me.rec.onstop = function () { if (me !== now) return; me.blob = new Blob(me.parts, { type: me.rec.mimeType || 'audio/webm' }); me.parts = []; tidyUp(me); write(me); };
        me.rec.start(1000);
        return true;
      }, function (e) { me.fail(e && e.name === 'NotFoundError' ? 'No microphone found on this device.' : 'The microphone is blocked. Allow it in the browser’s address bar, then try again.'); return false; });
    }
    var r = me.sr = new SR(), done = [];
    r.lang = BCP[lang] || 'en-US'; r.continuous = true; r.interimResults = true;
    if (route === 'local') r.processLocally = true;   // refuse rather than send the sound anywhere
    r.onresult = function (e) {
      var live = '';
      for (var i = e.resultIndex; i < e.results.length; i++) { var t = e.results[i][0].transcript.trim(); if (e.results[i].isFinal) { if (t) done.push(t); } else live += ' ' + t; }
      on('live', (done.join('\n') + live).trim());
    };
    r.onerror = function (e) {
      if (e.error === 'no-speech' || e.error === 'aborted') return;
      me.fail(e.error === 'not-allowed' || e.error === 'service-not-allowed' ? 'The microphone or the speech service is blocked in this browser.' : e.error === 'network' ? 'The browser’s speech service can’t be reached.' : 'The browser stopped listening (' + e.error + ').');
    };
    r.onend = function () {
      if (me !== now || said) return;
      if (!me.ending && Date.now() - me.t0 < M.MAX * 1000) { try { r.start(); return; } catch (e) {} }   // Chrome stops after a pause
      said = true; tidyUp(me); on('done', done.join('\n'));
    };
    try { r.start(); } catch (e) { me.fail('The browser couldn’t start listening.'); return Promise.resolve(false); }
    return Promise.resolve(true);
  };
  function tidyUp(me) { clearInterval(me.tick); if (me.stream) { me.stream.getTracks().forEach(function (t) { t.stop(); }); me.stream = null; } }
  M.stop = function () { var me = now; if (!me) return; me.ending = true; if (me.rec && me.rec.state !== 'inactive') me.rec.stop(); else if (me.sr) me.sr.stop(); };
  M.cancel = function () { var me = now; now = null; if (!me) return; tidyUp(me); me.blob = null; me.parts = []; try { if (me.rec && me.rec.state !== 'inactive') me.rec.stop(); if (me.sr) me.sr.abort(); } catch (e) {} };
  M.hasFile = function () { return !!(now && now.blob); };
  M.saveFile = function () {   // only when asked: a file on the person's own device
    if (!M.hasFile()) return;
    var a = document.createElement('a'), u = URL.createObjectURL(now.blob); a.href = u; a.download = 'voice-memo.' + (/mp4/.test(now.blob.type) ? 'm4a' : /ogg/.test(now.blob.type) ? 'ogg' : 'webm'); a.click();
    setTimeout(function () { URL.revokeObjectURL(u); }, 4000);
  };
  var CODE = ["import { pipeline, env } from 'https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.0.2';", 'env.allowLocalModels = false; let asr = null;',
    'self.onmessage = async (e) => { const { id, audio, language } = e.data; try {',
    "  if (!asr) asr = await pipeline('automatic-speech-recognition', 'onnx-community/whisper-base', { dtype: 'q8', progress_callback: (p) => self.postMessage({ id, type: 'load', p }) });",
    "  self.postMessage({ id, type: 'run' }); const out = await asr(audio, { language, task: 'transcribe', chunk_length_s: 30, stride_length_s: 5 });",
    "  self.postMessage({ id, type: 'done', text: out.text || '' }); } catch (err) { self.postMessage({ id, type: 'error', error: String(err && err.message || err) }); } };"].join('\n');
  function listen(audio, language, prog) {
    if (M._asr) return M._asr(audio, language);   // tests
    return new Promise(function (res, rej) {
      var id = ++seq;
      jobs[id] = function (m) {
        if (m.type === 'load') { if (m.p && m.p.status === 'progress' && m.p.total > 1e6) prog('Downloading the speech model, only the first time: ' + Math.round(100 * m.p.loaded / m.p.total) + '%'); }
        else if (m.type === 'run') prog('Writing it down on this device…');
        else { delete jobs[id]; if (m.type === 'done') res(m.text); else rej(new Error(m.error)); }
      };
      if (!worker) {
        worker = new Worker(URL.createObjectURL(new Blob([CODE], { type: 'text/javascript' })), { type: 'module' });
        worker.onmessage = function (e) { if (jobs[e.data.id]) jobs[e.data.id](e.data); };
        worker.onerror = function (e) { worker = null; Object.keys(jobs).forEach(function (k) { jobs[k]({ type: 'error', error: e.message || 'the speech helper didn’t start' }); }); };
      }
      worker.postMessage({ id: id, audio: audio, language: language }, [audio.buffer]);
    });
  }
  function write(me) {
    me.on('work', 'Reading the sound…');
    me.blob.arrayBuffer().then(function (buf) { return new OfflineAudioContext(1, 16000, 16000).decodeAudioData(buf); }).then(function (ab) {
      var out = new Float32Array(ab.length), n = ab.numberOfChannels, peak = 0;
      for (var c = 0; c < n; c++) { var d = ab.getChannelData(c); for (var i = 0; i < d.length; i++) out[i] += d[i] / n; }
      for (i = 0; i < out.length; i += 7) peak = Math.max(peak, Math.abs(out[i]));
      if (peak < 0.004) throw new Error('quiet');   // the model makes words up when it hears nothing
      return listen(out, me.lang === 'en' ? 'english' : 'french', function (t) { if (me === now) me.on('work', t); });
    }).then(function (text) { if (me === now) me.on('done', String(text).trim()); }, function (e) {
      if (me === now) me.on('error', e.message === 'quiet' ? 'There was no sound in that recording. Is the right microphone on?' : 'It couldn’t be written down on this device: ' + e.message + '. You can still save the recording, or type it.');
    });
  }
})();
