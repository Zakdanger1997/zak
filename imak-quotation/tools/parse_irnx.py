#!/usr/bin/env python3
"""Extract the IRNX shaft-mounted gear-unit performance tables into CSV.

Page layout (one input speed per page, "n1=700rpm" in the header):
  pulley ratio (block label, e.g. "1:1,5") | n2 | i | Mmax | 9 maximum motor powers [kW]
  (light / moderate / heavy load x 8 / 16 / 24 h per day, each with its own fs) | type | dim page | kg

Pulley blocks are bounded by the rules that start at the table's left edge; type blocks by the rules that
cross the whole table. Each row is checked: n2 ~ n1 / (pulley ratio x i), and every power must stay within
what Mmax allows: P * fs / (Mmax * n2 / 9550) must lie in 0.9-1.2 (that is 1/efficiency).

Usage: parse_irnx.py <catalogue.pdf> <out.csv>
"""
import csv
import hashlib
import re
import sys

import pdfplumber

NUM = re.compile(r"^\d+(?:,\d+)?$")
PULLEY = re.compile(r"^1:(\d+(?:,\d+)?)$")
DUTY = [f"{load}_{h}h" for load in ("light", "moderate", "heavy") for h in (8, 16, 24)]


def num(s):
    return float(s.replace(",", "."))


def half(s):
    return 0.5 * 10 ** -len(s.partition(",")[2])


def within(y, cs):
    for a, b in zip(cs, cs[1:]):
        if a - 1 <= y < b - 1:
            return a
    return None


def parse_page(page):
    words = page.extract_words(extra_attrs=["size"])
    hdr = "".join(w["text"] for w in words if w["top"] < 175)
    m = re.search(r"n1=(\d+)rpm", hdr)
    if not m or "Hafif" not in " ".join(w["text"] for w in words if w["top"] < 175):
        return None, []
    n1 = int(m.group(1))
    fs = re.findall(r"\(fs=(\d,\d+)\)", hdr)
    thin = [r for r in page.rects if r["height"] <= 4] + list(page.lines)
    hz = [e for e in thin if 175 < e["top"] < 800 and e["x1"] - e["x0"] < 560]
    left = min(e["x0"] for e in hz)
    pcuts = sorted({175, 800, *(round(e["top"]) for e in hz if e["x0"] <= left + 2)})
    tcuts = sorted({175, 800, *(round(e["top"]) for e in hz if e["x0"] <= left + 2 and e["x1"] > 540)})
    body = [w for w in words if 175 < w["top"] < 800]
    pulleys = [w for w in body if PULLEY.match(w["text"])]
    types = [w for w in body if w["text"].startswith(("İRNX", "IRNX"))]
    nums = sorted((w for w in body if NUM.match(w["text"]) and w["x0"] < 475 and w["x0"] > 60),
                  key=lambda w: (round(w["top"]), w["x0"]))
    lines = []
    for w in nums:
        if lines and abs(lines[-1][0] - w["top"]) <= 2:
            lines[-1][1].append(w)
        else:
            lines.append([w["top"], [w]])
    hcols = sorted((w for w in words if w["text"] in ("8h", "16h", "24h") and w["top"] < 175), key=lambda w: w["x0"])
    hx = [(w["x0"] + w["x1"]) / 2 for w in hcols]
    out, errs = [], []
    for y, ws in lines:
        ws = sorted(ws, key=lambda w: w["x0"])
        cells = [w["text"] for w in ws]
        if len(cells) < 3 or len(hx) != 9:
            errs.append(f"row y={y:.0f}: {cells}")
            continue
        # powers sit under their duty column; a blank cell means the catalogue gives no power for that duty
        powers = [""] * 9
        for w in ws[3:]:
            k = min(range(9), key=lambda j: abs(hx[j] - (w["x0"] + w["x1"]) / 2))
            powers[k] = w["text"]
        pb, tb = within(y, pcuts), within(y, tcuts)
        pl = [w["text"] for w in pulleys if within(w["top"], pcuts) == pb]
        ty = [w for w in types if within(w["top"], tcuts) == tb]
        if len(pl) != 1 or len(ty) != 1:
            errs.append(f"row y={y:.0f}: pulley {pl} type {[t['text'] for t in ty]}")
            continue
        right = sorted((w for w in body if NUM.match(w["text"]) and w["x0"] > ty[0]["x1"]
                        and abs(w["top"] - ty[0]["top"]) <= 2), key=lambda w: w["x0"])
        rec = {"n1_rpm": n1, "pulley_ratio": pl[0], "n2_rpm": cells[0], "ratio": cells[1], "mmax_nm": cells[2],
               "type": ty[0]["text"].replace("İRNX", "İRNX "), "dim_page": right[0]["text"] if right else "",
               "kg": right[1]["text"] if len(right) > 1 else ""}
        rec.update(zip(DUTY, powers))
        rec["fs_by_duty"] = "|".join(fs[:9])
        out.append(rec)
    return n1, out + [{"error": e} for e in errs]


def check(r):
    flags = []
    k = num(PULLEY.match(r["pulley_ratio"]).group(1))
    n2, i, mmax = num(r["n2_rpm"]), num(r["ratio"]), num(r["mmax_nm"])
    expect = r["n1_rpm"] / (k * i)
    if not 0.91 <= n2 / expect <= 1.06:  # the printed i is the nominal ratio
        flags.append(f"n2 {n2:g} vs n1/(pulley*i) {expect:.3g}")
    for d, f in zip(DUTY, r["fs_by_duty"].split("|")):
        if not r[d]:
            continue
        # input power x fs over the output power at Mmax: 1/efficiency, about 1.0-1.13 across the catalogue
        q = num(r[d]) * num(f) / (mmax * n2 / 9550)
        if not 0.9 <= q <= 1.2:
            flags.append(f"{d} {r[d]} kW: P*fs/(Mmax*n2/9550) = {q:.2f}")
    return flags


def main():
    pdf_path, out_path = sys.argv[1:3]
    sha = hashlib.sha256(open(pdf_path, "rb").read()).hexdigest()[:16]
    fields = ["family", "catalogue", "sha256", "page", "n1_rpm", "pulley_ratio", "n2_rpm", "ratio", "mmax_nm",
              *DUTY, "fs_by_duty", "type", "dim_page", "kg", "flags"]
    n = bad = flagged = 0
    with pdfplumber.open(pdf_path) as pdf, open(out_path, "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields)
        wr.writeheader()
        for pno, page in enumerate(pdf.pages, 1):
            _, recs = parse_page(page)
            for r in recs:
                if "error" in r:
                    bad += 1
                    print(f"p{pno}: {r['error']}", file=sys.stderr)
                    continue
                fl = check(r)
                flagged += bool(fl)
                n += 1
                wr.writerow({"family": "IRNX", "catalogue": pdf_path.split("/")[-1], "sha256": sha, "page": pno,
                             **r, "flags": "; ".join(fl)})
    print(f"IRNX: {n} rows, {bad} unparsed, {flagged} flagged -> {out_path}")


if __name__ == "__main__":
    main()
