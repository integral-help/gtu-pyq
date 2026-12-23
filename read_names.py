#!/usr/bin/env python3
"""Read the subject name, semester and programme off one paper per subject.

Picks the newest paper of each (course, code) from archive.json, downloads it,
and reads page one. GTU papers are typed PDFs, so no OCR is involved.
Safe to re-run: finished subjects are skipped.

Writes archive-named.json
"""

import json
import os
import re
import time
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "archive.json")
OUT = os.path.join(HERE, "archive-named.json")

SESSION_ORDER = ["S2026", "W2025", "S2025", "W2024", "S2024", "W2023", "S2023", "W2022",
                 "S2022", "W2021", "S2021", "W2020", "S2020", "W2019", "S2019", "W2018",
                 "S2018", "W2017", "W2016"]

NAME = re.compile(r"Subject\s*Name\s*[:\-]\s*(.+)", re.I)
SEM = re.compile(r"SEMESTER\s*[-–:]?\s*([IVX]{1,4}|\d{1,2})", re.I)
ROMAN = {"I": "1", "II": "2", "III": "3", "IV": "4", "V": "5", "VI": "6",
         "VII": "7", "VIII": "8", "IX": "9", "X": "10"}


HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"),
    "Accept": "application/pdf,*/*",
    "Referer": "https://gtu.ac.in/student-corner/examination/question-paper-repository",
}


def fetch(blob_url, tries=3):
    for attempt in range(tries):
        try:
            req = urllib.request.Request(blob_url, headers=HEADERS)
            return urllib.request.urlopen(req, timeout=60).read()
        except Exception as e:                               # noqa: BLE001
            last = e
            time.sleep(4 * (attempt + 1))
    raise last


def read_one(p):
    try:
        blob = fetch(p["url"])
        time.sleep(0.15)
        doc = pymupdf.open(stream=blob, filetype="pdf")
        text = "\n".join(page.get_text() for page in doc[:2])
    except Exception as e:                                   # noqa: BLE001
        return {**p, "name": "", "semester": "", "programme": "", "error": str(e)[:100]}

    lines = [re.sub(r"\s+", " ", l).strip() for l in text.split("\n") if l.strip()]

    name = ""
    m = NAME.search(text)
    if m:
        name = m.group(1).strip(" :-")
    if not name:
        for i, l in enumerate(lines):
            if re.fullmatch(r"Subject\s*Name\s*[:\-]?", l, re.I) and i + 1 < len(lines):
                name = lines[i + 1]
                break

    sem = ""
    ms = SEM.search(text)
    if ms:
        v = ms.group(1).upper()
        sem = ROMAN.get(v, v if v.isdigit() else "")

    prog = ""
    for l in lines[:8]:
        if re.search(r"(BACHELOR|MASTER|DIPLOMA|B\.?Tech|M\.?Tech)", l, re.I):
            prog = l
            break

    return {**p, "name": re.sub(r"\s+", " ", name).strip(),
            "semester": sem, "programme": prog, "error": ""}


def main():
    papers = json.load(open(SRC, encoding="utf-8"))["papers"]
    rank = {s: i for i, s in enumerate(SESSION_ORDER)}

    newest = {}
    for p in papers:
        key = (p["course"], p["code"])
        if key not in newest or rank.get(p["session"], 99) < rank.get(newest[key]["session"], 99):
            newest[key] = p

    done = {}
    if os.path.exists(OUT):
        for r in json.load(open(OUT, encoding="utf-8"))["subjects"]:
            if not r.get("error"):
                done[(r["course"], r["code"])] = r

    todo = [p for k, p in newest.items() if k not in done]
    print(f"subjects {len(newest)}  done {len(done)}  to read {len(todo)}", flush=True)

    out = list(done.values())
    with ThreadPoolExecutor(max_workers=4) as ex:
        for i, r in enumerate(ex.map(read_one, todo), 1):
            out.append(r)
            if i % 100 == 0:
                print(f"  {i}/{len(todo)}", flush=True)
                json.dump({"subjects": out}, open(OUT, "w", encoding="utf-8"),
                          ensure_ascii=False)

    out.sort(key=lambda x: (x["course"], x["code"]))
    json.dump({"total": len(out), "subjects": out}, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False)
    named = sum(1 for x in out if x.get("name"))
    print(f"done. named {named}/{len(out)}", flush=True)


if __name__ == "__main__":
    main()
