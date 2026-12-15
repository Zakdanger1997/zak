#!/usr/bin/env python3
"""Extract performance tables from I-MAK catalogue PDFs into CSV.

Two table kinds are recognised on each page:

* motor  - geared-motor tables. Left block label = motor power P1 [kW] (with hp below).
           Columns: n2 [rpm] | i | Sf | M2 [Nm] | Fr [N]
* gear   - gear-unit tables (Sf = 1, n1 = 1400 rpm). Left block label = torque class "160 Nm".
           Columns: P1 [kW] | n2 [rpm] | i | M2 [Nm] | Fr1 [N] | Fr2 [N]

Right of the numbers: type block (variant names + size/motor), dimension pages and weight.
Blocks are delimited by the horizontal rules drawn in the PDF. A block whose label is on the
previous page inherits that label.

Every row keeps catalogue file, SHA-256 prefix and PDF page, and gets physics checks:
  - n2 ~ n1 / i   (n1 from motor poles, or the n1 printed in a gear-table header)
  - implied efficiency M2*n2 / (9550*P1) in [0.4, 1.0]

Usage: parse_ratings.py <catalogue.pdf> <family> <out.csv> [first_page last_page]
       parse_ratings.py --recheck <ratings.csv>...
"""
import csv
import hashlib
import re
import sys

import pdfplumber

NUM = re.compile(r"^\d+(?:[.,]\d+)?$")
POLES_RPM = {"2": (2700, 2950), "4": (1340, 1480), "6": (840, 990), "8": (640, 740)}  # asynchronous speed band, sanity check only
TYPE_WORD = re.compile(r"^\d?(İ|I)?[A-Z]+[A-Z0-9]*$")


def num(s):
    return float(s.replace(",", "."))


CID = {"(cid:248)": "İ", "(cid:51)": "P"}  # glyphs without a unicode map, checked on rendered pages


def fix(s):
    for k, v in CID.items():
        s = s.replace(k, v)
    return s


def cuts(edges, x0max, x1min):
    ys = sorted(e["top"] for e in edges
                if e["orientation"] == "h" and e["x0"] <= x0max and e["x1"] >= x1min)
    out = []
    for y in ys:
        if not out or y - out[-1] > 3:
            out.append(y)
    return out


def within(y, cs):
    for a, b in zip(cs, cs[1:]):
        if a - 1 <= y < b - 1:
            return (a, b)
    return None


HEAD_NAMES = {"Input Speeds": "n1_col", "Power": "p1_kw", "Output Speeds": "n2_rpm", "Ratio": "ratio", "Total Ratio": "ratio", "Worm Ratio": "worm_ratio", "Efficiency": "eta_pct",
              "Service Factor": "sf", "Output Torque": "m2_nm", "Over Loads": "fr"}


def table_kind(words):
    """Return (kind, n1) for a rating-table page, or (None, None)."""
    hdr = " ".join(w["text"] for w in words if w["top"] < 190 and w["size"] < 11)
    if "Output" not in hdr or ("Service" not in hdr and "Torque" not in hdr):
        return None, None
    m = re.search(r"n1=(\d+)rpm", hdr.replace(" ", ""))
    n1 = int(m.group(1)) if m else None
    gear = n1 is not None or "Sf =1" in hdr or "S f =1" in hdr or "Sf=1" in hdr.replace(" ", "")
    return ("gear" if gear else "motor"), n1


def header_columns(page, words):
    """Column name and x-centre, read from the English header line (the one holding 'Ratio')."""
    sp = [w for w in words if w["text"] == "Speeds" and w["top"] < 170]
    if not sp:
        return []
    y = sp[0]["top"]
    line = [w for w in words if abs(w["top"] - y) < 2]
    if not any(w["text"] == "Ratio" for w in line):  # some catalogues print "Ratio" on its own line
        line += [w for w in words if w["text"] == "Ratio" and abs(w["top"] - y) < 25][:1]
    line.sort(key=lambda w: w["x0"])
    groups = []
    for w in line:
        joined = groups and groups[-1]["text"] + " " + w["text"]
        if groups and w["x0"] - groups[-1]["x1"] < 8 and any(k.startswith(joined) for k in HEAD_NAMES):
            groups[-1]["text"] += " " + w["text"]
            groups[-1]["x1"] = w["x1"]
        else:
            groups.append({"text": w["text"], "x0": w["x0"], "x1": w["x1"]})
    cols = []
    for g in groups:
        name = HEAD_NAMES.get(g["text"])
        if not name:
            continue
        if name == "fr":
            # symbol above the column: F_Q1 = input shaft, F_Qlo = output shaft
            sym = "".join(c["text"] for c in page.chars
                          if y - 40 < c["top"] < y - 15 and g["x0"] - 5 <= c["x0"] <= g["x1"] + 5 and c["size"] < 7)
            name = "fr_in_n" if "1" in sym else "fr_out_n"
        cols.append((name, (g["x0"] + g["x1"]) / 2))
    return cols


def split_type_block(words):
    """Split the type-cell words into variant names (left lines without digits) and the size/motor text."""
    lines = []
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if lines and abs(lines[-1][0] - w["top"]) <= 2:
            lines[-1][1].append(w)
        else:
            lines.append([w["top"], [w]])
    variants, rest = [], []
    for _, ws in lines:
        ws = sorted(ws, key=lambda w: w["x0"])
        k = 0
        while k < len(ws) and not any(c.isdigit() for c in ws[k]["text"]) and ws[k]["text"] not in ("/", "İR", "IR"):
            k += 1
        if k and TYPE_WORD.match(ws[0]["text"]):
            variants.append(" ".join(w["text"] for w in ws[:k]).replace(" -", "-"))
            rest += ws[k:]
        else:
            rest += ws
    size = re.sub(r"\s*/\s*", "/", " ".join(w["text"] for w in rest)).strip()
    return sorted(set(variants)), size


def parse_page(page, carry):
    words = page.extract_words(extra_attrs=["size"])
    for w in words:
        w["text"] = fix(w["text"])
    kind, hdr_n1 = table_kind(words)
    if not kind:
        return [], carry
    cols = header_columns(page, words)
    hdr_bottom = max([w["bottom"] for w in words if w["text"] in ("[N]", "[Nm]", "[kW]") and w["top"] < 200] or [140])
    body = [w for w in words if w["top"] > hdr_bottom and w["top"] < 800]
    tcol = [w for w in body if TYPE_WORD.match(w["text"]) and w["size"] < 9.5 and w["x0"] > 150]
    if not tcol or not cols:
        return [{"error": "no type column or header"}], carry
    tx = min(w["x0"] for w in tcol)
    nums = [w for w in body if NUM.match(w["text"]) and 8.5 <= w["size"] <= 10 and w["x0"] < tx - 5]
    labels = [w for w in body if w["size"] >= 11.5 and w["x0"] < tx]
    # block rules are the horizontal rules that start at the table's left edge (row rules start further right)
    # drawn rules only (thin rectangles and lines); the edges of filled cell backgrounds are not rules
    thin = [r for r in page.rects if r["height"] <= 4] + [l for l in page.lines if abs(l["top"] - l["bottom"]) <= 1]
    hz = [e for e in thin if 30 < e["x1"] - e["x0"] < 560 and hdr_bottom - 20 < e["top"] < 800]
    left = min((e["x0"] for e in hz), default=30)
    # a block rule runs unbroken from the table's left edge across the number columns (segments joined);
    # short rules inside the label column alone are cell decorations, not block ends
    num_right = max((w["x1"] for w in nums), default=tx) - 10
    spans = {}
    for e in sorted(hz, key=lambda e: e["x0"]):
        key = next((k for k in spans if abs(k - e["top"]) <= 1.5), e["top"])
        segs = spans.setdefault(key, [])
        if segs and e["x0"] <= segs[-1][1] + 3:
            segs[-1][1] = max(segs[-1][1], e["x1"])
        else:
            segs.append([e["x0"], e["x1"]])
    rules = [y for y, segs in spans.items() if any(a <= left + 10 and b >= num_right for a, b in segs)]
    pcuts = sorted({hdr_bottom - 1, 800, *cuts([{"orientation": "h", "top": y, "x0": 0, "x1": 1} for y in rules], 1, 0)})
    tcuts = cuts(page.edges, tx + 5, tx + 100)
    # dimension-page and weight columns: the two right-most clusters of numbers in the type area
    xs = sorted({round(w["x0"]) for w in body if NUM.match(w["text"]) and w["x0"] > tx + 20})
    clusters = []
    for x in xs:
        if clusters and x - clusters[-1][-1] <= 15:
            clusters[-1].append(x)
        else:
            clusters.append([x])
    dx = clusters[-2][0] if len(clusters) >= 2 else tx + 120
    right = [w for w in body if NUM.match(w["text"]) and w["x0"] >= dx - 3 and w["size"] < 11]
    tlab = [w for w in body if tx - 3 <= w["x0"] < dx - 3 and w["size"] < 11]
    # the left-most column holds no row values when it is a block label (motor power, or ratio in the A series)
    first = cols[0][0]
    if not any(NUM.match(w["text"]) and 8.5 <= w["size"] <= 10 and abs((w["x0"] + w["x1"]) / 2 - cols[0][1]) <= 30
               for w in body):
        data_cols = cols[1:]
    else:
        first, data_cols = None, cols
    # every number goes to the column whose header centre is nearest
    bycol = {name: [] for name, _ in data_cols}
    stray = []
    for w in nums:
        cx = (w["x0"] + w["x1"]) / 2
        name, hx = min(data_cols, key=lambda c: abs(c[1] - cx))
        if abs(hx - cx) <= 30:
            bycol[name].append(w)
        else:
            stray.append(w["text"])
    # rows are anchored on the output-torque column; a merged (vertically spanning) cell is shared by
    # every row inside the ruled segment of its column
    colcuts = {name: cuts([e for e in page.edges if e["x0"] <= hx - 5 and e["x1"] >= hx + 5], 1e9, 0)
               for name, hx in data_cols}
    out = []
    if stray:
        out.append({"error": f"{len(stray)} numbers under no header column, e.g. {stray[:5]}"})
    for a in sorted(bycol.get("m2_nm", []), key=lambda w: w["top"]):
        y = a["top"]
        rec = {"kind": kind, "n1_rpm": hdr_n1 or ""}
        missing = []
        for name, _ in data_cols:
            same = [w for w in bycol[name] if abs(w["top"] - y) <= 2]
            if not same:
                seg = within(y + 3, colcuts[name])
                same = [w for w in bycol[name] if seg and seg[0] - 1 <= w["top"] < seg[1]]
            if len(same) != 1:
                missing.append(name)
                continue
            rec[name] = same[0]["text"]
        if missing:
            out.append({"error": f"{kind} row y={y:.0f} M2={a['text']}: no single value for {missing}"})
            continue
        pb = within(y, pcuts)
        lab = sorted((w for w in labels if pb and pb[0] - 1 <= w["top"] < pb[1]), key=lambda w: (-w["size"], w["top"]))
        if lab:
            block = lab[0]["text"]
            carry = block
        else:
            block = carry or ""
        rec["block"] = block
        if first:
            rec[first] = block
        if kind == "gear":
            rec.setdefault("sf", "1")
        tb = within(y, tcuts)
        variants, size = split_type_block([w for w in tlab if tb and tb[0] - 1 <= w["top"] < tb[1]])
        rec["variants"] = "|".join(variants)
        rec["size_motor"] = size
        rec["dim_pages_and_kg"] = " ".join(w["text"] for w in sorted(right, key=lambda w: (round(w["top"]), w["x0"]))
                                           if tb and tb[0] - 1 <= w["top"] < tb[1])
        out.append(rec)
    return out, carry


def check(r):
    flags = []
    try:
        p1, n2, i, m2 = num(r["p1_kw"]), num(r["n2_rpm"]), num(r["ratio"]), num(r["m2_nm"])
    except ValueError:
        return ["unparsed number"]
    n1 = int(r["n1_rpm"]) if r["n1_rpm"] else None
    band = (n1, n1) if n1 else None
    if r.get("n1_col"):
        band = (num(r["n1_col"]),) * 2
    elif r["kind"] == "motor":
        m = re.search(r"(\d)[a-z]$", r["size_motor"].replace(" ", ""))
        band = POLES_RPM.get(m.group(1)) if m else None
    if band:
        tol = 0.06 if n2 >= 2 else 0.30  # n2 is rounded to 2 digits at very low speeds
        lo, hi = band[0] / i * (1 - tol), band[1] / i * (1 + tol)
        if not lo <= n2 <= hi:
            flags.append(f"n2 {n2:g} outside n1/i {band[0] / i:.3g}-{band[1] / i:.3g}")
    if p1 > 0:
        eta = m2 * n2 / (9550 * p1)

        def half(v):  # half of the last printed digit: the rounding interval of a catalogue value
            return 0.5 * 10 ** -len(r[v].replace(",", ".").partition(".")[2])
        eta_lo = (m2 - half("m2_nm")) * (n2 - half("n2_rpm")) / (9550 * (p1 + half("p1_kw")))
        eta_hi = (m2 + half("m2_nm")) * (n2 + half("n2_rpm")) / (9550 * max(p1 - half("p1_kw"), 1e-6))
        lo = 0.4 if n2 >= 2 else 0.2
        if r.get("eta_pct"):
            # worm tables print the efficiency: the implied one must agree with it
            lo = num(r["eta_pct"]) / 100 * 0.85
        if eta_lo > 1.02 or eta_hi < lo:
            flags.append(f"implied efficiency {eta:.2f}")
    return flags


def recheck(path):
    """Re-run the checks on an existing CSV without parsing the PDF again."""
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    for r in rows:
        r["flags"] = "; ".join(check(r))
    with open(path, "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)
    print(f"{path}: {sum(bool(r['flags']) for r in rows)} flagged of {len(rows)}")


def main():
    if sys.argv[1] == "--recheck":
        for p in sys.argv[2:]:
            recheck(p)
        return
    pdf_path, family, out_path = sys.argv[1:4]
    first, last = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (1, None)
    sha = hashlib.sha256(open(pdf_path, "rb").read()).hexdigest()[:16]
    fields = ["family", "catalogue", "sha256", "page", "kind", "n1_rpm", "n1_col", "block", "p1_kw", "n2_rpm", "ratio", "worm_ratio", "eta_pct",
              "sf", "m2_nm", "fr_in_n", "fr_out_n", "variants", "size_motor", "dim_pages_and_kg", "flags"]
    stats = {"rows": 0, "errors": 0, "flagged": 0, "pages": 0}
    carry = None
    with pdfplumber.open(pdf_path) as pdf, open(out_path, "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields, restval="")
        wr.writeheader()
        last = last or len(pdf.pages)
        for pno in range(first, last + 1):
            recs, carry = parse_page(pdf.pages[pno - 1], carry)
            stats["pages"] += bool(recs)
            for r in recs:
                if "error" in r:
                    stats["errors"] += 1
                    print(f"p{pno}: {r['error']}", file=sys.stderr)
                    continue
                fl = check(r)
                stats["flagged"] += bool(fl)
                stats["rows"] += 1
                wr.writerow({"family": family, "catalogue": pdf_path.split("/")[-1], "sha256": sha,
                             "page": pno, **r, "flags": "; ".join(fl)})
    print(f"{family}: {stats['rows']} rows from {stats['pages']} pages, {stats['errors']} unparsed rows, "
          f"{stats['flagged']} flagged -> {out_path}")


if __name__ == "__main__":
    main()
