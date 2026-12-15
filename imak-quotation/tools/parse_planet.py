#!/usr/bin/env python3
"""Extract the IPR / IPRK planetary gearbox rating tables into CSV.

One size per page (title "IPR 101" or "IPRK 101"). Rows grouped by stage label ("IPR 101 S3"):
  i | T2 [Nm] at n2 x h = 10 000 / 20 000 / 50 000 / 100 000 | n1max [1/min] | T2max [Nm] | Pt [kW] (thermal)

The bold labels use a font without a unicode map: "(cid:N)" stands for chr(N + 29), checked on rendered pages
("(cid:44)(cid:51)(cid:53)(cid:46)" = "IPRK").

Checks per row: T2 falls (or stays equal) as n2 x h rises, and T2 at 10 000 does not exceed T2max.

Usage: parse_planet.py <catalogue.pdf> <out.csv>
"""
import csv
import hashlib
import re
import sys

import pdfplumber

NUM = re.compile(r"^\d+(?:\.\d+)?$")
LIFE = ["t2_10000", "t2_20000", "t2_50000", "t2_100000"]


def decode(s):
    return re.sub(r"\(cid:(\d+)\)", lambda m: chr(int(m.group(1)) + 29), s)


def within(y, cs):
    for a, b in zip(cs, cs[1:]):
        if a - 1 <= y < b - 1:
            return a
    return None


def parse_page(page):
    words = page.extract_words(extra_attrs=["size"])
    for w in words:
        w["text"] = decode(w["text"])
    hdr = " ".join(w["text"] for w in words if w["top"] < 170)
    if "1max" not in hdr or "2max" not in hdr or "000" not in hdr:
        return []
    labels = [w for w in words if w["size"] > 11 and 170 < w["top"] < 800 and w["x0"] < 200]
    nums = [w for w in words if NUM.match(w["text"]) and 8.5 <= w["size"] <= 9.5 and 170 < w["top"] < 800
            and w["x0"] > 195]
    # block rules: lines or curves that start at the table's left edge and cross the number columns
    # (short curves inside the label column alone are drawing leftovers, not rules)
    hz = [e for e in page.edges if e["orientation"] == "h" and e.get("object_type") in ("line", "curve_edge")
          and 165 < e["top"] < 800 and 20 < e["x1"] - e["x0"] < 560]
    left = min((e["x0"] for e in hz), default=0)
    num_right = min((w["x0"] for w in nums), default=200) + 150  # well into the T2 columns
    cuts = sorted({165, 800, *(round(e["top"]) for e in hz if e["x0"] <= left + 2 and e["x1"] >= num_right)})
    lines = []
    for w in sorted(nums, key=lambda w: (w["top"], w["x0"])):
        if lines and abs(lines[-1][0] - w["top"]) <= 2:
            lines[-1][1].append(w)
        else:
            lines.append([w["top"], [w]])
    out = []
    for y, ws in lines:
        cells = [w["text"] for w in sorted(ws, key=lambda w: w["x0"])]
        blk = within(y, cuts)
        lab = sorted((w for w in labels if within(w["top"], cuts) == blk), key=lambda w: w["x0"])
        stage = re.sub(r"\s+", " ", " ".join(w["text"] for w in lab)).strip()
        if len(cells) != 8 or not re.match(r"^IPRK? \d+ S\d$", stage):
            out.append({"error": f"y={y:.0f}: {cells} label '{stage}'"})
            continue
        title = " ".join(w["text"] for w in sorted(words, key=lambda w: w["x0"]) if w["top"] < 60 and w["size"] > 20)
        rec = {"page_title": re.sub(r"\s+", " ", title).strip(), "stage_type": stage, "ratio": cells[0], "n1max_rpm": cells[5], "t2max_nm": cells[6],
               "pt_kw": cells[7]}
        rec.update(zip(LIFE, cells[1:5]))
        out.append(rec)
    return out


def check(r):
    flags = []
    t = [float(r[k]) for k in LIFE]
    if any(b > a for a, b in zip(t, t[1:])):
        flags.append("T2 rises with n2xh: " + "/".join(r[k] for k in LIFE))
    if t[0] > float(r["t2max_nm"]):
        flags.append(f"T2(10000) {r['t2_10000']} > T2max {r['t2max_nm']}")
    if not r["stage_type"].startswith(r["page_title"] + " "):
        flags.append(f"stage label '{r['stage_type']}' on page titled '{r['page_title']}'")
    if any(r[k].startswith("0") for k in LIFE):
        flags.append("leading zero in printed value")
    return flags


def main():
    pdf_path, out_path = sys.argv[1:3]
    sha = hashlib.sha256(open(pdf_path, "rb").read()).hexdigest()[:16]
    fields = ["family", "catalogue", "sha256", "page", "page_title", "stage_type", "ratio", *LIFE, "n1max_rpm", "t2max_nm",
              "pt_kw", "flags"]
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
                wr.writerow({"family": "IPR", "catalogue": pdf_path.split("/")[-1], "sha256": sha, "page": pno,
                             **r, "flags": "; ".join(fl)})
            page.flush_cache()
    print(f"IPR: {n} rows, {bad} unparsed, {flagged} flagged -> {out_path}")


if __name__ == "__main__":
    main()
