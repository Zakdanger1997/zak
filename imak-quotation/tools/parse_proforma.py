#!/usr/bin/env python3
"""Read I-MAK proforma invoice PDFs (made from the Excel proforma file) into JSON.

Usage: parse_proforma.py <out_dir> <pdf> ...

For every PDF it writes <out_dir>/<name>.json with:
  header  - the "Key : value" fields at the top (company, address, P.I. No., date, ...)
  items   - item no, qty, ratio, description lines, unit price, total price (as printed)
  totals  - the printed total and the total in words
  footer  - the "Key: value" lines under the items (payment, delivery, incoterms, bank, ...)
  notes   - footer lines that are not "Key: value"
  checks  - arithmetic and consistency checks (qty x unit = line total, sum = total, empty lines)

Nothing is corrected; values are kept as printed. Proformas contain customer data:
run this only on files under the git-ignored private/ folder.
"""
import json, os, re, statistics, subprocess, sys
import pdfplumber

PRICE = r'[€$£]\s?-?[\d.,]+|-?[\d.,]+\s?(?:€|\$|TL|USD|EUR)'
HEADER_KEYS = ['Company Name', 'Address', 'Tel', 'E-mail', 'Contact', 'Date', 'P.I. No.', 'Sales Engineer']
ITEM_RE = re.compile(r'^\s{0,4}(\d{1,3})\s{2,}(\d+(?:[.,]\d+)?)\b(.*)$')


def money(s):
    """'€7.800,00' / '$1,500.00' / '7.800,00 €' -> (currency, float or None)."""
    cur = next((c for c in ('€', '$', '£', 'TL', 'USD', 'EUR') if c in s), '')
    num = re.sub(r'[^\d.,-]', '', s)
    if not num:
        return cur, None
    if re.search(r',\d{2}$', num):        # 7.800,00
        num = num.replace('.', '').replace(',', '.')
    elif re.search(r'\.\d{2}$', num):     # 1,500.00
        num = num.replace(',', '')
    else:
        num = num.replace('.', '').replace(',', '')
    try:
        return cur, float(num)
    except ValueError:
        return cur, None


def split_cols(line):
    return [c for c in re.split(r'\s{3,}', line.strip()) if c]


def parse(text):
    lines = text.splitlines()
    out = {'header': {}, 'items': [], 'totals': {}, 'footer': {}, 'notes': [], 'checks': []}
    # header: before the item table heading
    head_end = next((i for i, l in enumerate(lines) if re.search(r'Product Description|Description', l)), len(lines))
    for l in lines[:head_end]:
        for cell in split_cols(l):
            m = re.match(r'^([A-Za-z.\- ]+?)\s*:\s*(.*)$', cell)
            if m and any(m.group(1).strip().lower() == k.lower() for k in HEADER_KEYS):
                out['header'][m.group(1).strip()] = m.group(2).strip()
    # footer starts at the "Total" line
    foot_start = next((i for i in range(head_end, len(lines)) if re.match(r'^\s*Total\s*:', lines[i])
                       or re.search(r'\bTotal\b\s+' + '(' + PRICE + ')', lines[i])), len(lines))
    # items: read from the page geometry (see items_from_pdf); filled in by main()
    # footer
    for l in lines[foot_start:]:
        for cell in split_cols(l):
            m = re.match(r'^(Total)\s*:?\s*(.*)$', cell)
            if m and re.search(PRICE, cell) and 'words' not in out['totals']:
                out['totals'].setdefault('total', re.findall(PRICE, cell)[-1].strip())
                continue
            if cell.startswith('Total') and '"' in cell:
                out['totals']['words'] = cell.split(':', 1)[1].strip() if ':' in cell else cell
                continue
            if re.fullmatch(PRICE, cell.strip()):
                out['totals'].setdefault('total', cell.strip())
                continue
            m = re.match(r'^([A-Za-zÇĞİÖŞÜçğıöşü./ \-]{2,40}?)\s*:\s*(.+)$', cell)
            if m:
                out['footer'][m.group(1).strip()] = m.group(2).strip()
            elif cell.strip() not in ('Total',):
                out['notes'].append(cell.strip())
    check(out)
    return out


def items_from_pdf(pdf):
    """Item rows and their description blocks, using word positions.

    The item number, qty, ratio and prices sit on one row, vertically centred on
    the item's description block. Description lines are grouped into blocks by
    vertical gaps; each block goes to the item row it surrounds (or the nearest)."""
    items = []
    with pdfplumber.open(pdf) as doc:
        for page in doc.pages:
            ws = page.extract_words(keep_blank_chars=True, x_tolerance=1.5)
            head = {}
            for w in ws:
                first = w['text'].strip().split(' ')[0]
                if first in ('Item', 'Qty.', 'Ratio', 'Unit', 'Product') and first not in head:
                    head[first] = w
            if 'Item' not in head or 'Unit' not in head:
                continue
            top = head['Item']['bottom'] + 8
            tot = [w for w in ws if w['text'].strip().startswith('Total') and w['top'] > top]
            bottom = min(w['top'] for w in tot) - 2 if tot else page.height
            x_desc0 = head['Ratio']['x1'] + 4 if 'Ratio' in head else head['Qty.']['x1'] + 4
            x_desc1 = head['Unit']['x0'] - 15
            band = [w for w in ws if top < w['top'] < bottom]
            # rows: an integer under "Item"
            rows = [w for w in band if w['x1'] < head['Qty.']['x0'] + 2 and re.fullmatch(r'\d{1,3}', w['text'].strip())]
            for r in rows:
                same = [w for w in band if abs(w['top'] - r['top']) < 3]
                qty = [w['text'].strip() for w in same if head['Qty.']['x0'] - 6 < w['x0'] < head['Qty.']['x1'] + 6]
                rat = [w['text'].strip() for w in same if 'Ratio' in head and head['Ratio']['x0'] - 6 < w['x0'] < x_desc0]
                price = [w['text'].strip() for w in same if w['x0'] > x_desc1]
                items.append({'item': r['text'].strip(), 'qty': qty[0] if qty else '', 'ratio': rat[0] if rat else '',
                              'unit_price': price[0] if len(price) > 1 else '', 'total_price': price[-1] if price else '',
                              'description': [], '_y': r['top'], '_page': page.page_number})
            # description lines
            dws = sorted((w for w in band if x_desc0 <= w['x0'] < x_desc1), key=lambda w: (round(w['top']), w['x0']))
            lines = []
            for w in dws:
                if lines and abs(lines[-1]['top'] - w['top']) < 3:
                    lines[-1]['text'] += ' ' + w['text'].strip()
                else:
                    lines.append({'top': w['top'], 'text': w['text'].strip()})
            if not lines:
                continue
            gaps = [b['top'] - a['top'] for a, b in zip(lines, lines[1:])]
            lh = statistics.median(gaps) if gaps else 10
            blocks = [[lines[0]]]
            for a, b in zip(lines, lines[1:]):
                if b['top'] - a['top'] > 3.2 * lh:
                    blocks.append([])
                blocks[-1].append(b)
            prow = [it for it in items if it['_page'] == page.page_number]
            for bl in blocks:
                if not prow:
                    break
                y0, y1 = bl[0]['top'], bl[-1]['top']
                inside = [it for it in prow if y0 - lh <= it['_y'] <= y1 + lh]
                tgt = inside[0] if inside else min(prow, key=lambda it: min(abs(it['_y'] - y0), abs(it['_y'] - y1)))
                tgt['description'].extend(l['text'] for l in bl)
    for it in items:
        it.pop('_y'), it.pop('_page')
    return items


def check(out):
    total = 0.0
    curs = set()
    for it in out['items']:
        cu, up = money(it['unit_price'])
        ct, tp = money(it['total_price'])
        curs.update(c for c in (cu, ct) if c)
        try:
            q = float(it['qty'].replace(',', '.'))
        except ValueError:
            q = None
        if tp is not None:
            total += tp
        if up is not None and tp is not None and q is not None and abs(q * up - tp) > 0.01:
            out['checks'].append(f"item {it['item']}: {it['qty']} x {it['unit_price']} != {it['total_price']}")
        if (tp == 0 or tp is None) and not any(it['description']):
            out['checks'].append(f"item {it['item']}: empty line left in the proforma (qty {it['qty']}, price {it['total_price'] or 'none'})")
    if 'total' in out['totals']:
        c, t = money(out['totals']['total'])
        curs.add(c)
        if t is not None and abs(t - total) > 0.01:
            out['checks'].append(f"sum of lines {total:.2f} != printed total {out['totals']['total']}")
    curs.discard('')
    if len(curs) > 1:
        out['checks'].append('more than one currency: ' + ', '.join(sorted(curs)))
    if 'P.I. No.' not in out['header']:
        out['checks'].append('no P.I. No. found')


def main():
    outdir = sys.argv[1]
    os.makedirs(outdir, exist_ok=True)
    for pdf in sys.argv[2:]:
        text = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout
        res = parse(text)
        res['items'] = items_from_pdf(pdf)
        res['checks'] = []
        check(res)
        res['file'] = os.path.basename(pdf)
        res['pages'] = text.count('\f') or 1
        with open(os.path.join(outdir, os.path.splitext(os.path.basename(pdf))[0] + '.json'), 'w') as f:
            json.dump(res, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
