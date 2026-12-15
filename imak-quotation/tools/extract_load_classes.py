#!/usr/bin/env python3
"""Extract the service-factor material from the I-MAK catalogues.

1. Application load classes ("Redüktör Yükleme Karakteristikleri", table 1):
   one row per machine, in TR / EN / FR, each with its load class U, M or H.
2. Service factor chart (table 2): minimum service factor by driving machine,
   hours per day and load class.

Usage: extract_load_classes.py <out_dir> <pdf>:<family>[:a-b] ...
Writes load_classes.csv and service_factor_chart.csv. Values are copied as
printed; a row whose three language columns give different classes is kept
and flagged.
"""
import csv, hashlib, os, re, sys
import pdfplumber

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_options import decode, lines_of, chunks  # noqa: E402

CLS = {'U', 'M', 'H', 'S'}  # S is printed for some metal-working machines; it is not in the SF chart
# Cells whose text is not in the PDF text layer (bold words drawn as shapes): transcribed from the page image
FROM_IMAGE = {  # (missing language, English text of the row) -> text read from the rendered page
    ('Turkish', 'Agitators ( Liquids )'): 'Çalkalayıcılar (Hafif Akışkanlar)',
    ('Turkish', 'Turbin ( Light - Liquids )'): 'Türbin ( Hafif Akışkan )',
    ('Turkish', 'Roller tables ( Lights )'): 'Rulolu nakil ( Hafif )',
    ('French', 'Rotary piston blowers'): 'Souffleurs rotatifs',
    ('French', 'Blowers ( Axial and Radial )'): 'Souffleurs ( Axe et radial )',
}
HOURS = re.compile(r'^(\d+)\s*(?:[^\d\s.,][^\d\s]*|[.]{2,}[^\d\s]*)\s*(\d+)$')  # 0…3, printed with an ellipsis glyph
NUM = re.compile(r'^\d+(?:[.,]\d+)?$')
DRIVERS = [
    'Electric motor / turbine / hydraulic',
    'Piston machine 4-6 cylinders',
    'Piston machine 1-2 cylinders',
]


def parse_page(page):
    ws = [w for w in page.extract_words(extra_attrs=['upright']) if w['upright']]  # drop the rotated side label
    for w in ws:
        w['text'] = decode(w['text'].replace('(cid:2118)', ''))  # 2118 = combining dot above (İ written as I + dot)
    apps, sf = [], []
    section = None
    for y, ln in lines_of(ws):
        cs = chunks(ln)
        for c in cs:
            c['text'] = re.sub(r'\s+', ' ', c['text']).strip()
        texts = [c['text'] for c in cs]
        ci = [i for i, t in enumerate(texts) if t in CLS]
        if len(ci) == 3:
            # each language cell = the text chunks left of its class letter
            cells, start = [], 0
            for i in ci:
                cells.append(' '.join(texts[start:i]))
                start = i + 1
            if start == len(texts):
                classes = [texts[i] for i in ci]
                flags = []
                for k, lang in enumerate(('Turkish', 'English', 'French')):
                    if not cells[k]:
                        key = (lang, cells[1] or cells[0])
                        cells[k] = FROM_IMAGE.get(key, '')
                        flags.append(f'{lang} text transcribed from the page image' if cells[k]
                                     else f'{lang} text not readable')
                if len(set(classes)) > 1:
                    flags.append('classes differ between languages')
                apps.append([section or '', *cells, *classes, round(y), '; '.join(flags)])
                continue
        if len(cs) == 3 and not any(t in CLS for t in texts) and not any(NUM.match(t) for t in texts):
            section = ' / '.join(texts)
            continue
        hs = [i for i, t in enumerate(texts) if HOURS.match(t)]
        if len(hs) == 1 and len(texts) >= hs[0] + 4 and all(NUM.match(t) for t in texts[hs[0] + 1:hs[0] + 4]):
            a, b = HOURS.match(texts[hs[0]]).groups()
            sf.append([f'{a}-{b}', *[t.replace(',', '.') for t in texts[hs[0] + 1:hs[0] + 4]], round(y)])
    return apps, sf


def main():
    out = sys.argv[1]
    app_rows, sf_rows = [], []
    for arg in sys.argv[2:]:
        parts = arg.split(':')
        pdf, fam = parts[0], parts[1]
        sha = hashlib.sha256(open(pdf, 'rb').read()).hexdigest()[:16]
        with pdfplumber.open(pdf) as doc:
            a, b = (1, len(doc.pages))
            if len(parts) > 2:
                a, b = map(int, parts[2].split('-'))
            for pno in range(a, min(b, len(doc.pages)) + 1):
                apps, sf = parse_page(doc.pages[pno - 1])
                for r in apps:
                    if 'S' in r[4:7]:
                        r[8] = '; '.join(x for x in (r[8], 'class S is not in the service factor chart') if x)
                    app_rows.append([fam, os.path.basename(pdf), sha, pno] + r[:7] + [r[8]])
                if sf:
                    if len(sf) != 9:
                        print(f'{fam} p{pno}: {len(sf)} SF rows, expected 9', file=sys.stderr)
                        continue
                    for i, r in enumerate(sf):
                        sf_rows.append([fam, os.path.basename(pdf), sha, pno, DRIVERS[i // 3], r[0], r[1], r[2], r[3]])
        print(fam, sum(1 for r in app_rows if r[0] == fam), 'applications,',
              sum(1 for r in sf_rows if r[0] == fam) // 9, 'SF charts', file=sys.stderr)
    with open(os.path.join(out, 'load_classes.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['family', 'catalogue', 'sha256', 'page', 'section', 'machine_tr', 'machine_en', 'machine_fr',
                    'class_tr', 'class_en', 'class_fr', 'flags'])
        w.writerows(app_rows)
    with open(os.path.join(out, 'service_factor_chart.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['family', 'catalogue', 'sha256', 'page', 'driver', 'hours_per_day', 'sf_U', 'sf_M', 'sf_H'])
        w.writerows(sf_rows)


if __name__ == '__main__':
    main()
