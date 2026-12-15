#!/usr/bin/env python3
"""Extract the option and variation code tables ("Kod / Code | Opsiyon | Options | Options") from I-MAK catalogues.

Every table row becomes one CSV row with the catalogue, PDF page, the section it sits under (e.g. "Çıkış Mili /
Output shaft"), the code, and the Turkish / English / French texts exactly as printed.

Several catalogues set text in fonts without a unicode map, so pdfplumber returns "(cid:N)". In those fonts the glyph
order is the standard Macintosh one: N + 29 is the ASCII character for 3 <= N <= 97, and the accented letters are
listed in GLYPH below (checked against rendered pages). An unknown glyph becomes "?" and the row is flagged.

Usage: extract_options.py <out.csv> <catalogue.pdf>:<family>[:first-last] ...
"""
import csv
import hashlib
import re
import sys

import pdfplumber

GLYPH = {100: "Ç", 103: "Ö", 104: "Ü", 106: "à", 111: "ç", 112: "é", 113: "è", 114: "ê", 119: "ï", 121: "ó",
         124: "ö", 128: "ù", 129: "ü", 131: "°", 171: "”", 176: "œ", 179: "«", 180: "»", 182: "’", 213: "ı",
         241: "İ", 246: "Ğ", 247: "ğ", 248: "İ", 249: "Ş", 250: "ş"}
CODE = re.compile(r"^[A-ZÇĞİÖŞÜ0-9][A-ZÇĞİÖŞÜ0-9\-+./]{0,7}\*{0,2}$")


def decode(s):
    def one(m):
        n = int(m.group(1))
        if 3 <= n <= 97:
            return chr(n + 29)
        return GLYPH.get(n, "?")
    return re.sub(r"\(cid:(\d+)\)", one, s)


def lines_of(words, tol=2.0):
    out = []
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if out and abs(out[-1][0] - w["top"]) <= tol:
            out[-1][1].append(w)
        else:
            out.append([w["top"], [w]])
    return [(y, sorted(ws, key=lambda w: w["x0"])) for y, ws in out]


def chunks(ws, gap=9):
    out = []
    for w in ws:
        if out and w["x0"] - out[-1]["x1"] <= gap:
            # a split glyph (e.g. "Flan ş") sits closer than a real word space
            sep = "" if w["x0"] - out[-1]["x1"] < 1.2 and len(w["text"]) == 1 else " "
            out[-1]["text"] += sep + w["text"]
            out[-1]["x1"] = w["x1"]
        else:
            out.append({"text": w["text"], "x0": w["x0"], "x1": w["x1"]})
    return out


def parse_page(page):
    words = page.extract_words(extra_attrs=["size"], keep_blank_chars=False, use_text_flow=False)
    words = [dict(w, text=decode(w["text"])) for w in words if w.get("upright", True)]
    lines = lines_of(words)
    heads = []  # (y, code_x, column centres, right limit)
    for y, ws in lines:
        cs = chunks(ws, gap=6)
        for k, c in enumerate(cs):
            if re.match(r"^Kod ?/ ?Code$", c["text"].replace("  ", " ")) or c["text"] in ("Kod / Code", "Kod/Code"):
                cols = [((d["x0"] + d["x1"]) / 2) for d in cs[k + 1:k + 4]]
                if len(cols) == 3:
                    heads.append({"y": y, "x": c["x0"], "cols": cols})
    if not heads:
        return []
    # a table runs from its header down to the next header in the same x band
    for h in heads:
        same_band = [g for g in heads if g is not h and abs(g["x"] - h["x"]) < 60 and g["y"] > h["y"]]
        h["end"] = min([g["y"] for g in same_band] + [800])
        right = [g["x"] for g in heads if abs(g["y"] - h["y"]) < 3 and g["x"] > h["x"] + 60]
        h["right"] = min(right) - 5 if right else 600
        # section title: the line just above the header, inside the table's x band
        above = [(y, ws) for y, ws in lines if h["y"] - 30 < y < h["y"] - 2
                 and any(h["x"] - 20 <= w["x0"] < h["right"] for w in ws)]
        h["sec_y"] = above[-1][0] if above else h["y"]
        sec = []
        for y, ws in above[-1:]:
            sec = [c["text"] for c in chunks([w for w in ws if h["x"] - 20 <= w["x0"] < h["right"]], gap=12)]
        h["section"] = sec
    for h in heads:  # stop before the next table's section title
        nxt = [g["sec_y"] for g in heads if g is not h and abs(g["x"] - h["x"]) < 60 and g["y"] > h["y"]]
        h["end"] = min(nxt + [h["end"]])
    out = []
    for h in heads:
        bounds = [h["x"] - 5, (h["cols"][0] + h["cols"][1]) / 2, (h["cols"][1] + h["cols"][2]) / 2, h["right"]]
        tr_left = (h["cols"][0] + h["x"]) / 2
        last_y = h["y"]
        rows, texts = [], []  # codes, and (y, chunk) of every text line in the table
        for y, ws in lines:
            if not (h["y"] + 3 < y < h["end"] - 2):
                continue
            ws = [w for w in ws if h["x"] - 5 <= w["x0"] < h["right"]]
            if not ws:
                continue
            if y - last_y > 30:  # a gap ends the table
                break
            last_y = y
            first = ws[0]
            if first["text"].startswith("*"):  # footnote: the table is over
                break
            if first["x0"] < tr_left - 10 and CODE.match(first["text"]):
                rows.append({"code": first["text"], "tr": [], "en": [], "fr": [], "y": y,
                             "section": " / ".join(h["section"][:2])})
                ws = ws[1:]
            texts += [(y, c) for c in chunks(ws)]
        # a code may sit level with the first text line or centred on a wrapped text: give each text line to
        # the nearest code (on a tie, the one above)
        for y, c in texts:
            if not rows:
                break
            r = min(rows, key=lambda r: (abs(r["y"] - y), r["y"] > y))
            mid = c["x0"] + 3
            k = 0 if mid < bounds[1] else 1 if mid < bounds[2] else 2
            r[("tr", "en", "fr")[k]].append(c["text"])
        out += rows
    for r in out:
        for k in ("tr", "en", "fr"):
            r[k] = " ".join(r[k]).strip()
    return out


def main():
    out_path, specs = sys.argv[1], sys.argv[2:]
    fields = ["family", "catalogue", "sha256", "page", "section", "code", "tr", "en", "fr", "flags"]
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields)
        wr.writeheader()
        for spec in specs:
            parts = spec.split(":")
            path, fam = parts[0], parts[1]
            sha = hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]
            n = 0
            with pdfplumber.open(path) as pdf:
                a, b = (map(int, parts[2].split("-")) if len(parts) > 2 else (1, min(len(pdf.pages), 60)))
                for pno in range(a, b + 1):
                    for r in parse_page(pdf.pages[pno - 1]):
                        flags = []
                        if "?" in r["tr"] + r["en"] + r["fr"]:
                            flags.append("unmapped glyph")
                        if not (r["tr"] and r["en"]):
                            flags.append("missing text")
                        wr.writerow({"family": fam, "catalogue": path.split("/")[-1], "sha256": sha, "page": pno,
                                     "section": r["section"], "code": r["code"], "tr": r["tr"], "en": r["en"],
                                     "fr": r["fr"], "flags": "; ".join(flags)})
                        n += 1
                    pdf.pages[pno - 1].flush_cache()
            print(f"{fam}: {n} codes")


if __name__ == "__main__":
    main()
