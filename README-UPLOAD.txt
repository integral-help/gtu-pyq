GTU PAST PAPERS — FINAL PACKAGE
===============================

UPLOAD THIS
  Everything at the top of this zip is the website: index.html, style.css,
  filters.js, robots.txt, sitemap.xml, .nojekyll and the 44 course folders.
  Upload the zip to the gtu-pyq repo the way you did before; the robot
  unpacks it and the site updates.

  If you are uploading to a fresh repo, the robot has to exist first:
  create .github/workflows/publish.yml (see setup/publish.yml).

THE REFRESH FILES
  harvest.py           pulls the GTU archive index (18 sessions)
  read_names.py        reads subject names off one paper per subject
  build_full.py        rebuilds the site from the two json files
  archive.json         every paper: session, course, code, file url
  archive-named.json   one row per subject: name, semester, programme

  These sit at the repo root so the daily job can run them. They do not
  affect the website.

TO TURN ON THE NIGHTLY REFRESH (two minutes, once)
  1. Open the repo, tap +, Create new file.
  2. Name it exactly:   .github/workflows/daily.yml
  3. Paste the contents of setup/daily.yml, commit.
  4. Actions tab, tap "daily", Run workflow, to test it once.

  It runs at 3 am every night after that: re-reads GTU's archive, reads names
  for any new subject, rebuilds the pages, commits.

WHY THE WORKFLOW FILE IS IN setup/ AND NOT IN PLACE
  GitHub blocks its own robot from creating workflow files. If this zip
  carried .github/workflows/daily.yml, the whole upload would be rejected.
  So it sits in setup/ for you to paste once by hand.

CURRENT STATE
  9,459 subjects · 49,463 papers · 18 sessions · 9,736 pages
  9,397 subjects carry a name; 62 show their code
  Live at https://integral-help.github.io/gtu-pyq/

STILL OPEN
  1. 62 subjects with no name.
  2. Name cleanup: some names carry the paper's own typos or are cut short.
  3. The repetition view, and the "which two papers to read first" line.
  See GTU-PLAN.txt in the gtu-plan.zip for the design of both.
