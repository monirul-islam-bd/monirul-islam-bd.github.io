
"""
Fetch Google Scholar citation metrics through SerpApi
and save them to scholar.json.

The script updates the data at most once per day.
If fetching fails, the previously saved data is preserved.
After 7 days without a successful update, the run fails.
"""

import datetime
import json
import os
import sys
import urllib.parse
import urllib.request

from zoneinfo import ZoneInfo

AUTHOR_ID = "PkpuXx8AAAAJ"
SINCE_YEAR = 2021
API_URL = "https://serpapi.com/search.json"


def parse(data):
    """Extract citation metrics from SerpApi JSON response."""

    if data.get("search_metadata", {}).get("status") != "Success":
        raise ValueError(
            data.get("error", "SerpApi request was unsuccessful")
        )

    table = data.get("cited_by", {}).get("table", [])

    if len(table) < 3:
        raise ValueError("Citation metrics not found in API response")

    since_key = f"since_{SINCE_YEAR}"

    try:
        citations = table[0]["citations"]
        h_index = table[1]["h_index"]
        i10_index = table[2]["i10_index"]

        result = {
            "since": SINCE_YEAR,
            "citations": [
                int(citations["all"]),
                int(citations[since_key])
            ],
            "h_index": [
                int(h_index["all"]),
                int(h_index[since_key])
            ],
            "i10_index": [
                int(i10_index["all"]),
                int(i10_index[since_key])
            ]
        }

    except (KeyError, TypeError, ValueError) as err:
        raise ValueError(
            "Unexpected citation data structure"
        ) from err

    if any(
        value < 0
        for key in ("citations", "h_index", "i10_index")
        for value in result[key]
    ):
        raise ValueError("Invalid negative citation metric")

    return result


def keep_old(reason, age):
    print(
        f"::warning::Keeping the old numbers, "
        f"{age} days old: {reason}"
    )
    sys.exit(1 if age >= 7 else 0)


if __name__ == "__main__":

    with open("scholar.json", encoding="utf-8") as f:
        old = json.load(f)

    today = datetime.datetime.now(
        ZoneInfo("Asia/Seoul")
    ).date()

    age = (
        today -
        datetime.date.fromisoformat(old["updated"])
    ).days

    if age <= 0:
        print("Today's numbers are already saved")
        sys.exit(0)

    api_key = os.environ.get("SERPAPI_KEY")

    if not api_key:
        keep_old("SERPAPI_KEY environment variable is missing", age)

    params = {
        "engine": "google_scholar_author",
        "author_id": AUTHOR_ID,
        "hl": "en",
        "api_key": api_key
    }

    url = API_URL + "?" + urllib.parse.urlencode(params)

    try:
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))

        new = parse(data)

    except Exception as err:
        keep_old(err, age)

    # Protect against an unexpectedly low citation count.
    if new["citations"][0] < old["citations"][0] * 0.8:
        keep_old(
            "The new total is far lower than the old one",
            age
        )

    new["updated"] = today.isoformat()

    with open("scholar.json", "w", encoding="utf-8") as f:
        json.dump(new, f, indent=2)

    print("Successfully saved Google Scholar metrics:")
    print(json.dumps(new, indent=2))
