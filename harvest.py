#!/usr/bin/env python3
"""Download the whole GTU question-paper archive index (19 sessions, back to 2016).

Polite: one request at a time, short pauses, and backs off when the server says 403.
Writes archive.json  {papers:[{session,course,code,file_name,url}]}
"""

import json
import os
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "archive.json")
BASE = "https://gtu.ac.in/api/v1/question-papers/archive/search/"
FILE = "https://gtu.ac.in/api/v1/question-papers/archive/file/"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122 Safari/537.36",
      "Accept": "application/json"}
PAGE_SIZE = 100


def fetch(page, tries=6):
    url = f"{BASE}?page={page}&page_size={PAGE_SIZE}"
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)["data"]
        except urllib.error.HTTPError as e:
            if e.code in (403, 429, 500, 502, 503):
                wait = 15 * (attempt + 1)
                print(f"  page {page}: HTTP {e.code}, waiting {wait}s", flush=True)
                time.sleep(wait)
                continue
            raise
        except Exception as e:                                  # noqa: BLE001
            print(f"  page {page}: {e}, retrying", flush=True)
            time.sleep(10)
    return None


def main():
    first = fetch(1)
    if not first:
        raise SystemExit("could not read page 1")
    total_pages = first["data"]["total_pages"] if "data" in first else first["total_pages"]
    total = first.get("total") or first["data"]["total"]
    print(f"total papers {total} across {total_pages} pages", flush=True)

    papers = []
    seen = set()

    def add(batch):
        for p in batch:
            key = (p["session"], p["course"], p["subject_code"])
            if key in seen:
                continue
            seen.add(key)
            papers.append({
                "session": p["session"],
                "course": p["course"],
                "code": p["subject_code"],
                "file_name": p["file_name"],
                "url": FILE + f"{p['session']}/{p['course']}/{p['file_name']}",
            })

    add(first["papers"])

    for page in range(2, total_pages + 1):
        data = fetch(page)
        if not data:
            print(f"  page {page}: gave up", flush=True)
            continue
        add(data["papers"])
        if page % 25 == 0:
            print(f"  page {page}/{total_pages}  papers {len(papers)}", flush=True)
            json.dump({"papers": papers}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
        time.sleep(0.7)

    json.dump({"total": len(papers), "papers": papers}, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False)
    print(f"done: {len(papers)} papers -> {OUT}", flush=True)


if __name__ == "__main__":
    main()
