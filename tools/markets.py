"""Fetch the last 30 days of daily prices for the markets listed in data.js and write markets.js.
Runs on GitHub Actions (see .github/workflows/markets.yml). Standard library only.
Source: Yahoo Finance chart data, with Stooq as a fallback. No API key needed."""
import csv, io, json, re, sys, time, urllib.request
from datetime import datetime, timezone, timedelta

UA = {"User-Agent": "Mozilla/5.0 (compatible; NodaTV/1.0)"}
SAST = timezone(timedelta(hours=2))

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "replace")

def codes(tv):
    """TradingView code (EXCHANGE:TICKER) -> (yahoo symbol, stooq symbol)."""
    ex, _, t = tv.upper().partition(":")
    if not t: ex, t = "", ex
    metals = {"XAUUSD": ("GC=F", "xauusd"), "XAGUSD": ("SI=F", "xagusd"), "XPTUSD": ("PL=F", "xptusd"), "XPDUSD": ("PA=F", "xpdusd")}
    if t in metals: return metals[t]
    if re.match(r"^[A-Z]{2,5}USDT?$", t) and ex in ("BITSTAMP", "COINBASE", "BINANCE", "KRAKEN", "BITFINEX", "CRYPTO", "GEMINI"):
        base = t[:-4] if t.endswith("USDT") else t[:-3]
        return (base + "-USD", base.lower() + "usd")
    if ex in ("NASDAQ", "NYSE", "AMEX", "NYSEARCA", "ARCA", "BATS"):
        return (t.replace(".", "-"), t.lower().replace(".", "-") + ".us")
    if ex == "JSE":
        return (t + ".JO", None)
    return (t, t.lower())

def yahoo(sym):
    j = json.loads(get("https://query1.finance.yahoo.com/v8/finance/chart/%s?range=1mo&interval=1d" % urllib.request.quote(sym)))
    r = j["chart"]["result"][0]
    pts = []
    for ts, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]):
        if c is not None:
            pts.append([datetime.fromtimestamp(ts, SAST).strftime("%Y-%m-%d"), round(float(c), 4)])
    meta = r.get("meta", {})
    live = meta.get("regularMarketPrice")
    if live and pts: pts[-1][1] = round(float(live), 4)
    cur = meta.get("currency") or "USD"
    if cur in ("ZAc", "GBp", "GBX"):  # JSE and London quote in cents/pence
        pts = [[d, round(v / 100, 4)] for d, v in pts]
        cur = {"ZAc": "ZAR"}.get(cur, "GBP")
    return pts, cur

def stooq(sym):
    rows = list(csv.DictReader(io.StringIO(get("https://stooq.com/q/d/l/?s=%s&i=d" % sym))))
    cut = (datetime.now(SAST) - timedelta(days=31)).strftime("%Y-%m-%d")
    return [[r["Date"], round(float(r["Close"]), 4)] for r in rows if r.get("Close") and r["Date"] >= cut], "USD"

def load_items(path):
    s = open(path, encoding="utf-8").read()
    d = json.loads(s[s.index("{"):s.rindex("}") + 1])
    m = d.get("markets") or {}
    return [x for x in m.get("items", []) if x.get("symbol")][:6]

def main(data_path="data.js", out_path="markets.js"):
    items, out, fails = load_items(data_path), [], []
    for x in items:
        y, s = codes(x["symbol"])
        pts, cur = [], "USD"
        for name, fn, sym in (("yahoo", yahoo, y), ("stooq", stooq, s)):
            if not sym: continue
            try:
                pts, cur = fn(sym)
                if len(pts) >= 2: break
            except Exception as e:
                fails.append("%s %s: %s" % (name, sym, e))
            time.sleep(1)
        cut = (datetime.now(SAST) - timedelta(days=30)).strftime("%Y-%m-%d")
        pts = [p for p in pts if p[0] >= cut]
        out.append({"label": x.get("label", ""), "group": x.get("group", ""), "symbol": x["symbol"], "currency": cur, "points": pts})
    ok = [o for o in out if len(o["points"]) >= 2]
    print("got %d of %d markets" % (len(ok), len(out)))
    for f in fails: print("  ", f)
    if not ok:
        print("Nothing fetched, keeping the old markets.js"); return 0
    # keep the old series for a market that failed this time
    try:
        old = open(out_path, encoding="utf-8").read()
        prev = {o["symbol"]: o for o in json.loads(old[old.index("{"):old.rindex("}") + 1])["items"]}
        for o in out:
            if len(o["points"]) < 2 and o["symbol"] in prev: o["points"] = prev[o["symbol"]]["points"]
    except Exception:
        pass
    doc = {"updated": datetime.now(SAST).strftime("%Y-%m-%d %H:%M"), "items": out}
    open(out_path, "w", encoding="utf-8").write("/* Written by the markets job (.github/workflows/markets.yml) */\nvar MARKETS = " + json.dumps(doc, ensure_ascii=False) + ";\n")
    return 0

if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
