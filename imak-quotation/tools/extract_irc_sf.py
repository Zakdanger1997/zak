#!/usr/bin/env python3
"""Extract the IRC crane service-factor table (IRC catalogue PDF p27, printed 23).

Table 1: service factor by load spectrum (L1-L4) and class of utilisation (T0-T9).
Table 2: ISO (FEM) mechanism group M1-M8 by service-factor band.
Values are copied as printed (decimal comma turned into a point).

Usage: extract_irc_sf.py <IRC pdf> <out_dir>
"""
import csv, hashlib, os, re, sys
import pdfplumber

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_options import decode  # noqa: E402

PAGE = 27
LOADS = ['L1 Light (Hafif)', 'L2 Moderate (Orta)', 'L3 Heavy (Ağır)', 'L4 Very heavy (Çok ağır)']


def main(pdf, out):
    sha = hashlib.sha256(open(pdf, 'rb').read()).hexdigest()[:16]
    cat = os.path.basename(pdf)
    page = pdfplumber.open(pdf).pages[PAGE - 1]
    ws = [w for w in page.extract_words(extra_attrs=['upright']) if w['upright']]
    for w in ws:
        w['text'] = decode(w['text'])
    hdr = {w['text']: (w['x0'] + w['x1']) / 2 for w in ws if re.fullmatch(r'T\d', w['text'])}
    if len(hdr) != 10:
        raise SystemExit('T0-T9 header not found: page layout changed')
    rows = {}
    for w in ws:
        if re.fullmatch(r'\d,\d', w['text']) and w['top'] < 400:
            col = min(hdr, key=lambda k: abs(hdr[k] - (w['x0'] + w['x1']) / 2))
            rows.setdefault(round(w['top']), {})[col] = w['text'].replace(',', '.')
    if len(rows) != 4:
        raise SystemExit(f'expected 4 load rows, got {len(rows)}')
    with open(os.path.join(out, 'irc_service_factor.csv'), 'w', newline='') as f:
        wr = csv.writer(f)
        wr.writerow(['catalogue', 'sha256', 'page', 'load_spectrum', 'utilisation_class', 'sf'])
        for load, y in zip(LOADS, sorted(rows)):
            for t in sorted(hdr):
                wr.writerow([cat, sha, PAGE, load, t, rows[y].get(t, '')])
    fem = [w['text'] for w in ws if 400 < w['top'] < 450]
    groups = [t for t in fem if re.fullmatch(r'M\d\(.+\)', t)]
    bands = [t for t in fem if '>' in t]
    if len(groups) != 8 or len(bands) != 8:
        raise SystemExit('FEM row not found: page layout changed')
    with open(os.path.join(out, 'irc_fem_groups.csv'), 'w', newline='') as f:
        wr = csv.writer(f)
        wr.writerow(['catalogue', 'sha256', 'page', 'iso_fem_group', 'sf_band_as_printed'])
        for g, b in zip(groups, bands):
            wr.writerow([cat, sha, PAGE, g, b])
    print('IRC: 40 SF cells, 8 FEM groups')


if __name__ == '__main__':
    main(*sys.argv[1:3])
