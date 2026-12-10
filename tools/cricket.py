"""Fetch international (ICC) cricket matches from CricketData.org (CricAPI) and write cricket.js.
Runs on GitHub Actions (.github/workflows/cricket.yml). Needs the repository secret CRICKETDATA_KEY
(free account at https://cricketdata.org, 100 calls a day; this job uses about 2 per run).
Without the key it does nothing. Standard library only."""
import json, os, sys, urllib.request
from datetime import datetime, timezone, timedelta

SAST = timezone(timedelta(hours=2))
FULL = ["South Africa", "India", "Australia", "England", "New Zealand", "Pakistan", "Sri Lanka",
        "West Indies", "Bangladesh", "Afghanistan", "Ireland", "Zimbabwe"]
ASSOC = ["Netherlands", "Scotland", "Nepal", "United Arab Emirates", "UAE", "Oman", "Namibia",
         "United States of America", "USA", "Canada", "Hong Kong", "Papua New Guinea", "Uganda", "Kenya", "Italy", "Jersey"]
NATIONS = set(FULL + ASSOC)

def get(path, key, **params):
    q = "&".join("%s=%s" % (k, v) for k, v in params.items())
    url = "https://api.cricapi.com/v1/%s?apikey=%s&%s" % (path, key, q)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "NodaTV/1.0"}), timeout=25) as r:
        j = json.loads(r.read().decode("utf-8"))
    if j.get("status") != "success":
        raise RuntimeError("%s: %s" % (path, j.get("reason") or j.get("status")))
    info = j.get("info") or {}
    print("%s ok, hits today %s of %s" % (path, info.get("hitsToday"), info.get("hitsLimit")))
    return j.get("data") or []

def nation(t):
    t = (t or "").strip()
    for suf in (" Women", " Woman", " W", " Men", " U19", " A"):
        if t.endswith(suf):
            return t[: -len(suf)]
    return t

def international(m):
    teams = m.get("teams") or []
    return len(teams) == 2 and all(nation(t) in NATIONS for t in teams) and any(nation(t) in FULL for t in teams)

def when(m):
    s = m.get("dateTimeGMT") or (m.get("date") or "") + "T00:00:00"
    try:
        return datetime.fromisoformat(s.replace("Z", "")).replace(tzinfo=timezone.utc)
    except ValueError:
        return None

def slim(m):
    w = when(m)
    sc = []
    for s in m.get("score") or []:
        sc.append({"inning": s.get("inning", ""), "r": s.get("r"), "w": s.get("w"), "o": s.get("o")})
    return {"name": m.get("name", ""), "type": (m.get("matchType") or "").upper(), "status": m.get("status", ""),
            "venue": m.get("venue", ""), "teams": m.get("teams") or [], "score": sc,
            "start": w.astimezone(SAST).strftime("%Y-%m-%d %H:%M") if w else "",
            "sa": any(nation(t) == "South Africa" for t in (m.get("teams") or []))}

def main(out="cricket.js"):
    key = os.environ.get("CRICKETDATA_KEY", "").strip()
    if not key:
        print("No CRICKETDATA_KEY secret yet: nothing to do."); return 0
    now = datetime.now(timezone.utc)
    seen, live, recent, upcoming = set(), [], [], []
    current = get("currentMatches", key, offset=0)
    try:
        listing = get("matches", key, offset=0)
    except Exception as e:
        print("matches list failed:", e); listing = []
    for m in current + listing:
        mid = m.get("id") or m.get("name")
        if mid in seen or not international(m): continue
        seen.add(mid)
        w = when(m)
        started, ended = bool(m.get("matchStarted")), bool(m.get("matchEnded"))
        if started and not ended:
            live.append(slim(m))
        elif ended and w and now - w < timedelta(days=4):
            recent.append(slim(m))
        elif not started and w and timedelta(0) <= w - now < timedelta(days=14):
            upcoming.append(slim(m))
    key_fn = lambda x: (not x["sa"], x["start"])
    live.sort(key=key_fn); recent.sort(key=lambda x: x["start"], reverse=True); upcoming.sort(key=lambda x: x["start"])
    doc = {"updated": datetime.now(SAST).strftime("%Y-%m-%d %H:%M"), "live": live[:4], "recent": recent[:5], "upcoming": upcoming[:6]}
    print("live %d, recent %d, upcoming %d" % (len(live), len(recent), len(upcoming)))
    open(out, "w", encoding="utf-8").write("/* Written by the cricket job (.github/workflows/cricket.yml) */\nvar CRICKET = " + json.dumps(doc, ensure_ascii=False) + ";\n")
    return 0

if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
