'use strict';
(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
  const fold = s => (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[·'’`]/g, ' ');
  const PAS = 24;

  const S = { fitxes: [], text: null, hay: {}, q: '', bloc: new Set(), conv: new Set(), tipus: new Set(), amin: 0, amax: 9999, sol: false, shown: PAS, fitxa: [] };

  // ---------- estat de la fitxa (localStorage, amb protecció)
  const LS = { get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} } };
  S.fitxa = LS.get('bpf-fitxa', []);

  function toast(msg) { const t = $('#toast'); t.textContent = msg; t.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(() => { t.hidden = true; }, 2200); }

  function titol(f) {
    let t = `${f.tipus} ${f.num.replace(/^[PQE]/, '')}`;
    if (f.opcio) t += ` · opció ${f.opcio}`;
    return t;
  }
  function refCurta(f) { return `PAU Física ${f.any} · ${f.conv} · Sèrie ${f.serie}`; }

  // ---------- filtres
  function mkXips(cont, valors, set, comptes) {
    cont.textContent = '';
    valors.forEach(v => {
      const b = el('button', 'xip'); b.type = 'button'; b.dataset.v = v; b.setAttribute('aria-pressed', set.has(v));
      b.append(document.createTextNode(v)); const n = el('span', 'n', String(comptes[v] || 0)); b.append(n);
      b.addEventListener('click', () => { set.has(v) ? set.delete(v) : set.add(v); S.shown = PAS; render(); });
      cont.append(b);
    });
  }
  function matches(f, skip) {
    if (skip !== 'bloc' && S.bloc.size && !S.bloc.has(f.bloc)) return false;
    if (skip !== 'conv' && S.conv.size && !S.conv.has(f.conv)) return false;
    if (skip !== 'tipus' && S.tipus.size && !S.tipus.has(f.tipus)) return false;
    if (f.any < S.amin || f.any > S.amax) return false;
    if (S.sol && !(f.sol_img || f.sol_pages)) return false;
    if (S.q) {
      const h = S.hay[f.id] || fold(`${f.bloc} ${f.tema} ${f.tipus} ${f.num} ${f.any} ${f.conv}`);
      for (const w of S.terms) if (!h.includes(w)) return false;
    }
    return true;
  }
  function comptes(clau, camp) {
    const c = {};
    S.fitxes.forEach(f => { if (matches(f, clau)) c[f[camp]] = (c[f[camp]] || 0) + 1; });
    return c;
  }

  function targeta(f) {
    const card = el('article', 'fitxa'); card.dataset.id = f.id;
    const cap = el('div', 'fitxa-cap');
    cap.append(el('div', 'fitxa-tit', `${f.any} · ${f.conv} · Sèrie ${f.serie} · ${titol(f)}`));
    const meta = el('div', 'fitxa-meta');
    meta.append(el('span', 'tag bloc', f.bloc), el('span', 'tag', f.tema));
    if (f.punts) meta.append(el('span', 'tag', `${String(f.punts).replace('.', ',')} p`));
    cap.append(meta); card.append(cap);
    const w = el('div', 'imgwrap'); const im = new Image(); im.loading = 'lazy'; im.decoding = 'async'; im.src = f.img; im.alt = `${refCurta(f)}, ${titol(f)}`;
    if (f.w && f.h) { im.width = Math.round(f.w / 1.9); im.height = Math.round(f.h / 1.9); }
    w.append(im); card.append(w);
    const sol = el('div', 'sol'); sol.hidden = true; card.append(sol);
    const acc = el('div', 'accions');
    const tieSol = f.sol_img || f.sol_pages;
    if (tieSol) {
      const b = el('button', 'btn petit', 'Veure solució i criteris'); b.type = 'button';
      b.addEventListener('click', () => {
        if (sol.hidden && !sol.childElementCount) {
          if (f.sol_pages) { sol.append(el('div', 'etq', 'Pauta de correcció completa de la convocatòria (pàgines escanejades)')); f.sol_pages.forEach(p => { const i = new Image(); i.loading = 'lazy'; i.src = p; i.alt = 'Pauta de correcció'; sol.append(i); }); }
          else { sol.append(el('div', 'etq', 'Solució i criteris de correcció oficials')); const i = new Image(); i.loading = 'lazy'; i.src = f.sol_img; i.alt = 'Solució oficial'; sol.append(i); }
        }
        sol.hidden = !sol.hidden; b.textContent = sol.hidden ? 'Veure solució i criteris' : 'Amaga la solució'; b.classList.toggle('on', !sol.hidden);
      });
      acc.append(b);
    } else acc.append(el('span', 'nosol', 'Sense solució publicada'));
    const cp = el('button', 'btn petit', 'Copia imatge'); cp.type = 'button'; cp.addEventListener('click', () => copiaImatge(f)); acc.append(cp);
    const af = el('button', 'btn petit'); af.type = 'button'; af.dataset.af = f.id; pintaAf(af, f.id);
    af.addEventListener('click', () => { toggleFitxa(f.id); pintaAf(af, f.id); }); acc.append(af);
    card.append(acc);
    return card;
  }
  function pintaAf(b, id) { const dins = S.fitxa.includes(id); b.textContent = dins ? '✔ A la fitxa (treu-la)' : '✚ Afegeix a la fitxa'; b.classList.toggle('on', dins); }
  function toggleFitxa(id) {
    const i = S.fitxa.indexOf(id); i >= 0 ? S.fitxa.splice(i, 1) : S.fitxa.push(id);
    LS.set('bpf-fitxa', S.fitxa); $('#n-fitxa').textContent = S.fitxa.length;
  }
  async function copiaImatge(f) {
    try {
      const r = await fetch(f.img); const b = await r.blob();
      const png = await new Promise((ok, ko) => { const i = new Image(); i.onload = () => { const c = document.createElement('canvas'); c.width = i.naturalWidth; c.height = i.naturalHeight; c.getContext('2d').drawImage(i, 0, 0); c.toBlob(ok, 'image/png'); }; i.onerror = ko; i.src = URL.createObjectURL(b); });
      await navigator.clipboard.write([new ClipboardItem({ 'image/png': png })]); toast('Imatge copiada. Ja la pots enganxar.');
    } catch (e) { toast('No s’ha pogut copiar. Fes clic dret sobre la imatge i tria «Copia la imatge».'); }
  }

  // ---------- render
  function render() {
    S.terms = fold(S.q).split(/\s+/).filter(Boolean);
    const res = S.fitxes.filter(f => matches(f));
    $('#compte').textContent = `${res.length} ${res.length === 1 ? 'exercici' : 'exercicis'}`;
    mkXips($('#f-bloc'), S.blocs, S.bloc, comptes('bloc', 'bloc'));
    mkXips($('#f-conv'), ['Juny', 'Setembre'], S.conv, comptes('conv', 'conv'));
    mkXips($('#f-tipus'), S.tipusLlista, S.tipus, comptes('tipus', 'tipus'));
    const cont = $('#resultats'); cont.textContent = '';
    res.slice(0, S.shown).forEach(f => cont.append(targeta(f)));
    $('#buit').hidden = res.length > 0;
    $('#mostra-mes').hidden = res.length <= S.shown;
    $('#mostra-mes').textContent = `Mostra'n més (${Math.min(PAS, res.length - S.shown)} de ${res.length - S.shown} restants)`;
  }

  // ---------- fitxa imprimible
  function pintaFitxa() {
    const by = Object.fromEntries(S.fitxes.map(f => [f.id, f]));
    const ol = $('#p-llista'); ol.textContent = '';
    const amb = $('#amb-sol').checked;
    S.fitxa.map(id => by[id]).filter(Boolean).forEach(f => {
      const li = el('li'); li.append(el('div', 'ref', `${refCurta(f)} · ${titol(f)} · ${f.bloc}`));
      const i = new Image(); i.src = f.img; i.alt = titol(f); li.append(i);
      if (amb && (f.sol_img || f.sol_pages)) {
        const s = el('div', 'p-sol'); s.append(el('div', 'etq', 'Solució i criteris'));
        (f.sol_pages || [f.sol_img]).forEach(p => { const x = new Image(); x.src = p; s.append(x); }); li.append(s);
      }
      ol.append(li);
    });
    $('#p-buit').hidden = S.fitxa.length > 0;
    $('#p-titol').textContent = $('#c-titol').value || 'Fitxa de Física';
    $('#p-curs').textContent = $('#c-curs').value || '—';
    $('#p-data').textContent = $('#c-data').value || '—';
  }
  function vista(fitxa) { $('#cercador').hidden = fitxa; $('#fitxa-vista').hidden = !fitxa; $('#obre-fitxa').hidden = fitxa; if (fitxa) pintaFitxa(); else render(); window.scrollTo(0, 0); }

  // ---------- inici
  async function inici() {
    $('#n-fitxa').textContent = S.fitxa.length;
    const r = await fetch('data/index.json'); const d = await r.json(); S.fitxes = d.fitxes;
    const blocs = {}; const tip = {}; let amin = 9999, amax = 0;
    S.fitxes.forEach(f => { blocs[f.bloc] = (blocs[f.bloc] || 0) + 1; tip[f.tipus] = 1; amin = Math.min(amin, f.any); amax = Math.max(amax, f.any); });
    S.blocs = Object.keys(blocs).sort((a, b) => blocs[b] - blocs[a]);
    S.tipusLlista = ['Problema', 'Qüestió', 'Exercici'].filter(t => tip[t]);
    S.amin = amin; S.amax = amax;
    ['#any-min', '#any-max'].forEach((s, k) => { const sel = $(s); for (let y = amin; y <= amax; y++) sel.append(new Option(y, y)); sel.value = k ? amax : amin; sel.addEventListener('change', () => { S.amin = +$('#any-min').value; S.amax = +$('#any-max').value; S.shown = PAS; render(); }); });
    $('#estat').textContent = ''; render();
    // corpus de cerca (després del primer pintat)
    fetch('data/text.json').then(r => r.json()).then(t => {
      S.text = t; S.fitxes.forEach(f => { S.hay[f.id] = fold(`${t[f.id] || ''} ${f.bloc} ${f.tema} ${f.tipus} ${f.num} ${f.any} ${f.conv} serie ${f.serie}`); });
      $('#estat').textContent = ''; if (S.q) render();
    }).catch(() => { $('#estat').textContent = 'La cerca per text no està disponible.'; });
  }
  let tq; $('#q').addEventListener('input', e => { clearTimeout(tq); tq = setTimeout(() => { S.q = e.target.value; S.shown = PAS; render(); }, 120); });
  $('#f-sol').addEventListener('change', e => { S.sol = e.target.checked; S.shown = PAS; render(); });
  $('#neteja').addEventListener('click', () => { S.bloc.clear(); S.conv.clear(); S.tipus.clear(); S.q = ''; $('#q').value = ''; S.sol = false; $('#f-sol').checked = false; S.amin = +$('#any-min').options[0].value; S.amax = +$('#any-max').options[$('#any-max').options.length - 1].value; $('#any-min').value = S.amin; $('#any-max').value = S.amax; S.shown = PAS; render(); });
  $('#mostra-mes').addEventListener('click', () => { S.shown += PAS; render(); });
  $('#obre-fitxa').addEventListener('click', () => vista(true));
  $('#torna').addEventListener('click', () => vista(false));
  $('#buida').addEventListener('click', () => { S.fitxa = []; LS.set('bpf-fitxa', S.fitxa); $('#n-fitxa').textContent = 0; pintaFitxa(); });
  $('#imprimeix').addEventListener('click', () => { pintaFitxa(); setTimeout(() => window.print(), 150); });
  ['#amb-sol', '#c-curs', '#c-data', '#c-titol'].forEach(s => $(s).addEventListener('input', pintaFitxa));
  inici().catch(e => { $('#estat').textContent = 'Error en carregar les dades: ' + e.message; });
})();
