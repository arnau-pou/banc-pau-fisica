"""Retalla cada pregunta (problema/qüestió/exercici) dels PDF de PAU de Física (selecat.cat) en imatges WebP.

Ús:  python segmenta.py enunciats [codi_pdf ...]
     python segmenta.py pautes    [codi_pdf ...]
Escriu site/crops/*.webp i work/<tipus>.json amb les peces trobades.
"""
import os, re, sys, json
import pymupdf
from PIL import Image
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = os.path.join(ROOT, 'pdf')
CROPS = os.path.join(ROOT, 'site', 'crops')
WORK = os.path.join(ROOT, 'work')
DPI = 190
Z = DPI / 72
os.makedirs(CROPS, exist_ok=True); os.makedirs(WORK, exist_ok=True)

RE_ITEM = re.compile(r'^\s*(P\d{1,2}|Q\d{1,2}|Exercici\s*\d)\s*[\.\)\-–—:]*', re.I)
RE_OPC = re.compile(r'^\s*OPCI[ÓO]\s*([AB])\b', re.I)
RE_PART = re.compile(r'^\s*PART\s+(COMUNA|OPTATIVA)', re.I)
RE_SER = re.compile(r'^\s*S[ÈE]RIE\s*(\d)\s*$', re.I)
RE_STOP = re.compile(r'^\s*(Espai per a la correcci|Espai per a la revisi|Etiqueta de|Ubicaci[óo] del tribunal)', re.I)
RE_REF = re.compile(r'^(,|;|-\d|\s*(i|o|y)\s+[PQ]\d|\s*(i|o)\s+(Q|P)\d)', re.I)


def page_lines(page):
    """Línies horitzontals de text amb la seva caixa."""
    out = []
    for b in page.get_text('dict')['blocks']:
        if b.get('type') != 0: continue
        for l in b['lines']:
            if abs(l['dir'][0] - 1) > 0.05: continue            # descarta text girat
            t = ''.join(s['text'] for s in l['spans']).strip()
            if t: out.append((t, *l['bbox']))
    out.sort(key=lambda r: (round(r[2]), r[1]))
    return out


def events_of(doc, kind, year):
    """Llista d'esdeveniments ordenats (pàgina, y): sèrie, part, opció, ítem."""
    ev = []
    for pn, page in enumerate(doc):
        for (t, x0, y0, x1, y1) in page_lines(page):
            m = RE_SER.match(t)
            if m and y0 < 330 and x0 < 540:
                ev.append(dict(p=pn, y=y0, k='serie', v=m.group(1))); continue
            if RE_STOP.match(t):
                ev.append(dict(p=pn, y=y0, k='stop', v='')); continue
            m = RE_OPC.match(t)
            if m and x0 < 540:
                ev.append(dict(p=pn, y=y0, k='opcio', v=m.group(1).upper())); continue
            m = RE_PART.match(t)
            if m and x0 < 200:
                ev.append(dict(p=pn, y=y0, k='part', v=m.group(1).upper())); continue
            m2 = re.match(r'^\s*EXERCICI\s*(\d)\s*,\s*opci[óo]\s*(\d)', t, re.I)
            if m2 and x0 < 135:
                ev.append(dict(p=pn, y=y0, k='item', v='E' + m2.group(1), txt='', op='AB'[int(m2.group(2)) - 1])); continue
            m = RE_ITEM.match(t)
            if m and x0 < 135:
                lab = re.sub(r'\s+', '', m.group(1)).upper().replace('EXERCICI', 'E')
                rest = t[m.end():].strip()
                if RE_REF.match(t[len(m.group(1)):]): continue         # referència dins del text
                if lab[0] == 'Q' and year >= 2010: continue
                if lab[0] == 'E' and (pn == 0 and kind == 'enunciats'): continue   # taula de portada
                ev.append(dict(p=pn, y=y0, k='item', v=lab, txt=rest[:80]))
    ev.sort(key=lambda e: (e['p'], e['y']))
    return ev


def trim(img, pad=14):
    a = np.asarray(img.convert('L'))
    ink = a < 235
    if ink.sum() < 40: return None
    rows = np.where(ink.any(axis=1))[0]; cols = np.where(ink.any(axis=0))[0]
    if rows[-1] - rows[0] < 14: return None
    y0 = max(0, rows[0] - pad); y1 = min(a.shape[0], rows[-1] + pad)
    x0 = max(0, cols[0] - pad); x1 = min(a.shape[1], cols[-1] + pad)
    return img.crop((x0, y0, x1, y1))


def content_xmax(page):
    """x màxima del contingut real (text horitzontal, imatges i figures), sense el text girat del marge."""
    W = page.rect.width; xm = 0
    for (t, x0, y0, x1, y1) in page_lines(page):
        if x1 < W - 6: xm = max(xm, x1)
    try:
        for im in page.get_image_info():
            b = im['bbox']
            if b[2] < W - 6 and (b[2] - b[0]) < W * 0.95: xm = max(xm, b[2])
    except Exception: pass
    for d in page.get_drawings():
        r = d['rect']
        if r.width < W * 0.95 and r.x1 < W - 6 and r.height > 0.5: xm = max(xm, r.x1)
    return min(W - 8, max(xm, W * 0.6) + 8)


RE_HEAD = re.compile(r"^(F[íi]sica|S[èe]rie|Proves d.acc|P[àa]gina|\d{1,2}$|PAU\b|Districte|Convocat|Generalitat|Oficina|Consell|Curs|Criteri|Pautes|Organitzaci)", re.I)


def header_footer_limits(page):
    """y mínima (sota la capçalera) i y màxima (damunt del peu) del cos de la pàgina."""
    H = page.rect.height
    top, bot = 0, H
    for (t, x0, y0, x1, y1) in page_lines(page):
        if y1 < 72 and len(t) < 90 and RE_HEAD.match(t): top = max(top, y1 + 1)
        if y0 > H - 52 and len(t) < 60 and (re.fullmatch(r"[\d\s/-]+", t) or RE_HEAD.match(t)): bot = min(bot, y0 - 1)
        if y0 > H * 0.80 and re.search(r"Institut d.Estudis Catalans|ha tingut cura|Oficina d.Acc[ée]s", t): bot = min(bot, y0 - 42)
        if y0 > H * 0.70 and re.search(r"^P[àa]gina \d+ de \d+|Proves d.acc[ée]s a la Universitat \d{4}|Generalitat de Catalunya$|Consell Interuniversitari", t): bot = min(bot, y0 - 58)
    return top, bot


def render_segment(doc, start, end):
    """Imatge (PIL) del contingut entre dos esdeveniments, enganxant pàgines si cal."""
    parts, texts = [], []
    last = end['p'] if end else len(doc) - 1
    for pn in range(start['p'], last + 1):
        page = doc[pn]; W, H = page.rect.width, page.rect.height
        top, bot = header_footer_limits(page)
        y0 = max(top, start['y'] - 3) if pn == start['p'] else top
        y1 = bot
        if end and pn == end['p']: y1 = min(bot, end['y'] - 2)
        if y1 - y0 < 8: continue
        rect = pymupdf.Rect(26, y0, content_xmax(page), y1)
        pix = page.get_pixmap(clip=rect, dpi=DPI)
        im = trim(Image.frombytes('RGB', (pix.width, pix.height), pix.samples))
        if im is not None:
            parts.append(im); texts.append(page.get_text('text', clip=rect).strip())
    if not parts: return None, ''
    w = max(p.width for p in parts); h = sum(p.height for p in parts) + 10 * (len(parts) - 1)
    out = Image.new('RGB', (w, h), 'white'); y = 0
    for p in parts:
        out.paste(p, (0, y)); y += p.height + 10
    return out, '\n'.join(texts)


def code_info(code):
    m = re.match(r'pau_fisi(\d\d)([js])[lp]$', code)
    yy = int(m.group(1)); return (2000 + yy, 'JUN' if m.group(2) == 'j' else 'SET')


def segment(code, kind):
    suf = 'l' if kind == 'enunciats' else 'p'
    doc = pymupdf.open(os.path.join(PDF, f'{code[:-1]}{suf}.pdf'))
    year, conv = code_info(code)
    ev = events_of(doc, kind, year)
    era4 = year >= 2025 and kind == 'enunciats'
    items, serie, opcio, part, labs_seen, nser = [], None, None, None, [], 0
    cur_ex = None
    for i, e in enumerate(ev):
        k = e['k']
        if k == 'serie': serie, opcio, part, labs_seen, cur_ex = e['v'], None, None, [], None; continue
        if k == 'part': part = e['v']; opcio = None if e['v'] == 'COMUNA' else opcio; continue
        if k == 'opcio':
            if era4 and cur_ex is not None:
                items.append(dict(serie=serie, opcio=e['v'], part=None, lab=cur_ex['v'], ev=e, i=i, head=cur_ex, title=cur_ex.get('txt', '')))
            else:
                opcio = e['v']
            continue
        if k != 'item': continue
        lab = e['v']
        if kind == 'pautes' and serie is None and not labs_seen: serie = '?'
        if kind == 'pautes' and not e.get('op') and lab in ('P1', 'E1') and lab in labs_seen:        # P1 repetit: nova sèrie sense capçalera
            serie = '?%d' % (nser + 1); nser += 1; opcio = None; labs_seen = []
        labs_seen.append(lab)
        if e.get('op'):
            items.append(dict(serie=serie, opcio=e['op'], part=None, lab=lab, ev=e, i=i, head=None, title='')); continue
        if era4:
            cur_ex = e
            nxt = next((x for x in ev[i + 1:] if x['k'] in ('item', 'opcio', 'serie')), None)
            if nxt and nxt['k'] == 'opcio': continue          # l'exercici es parteix en les seves opcions
            items.append(dict(serie=serie, opcio=None, part=None, lab=lab, ev=e, i=i, head=None, title=e.get('txt', '')))
        else:
            items.append(dict(serie=serie, opcio=opcio, part=part, lab=lab, ev=e, i=i, head=None, title=e.get('txt', '')))
    if kind == 'pautes':          # pautes que no anuncien l'opció: el 2n joc d'etiquetes repetides és l'opció B
        by = {}
        for it in items:
            by.setdefault((it['serie'], it['lab']), []).append(it)
        for (ser, lab), lst in by.items():
            if len(lst) == 2 and all(x['opcio'] is None for x in lst) and lab not in ('P1', 'P2', 'Q1', 'Q2', 'E1') or \
               (len(lst) == 2 and all(x['opcio'] is None for x in lst) and lab in ('P2',) and year <= 2009):
                lst[0]['opcio'], lst[1]['opcio'] = 'A', 'B'
    return doc, ev, items, year, conv


def render_item(doc, ev, it):
    e = it['ev']; i = it['i']
    nxt = ev[i + 1] if i + 1 < len(ev) else None
    if nxt and nxt['k'] == 'serie' and nxt['y'] < 330:                    # la portada de la sèrie següent no forma part de l'ítem
        nxt = dict(p=nxt['p'], y=0, k='serie')
    imgs, txt = [], ''
    if it.get('head') is not None:                                        # capçalera de l'exercici (era 2025+)
        h = it['head']; hi = ev.index(h)
        im, t = render_segment(doc, h, ev[hi + 1] if hi + 1 < len(ev) else None)
        if im is not None: imgs.append(im); txt += t + '\n'
    im, t = render_segment(doc, e, nxt)
    if im is not None: imgs.append(im); txt += t
    if not imgs: return None, ''
    w = max(x.width for x in imgs); h = sum(x.height for x in imgs) + 8 * (len(imgs) - 1)
    out = Image.new('RGB', (w, h), 'white'); y = 0
    for x in imgs: out.paste(x, (0, y)); y += x.height + 8
    return out, txt


def item_id(prefix, year, conv, it):
    s = it['serie'] or '0'
    return f"{prefix}_{year}_{conv}_S{s}_{it['lab']}{it['opcio'] or ''}"


if __name__ == '__main__':
    kind = sys.argv[1]
    save = '--guarda' in sys.argv
    codes = [a for a in sys.argv[2:] if not a.startswith('--')] or sorted({f[:-4] for f in os.listdir(PDF) if f.endswith('l.pdf')})
    prefix = 'PAUF' if kind == 'enunciats' else 'SOL'
    res = {}
    for code in codes:
        doc, ev, items, year, conv = segment(code, kind)
        out = []
        for it in items:
            rec = dict(id=item_id('PAUF', year, conv, it), any=year, conv=conv, serie=it['serie'], opcio=it['opcio'], part=it['part'],
                       lab=it['lab'], p=it['ev']['p'], y=round(it['ev']['y']), title=it['title'])
            if save:
                im, txt = render_item(doc, ev, it)
                if im is not None:
                    suffix = 'e' if kind == 'enunciats' else 's'
                    sub = 'pau'
                    fn = f"{rec['id']}_{suffix}.webp"
                    im.save(os.path.join(CROPS, fn), 'WEBP', quality=80, method=4)
                    rec['img'] = 'crops/' + fn; rec['w'] = im.width; rec['h'] = im.height; rec['text'] = txt
                else:
                    rec['img'] = None
            out.append(rec)
        res[code] = out
        print(code, year, conv, len(doc), 'pàg', len(items), 'ítems:', ' '.join(f"{it['serie']}{it['opcio'] or ''}{it['lab']}" for it in items))
    json.dump(res, open(os.path.join(WORK, f'{kind}.json' if save else f'ancoratges_{kind}.json'), 'w'), ensure_ascii=False, indent=0)
