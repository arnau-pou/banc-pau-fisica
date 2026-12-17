# Banc de PAU de Física

Cercador estàtic d'exercicis oficials de Física de les **PAU de Catalunya (2000–2026)**, amb la solució/pauta oficial, filtres per bloc, convocatòria, any i tipus, còpia d'imatge i **fitxes imprimibles** (amb o sense solucions).

- 658 exercicis (448 problemes, 186 qüestions, 24 exercicis), 621 amb solució.
- Cada exercici és una imatge retallada del PDF oficial; la cerca de text usa el text extret dels PDF.
- 100 % estàtic: es publica amb GitHub Pages, sense servidor.

## Com es construeix
1. `pdf/` — PDF oficials baixats de selecat.cat (`pau_fisiAAjl.pdf` = enunciat, `…jp.pdf` = pauta; `j` juny, `s` setembre). No es pugen al repositori.
2. `scripts/segmenta.py` + `scripts/construeix_dades.py` — retallen cada pregunta i la seva solució (WebP) i aparellen enunciat i pauta.
3. `scripts/classifica.py` — assigna bloc i tema per paraules clau i escriu `data/index.json` i `data/text.json`. Les correccions manuals van a `scripts/correccions.csv`.
4. La pàgina (`index.html`, `app.js`, `style.css`) llegeix `data/` i `crops/`.

## Limitacions conegudes
- La classificació per blocs és automàtica i pot tenir errors (es corregeixen a `correccions.csv`).
- Les pautes de 2003–2007 són escanejades: es mostren senceres (totes les pàgines de la convocatòria).
- A les convocatòries de 2000, 2001 i 2002 només hi ha la pauta d'una de les dues sèries; les altres no tenen solució publicada.
- 2019 · juny · sèrie 4 · P5: sense solució aparellada.

## Fonts i ús
Enunciats i pautes: Generalitat de Catalunya · Consell Interuniversitari de Catalunya, a través de [selecat.cat](https://www.selecat.cat). Ús docent. Disseny inspirat en el [Mostrari de proves oficials](https://adriasantacreu.github.io/banc-proves-oficials/).
