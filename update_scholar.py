"""Reads the public Google Scholar profile and saves the totals in scholar.json.
Runs a few times a day and stops once that day's numbers are saved.
If Google refuses, the last saved numbers and their date stay on the site.
After 7 days without a successful read the run fails, so GitHub can report it."""
import datetime, json, re, sys, urllib.request
from zoneinfo import ZoneInfo

URL = "https://scholar.google.com/citations?user=PkpuXx8AAAAJ&hl=en"

def parse(html):
    n = [int(x) for x in re.findall(r'class="gsc_rsb_std"[^>]*>(\d+)<', html)]
    since = re.search(r">Since (\d{4})<", html)
    if len(n) != 6 or not since:
        raise ValueError("citation table not found (Google may have asked for a robot check)")
    return {"since": int(since[1]), "citations": n[0:2], "h_index": n[2:4], "i10_index": n[4:6]}

def keep_old(reason, age):
    print(f"::warning::Keeping the old numbers, {age} days old: {reason}")
    sys.exit(1 if age >= 7 else 0)

if __name__ == "__main__":
    old = json.load(open("scholar.json"))
    today = datetime.datetime.now(ZoneInfo("Asia/Seoul")).date()
    age = (today - datetime.date.fromisoformat(old["updated"])).days
    if age <= 0:
        print("Today's numbers are already saved")
        sys.exit(0)
    try:
        with urllib.request.urlopen(URL, timeout=30) as r:
            new = parse(r.read().decode("utf-8", "replace"))
    except Exception as err:
        keep_old(err, age)
    if new["citations"][0] < old["citations"][0] * 0.8:
        keep_old("the new total is far lower than the old one", age)
    new["updated"] = today.isoformat()
    json.dump(new, open("scholar.json", "w"), indent=2)
    print("Saved", new)
