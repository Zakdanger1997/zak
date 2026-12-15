#!/usr/bin/env python3
"""Extract the IRC hoisting (crane) selection tables into CSV.

Each page is one load (e.g. "0,75 Ton") and one reeving ("1/1 Donam / Falls"). Rows:
  drum diameter D_T (block label "Ø150") | lifting speed Vh [m/min] | crane class ISO (FEM) |
  P1 [kW] | n2 [rpm] | i | M2 [Nm] | type | dimension pages (merged per drum block) | kg

Checks per row:
  - Vh ~ pi * D * n2 / falls        (falls = first number of "2/1")
  - n2 ~ n1 / i                     (n1 from the motor's pole count, asynchronous speed band)
  - M2 * n2 / (9550 * P1) <= 1.02   (implied efficiency, allowing for rounding)

Usage: parse_irc.py <catalogue.pdf> <out.csv>
"""
import csv
import hashlib
import math
import re
import sys

import pdfplumber

POLES_RPM = {"2": (2700, 2950), "4": (1340, 1480), "6": (840, 990), "8": (640, 740)}
ROW = re.compile(r"^(?P<vh>[\d,]+) (?P<cls>M\d) \((?P<fem>\w+)\) (?P<p1>[\d,]+) (?P<n2>[\d,]+) (?P<i>[\d,]+) "
                 r"(?P<m2>[\d,]+) (?P<type>[İI]RC.*?) (?P<kg>\d+(?:,\d+)?)$")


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
    words = page.extract_words(extra_attrs=["size", "upright"])
    top = [w for w in words if w["top"] < 60 and w["size"] >= 12]
    txt = " ".join(w["text"] for w in top)
    m_load = re.search(r"([\d,]+) Ton", txt)
    m_falls = re.search(r"(\d+)/(\d+)", txt)
    if not (m_load and m_falls and any(w["text"] == "Donam" for w in top)):
        return []
    body = [w for w in words if 140 < w["top"] < 800 and 7 <= w["size"] <= 9 and w["x0"] < 565 and w["upright"]]
    drums = [w for w in words if w["text"].startswith("Ø") and w["size"] > 10 and w["top"] > 140]
    thin = [r for r in page.rects if r["height"] <= 4] + list(page.lines)
    hz = [e for e in thin if 140 < e["top"] < 800 and e["x1"] - e["x0"] < 560]
    left = min((e["x0"] for e in hz), default=0)
    cuts = sorted({140, 800, *(round(e["top"]) for e in hz if e["x0"] <= left + 2)})
    tx = min((w["x0"] for w in body if w["text"] in ("IRCM", "İRCM", "IRC", "İRC")), default=420)
    kgx = max((w["x0"] for w in body), default=540) - 10
    dims = [w for w in body if tx + 70 < w["x0"] < kgx and w["text"].isdigit()]
    lines = []
    for w in sorted((w for w in body if not (tx + 70 < w["x0"] < kgx)), key=lambda w: (w["top"], w["x0"])):
        if lines and abs(lines[-1][0] - w["top"]) <= 2:
            lines[-1][1].append(w)
        else:
            lines.append([w["top"], [w]])
    out = []
    for y, ws in lines:
        text = " ".join(w["text"] for w in sorted(ws, key=lambda w: w["x0"]))
        m = ROW.match(text)
        if not m:
            if any(c.isdigit() for c in text):
                out.append({"error": f"y={y:.0f}: {text}"})
            continue
        blk = within(y, cuts)
        dr = [w["text"] for w in drums if within(w["top"], cuts) == blk]
        dp = " ".join(w["text"] for w in sorted(dims, key=lambda w: w["top"]) if within(w["top"], cuts) == blk)
        if len(dr) != 1:
            out.append({"error": f"y={y:.0f}: drum label {dr}"})
            continue
        rec = {"load_t": m_load.group(1), "falls": f"{m_falls.group(1)}/{m_falls.group(2)}",
               "drum_mm": dr[0].lstrip("Ø"), "vh_m_min": m["vh"], "crane_class": m["cls"], "fem": m["fem"],
               "p1_kw": m["p1"], "n2_rpm": m["n2"], "ratio": m["i"], "m2_nm": m["m2"],
               "type": re.sub(r"\s*/\s*", " / ", m["type"]), "dim_pages": dp, "kg": m["kg"]}
        out.append(rec)
    return out


def check(r):
    flags = []
    d, n2, i, p1, m2, vh = (num(r[k]) for k in ("drum_mm", "n2_rpm", "ratio", "p1_kw", "m2_nm", "vh_m_min"))
    falls = int(r["falls"].split("/")[0])
    v = math.pi * d / 1000 * n2 / falls
    if abs(v - vh) / vh > 0.06 + half(r["n2_rpm"]) / n2 + half(r["vh_m_min"]) / vh:
        flags.append(f"Vh {vh:g} vs pi*D*n2/falls {v:.3g}")
    m = re.search(r"(\d)[a-z]$", r["type"].replace(" ", ""))
    band = POLES_RPM.get(m.group(1)) if m else None
    if band and not band[0] / i * 0.94 <= n2 <= band[1] / i * 1.06:
        flags.append(f"n2 {n2:g} outside n1/i {band[0] / i:.3g}-{band[1] / i:.3g}")
    eta_lo = (m2 - 0.5) * (n2 - half(r["n2_rpm"])) / (9550 * (p1 + half(r["p1_kw"])))
    if eta_lo > 1.02:
        flags.append(f"implied efficiency {m2 * n2 / (9550 * p1):.2f}")
    return flags


def main():
    pdf_path, out_path = sys.argv[1:3]
    sha = hashlib.sha256(open(pdf_path, "rb").read()).hexdigest()[:16]
    fields = ["family", "catalogue", "sha256", "page", "load_t", "falls", "drum_mm", "vh_m_min", "crane_class", "fem",
              "p1_kw", "n2_rpm", "ratio", "m2_nm", "type", "dim_pages", "kg", "flags"]
    n = bad = flagged = 0
    with pdfplumber.open(pdf_path) as pdf, open(out_path, "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields)
        wr.writeheader()
        for pno, page in enumerate(pdf.pages, 1):
            for r in parse_page(page):
                if "error" in r:
                    bad += 1
                    print(f"p{pno}: {r['error']}", file=sys.stderr)
                    continue
                fl = check(r)
                flagged += bool(fl)
                n += 1
                wr.writerow({"family": "IRC", "catalogue": pdf_path.split("/")[-1], "sha256": sha, "page": pno,
                             **r, "flags": "; ".join(fl)})
            page.flush_cache()
    print(f"IRC: {n} rows, {bad} unparsed, {flagged} flagged -> {out_path}")


if __name__ == "__main__":
    main()
