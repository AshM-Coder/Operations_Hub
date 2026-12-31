"""Weekly operations check for a Notion workspace.

python ops_check.py export          saves everything to raw_data.json
python ops_check.py check           runs the rules, saves findings.md
python ops_check.py post brief.md   posts a reviewed brief to Notion
"""
import json, os, sys
from datetime import date, timedelta
from getpass import getpass
import requests

TODAY = date(2027, 2, 1)          # fixed, so the test gives the same answer every time
UNUSED_DAYS = 60                  # flag software not used for longer than this
NOTICE_WARNING_DAYS = 30          # flag notice deadlines this close

ID_FILE = "ids.json"              # remembers the IDs, so they are only asked for once

def get_ids():
    if os.path.exists(ID_FILE):
        with open(ID_FILE, encoding="utf-8") as f:
            return json.load(f)
    print("Enter the IDs from your copy of the Notion hub.")
    ids = {name: input(f"{name} ID: ").strip()
           for name in ["People", "Vendors", "Software", "Tasks"]}
    link = input("Hub page link: ").strip()
    ids["Hub page"] = link.split("?")[0].split("#")[0].replace("-", "")[-32:]
    with open(ID_FILE, "w", encoding="utf-8") as f:
        json.dump(ids, f, indent=1)
    return ids


SOURCES = get_ids()
HUB_PAGE_ID = SOURCES.pop("Hub page")    

API = "https://api.notion.com/v1"

# Ask for token
def headers():
    token = os.environ.get("NOTION_TOKEN") or getpass("Notion token: ")
    return {"Authorization": f"Bearer {token}", "Notion-Version": "2026-03-11",
            "Content-Type": "application/json"}


def fetch_rows(source_id, head):
    """Read every row of one database, a page of results at a time."""
    rows, cursor = [], None
    while True:
        body = {"page_size": 100}
        if cursor:
            body["start_cursor"] = cursor
        r = requests.post(f"{API}/data_sources/{source_id}/query", headers=head, json=body, timeout=30)
        if not r.ok:
            sys.exit(f"Notion said no ({r.status_code}): {r.text}")
        data = r.json()
        rows += data["results"]
        if not data.get("has_more"):
            return rows
        cursor = data["next_cursor"]


def simple(prop, names):
    """Turn Notion's nested JSON for one cell into a plain value."""
    kind = prop["type"]
    v = prop.get(kind)
    if kind in ("title", "rich_text"):
        return "".join(t["plain_text"] for t in v)
    if kind in ("select", "status"):
        return v["name"] if v else ""
    if kind == "date":
        return v["start"][:10] if v else ""
    if kind == "relation":
        return ", ".join(names.get(x["id"], "?") for x in v)
    if kind in ("formula", "rollup"):
        inner = v.get(v["type"])
        return inner["start"][:10] if isinstance(inner, dict) and "start" in inner else inner
    return v


def load():
    head = headers()
    raw = {name: fetch_rows(sid, head) for name, sid in SOURCES.items()}
    names = {}                    # page id -> title, so links can be shown as names
    for rows in raw.values():
        for row in rows:
            for p in row["properties"].values():
                if p["type"] == "title":
                    names[row["id"]] = simple(p, names)
    return {name: [{k: simple(p, names) for k, p in row["properties"].items()} for row in rows]
            for name, rows in raw.items()}


def day(text):
    """'2027-02-01' -> a date, or None if the cell is empty."""
    return date.fromisoformat(text) if text else None


# ---------------------------------------------------------------- 
# Automated Checks

def overdue_tasks(d):
    return [f"Task overdue: {t['Task']} was due {t['Due']}"
            for t in d["Tasks"]
            if t["Status"] != "Done" and day(t["Due"]) and day(t["Due"]) < TODAY]


def tools_owned_by_leavers(d):
    # Uses two databases: find who has left, then look for their names in Software
    left = {p["Name"] for p in d["People"] if p["Status"] == "Left"}
    return [f"Owner has left: {s['Tool']} still belongs to {s['Owner']}"
            for s in d["Software"] if s["Owner"] in left]


def software_without_owner(d):
    return [f"No owner: {s['Tool']}"
            for s in d["Software"] if not s["Owner"]]


def unused_software(d):
    return [f"Not used for {(TODAY - day(s['Last used'])).days} days: {s['Tool']}"
            for s in d["Software"]
            if day(s["Last used"]) and (TODAY - day(s["Last used"])).days > UNUSED_DAYS]


def notice_deadlines(d):
    found = []
    for v in d["Vendors"]:
        if not v["Contract end"] or v["Notice days"] is None:
            continue
        deadline = day(v["Contract end"]) - timedelta(days=v["Notice days"])
        if deadline < TODAY:
            found.append(f"Notice deadline missed: {v['Vendor']} was {deadline}")
        elif deadline <= TODAY + timedelta(days=NOTICE_WARNING_DAYS):
            found.append(f"Notice deadline coming up: {v['Vendor']} is {deadline}")
    return found


def tasks_owned_by_leavers(d):
    left = {p["Name"] for p in d["People"] if p["Status"] == "Left"}
    return [f"Task owner has left: {t['Task']} is assigned to {t['Owner']}"
            for t in d["Tasks"] if t["Status"] != "Done" and t["Owner"] in left]


def joiners_without_manager(d):
    return [f"New joiner has no manager: {p['Name']} starts {p['Start date']}"
            for p in d["People"] if p["Status"] == "Starting" and not p["Manager"]]


def manager_has_left(d):
    left = {p["Name"] for p in d["People"] if p["Status"] == "Left"}
    return [f"Manager has left: {p['Name']} reports to {p['Manager']}"
            for p in d["People"] if p["Status"] != "Left" and p["Manager"] in left]


def joiners_without_task(d):
    # Someone else prepares for a new joiner, so look for their name in the task title
    return [f"Nothing prepared for new joiner: {p['Name']} starts {p['Start date']}"
            for p in d["People"]
            if p["Status"] == "Starting" and not any(p["Name"] in t["Task"] for t in d["Tasks"])]


RULES = [
    overdue_tasks,
    tools_owned_by_leavers,
    software_without_owner,
    unused_software,
    notice_deadlines,
    tasks_owned_by_leavers,
    joiners_without_manager,
    manager_has_left,
    joiners_without_task,
]


def check(d):
    return [line for rule in RULES for line in rule(d)]


def post(path):
    text = open(path, encoding="utf-8").read()
    body = {"parent": {"page_id": HUB_PAGE_ID},
            "properties": {"title": {"title": [{"type": "text", "text": {"content": f"Operations brief, {TODAY}"}}]}},
            "markdown": text}
    r = requests.post(f"{API}/pages", headers=headers(), json=body, timeout=30)
    print("Posted to Notion" if r.ok else f"Notion said no ({r.status_code}): {r.text}")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "export":
        data = load()
        with open("raw_data.json", "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, ensure_ascii=False)
        print({k: len(v) for k, v in data.items()}, "rows saved to raw_data.json")
    elif command == "check":
        found = check(load())
        with open("findings.md", "w", encoding="utf-8") as f:
            f.write("\n".join("- " + x for x in found))
        print("\n".join(found) or "Nothing found")
        print(len(found), "findings saved to findings.md")
    elif command == "post" and len(sys.argv) > 2:
        post(sys.argv[2])
    else:
        print(__doc__)