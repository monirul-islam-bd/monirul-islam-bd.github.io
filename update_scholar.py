"""Reads the public Google Scholar profile once and saves the totals in scholar.json.
If Google blocks the request, the last saved numbers stay on the site."""
import datetime, json, re, sys, urllib.request
from zoneinfo import ZoneInfo

URL = "https://scholar.google.com/citations?user=PkpuXx8AAAAJ&hl=en"

def parse(html):
    n = [int(x) for x in re.findall(r'class="gsc_rsb_std"[^>]*>(\d+)<', html)]
    since = re.search(r">Since (\d{4})<", html)
    if len(n) != 6 or not since:
        raise ValueError("citation table not found (Google may have asked for a robot check)")
    return {"since": int(since[1]), "citations": n[0:2], "h_index": n[2:4], "i10_index": n[4:6]}

if __name__ == "__main__":
    try:
        with urllib.request.urlopen(URL, timeout=30) as r:
            new = parse(r.read().decode("utf-8", "replace"))
    except Exception as err:
        print(f"::warning::Scholar was not read, keeping the old numbers: {err}")
        sys.exit(0)
    old = json.load(open("scholar.json"))
    if new["citations"][0] < old["citations"][0] * 0.8:
        print("::warning::The new total is far lower than the old one, keeping the old numbers")
        sys.exit(0)
    new["updated"] = datetime.datetime.now(ZoneInfo("Asia/Seoul")).date().isoformat()
    json.dump(new, open("scholar.json", "w"), indent=2)
    print("Saved", new)
