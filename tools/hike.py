"""Weekend trail pick for the Events tab. Writes hike.js (and keeps trails.json and hike-history.json).

1. Trails: hiking and foot routes from OpenStreetMap (Overpass API) within 200 km of Citrusdal, 10-50 km long.
   The list is cached in trails.json and refreshed every 30 days.
2. Weather: Open-Meteo daily forecast (no key) for the coming Friday, Saturday and Sunday at each trail's start.
3. Pick: the best trail and day for hiking, skipping any trail recommended in the last 365 days.
   If every trail has been used within a year, the one used longest ago comes back first.
Each trail links to Waymarked Trails, where its GPX can be downloaded. Map data (c) OpenStreetMap contributors, ODbL.
Runs on GitHub Actions (.github/workflows/hike.yml). Standard library only."""
import json, math, os, sys, time, urllib.parse, urllib.request
from datetime import date, datetime, timedelta, timezone

HOME = (-32.589, 18.977)  # Citrusdal
RADIUS_KM, MIN_KM, MAX_KM = 200, 10, 50
SAST = timezone(timedelta(hours=2))
UA = {"User-Agent": "NodaOfficeTV/1.0 (github.com/PietV007/pietersetv)"}
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]


def http(url, data=None, timeout=180):
    req = urllib.request.Request(url, data=data, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read().decode("utf-8", "replace")
    try:
        return json.loads(body)
    except ValueError:
        raise RuntimeError("not JSON: " + " ".join(body[:200].split()))


def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def fetch_trails():
    q = """[out:json][timeout:170];
relation["type"="route"]["route"~"^(hiking|foot)$"]["name"](%f,%f,%f,%f);
out geom;""" % (HOME[0] - 1.85, HOME[1] - 2.2, HOME[0] + 1.85, HOME[1] + 2.2)
    last = None
    for url in OVERPASS:
        try:
            j = http(url, urllib.parse.urlencode({"data": q}).encode())
            break
        except Exception as e:
            last = e
            print("overpass failed at", url, e)
    else:
        raise last
    els = j.get("elements", [])
    print("overpass returned %d routes%s" % (len(els), (", remark: " + j["remark"]) if j.get("remark") else ""))
    out, skipped = [], []
    for el in els:
        t = el.get("tags", {})
        length, start = 0.0, None
        for m in el.get("members", []):
            g = m.get("geometry") if m.get("type") == "way" else None
            if not g:
                continue
            pts = [(p["lat"], p["lon"]) for p in g]
            if start is None:
                start = pts[0]
            for i in range(1, len(pts)):
                length += km(pts[i - 1], pts[i])
        if not start:
            continue
        given = t.get("distance", "").replace("km", "").replace(",", ".").strip()
        try:
            length = float(given) if given else length
        except ValueError:
            pass
        far = km(HOME, start)
        if not (MIN_KM <= length <= MAX_KM and far <= RADIUS_KM):
            skipped.append("%s %.1fkm %dkm-away" % (t.get("name"), length, far))
        if MIN_KM <= length <= MAX_KM and far <= RADIUS_KM:
            out.append({"id": el["id"], "name": t.get("name"), "km": round(length, 1), "from_km": round(far),
                        "lat": round(start[0], 4), "lon": round(start[1], 4),
                        "kind": "trail run or hike" if t.get("route") == "foot" else "hike"})
    out.sort(key=lambda x: x["name"])
    print("kept %d; examples skipped: %s" % (len(out), "; ".join(skipped[:15])))
    return out


def load(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default


def weekend(today):
    """Friday, Saturday and Sunday of this week (on Sat/Sun: the days of this weekend still to come)."""
    fri = today + timedelta(days=(4 - today.weekday()) % 7) if today.weekday() <= 4 else today - timedelta(days=today.weekday() - 4)
    days = [fri + timedelta(days=i) for i in range(3)]
    return fri, [d for d in days if d >= today]


def forecast(trails, days):
    """Daily weather per trail start, grouped by 0.25 degree cells to keep requests small."""
    cells = {}
    for t in trails:
        cells.setdefault((round(t["lat"] * 4) / 4, round(t["lon"] * 4) / 4), []).append(t)
    keys = list(cells)
    wx = {}
    for i in range(0, len(keys), 50):
        chunk = keys[i:i + 50]
        url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s&timezone=Africa%%2FJohannesburg&forecast_days=10"
               "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max"
               % (",".join(str(k[0]) for k in chunk), ",".join(str(k[1]) for k in chunk)))
        res = http(url, timeout=60)
        if isinstance(res, dict):
            res = [res]
        for k, r in zip(chunk, res):
            d = r["daily"]
            per = {}
            for n, ds in enumerate(d["time"]):
                per[ds] = {"code": d["weather_code"][n], "tmax": d["temperature_2m_max"][n], "tmin": d["temperature_2m_min"][n],
                           "rain": d["precipitation_sum"][n], "prob": d["precipitation_probability_max"][n], "wind": d["wind_speed_10m_max"][n]}
            for t in cells[k]:
                wx[t["id"]] = {ds.isoformat(): per.get(ds.isoformat()) for ds in days}
        time.sleep(1)
    return wx


def score(w):
    """Higher is better for a day on a trail: dry, 12-26 C, not windy."""
    if not w or w["tmax"] is None:
        return -999
    s = 100.0
    s -= (w["prob"] or 0) * 0.6
    s -= (w["rain"] or 0) * 6
    s -= max(0, w["tmax"] - 26) * 4      # Cederberg summers get very hot
    s -= max(0, 12 - w["tmax"]) * 3
    s -= max(0, (w["wind"] or 0) - 25) * 1.5
    if w["code"] in (95, 96, 99):
        s -= 40
    return round(s, 1)


def main(out="hike.js", trails_path="trails.json", hist_path="hike-history.json", extra_path="trails-extra.json"):
    now = datetime.now(SAST)
    today = now.date()
    cache = load(trails_path, {})
    fresh = cache.get("fetched") and (today - date.fromisoformat(cache["fetched"])).days < 30 and cache.get("trails")
    if not fresh:
        try:
            cache = {"fetched": today.isoformat(), "trails": fetch_trails()}
            json.dump(cache, open(trails_path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        except Exception as e:
            print("trail list refresh failed:", e)
            if not cache.get("trails"):
                return 1
    trails = [t for t in cache["trails"] if "urban" not in t["name"].lower()]
    for t in load(extra_path, {}).get("trails", []):
        if t.get("id") and t.get("name") and MIN_KM <= float(t.get("km", 0)) <= MAX_KM:
            far = round(km(HOME, (t["lat"], t["lon"])))
            if far <= RADIUS_KM:
                trails.append(dict(t, from_km=far))
    print("trails in range:", len(trails))
    if not trails:
        print("no trails found"); return 1
    fri, days = weekend(today)
    wx = forecast(trails, days)

    hist = load(hist_path, [])
    wk = fri.isoformat()
    hist = [h for h in hist if h["weekend"] != wk]  # this weekend's pick is redone with the newest forecast
    last = {}
    for h in hist:
        last[h["id"]] = max(last.get(h["id"], ""), h["weekend"])
    cutoff = (fri - timedelta(days=365)).isoformat()
    eligible = [t for t in trails if last.get(t["id"], "") < cutoff]
    if not eligible:  # every trail used within a year: oldest first
        oldest = min(last.values())
        eligible = [t for t in trails if last.get(t["id"]) == oldest]
    best = None
    for t in eligible:
        for d in days:
            w = (wx.get(t["id"]) or {}).get(d.isoformat())
            sc = score(w)
            key = (sc, -abs(t["km"] - 18), -t["from_km"])  # ties: about 18 km and closer to Citrusdal
            if best is None or key > best[0]:
                best = (key, t, d, w)
    if not best or best[0][0] <= -999:
        print("no usable forecast"); return 1
    _, t, d, w = best
    hist.append({"weekend": wk, "id": t["id"], "name": t["name"], "date": d.isoformat()})
    hist.sort(key=lambda h: h["weekend"])
    json.dump(hist, open(hist_path, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    doc = {"updated": now.strftime("%Y-%m-%d %H:%M"), "weekend": wk, "pool": len(trails), "eligible": len(eligible),
           "pick": dict(t, date=d.isoformat(), weather=w, link=t.get("link") or "GPX: hiking.waymarkedtrails.org/#route?id=%s" % t["id"]),
           "days": [{"date": x.isoformat(), "weather": (wx.get(t["id"]) or {}).get(x.isoformat())} for x in days]}
    open(out, "w", encoding="utf-8").write("/* Written by the weekend trail job (.github/workflows/hike.yml). Map data (c) OpenStreetMap contributors */\nvar HIKE = "
                                           + json.dumps(doc, ensure_ascii=False) + ";\n")
    print("pick:", t["name"], t["km"], "km,", d.isoformat(), w)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
