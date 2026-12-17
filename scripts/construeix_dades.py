"""Aparella enunciats i pautes, desa les imatges i escriu work/dades_brutes.json."""
import os, re, sys, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from segmenta import *

def key(it): return (it['lab'], it['opcio'] or '')

def main(codes=None):
    codes = codes or sorted({f[:-4] for f in os.listdir(PDF) if f.endswith('l.pdf')})
    out, avisos = [], []
    for code in codes:
        year, conv = code_info(code)
        docE, evE, itE, _, _ = segment(code, 'enunciats')
        docP, evP, itP, _, _ = segment(code, 'pautes')
        sE = []                                      # sèries de l'enunciat en ordre d'aparició
        for it in itE:
            if it['serie'] not in sE: sE.append(it['serie'])
        sP = []
        for it in itP:
            if it['serie'] not in sP: sP.append(it['serie'])
        # correspondència sèrie pauta -> sèrie enunciat
        if all(re.fullmatch(r'\d', str(x)) for x in sP):
            mp = {x: x for x in sP}
        else:                                        # sense capçalera de sèrie: per ordre
            mp = {x: (sE[i] if i < len(sE) else None) for i, x in enumerate(sP)}
        solP = {}
        for it in itP:
            solP[(mp.get(it['serie']), ) + key(it)] = it
        # pautes escanejades: totes les pàgines
        pages = []
        if not itP:
            for pn, page in enumerate(docP):
                fn = f"{code[:-1]}p_pag{pn + 1}.webp"
                pix = page.get_pixmap(dpi=125)
                im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
                t = trim(im, pad=10) or im
                t.save(os.path.join(CROPS, fn), 'WEBP', quality=78, method=4)
                pages.append('crops/' + fn)
            avisos.append(f'{code}: pauta sense text, {len(pages)} pàgines senceres')
        for it in itE:
            rec = dict(id=item_id('PAUF', year, conv, it), any=year, conv=conv, serie=it['serie'], opcio=it['opcio'], part=it['part'],
                       lab=it['lab'], title=it['title'], fitxer=code)
            im, txt = render_item(docE, evE, it)
            if im is None: avisos.append(f"{rec['id']}: enunciat buit"); continue
            fn = rec['id'] + '_e.webp'
            im.save(os.path.join(CROPS, fn), 'WEBP', quality=80, method=4)
            rec.update(img='crops/' + fn, w=im.width, h=im.height, text=txt)
            sp = solP.get((it['serie'],) + key(it)) or solP.get((it['serie'], it['lab'], ''))
            if sp is not None:
                sim, _ = render_item(docP, evP, sp)
                if sim is not None:
                    sfn = rec['id'] + '_s.webp'
                    sim.save(os.path.join(CROPS, sfn), 'WEBP', quality=80, method=4)
                    rec['sol_img'] = 'crops/' + sfn
            if 'sol_img' not in rec and pages:
                rec['sol_pages'] = pages
            if 'sol_img' not in rec and 'sol_pages' not in rec:
                avisos.append(f"{rec['id']}: sense solució")
            out.append(rec)
        print(code, len(itE), 'ítems,', sum(1 for r in out if r['fitxer'] == code and ('sol_img' in r or 'sol_pages' in r)), 'amb solució', flush=True)
    json.dump(out, open(os.path.join(WORK, 'dades_brutes.json'), 'w'), ensure_ascii=False)
    open(os.path.join(WORK, 'avisos.txt'), 'w').write('\n'.join(avisos))
    print('TOTAL', len(out), 'ítems;', len(avisos), 'avisos')

if __name__ == '__main__':
    main(sys.argv[1:] or None)
