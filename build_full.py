#!/usr/bin/env python3
"""
Build the full GTU Past Papers site from the complete archive.

    site/index.html                     44 courses, grouped by programme family
    site/<course>/index.html            subjects of that course
    site/<course>/<code>/index.html     one subject, papers by year
    site/<course>/<code>/<session>/     one paper, its own address
    site/style.css, sitemap.xml, robots.txt
"""

import html
import json
import os
import re
import shutil
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.environ.get("OUT_DIR") or os.path.join(HERE, "site"))

BASE_URL = "https://integral-help.github.io/gtu-pyq"
SITE = "GTU Past Papers"

SESSION_ORDER = ["S2026", "W2025", "S2025", "W2024", "S2024", "W2023", "S2023", "W2022",
                 "S2022", "W2021", "S2021", "W2020", "S2020", "W2019", "S2019", "W2018",
                 "S2018", "W2017", "W2016"]
RANK = {s: i for i, s in enumerate(SESSION_ORDER)}

FAMILIES = ["Engineering", "Diploma", "Management", "Computer Applications", "Pharmacy",
            "Science", "Design", "Architecture", "Commerce", "Other"]

# Programme names read off the papers themselves (majority print on each course's papers).
COURSE_NAMES = {
    "BA": "Bachelor of Architecture",
    "BB": "Bachelor of Business Administration",
    "BE": "Bachelor of Engineering",
    "BH": "Bachelor of Hotel Management and Catering Technology",
    "BI": "Bachelor of Interior Design",
    "BP": "Bachelor of Pharmacy",
    "BS": "Bachelor of Science (Honours)",
    "BV": "Bachelor of Vocation",
    "DA": "Diploma in Architecture",
    "DB": "Post Graduate Diploma in Bioinformatics",
    "DH": "Diploma in Engineering",
    "DI": "Diploma in Engineering",
    "DP": "Diploma in Pharmacy",
    "DS": "Post Graduate Diploma in Data Science",
    "DV": "Diploma in Vocation",
    "IB": "Master of Science (Industrial Biotechnology)",
    "IM": "Master of Science (Biotechnology) Integrated",
    "MC": "Master of Computer Applications",
    "ME": "Master of Engineering",
    "MH": "Master of Arts in Hindu Studies",
    "MP": "Master of Pharmacy",
    "MR": "Master of Architecture",
    "PD": "Post Diploma Degree Course",
    "PR": "Post Graduate Diploma in Intellectual Property Rights",
}


def course_label(c):
    """Bachelor of Engineering (BE); just BE when the papers print no programme name."""
    n = COURSE_NAMES.get(c)
    return f"{n} ({c})" if n else c


def esc(t):
    return html.escape(str(t), quote=True)


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", str(t).lower()).strip("-") or "x"


def session_label(s):
    m = re.fullmatch(r"([WS])(\d{4})", s or "")
    if m:
        return ("Winter " if m.group(1) == "W" else "Summer ") + m.group(2)
    return s or ""


def year_of(s):
    m = re.search(r"(\d{4})", s or "")
    return m.group(1) if m else "Older"


def family_of(prog):
    t = (prog or "").upper()
    if "DIPLOMA" in t: return "Diploma"
    if "PHARM" in t: return "Pharmacy"
    if "ARCHITECT" in t: return "Architecture"
    if "DESIGN" in t: return "Design"
    if "MANAGEMENT" in t or "MBA" in t or "BBA" in t: return "Management"
    if "ENGINEERING" in t: return "Engineering"
    if "SCIENCE" in t: return "Science"
    if "COMPUTER APPLICATION" in t: return "Computer Applications"
    if "COMMERCE" in t: return "Commerce"
    return ""


CSS = """*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
:root{--paper:#FAFAF7;--card:#FFF;--ink:#1A1B21;--dim:#444651;--cobalt:#00246D;--tint:#E2E6F5;
--line:#D0CEC4;--out:#6E707B;--grid:rgba(0,36,109,.055);
--disp:"Hanken Grotesk","Segoe UI",system-ui,sans-serif;--mono:"IBM Plex Mono",Consolas,monospace}
@media(prefers-color-scheme:dark){:root{--paper:#111318;--card:#1A1B21;--ink:#E2E2E9;--dim:#C4C6D3;
--cobalt:#B4C5FF;--tint:#3E4868;--line:#3A3C46;--out:#8E909D;--grid:rgba(180,197,255,.07)}}
html,body{margin:0;padding:0}
body{background:var(--paper);color:var(--ink);font-family:var(--disp);font-size:14px;line-height:1.45;
-webkit-font-smoothing:antialiased;background-image:linear-gradient(var(--grid) 1px,transparent 1px),
linear-gradient(90deg,var(--grid) 1px,transparent 1px);background-size:24px 24px}
.wrap{max-width:760px;margin:0 auto;border-left:1px solid var(--line);border-right:1px solid var(--line);
min-height:100vh;display:flex;flex-direction:column}
a{color:inherit;text-decoration:none}
.top{padding:16px;border-bottom:1px solid var(--line);background:var(--card)}
.kicker{font-family:var(--mono);font-size:11px;letter-spacing:.12em;color:var(--cobalt);
text-transform:uppercase;margin:0 0 6px}
.headline{display:flex;align-items:flex-start;justify-content:space-between;gap:12px}
h1{font-size:26px;line-height:30px;letter-spacing:-.5px;font-weight:700;margin:0}
.badge{font-family:var(--mono);font-size:12px;font-weight:600;color:var(--cobalt);background:var(--tint);
border:1px solid var(--line);border-radius:9999px;padding:3px 9px;white-space:nowrap}
.search{position:relative;margin-top:12px}
.search input{width:100%;padding:11px 12px;font-size:15px;font-family:var(--disp);color:var(--ink);
background:var(--card);border:1px solid var(--line);border-radius:2px;outline:none}
.search input:focus{border-color:var(--cobalt);box-shadow:0 0 0 2px var(--tint)}
.chips{display:flex;flex-wrap:wrap;gap:6px;padding:10px 16px;border-bottom:1px solid var(--line);background:var(--card)}
.chips .lbl{font-family:var(--mono);font-size:10.5px;letter-spacing:.1em;color:var(--out);
text-transform:uppercase;width:100%;margin-bottom:2px}
.chip{font-family:var(--mono);font-size:11.5px;font-weight:600;padding:6px 10px;border:1px solid var(--line);
border-radius:2px;background:var(--card);color:var(--dim);cursor:pointer;white-space:nowrap}
.chip[aria-pressed=true]{background:var(--cobalt);border-color:var(--cobalt);color:#fff}
@media(prefers-color-scheme:dark){.chip[aria-pressed=true]{color:#002979}}
main{flex:1;padding:14px 16px 28px}
.rowhead{display:flex;align-items:baseline;justify-content:space-between;margin:6px 0 8px}
.rowhead h2{font-size:13px;font-weight:600;margin:0}
.rowhead .count{font-family:var(--mono);font-size:11px;color:var(--out)}
h2.fam{font-family:var(--mono);font-size:12px;letter-spacing:.08em;color:var(--out);text-transform:uppercase;margin:18px 0 8px}
ul.grid{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:1fr;gap:8px}
@media(min-width:620px){ul.grid{grid-template-columns:1fr 1fr}}
ul.grid li{background:var(--card);border:1px solid var(--line);border-radius:2px}
ul.grid a.card{display:block;padding:12px}
ul.grid a.card:hover{background:var(--tint)}
.code{font-family:var(--mono);font-size:12px;font-weight:600;color:var(--cobalt);background:var(--tint);
border:1px solid var(--line);border-radius:2px;padding:2px 6px}
.cardtop{display:flex;align-items:center;gap:8px}
.meta{font-family:var(--mono);font-size:11px;color:var(--out);margin-left:auto;white-space:nowrap}
.title{font-size:15px;font-weight:600;margin-top:7px;line-height:1.3;overflow-wrap:break-word}
.title.unnamed{font-family:var(--mono);color:var(--dim);font-weight:500}
.back{display:inline-flex;gap:6px;font-family:var(--mono);font-size:12px;font-weight:600;color:var(--cobalt)}
.titleblock{background:var(--card);border:1px solid var(--line);border-radius:2px;padding:14px;margin-top:12px}
.titleblock h1{font-size:21px;line-height:26px;letter-spacing:-.3px;margin-top:8px}
.titleblock .sub{font-family:var(--mono);font-size:11.5px;color:var(--dim);margin:8px 0 0}
h2.year{font-family:var(--mono);font-size:12px;letter-spacing:.08em;color:var(--out);margin:18px 0 6px;text-transform:uppercase}
ul.papers{list-style:none;margin:0;padding:0;background:var(--card);border:1px solid var(--line);border-radius:2px}
ul.papers li{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:11px 12px;
border-bottom:1px solid var(--line)}
ul.papers li:last-child{border-bottom:none}
.sesname{font-size:14.5px;font-weight:600}
.latest{font-family:var(--mono);font-size:10.5px;color:var(--cobalt);display:block}
.open{font-family:var(--mono);font-size:11.5px;font-weight:600;color:#fff;background:var(--cobalt);
border-radius:2px;padding:7px 10px;white-space:nowrap}
@media(prefers-color-scheme:dark){.open{color:#002979}}
.big{display:block;text-align:center;padding:14px;font-size:15px;margin-top:14px}
.note{margin-top:16px;padding:12px;background:var(--card);border:1px solid var(--line);border-radius:2px;
font-size:12px;color:var(--dim);line-height:1.55}
.note b{color:var(--ink)}
.empty{padding:24px 4px;color:var(--out);font-size:13px;font-family:var(--mono)}
footer{padding:14px 16px 26px;border-top:1px solid var(--line);font-size:11.5px;color:var(--out);
font-family:var(--mono);line-height:1.7}
footer a{color:var(--cobalt)}
.ans{background:var(--card);border:1px solid var(--line);border-radius:2px;padding:12px;margin-bottom:8px}
.anst{display:flex;gap:8px;align-items:center;margin-bottom:6px}
.ansname{font-size:15px;font-weight:600;line-height:1.35}
.ansmeta{font-family:var(--mono);font-size:11.5px;color:var(--out);margin-top:4px}
.ansrow{margin-top:10px}
.repbody{margin-top:8px}
.repitem{border-top:1px solid var(--line);padding:9px 0}
.repc{font-family:var(--mono);font-size:11px;color:var(--cobalt);margin-bottom:3px}
.rept{font-size:14px;line-height:1.4}
.hint{font-family:var(--mono);font-size:11px;color:var(--out);margin:10px 0 0}
.replink{display:block;margin-top:14px;padding:15px 14px;background:var(--tint);
border:2px solid var(--cobalt);border-radius:2px;font-size:15px;font-weight:600;color:var(--cobalt);
line-height:1.45;letter-spacing:-.1px}
.replink b{font-weight:700}
ul.rep-list{list-style:none;margin:14px 0 0;padding:0;display:flex;flex-direction:column;gap:8px}
li.rep{background:var(--card);border:1px solid var(--line);border-radius:2px;padding:12px}
.reptop{display:flex;justify-content:space-between;font-family:var(--mono);font-size:11.5px;color:var(--cobalt);margin-bottom:6px}
.repmarks{color:var(--out)}
.reptext{font-size:14.5px;line-height:1.4;font-weight:500}
.repses{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.seschip{font-family:var(--mono);font-size:11px;padding:4px 7px;border:1px solid var(--line);border-radius:2px;color:var(--dim);background:var(--paper)}
.fast{display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:10px 16px;border-bottom:1px solid var(--line);background:var(--card)}
.fast .lbl{font-family:var(--mono);font-size:10.5px;letter-spacing:.1em;color:var(--out);text-transform:uppercase}
.fast a{font-family:var(--mono);font-size:11.5px;font-weight:600;color:var(--cobalt);border:1px solid var(--line);border-radius:2px;padding:5px 8px;background:var(--paper)}
.yblock{display:block}
.copy{font-family:var(--mono);font-size:11.5px;font-weight:600;color:var(--cobalt);background:var(--card);
border:1px solid var(--line);border-radius:2px;padding:8px 10px;margin-top:8px;cursor:pointer}
.copy[data-done="1"]{color:var(--paper);background:var(--cobalt);border-color:var(--cobalt)}
.tag{font-family:var(--mono);font-size:10px;font-weight:600;letter-spacing:.04em;padding:2px 6px;
border-radius:2px;border:1px solid var(--line);margin-left:6px;white-space:nowrap}
.tag.latest{color:var(--cobalt);background:var(--tint);border-color:var(--cobalt)}
.tag.oldcode,.tag.veryold{color:#8A5300;background:#FBEEDC;border-color:#E4C48A}
@media(prefers-color-scheme:dark){.tag.oldcode,.tag.veryold{color:#F2D49B;background:#3A2E18;border-color:#6B5220}}
.pc{font-family:var(--mono);font-size:11px;color:var(--out);margin-left:6px}
.facts{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.facts div{flex:1 1 64px;border:1px solid var(--line);border-radius:2px;padding:8px 10px;background:var(--paper)}
.facts b{display:block;font-family:var(--mono);font-size:15px;font-weight:600;color:var(--ink)}
.facts span{font-family:var(--mono);font-size:10px;color:var(--out);text-transform:uppercase;letter-spacing:.06em}
.codehist{margin:10px 0 0;padding:9px 11px;border-left:3px solid var(--cobalt);background:var(--tint);
font-size:12.5px;color:var(--dim);line-height:1.5}
.codehist b{color:var(--cobalt);font-family:var(--mono)}"""

FOOTER = """  <footer>Made by Integral Help &amp; Sarvam AI &middot; Independent project, not affiliated with GTU.<br>
  Papers link to GTU's own servers &middot;
  <a href="https://gtu.ac.in/student-corner/examination/question-paper-repository" target="_blank" rel="noopener">source</a></footer>"""


def shell(title, desc, canonical, body, up=""):
    return f"""<!DOCTYPE html><html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canonical)}"><meta name="robots" content="index,follow">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Hanken+Grotesk:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}style.css"></head><body>
{body}
</body></html>"""


def shell_light(title, canonical, body):
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{esc(title)}</title><link rel="canonical" href="{esc(canonical)}">'
            f'<link rel="stylesheet" href="../../../style.css"></head><body>{body}</body></html>')


REPEATS = {}


def clean_code(code):
    """GTU's archive has messy file names: '3160621 (1)', '3110015 - Mathematics - 2'."""
    c = (code or "").strip()
    c = re.sub(r"\s*\(\d+\)$", "", c)
    m = re.match(r"^([A-Za-z0-9]+)\s+-\s+", c)
    if m:
        c = m.group(1)
    return c.strip()


def clean_name(code, name):
    n = (name or "").strip()
    if n and n.upper().startswith(code.upper()) and len(n) > len(code):
        rest = n[len(code):].lstrip(" -–—:.")
        if rest:
            return rest
    return n


def _shape(code):
    if code.isdigit():
        return "num"
    return "2x" if code.upper().startswith("2X") else "alpha"


def merge_subjects(subjects):
    """Same subject under an old code and a new code -> one page.

    Two codes merge when they never share an exam session, or when they share
    at most two sessions and are from different code schemes (230005 -> BP304TT).
    Codes that run side by side session after session (two branches that share
    a subject name) stay apart.
    """
    groups = defaultdict(list)
    for s in subjects:
        nm = (s["name"] or "").strip().lower()
        if nm:
            groups[(s["course"], s["semester"], nm)].append(s)

    redirects, dropped = {}, []
    for _, grp in groups.items():
        if len(grp) < 2:
            continue
        parent = list(range(len(grp)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        sets = [set(p["session"] for p in g["papers"]) for g in grp]
        for i in range(len(grp)):
            for j in range(i + 1, len(grp)):
                shared = len(sets[i] & sets[j])
                if shared == 0 or (shared <= 2 and _shape(grp[i]["code"]) != _shape(grp[j]["code"])):
                    parent[find(i)] = find(j)

        comp = defaultdict(list)
        for i, g in enumerate(grp):
            comp[find(i)].append(g)

        for members in comp.values():
            if len(members) < 2:
                continue

            def newest(g):
                return min(RANK.get(p["session"], 99) for p in g["papers"])

            members.sort(key=lambda g: (newest(g), -len(g["papers"]), g["code"]))
            primary = members[0]
            first = {g["code"]: max((p["session"] for p in g["papers"]),
                                    key=lambda x: RANK.get(x, 99)) for g in members}
            last = {g["code"]: min((p["session"] for p in g["papers"]),
                                   key=lambda x: RANK.get(x, 99)) for g in members}
            primary["papers"] = sorted([p for g in members for p in g["papers"]],
                                       key=lambda r: RANK.get(r["session"], 99))
            primary["codes"] = [g["code"] for g in members]
            primary["code_first"] = first
            primary["code_last"] = last
            for g in members[1:]:
                redirects[(g["course"], g["code"])] = primary["code"]
                g["goes_to"] = primary["code"]
                dropped.append(g)

    drop_keys = {(g["course"], g["code"]) for g in dropped}
    kept = [s for s in subjects if (s["course"], s["code"]) not in drop_keys]
    return kept, redirects, dropped


def load():
    archive = json.load(open(os.path.join(HERE, "archive.json"), encoding="utf-8"))["papers"]
    rp = os.path.join(HERE, "repeats.json")
    if os.path.exists(rp):
        REPEATS.update(json.load(open(rp, encoding="utf-8")))
    named = json.load(open(os.path.join(HERE, "archive-named.json"), encoding="utf-8"))["subjects"]

    info = {(s["course"], clean_code(s["code"])): s for s in named}
    votes = defaultdict(Counter)
    for s in named:
        f = family_of(s.get("programme"))
        if f:
            votes[s["course"]][f] += 1
    course_family = {c: v.most_common(1)[0][0] for c, v in votes.items()}

    subjects = {}
    for p in archive:
        p["code"] = clean_code(p["code"])
        key = (p["course"], p["code"])
        s = subjects.setdefault(key, {"course": p["course"], "code": p["code"], "papers": []})
        s["papers"].append(p)

    for key, s in subjects.items():
        n = info.get(key, {})
        s["name"] = clean_name(s["code"], n.get("name"))
        s["semester"] = (n.get("semester") or "").strip()
        s["family"] = course_family.get(s["course"], "Other")
        s["papers"].sort(key=lambda r: RANK.get(r["session"], 99))
        s["codes"] = [s["code"]]

    kept, redirects, dropped = merge_subjects(list(subjects.values()))
    return archive, kept, course_family, redirects, dropped


def build_home(subjects, course_family, archive):
    by_course = defaultdict(list)
    for s in subjects:
        by_course[s["course"]].append(s)

    blocks = []
    for fam in FAMILIES:
        courses = sorted(c for c, f in course_family.items() if f == fam)
        courses += sorted(c for c in by_course if c not in course_family and fam == "Other")
        if not courses:
            continue
        rows = "".join(
            f'<li><a class="card" href="{esc(slug(c))}/">'
            f'<div class="title">{esc(COURSE_NAMES.get(c) or c)}</div>'
            f'<div class="cardtop" style="margin-top:8px"><span class="code">{esc(c)}</span>'
            f'<span class="meta">{len(by_course[c])} subjects</span></div>'
            f'</a></li>'
            for c in courses)
        blocks.append(f'<h2 class="fam">{esc(fam)}</h2><ul class="grid">{rows}</ul>')

    body = f"""<div class="wrap">
<header class="top"><p class="kicker">GTU &middot; PYQ archive</p>
<div class="headline"><h1>GTU Past Papers</h1><span class="badge">{len(subjects)}</span></div>
<div class="search"><input id="q" type="search" placeholder="Search a subject — Data Structures" autocomplete="off"></div>
</header>
<div class="tri">
<span class="tri-s"></span>
<span class="tri-w"><span class="chakra"></span><b>Let&rsquo;s make India great again</b></span>
<span class="tri-g"></span>
</div>
<div class="fast"><span class="lbl">Fastest</span>
<a href="be/sem-3/">BE · Sem 3</a><a href="be/sem-5/">BE · Sem 5</a>
<a href="di/">DI · Diploma</a><a href="mb/">MBA</a>
<a href="helper/">Ask the helper</a></div>
<main>
<div class="rowhead"><h2>Programmes</h2><span class="count">{len(archive)} papers &middot; 18 sessions</span></div>
{''.join(blocks)}
<div class="empty" id="empty" style="display:none">No course matches. Try BE, DI, or a family name.</div>
</main>
{FOOTER}
</div>
<script>(function(){{
var q=document.getElementById('q'),items=[].slice.call(document.querySelectorAll('ul.grid li')),
heads=[].slice.call(document.querySelectorAll('h2.fam')),empty=document.getElementById('empty');
q.addEventListener('input',function(){{
 var t=q.value.trim().toLowerCase(),n=0;
 items.forEach(function(li){{var ok=!t||li.textContent.toLowerCase().indexOf(t)!==-1;li.style.display=ok?'':'none';if(ok)n++;}});
 heads.forEach(function(h){{var ul=h.nextElementSibling,any=[].slice.call(ul.children).some(function(li){{return li.style.display!=='none';}});h.style.display=any?'':'none';ul.style.display=any?'':'none';}});
 empty.style.display=n?'none':'block';
}});}})();</script>"""

    return shell(f"{SITE} — 9,000+ subjects, 18 sessions",
                 f"{len(archive)} GTU question papers across 18 sessions and 44 courses, "
                 f"{len(subjects)} subjects. Find your subject by name or code.",
                 BASE_URL + "/", body)


def build_course(course, subs):
    fam = subs[0]["family"]
    by_sem = defaultdict(list)
    for x in subs:
        by_sem[x["semester"] or "?"].append(x)
    rows = []
    for sem in sorted(by_sem, key=lambda v: (v == "?", v.zfill(2))):
        label = f"Semester {sem}" if sem != "?" else "Semester not printed"
        rows.append(
            f'<li><a class="card" href="{"sem-" + esc(sem) if sem != "?" else "sem-unknown"}/">'
            f'<div class="cardtop"><span class="code">{esc(sem if sem != "?" else "—")}</span>'
            f'<span class="meta">{len(by_sem[sem])} subjects</span></div>'
            f'<div class="title">{esc(label)}</div></a></li>')
    body = f"""<div class="wrap">
<header class="top"><a class="back" href="../">&larr; All programmes</a>
<div class="headline" style="margin-top:10px"><h1>{esc(course_label(course))}</h1>
<span class="badge">{len(subs)}</span></div></header>
<main><div class="rowhead"><h2>Choose a semester</h2><span class="count">{len(by_sem)} semesters</span></div>
<ul class="grid">{''.join(rows)}</ul></main>
{FOOTER}
</div>"""
    return shell(f"{COURSE_NAMES.get(course) or course} Question Papers — GTU",
                 f"{len(subs)} GTU subjects for {course_label(course)}, by semester.",
                 f"{BASE_URL}/{slug(course)}/", body, up="../")


def build_semester(course, sem, subs, fam):
    def _card(s):
        codes = s.get("codes") or [s["code"]]
        n = len(s["papers"])
        meta = f'{n} paper{"s" if n != 1 else ""}' + (f' \u00b7 {len(codes)} codes' if len(codes) > 1 else "")
        search = " ".join(codes) + " " + (s["name"] or s["code"])
        return (f'<li data-search="{esc(search.lower())}" data-papers="{n}" data-code="{esc(s["code"])}" '
                f'data-name="{esc((s["name"] or s["code"]).lower())}">'
                f'<a class="card" href="../{esc(slug(s["code"]))}/">'
                f'<div class="cardtop"><span class="code">{esc(s["code"])}</span>'
                f'<span class="meta">{esc(meta)}</span></div>'
                f'<div class="title{" unnamed" if not s["name"] else ""}">{esc(s["name"] or s["code"])}</div></a></li>')

    cards = "".join(_card(s) for s in sorted(subs, key=lambda x: (x["name"] or x["code"]).lower()))

    label = f"Semester {sem}" if sem != "?" else "Semester not printed"
    body = f"""<div class="wrap">
<header class="top"><a class="back" href="../">&larr; {esc(course)} semesters</a>
<div class="headline" style="margin-top:10px"><h1>{esc(course_label(course))} &middot; {esc(label)}</h1>
<span class="badge">{len(subs)}</span></div>
<div class="search"><input id="q" type="search" placeholder="Search subject or code" autocomplete="off"></div>
</header>
<div class="chips" id="sortRow"><span class="lbl">Sort</span>
<button class="chip" data-sort="code" aria-pressed="true">Code</button>
<button class="chip" data-sort="papers" aria-pressed="false">Most papers</button>
<button class="chip" data-sort="name" aria-pressed="false">A–Z</button></div>
<main><div class="rowhead"><h2>Subjects</h2><span class="count" id="shown">{len(subs)} shown</span></div>
<ul class="grid" id="list">{cards}</ul>
<div class="empty" id="empty" style="display:none">Nothing matches. Try another word.</div>
</main>
{FOOTER}
</div>
<script>(function(){{
var q=document.getElementById('q'),items=[].slice.call(document.getElementById('list').children),
shown=document.getElementById('shown'),empty=document.getElementById('empty');
q.addEventListener('input',function(){{
var t=q.value.trim().toLowerCase(),n=0;
items.forEach(function(li){{var ok=!t||li.dataset.search.indexOf(t)!==-1;li.style.display=ok?'':'none';if(ok)n++;}});
shown.textContent=n+' shown';empty.style.display=n?'none':'block';}});
document.getElementById('sortRow').addEventListener('click',function(e){{
var b=e.target.closest('.chip');if(!b)return;
[].slice.call(this.querySelectorAll('.chip')).forEach(function(c){{c.setAttribute('aria-pressed',c===b?'true':'false');}});
var k=b.dataset.sort,list=document.getElementById('list');
var arr=[].slice.call(list.children);
arr.sort(function(a,b){{
 if(k==='papers')return (+b.dataset.papers)-(+a.dataset.papers)||a.dataset.code.localeCompare(b.dataset.code);
 if(k==='name')return a.dataset.name.localeCompare(b.dataset.name);
 return a.dataset.code.localeCompare(b.dataset.code);}});
arr.forEach(function(li){{list.appendChild(li);}});}});}})();</script>"""

    return shell(f"{course} {label} Question Papers — GTU",
                 f"{len(subs)} GTU subjects for {fam} ({course}), {label}.",
                 f"{BASE_URL}/{slug(course)}/{'sem-' + slug(sem) if sem != '?' else 'sem-unknown'}/",
                 body, up="../../")


TAG_OLD_YEAR = 2017

TRAIL = ("of", "for", "the", "in", "to", "by", "and", "from", "with", "on", "at", "is", "are",
         "that", "which", "as", "a", "an", "or", "into", "over", "between", "under", "about",
         "using", "following", "given", "where", "when", "such")
TRAIL_RE = re.compile(r"(?i)\b(" + "|".join(TRAIL) + r")\s*$")


def fix_text(t):
    """A question cut off mid-sentence gets a dots mark: the formula was a picture in the PDF."""
    t = (t or "").strip()
    if not t:
        return "\u2026"
    if TRAIL_RE.search(t) or t.endswith(("=", ":", ",", "(", "-", "\u2013")):
        return t + " \u2026"
    return t


def build_subject(s):
    groups = defaultdict(list)
    for p in s["papers"]:
        groups[year_of(p["session"])].append(p)

    primary = s["code"]
    codes = s.get("codes") or [primary]
    multi = len(codes) > 1
    newest = s["papers"][0]["session"] if s["papers"] else ""

    blocks = []
    for year in sorted(groups, reverse=True):
        rows = []
        for p in groups[year]:
            tags = ""
            if p["session"] == newest:
                tags += '<span class="tag latest">Latest</span>'
            if p["code"] != primary:
                tags += '<span class="tag oldcode">Old code</span>'
            if year.isdigit() and int(year) <= TAG_OLD_YEAR:
                tags += '<span class="tag veryold">Very old</span>'
            season = "Winter" if p["session"].upper().startswith("W") else "Summer"
            pcode = f'<span class="pc">{esc(p["code"])}</span>' if multi else ""
            anchor = esc(slug(p["session"])) + ("-" + esc(slug(p["code"])) if multi else "")
            rows.append(
                f'<li id="{anchor}" data-season="{season}">'
                f'<div><span class="sesname">{esc(session_label(p["session"]))}</span>{pcode}{tags}</div>'
                f'<a class="open" href="{esc(p["url"])}" target="_blank" rel="noopener">Open</a></li>')
        blocks.append(f'<section class="yblock" data-year="{esc(year)}">'
                      f'<h2 class="year">{esc(year)} &middot; {len(rows)}</h2>'
                      f'<ul class="papers">{"".join(rows)}</ul></section>')

    years = sorted(groups, reverse=True)
    chips = ('<div class="chips" id="filt"><span class="lbl">Filter</span>'
             '<button class="chip" data-season="" data-year="" aria-pressed="true">All</button>'
             '<button class="chip" data-season="Summer" data-year="" aria-pressed="false">Summer</button>'
             '<button class="chip" data-season="Winter" data-year="" aria-pressed="false">Winter</button>'
             + "".join(f'<button class="chip" data-season="" data-year="{esc(y)}" aria-pressed="false">{esc(y)}</button>'
                       for y in years) + '</div>')

    reps = []
    for c in codes:
        rep = REPEATS.get(f'{s["course"]}|{c}')
        if not rep:
            continue
        href = "repeats/" if c == primary else f'../{esc(slug(c))}/repeats/'
        reps.append(f'<a class="replink" href="{href}"><b>What repeats</b> &middot; '
                    f'{len(rep["items"])} questions seen in more than one of the {rep["papers"]} '
                    f'{esc(c)} papers &rarr;</a>')
    rep_link = "".join(reps)

    n = len(s["papers"])
    nsess = len({p["session"] for p in s["papers"]})
    meta = " \u00b7 ".join(x for x in [s["family"], course_label(s["course"]),
                                     f"Sem {s['semester']}" if s["semester"] else ""] if x)

    hist = ""
    if multi:
        parts = []
        for c in codes:
            if c == primary:
                parts.append(f'<b>{esc(c)}</b> from {esc(session_label(s.get("code_first", {}).get(c, "")))}')
            else:
                parts.append(f'<b>{esc(c)}</b> till {esc(session_label(s.get("code_last", {}).get(c, "")))}')
        hist = f'<p class="codehist">Code changed &mdash; {", ".join(parts)}. Both codes are the same subject.</p>'

    facts = ('<div class="facts">'
             f'<div><b>{n}</b><span>paper{"s" if n != 1 else ""}</span></div>'
             f'<div><b>{nsess}</b><span>session{"s" if nsess != 1 else ""}</span></div>'
             f'<div><b>{len(codes)}</b><span>code{"s" if len(codes) != 1 else ""}</span></div>'
             f'<div><b>{esc(session_label(s["papers"][-1]["session"]))}</b><span>oldest</span></div>'
             '</div>')

    old_note = ""
    if multi:
        olds = ", ".join(esc(c) for c in codes[1:])
        old_note = f' Papers printed under the old code {olds} sit in the same list, marked Old code.'

    body = f"""<div class="wrap">
<header class="top"><a class="back" href="../">&larr; {esc(course_label(s["course"]))} subjects</a></header>
<main>
<div class="titleblock"><div class="cardtop"><span class="code">{esc(primary)}</span>
<span class="meta">{esc(meta)}</span></div>
<h1>{esc(s["name"] or s["code"])}</h1>
<p class="sub">{n} paper{"s" if n != 1 else ""} &middot; {esc(session_label(s["papers"][0]["session"]))} to {esc(session_label(s["papers"][-1]["session"]))}</p>
{hist}{facts}</div>
    {rep_link}
    {chips}
{''.join(blocks)}
<div class="note"><b>What this page is.</b> Every GTU question paper for <b>{esc(primary)}</b> that the
university archive lists, newest first. Each paper opens on GTU's own servers.{old_note}</div>
</main>
{FOOTER}
</div>
<script src="../../filters.js"></script>"""
    return shell(f"{primary} {s['name']} Question Papers — GTU",
                 f"All {n} GTU question papers for {primary} {s['name']}, newest first.",
                 f"{BASE_URL}/{slug(s['course'])}/{slug(primary)}/", body, up="../../")


def build_repeats(s, rep):
    url_by_session = {p["session"]: p["url"] for p in s["papers"]}
    rows = []
    for it in rep["items"]:
        chips = "".join(
            f'<a class="seschip" href="{esc(url_by_session.get(x, "#"))}" target="_blank" rel="noopener">'
            f'{esc(session_label(x))}</a>' for x in it["sessions"])
        rows.append(
            f'<li class="rep"><div class="reptop"><span class="repcount">{it["count"]} of {rep["papers"]}</span>'
            f'<span class="repmarks">{esc(it["marks"])} marks</span></div>'
            f'<div class="reptext">{esc(fix_text(it["text"]))}</div>'
            f'<div class="repses">{chips}</div></li>')

    body = f"""<div class="wrap">
<header class="top"><a class="back" href="../">&larr; {esc(s["name"] or s["code"])}</a></header>
<main>
<div class="titleblock"><div class="cardtop"><span class="code">{esc(s["code"])}</span>
<span class="meta">{esc(s["family"])} &middot; {esc(s["course"])}</span></div>
<h1>What repeats</h1>
<p class="sub">{rep.get("total", len(rep["items"]))} questions came back in more than one of the {rep["papers"]} papers &middot; showing the {len(rep["items"])} most repeated</p></div>
<ul class="rep-list">{''.join(rows)}</ul>
<div class="note"><b>How this is counted.</b> Every question printed in the {rep["papers"]} papers listed for
{esc(s["code"])} was read, and questions with the same wording were grouped. The count is how many papers
that question appeared in. Tap a session to open the paper it came from and check it yourself.
A question ending in &hellip; is cut off &mdash; the formula or figure was a picture in GTU's PDF, so it did not
come through as text.</div>
</main>
{FOOTER}
</div>"""
    return shell(f"What repeats — {s['code']} {s['name']} | GTU",
                 f"The questions that repeat across the {rep['papers']} GTU papers for {s['code']} {s['name']}.",
                 f"{BASE_URL}/{slug(s['course'])}/{slug(s['code'])}/repeats/", body, up="../../../")



HELPER_JS = """(function(){
  var q = document.getElementById('q'), out = document.getElementById('out'), hint = document.getElementById('hint');
  var INDEX = null, REPS = {}, names = [];
  function load(){
    fetch('../bot-index.json').then(function(r){ return r.json(); }).then(function(d){
      INDEX = d; names = d.map(function(x){ return (x.n || '').toLowerCase(); });
      hint.textContent = d.length.toLocaleString() + ' subjects loaded';
    }).catch(function(){ hint.textContent = 'Could not load the data. Reload the page.'; });
  }
  function el(tag, cls, txt){ var e = document.createElement(tag); if (cls) e.className = cls; if (txt) e.textContent = txt; return e; }
  function show(list){ out.innerHTML = ''; list.forEach(function(n){ out.appendChild(n); }); }
  function subjectCard(x){
    var box = el('div', 'ans');
    var top = el('div', 'anst');
    top.appendChild(el('span', 'code', x.c));
    if (x.s) top.appendChild(el('span', 'meta', 'Sem ' + x.s));
    box.appendChild(top);
    box.appendChild(el('div', 'ansname', x.n || x.c));
    box.appendChild(el('div', 'ansmeta', x.p + ' paper' + (x.p === 1 ? '' : 's') + ' \u00b7 ' + x.k));
    var row = el('div', 'ansrow');
    var a = el('a', 'open', 'Open papers');
    a.href = '../' + x.k.toLowerCase() + '/' + x.c.toLowerCase() + '/';
    row.appendChild(a);
    box.appendChild(row);
    return box;
  }
  function repeatsFor(x){
    var box = el('div', 'ans');
    box.appendChild(el('div', 'ansname', 'What repeats \u2014 ' + (x.n || x.c)));
    var body = el('div', 'repbody', 'Looking up\u2026');
    box.appendChild(body);
    var key = x.k.toLowerCase();
    function draw(map){
      var items = map && map[x.c];
      body.textContent = '';
      if (!items || !items.length){ body.textContent = 'No repeated questions found for ' + x.c + '.'; return; }
      items.slice(0, 24).forEach(function(it){
        var r = el('div', 'repitem');
        r.appendChild(el('div', 'repc', it[1] + ' of ' + x.p + (it[2] ? '  \u00b7  ' + it[2] + ' marks' : '')));
        r.appendChild(el('div', 'rept', it[0]));
        body.appendChild(r);
      });
      var a = el('a', 'open', 'All repeats for ' + x.c);
      a.href = '../' + key + '/' + x.c.toLowerCase() + '/repeats/';
      body.appendChild(a);
    }
    if (REPS[key]) { draw(REPS[key]); return box; }
    fetch('../bot-repeats-' + key + '.json').then(function(r){ return r.json(); }).then(function(d){
      REPS[key] = d; draw(d);
    }).catch(function(){ body.textContent = 'Could not load the repeats for ' + x.c + '.'; });
    return box;
  }
  function findCode(t){
    if (!INDEX) return null;
    var m = t.match(/[a-z0-9]{4,}/g) || [];
    for (var i = 0; i < m.length; i++){
      for (var j = 0; j < INDEX.length; j++){
        if (INDEX[j].c.toLowerCase() === m[i]) return INDEX[j];
      }
    }
    return null;
  }
  function ask(){
    var t = q.value.trim().toLowerCase();
    if (!t) { out.innerHTML = ''; return; }
    if (!INDEX) { out.innerHTML = '<div class="ans">Still loading the data\u2026</div>'; return; }
    var code = findCode(t);
    if (code){
      if (t.indexOf('repeat') !== -1) { show([repeatsFor(code)]); return; }
      show([subjectCard(code)]);
      return;
    }
    var hits = [];
    for (var i = 0; i < INDEX.length && hits.length < 12; i++){
      var x = INDEX[i];
      if ((x.n || '').toLowerCase().indexOf(t) !== -1 || x.c.toLowerCase().indexOf(t) !== -1) hits.push(x);
    }
    if (!hits.length){ out.innerHTML = '<div class="ans">Nothing found for \u201c' + q.value.trim() + '\u201d. Try a code like 3150401, or a word from the subject name.</div>'; return; }
    show(hits.map(subjectCard));
  }
  q.addEventListener('input', ask);
  var go = document.getElementById('go');
  if (go) go.addEventListener('click', ask);
  document.querySelectorAll('.ex').forEach(function(b){
    b.addEventListener('click', function(){ q.value = b.textContent; ask(); });
  });
  load();
})();"""


def build_helper():
    body = f"""<div class="wrap">
<header class="top"><a class="back" href="../">&larr; All programmes</a>
<div class="headline" style="margin-top:10px"><h1>Ask the helper</h1></div>
<div class="search"><input id="q" type="search" placeholder="3150401  ·  what repeats in 3150401  ·  data structures" autocomplete="off"></div>
</header>
<div class="fast"><span class="lbl">Try</span>
<button class="ex chip" type="button">3150401</button>
<button class="ex chip" type="button">what repeats in 3150401</button>
<button class="ex chip" type="button">data structures</button></div>
<main>
<div id="out"></div>
<p class="hint" id="hint">Loading the subject list&hellip;</p>
<div class="note"><b>How this works.</b> No AI and no guessing. The box reads the same lists the site is
built from: it finds a subject by code or name, and for a code it can show the questions that came back
in more than one paper. If it cannot find something it says so.</div>
</main>
{FOOTER}
</div>
<script src="helper.js"></script>"""
    return shell("Ask the helper — GTU Past Papers",
                 "Find a GTU subject by code or name, and see which questions repeat, without any guessing.",
                 BASE_URL + "/helper/", body, up="../")


def build_paper(s, p):
    body = f"""<div class="wrap">
<header class="top"><a class="back" href="../">&larr; {esc(s["name"] or s["code"])}</a></header>
<main>
<div class="titleblock"><div class="cardtop"><span class="code">{esc(s["code"])}</span>
<span class="meta">{esc(session_label(p["session"]))}</span></div>
<h1>{esc(s["name"] or s["code"])}</h1>
<p class="sub">{esc(s["family"])} &middot; {esc(s["course"])}{" · Sem " + esc(s["semester"]) if s["semester"] else ""}</p></div>
<a class="open big" href="{esc(p["url"])}" target="_blank" rel="noopener">Open the PDF</a>
<button class="copy" id="cp" data-done="0">Copy share link</button>
<p class="note">Opens GTU's own file, not a copy.</p>
</main>
</div>
<script src="../../../copy.js"></script>"""
    return shell_light(f"{s['code']} {s['name']} — {session_label(p['session'])} | GTU",
                       f"{BASE_URL}/{slug(s['course'])}/{slug(s['code'])}/{slug(p['session'])}/", body)


FILTER_JS = "(function(){var row=document.getElementById('filt'),season='',year='';\nrow.addEventListener('click',function(e){var b=e.target.closest('.chip');if(!b)return;\n[].slice.call(row.querySelectorAll('.chip')).forEach(function(c){c.setAttribute('aria-pressed',c===b?'true':'false');});\nseason=b.dataset.season||'';year=b.dataset.year||'';\n[].slice.call(document.querySelectorAll('section.yblock')).forEach(function(sec){\nvar keepYear=!year||sec.dataset.year===year,any=false;\n[].slice.call(sec.querySelectorAll('li')).forEach(function(li){\nvar ok=keepYear&&(!season||li.dataset.season===season);\nli.style.display=ok?'':'none';if(ok)any=true;});\nsec.style.display=any?'':'none';});});})();"

COPY_JS = "(function(){var b=document.getElementById('cp');if(!b)return;\nb.addEventListener('click',function(){\nif(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(location.href).catch(function(){});}\nelse{var t=document.createElement('textarea');t.value=location.href;document.body.appendChild(t);t.select();\ntry{document.execCommand('copy');}catch(e){}document.body.removeChild(t);}\nb.textContent='Link copied';b.dataset.done='1';\nsetTimeout(function(){b.textContent='Copy share link';b.dataset.done='0';},1600);});})();"


def main():
    archive, subjects, course_family, redirects, dropped = load()
    if os.path.isdir(OUT) and os.path.abspath(OUT) != os.path.abspath(HERE):
        shutil.rmtree(OUT)
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "style.css"), "w", encoding="utf-8").write(CSS)
    open(os.path.join(OUT, "filters.js"), "w", encoding="utf-8").write(FILTER_JS)
    open(os.path.join(OUT, "copy.js"), "w", encoding="utf-8").write(COPY_JS)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(
        build_home(subjects, course_family, archive))

    by_course = defaultdict(list)
    for s in subjects:
        by_course[s["course"]].append(s)

    urls = [f"{BASE_URL}/"]
    for course, subs in by_course.items():
        d = os.path.join(OUT, slug(course))
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(build_course(course, subs))
        urls.append(f"{BASE_URL}/{slug(course)}/")
        by_sem = defaultdict(list)
        for x in subs:
            by_sem[x["semester"] or "?"].append(x)
        for sem, group in by_sem.items():
            name = "sem-" + slug(sem) if sem != "?" else "sem-unknown"
            sd = os.path.join(d, name)
            os.makedirs(sd, exist_ok=True)
            open(os.path.join(sd, "index.html"), "w", encoding="utf-8").write(
                build_semester(course, sem, group, subs[0]["family"]))
            urls.append(f"{BASE_URL}/{slug(course)}/{name}/")

    for s in subjects:
        d = os.path.join(OUT, slug(s["course"]), slug(s["code"]))
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(build_subject(s))
        urls.append(f"{BASE_URL}/{slug(s['course'])}/{slug(s['code'])}/")
        rep = REPEATS.get(f'{s["course"]}|{s["code"]}')
        if rep:
            rd = os.path.join(d, "repeats")
            os.makedirs(rd, exist_ok=True)
            open(os.path.join(rd, "index.html"), "w", encoding="utf-8").write(build_repeats(s, rep))
            urls.append(f"{BASE_URL}/{slug(s['course'])}/{slug(s['code'])}/repeats/")


    # ---- old codes: their repeats page stays, the subject page redirects
    for old in dropped:
        rep = REPEATS.get(f'{old["course"]}|{old["code"]}')
        if not rep:
            continue
        rd = os.path.join(OUT, slug(old["course"]), slug(old["code"]), "repeats")
        os.makedirs(rd, exist_ok=True)
        open(os.path.join(rd, "index.html"), "w", encoding="utf-8").write(build_repeats(old, rep))

    for (course, old), primary in redirects.items():
        d = os.path.join(OUT, slug(course), slug(old))
        os.makedirs(d, exist_ok=True)
        target = f"../{slug(primary)}/"
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(
            '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
            f'<title>{esc(old)} has moved | GTU Past Papers</title>'
            f'<link rel="canonical" href="{BASE_URL}/{slug(course)}/{slug(primary)}/">'
            f'<meta http-equiv="refresh" content="0; url={target}">'
            '<meta name="robots" content="noindex"></head><body>'
            f'<p>This subject is now at <a href="{target}">{esc(primary)}</a>.</p>'
            '</body></html>')

    # ---- helper: page, script, data
    hd = os.path.join(OUT, "helper")
    os.makedirs(hd, exist_ok=True)
    open(os.path.join(hd, "index.html"), "w", encoding="utf-8").write(build_helper())
    open(os.path.join(hd, "helper.js"), "w", encoding="utf-8").write(HELPER_JS)
    urls.append(f"{BASE_URL}/helper/")

    idx = [{"c": s["code"], "k": s["course"], "n": s["name"], "s": s["semester"],
            "p": len(s["papers"])} for s in subjects]
    json.dump(idx, open(os.path.join(OUT, "bot-index.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))

    rep_by_course = defaultdict(dict)
    for key, rep in REPEATS.items():
        course, code = key.split("|", 1)
        rep_by_course[course][code] = [[fix_text(it["text"]), it["count"], it["marks"]]
                                       for it in rep["items"][:24]]
    for course, d in rep_by_course.items():
        json.dump(d, open(os.path.join(OUT, f"bot-repeats-{slug(course)}.json"), "w",
                          encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{esc(u)}</loc></url>\n" for u in urls) + "</urlset>\n")
    open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8").write(
        f"User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}/sitemap.xml\n")
    open(os.path.join(OUT, ".nojekyll"), "w").close()

    print(f"subjects : {len(subjects)}")
    print(f"papers   : {len(archive)}")
    print(f"pages    : {len(urls)}")
    print(f"courses  : {len(by_course)}")


if __name__ == "__main__":
    main()
