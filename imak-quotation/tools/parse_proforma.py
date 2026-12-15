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
import json, os, re, subprocess, sys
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
    if 'P.I. No.' not in out['header']:
        m = re.search(r'P\.I\. No\.\s*:\s*(\S+)', '\n'.join(lines[:head_end]))
        if m:
            out['header']['P.I. No.'] = m.group(1)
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
    the item's description block. Each description line goes to the item whose
    row lies between the same two row borders (Excel cell borders), or, when no
    borders are drawn, to the nearest item row."""
    items = []
    with pdfplumber.open(pdf) as doc:
        for page in doc.pages:
            ws = page.extract_words(keep_blank_chars=True, x_tolerance=1.5)
            head = {}
            for w in ws:
                first = w['text'].strip().split(' ')[0]
                first = 'Qty.' if first in ('Qty', 'Qty.') else first
                if first in ('Item', 'Qty.', 'Ratio', 'Unit', 'Product') and first not in head:
                    head[first] = w
            if not all(k in head for k in ('Item', 'Qty.', 'Unit')):
                continue
            top = head['Item']['bottom'] + 8
            hdr_line = [w for w in ws if abs(w['top'] - head['Unit']['top']) < 4 and w['x0'] > head['Unit']['x1']
                        and w['text'].strip().startswith('Total')]
            tot_x = hdr_line[0]['x0'] if hdr_line else None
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
                # prices may be split into several words ("€ 3", ",950.00"): join by column
                split_x = (head['Unit']['x1'] + tot_x) / 2 if tot_x else None
                pw = sorted((w for w in band if abs(w['top'] - r['top']) < 4 and w['x0'] > x_desc1), key=lambda w: w['x0'])
                unit = ''.join(w['text'] for w in pw if split_x and w['x0'] < split_x).replace(' ', '')
                total = ''.join(w['text'] for w in pw if not split_x or w['x0'] >= split_x).replace(' ', '')
                items.append({'item': r['text'].strip(), 'qty': qty[0] if qty else '', 'ratio': rat[0] if rat else '',
                              'unit_price': unit, 'total_price': total,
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
            # row borders drawn by Excel: long horizontal edges inside the table
            borders = sorted({round(e['top']) for e in page.edges
                              if e['orientation'] == 'h' and e['x1'] - e['x0'] > 200 and top - 10 < e['top'] < bottom + 10})
            prow = [it for it in items if it['_page'] == page.page_number]
            for ln in lines:
                if borders:
                    above = max([y for y in borders if y <= ln['top']], default=-1)
                    below = min([y for y in borders if y > ln['top']], default=10 ** 6)
                    same = [it for it in prow if above <= it['_y'] < below]
                    tgt = same[0] if same else None
                else:
                    tgt = None
                if tgt is None and prow:  # no borders: nearest row
                    tgt = min(prow, key=lambda it: abs(it['_y'] - ln['top']))
                if tgt is not None:
                    tgt['description'].append(ln['text'])
    for it in items:
        it.pop('_y'), it.pop('_page')
    return items


NUMW = {w: i for i, w in enumerate('zero one two three four five six seven eight nine ten eleven twelve thirteen '
                                     'fourteen fifteen sixteen seventeen eighteen nineteen'.split())}
NUMW.update({'twenty': 20, 'thirty': 30, 'forty': 40, 'fourty': 40, 'fifty': 50, 'sixty': 60, 'seventy': 70,
             'eighty': 80, 'ninety': 90})


def _int_words(t):
    total, cur = 0, 0
    for w in t:
        if w in NUMW:
            cur += NUMW[w]
        elif w == 'hundred':
            cur = (cur or 1) * 100
        elif w in ('thousand', 'million'):
            total += (cur or 1) * (1000 if w == 'thousand' else 10 ** 6)
            cur = 0
        else:
            return None
    return total + cur


def words_to_number(text):
    """English amount in words -> number ('Seven Thousand Eight Hundred' -> 7800).
    Returns None if unreadable and '' if there are no words at all.
    A part ending in 'cent(s)' is read as cents."""
    t = [w for w in re.sub(r'[^a-z ]', ' ', text.lower().replace('-', ' ')).split()
         if w not in ('total', 'eur', 'euro', 'euros', 'usd', 'dollar', 'dollars', 'us', 'only', 'rub')]
    if not t:
        return ''
    cents = 0
    if t[-1] in ('cent', 'cents'):
        body = t[:-1]
        # cents are one word ("eleven") or tens + unit ("eighty five")
        if len(body) >= 2 and NUMW.get(body[-2], 0) >= 20 and NUMW.get(body[-1], 99) < 10:
            cents, t = NUMW[body[-2]] + NUMW[body[-1]], body[:-2]
        elif body and body[-1] in NUMW:
            cents, t = NUMW[body[-1]], body[:-1]
        else:
            return None
    t = [w for w in t if w != 'and']
    n = _int_words(t)
    return None if n is None else n + cents / 100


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
        if tp and not any(it['description']):
            out['checks'].append(f"item {it['item']}: priced line without description (check the reader)")
        if (tp == 0 or tp is None) and not any(it['description']):
            out['checks'].append(f"item {it['item']}: empty line left in the proforma (qty {it['qty']}, price {it['total_price'] or 'none'})")
    if 'total' in out['totals']:
        c, t = money(out['totals']['total'])
        curs.add(c)
        if t is not None and abs(t - total) > 0.01:
            out['checks'].append(f"sum of lines {total:.2f} != printed total {out['totals']['total']}")
    if 'words' in out['totals'] and 'total' in out['totals']:
        wn = words_to_number(out['totals']['words'])
        _, t = money(out['totals']['total'])
        if wn == '':
            out['checks'].append('total in words is empty')
        elif wn is None:
            out['checks'].append(f"total in words not readable: {out['totals']['words']}")
        elif t is not None and abs(wn - t) > 0.01:
            out['checks'].append(f"total in words ({wn:g}) != total in figures ({out['totals']['total']})")
    for it in out['items']:
        r = next((re.search(r'[\d.,]+', l.split(':', 1)[1]) for l in it['description']
                  if re.match(r'^Ratio\s*\(i\)\s*:', l)), None)
        if r and it['ratio'] and r.group(0).replace(',', '.').rstrip('.') != it['ratio'].replace(',', '.'):
            out['checks'].append(f"item {it['item']}: ratio column {it['ratio']} != description Ratio(i) {r.group(0)}")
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
        try:
            res['items'] = items_from_pdf(pdf)
        except Exception as e:  # keep going; the file is reported as not read
            res['items'] = []
            res['error'] = f'items not read: {e}'
        res['checks'] = []
        check(res)
        if not res['items']:
            res['checks'].append('no item table found (different template?)')
        res['file'] = os.path.basename(pdf)
        res['pages'] = text.count('\f') or 1
        with open(os.path.join(outdir, os.path.splitext(os.path.basename(pdf))[0] + '.json'), 'w') as f:
            json.dump(res, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
