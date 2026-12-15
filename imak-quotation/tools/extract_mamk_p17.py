#!/usr/bin/env python3
"""Extract the two tables on MA-MK catalogue PDF page 17 (printed page 13).

1. Input orientation (G00-G10) x output option compatibility matrix.
   The cells are coloured boxes with no text, so the page is rendered at
   110 dpi and the colour at each cell centre is read: green = listed as
   connectable ("Giriş Yönlerine Göre Bağlanabilir Çıkış Opsiyonları"),
   light grey = not listed. Any other colour stops the script.
2. Thermal power tables (kW) for four cooling methods, read from
   `pdftotext -layout`.

Usage: extract_mamk_p17.py <MA-MK pdf> <out_dir>
Writes mamk_input_output_matrix.csv and mamk_thermal_power.csv.
The cell positions are fixed for MA-MK-Katalog-web-2026.pdf; the script
checks the page layout first and stops if it does not match.
"""
import csv, hashlib, os, re, subprocess, sys, tempfile
from PIL import Image

PAGE = 17
COLS = ['Hollow shaft', 'SL', 'SR', 'SD', 'FL', 'FR', 'FD', 'FL-SL', 'FR-SR', 'FD-SD']
XS = [222, 287, 354, 420, 487, 553, 620, 686, 752, 819]
Y0, DY = 248, 30
COOLING = [  # (Turkish, English as printed) in page order: top-left, top-right, bottom-left, bottom-right
    ('Soğutmasız redüktör', 'Gearbox without cooling'),
    ('Fanlı radyatör soğutma', 'Hydraulic oil cooling'),
    ('Serpantin soğutma', 'Serpentines cooling'),
    ('Lehimli-borulu eşanjör soğutma', 'Brazed-tube heat exchanger'),
]
TYPES = ['MA__2', 'MA__3', 'MA__4', 'MK__3', 'MK__4']


def classify(rgb):
    r, g, b = rgb
    if g > 150 and r < 190 and b < 120:
        return 'yes'
    if r > 200 and g > 200 and b > 200:
        return 'no'
    raise SystemExit(f'unexpected cell colour {rgb}: page layout changed, check by hand')


def main(pdf, out):
    sha = hashlib.sha256(open(pdf, 'rb').read()).hexdigest()[:16]
    cat = os.path.basename(pdf)
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(['pdftoppm', '-f', str(PAGE), '-l', str(PAGE), '-r', '110', '-png', pdf, f'{td}/p'], check=True)
        im = Image.open(os.path.join(td, os.listdir(td)[0])).convert('RGB')
    # layout check: the row label column (G00..G10) is the blue header colour
    for k in range(11):
        r, g, b = im.getpixel((135, Y0 + DY * k))
        if not (b > 150 and r < 120):
            raise SystemExit('row labels not where expected: page layout changed')
    with open(os.path.join(out, 'mamk_input_output_matrix.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['catalogue', 'sha256', 'page', 'input_orientation', 'output_option', 'listed_connectable'])
        for k in range(11):
            for c, x in zip(COLS, XS):
                w.writerow([cat, sha, PAGE, f'G{k:02d}', c, classify(im.getpixel((x, Y0 + DY * k)))])

    txt = subprocess.run(['pdftotext', '-f', str(PAGE), '-l', str(PAGE), '-layout', pdf, '-'],
                         capture_output=True, text=True, check=True).stdout
    rows = []
    blocks = 0
    for line in txt.splitlines():
        if re.search(r'MA__2\s+MA__3', line):
            blocks += 1
            continue
        m = re.findall(r'(\d{2,3})_\s+((?:(?:\d+|-)\s+){4}(?:\d+|-))', line)
        if not m:
            continue
        if len(m) != 2:
            raise SystemExit(f'expected two tables side by side: {line!r}')
        for side, (size, vals) in enumerate(m):
            tr, en = COOLING[(blocks - 1) * 2 + side]
            for t, v in zip(TYPES, vals.split()):
                rows.append([cat, sha, PAGE, tr, en, size + '_', t, '' if v == '-' else v])
    if len(rows) != 4 * 9 * 5:
        raise SystemExit(f'expected 180 thermal values, got {len(rows)}')
    with open(os.path.join(out, 'mamk_thermal_power.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['catalogue', 'sha256', 'page', 'cooling_tr', 'cooling_en_as_printed', 'size', 'type_stages', 'thermal_kw'])
        w.writerows(rows)
    print('matrix 110 cells, thermal', len(rows), 'values')


if __name__ == '__main__':
    main(*sys.argv[1:3])
