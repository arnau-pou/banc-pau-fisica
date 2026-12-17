"""Classifica cada pregunta per bloc i tema (paraules clau sobre el text) i escriu site/data/index.json i text.json.

Els canvis manuals es posen a scripts/correccions.csv (id;bloc;tema) i tenen prioritat.
"""
import os, re, json, csv, unicodedata, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, 'work'); DATA = os.path.join(ROOT, 'site', 'data')
os.makedirs(DATA, exist_ok=True)

def fold(s):
    s = unicodedata.normalize('NFD', s.lower())
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn')

# (bloc, tema, [paraules clau]) — es compara sobre el text sense accents
TEMES = [
    ('Gravitació', 'Camp gravitatori i òrbites', ['gravitator', 'gravitacio', 'satel', 'orbita', 'planeta', 'kepler', 'velocitat d escapament', 'velocitat d\'escapament', 'massa de la terra', 'lluna', 'meteosat', 'estacio espacial', 'geostacionari', 'newton de la gravitacio', 'g0', 'sistema solar']),
    ('Camp elèctric', 'Camp i potencial elèctric', ['camp electric', 'potencial electric', 'carrega puntual', 'carregues puntuals', 'coulomb', 'electrostat', 'linies de camp electric', 'energia potencial electrica', 'dipol', 'condensador', 'carrega electrica', 'electro ', 'placa', 'electron es mou', 'camp electric uniforme', 'bombeta', 'resistencia', 'circuit', 'intensitat de corrent', ' ohm', 'kw', 'pila ', 'ampermetre', 'voltimetre']),
    ('Camp magnètic', 'Camp magnètic i força de Lorentz', ['camp magnetic', 'lorentz', 'ciclotro', 'espectrometre', 'solenoide', 'bobina', 'fil conductor', 'corrent rectilini', 'biot', 'ampere', 'iman', 'selector de velocitats', 'forca magnetica', 'particula carregada', 'tesla']),
    ('Inducció electromagnètica', 'Inducció i corrent altern', ['induccio', 'induit', 'induida', 'flux magnetic', 'forca electromotriu', 'fem induida', 'faraday', 'lenz', 'espira', 'transformador', 'alternador', 'corrent altern', 'autoinduccio']),
    ('Vibracions i ones', 'Moviment ondulatori i MHS', ['oscil', 'vibrator', 'harmonic', 'mhs', 'ona ', 'ones ', 'longitud d ona', 'longitud d\'ona', 'frequencia', 'periode', 'interferenc', 'difraccio', 'doppler', 'so ', 'sonora', 'sonor', 'decibel', 'intensitat sonora', 'estacionaria', 'corda', 'molla', 'pendol', 'amplitud', 'fase inicial', 'propagacio', 'tub ', 'ressonan']),
    ('Òptica', 'Òptica geomètrica i física', ['lent', 'mirall', 'refraccio', 'reflexio', 'index de refraccio', 'raig de llum', 'optica', 'dioptre', 'fibra optica', 'angle limit', 'llum', 'imatge', 'focal', 'prisma', 'polaritz', 'miop', 'ull ', 'microscopi', 'lupa', 'dispersio', 'reflexio total']),
    ('Física moderna', 'Física quàntica, relativitat i nuclear', ['fotoelectric', 'foto ', 'fotons', 'quantic', 'quantitzat', 'planck', 'de broglie', 'nucli', 'nuclear', 'radioactiv', 'desintegracio', 'fissio', 'fusio', 'relativitat', 'relativista', 'bohr', 'espectre', 'laser', 'energia de lligam', 'semidesintegracio', 'isotop', 'treball d extraccio', 'frequencia llindar', 'incertesa', 'heisenberg', 'efecte compton', 'antimateria', 'particula alfa', 'nivell d energia', 'transicio']),
    ('Mecànica', 'Mecànica: dinàmica, energia i cinemàtica', ['pla inclinat', 'fregament', 'friccio', 'xoc', 'quantitat de moviment', 'energia cinetica', 'energia mecanica', 'cinematic', 'trajectoria', 'lleis de newton', 'velocitat inicial', 'acceleracio', 'projectil', 'caiguda', 'cotxe', 'bloc', 'forca de rebuig', 'treball de la forca', 'moviment circular', 'tir parabolic']),
]
FORT = {'Camp magnètic': ['camp magnetic', 'lorentz', 'ciclotro', 'solenoide'],
        'Inducció electromagnètica': ['induccio', 'induit', 'forca electromotriu', 'flux magnetic', 'faraday', 'lenz', 'transformador'],
        'Camp elèctric': ['camp electric', 'potencial electric', 'carrega puntual', 'carregues puntuals', 'electrostat'],
        'Gravitació': ['gravitator', 'gravitacio', 'satel', 'orbita', 'kepler', 'velocitat d escapament'],
        'Òptica': ['lent ', 'mirall', 'refraccio', 'index de refraccio', 'fibra optica', 'dioptre', 'raig de llum'],
        'Física moderna': ['fotoelectric', 'de broglie', 'radioactiv', 'desintegracio', 'fissio', 'fusio', 'nuclear', 'relativitat', 'bohr', 'treball d extraccio', 'laser', 'semidesintegracio'],
        'Vibracions i ones': ['harmonic', 'longitud d ona', 'interferenc', 'doppler', 'intensitat sonora', 'decibel', 'ones estacionaries', 'oscil']}

def classifica(text, title):
    t = ' ' + fold(text + ' ' + title).replace('\n', ' ') + ' '
    sc = collections.Counter()
    for bloc, tema, kws in TEMES:
        for k in kws:
            kk = fold(k)
            n = t.count(kk)
            if n: sc[bloc] += n
    for bloc, kws in FORT.items():
        for k in kws:
            n = t.count(fold(k))
            if n: sc[bloc] += 3 * n
    tt = ' ' + fold(title) + ' '
    for bloc, tema, kws in TEMES:                      # el títol de l'exercici (2025+) pesa molt
        b = fold(bloc)
        if any(fold(w) in tt for w in b.split()[:1]): sc[bloc] += 6
    if 'camps gravitatoris' in tt: sc['Gravitació'] += 12
    if 'camps electromagnetics' in tt: sc['Camp elèctric'] += 4; sc['Camp magnètic'] += 4; sc['Inducció electromagnètica'] += 4
    if 'ones' in tt or 'vibracions' in tt: sc['Vibracions i ones'] += 12
    if 'optica' in tt: sc['Òptica'] += 12
    if 'fisica moderna' in tt or 'fisica del segle' in tt: sc['Física moderna'] += 12
    if not sc: return 'Mecànica', 'Mecànica: dinàmica, energia i cinemàtica'
    bloc = sc.most_common(1)[0][0]
    tema = next(te for b, te, _ in TEMES if b == bloc)
    return bloc, tema

def punts_de(it):
    y = it['any']; lab = it['lab']
    if y <= 2009: return 3 if lab.startswith('P') else 1
    if y <= 2020: return 2
    return 2.5

def main():
    raw = json.load(open(os.path.join(WORK, 'dades_brutes.json')))
    corr = {}
    cf = os.path.join(ROOT, 'scripts', 'correccions.csv')
    if os.path.exists(cf):
        for r in csv.reader(open(cf, encoding='utf-8'), delimiter=';'):
            if len(r) >= 3 and not r[0].startswith('#'): corr[r[0]] = (r[1], r[2])
    fitxes, texts = [], {}
    for it in raw:
        bloc, tema = classifica(it.get('text', ''), it.get('title', ''))
        if it['id'] in corr: bloc, tema = corr[it['id']]
        tipus = {'P': 'Problema', 'Q': 'Qüestió', 'E': 'Exercici'}[it['lab'][0]]
        f = dict(id=it['id'], any=it['any'], conv='Juny' if it['conv'] == 'JUN' else 'Setembre', serie=it['serie'],
                 num=it['lab'], tipus=tipus, opcio=it['opcio'] or None, part=it['part'], punts=punts_de(it), bloc=bloc, tema=tema,
                 img=it['img'], w=it['w'], h=it['h'], sol_img=it.get('sol_img'), sol_pages=it.get('sol_pages'))
        fitxes.append(f); texts[it['id']] = re.sub(r'\s+', ' ', it.get('text', ''))[:3500]
    fitxes.sort(key=lambda f: (-f['any'], 0 if f['conv'] == 'Setembre' else 1, int(f['serie'] or 0), f['num'], f['opcio'] or ''))
    json.dump({'fitxes': fitxes}, open(os.path.join(DATA, 'index.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(texts, open(os.path.join(DATA, 'text.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    c = collections.Counter(f['bloc'] for f in fitxes)
    print(len(fitxes), 'fitxes'); [print(f'  {k:28} {v}') for k, v in c.most_common()]
    print('amb solució:', sum(1 for f in fitxes if f['sol_img'] or f['sol_pages']))

if __name__ == '__main__':
    main()
