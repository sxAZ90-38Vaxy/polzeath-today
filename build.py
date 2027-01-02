#!/usr/bin/env python3
"""Build polzeath.today: turns data.json + the content below into static HTML pages.
Run after every data.json update:  python3 build.py
"""
import json, html, datetime, math, os, re, hashlib, urllib.parse
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = "https://polzeath.today"
# Live beach car park count, read straight from the camera's MQTT broker (EMQX Cloud).
# Fill in once the camera is publishing; an empty url keeps the badge hidden.
# The login here must be the broker's READ-ONLY (subscribe-only) account: it is visible to anyone.
CARPARK = {"url": "", "user": "", "pass": "", "topic": "polzeath/carpark/count", "status_topic": "polzeath/carpark/connection",
           "capacity": 120, "bands": [0.35, 0.65, 0.85]}
NAME = "Polzeath today"
UK = ZoneInfo("Europe/London")
D = json.load(open(os.path.join(ROOT, "data.json")))
try:
    JOBS = json.load(open(os.path.join(ROOT, "jobs.json")))  # edited by hand; expired jobs drop off automatically
except Exception:
    JOBS = []
NOW = datetime.datetime.now(UK)
VER = {f: hashlib.md5(open(os.path.join(ROOT, "assets", f), "rb").read()).hexdigest()[:8] for f in ("site.css", "app.js", "pol.js")}
TODAY = NOW.date().isoformat()
# Backup data collected on GitHub without Claude (tools/backup.py). Each part counts only if it was collected today.
try:
    BACKUP = {k: v for k, v in json.load(open(os.path.join(ROOT, "backup.json"))).items() if isinstance(v, dict) and v.get("date") == TODAY}
except Exception:
    BACKUP = {}
def forecast_current(f):
    """True if the 7 days start today. A forecast with days cut off the front is an old one."""
    d = [x["date"] for x in f.get("days", [])]
    return bool(d) and d[0] == TODAY and d[-1] >= (NOW.date() + datetime.timedelta(days=6)).isoformat()
for k in ("met", "forecast"):  # the Met Office page read by GitHub, then Open-Meteo
    if not forecast_current(D["forecast"]) and forecast_current(BACKUP.get(k, {})):
        D["forecast"] = {"source": BACKUP[k]["source"], "backup": TODAY, "days": BACKUP[k]["days"]}
if D["tides"]["date"] != TODAY and BACKUP.get("tides"):
    D["tides"] = {**D["tides"], **BACKUP["tides"]}
# Weekly regulars. The next date is added to the events automatically, skipping any date the venue already has something else on in data.json.
# weekday: Monday is 0. "until" is the last date the venue has published, so an old listing drops off by itself: check with them and extend it.
WEEKLY = [
 {"weekday": 2, "time": "20:00", "title": "Charity quiz night", "where": "The Oystercatcher, Polzeath", "until": "2027-03-22", "every": "Every Wednesday, 8pm",
  "text": "Weekly quiz in aid of a different charity each month. £2 per person; booking essential (01208 862371).", "url": "https://www.oystercatcherpolzeath.co.uk/whats-on"},
]
WEEKLY = [w for w in WEEKLY if w["until"] >= TODAY]
for w in WEEKLY:
    for n in range(28):
        d = NOW.date() + datetime.timedelta(days=n); iso = d.isoformat()
        if d.weekday() != w["weekday"] or iso > w["until"] or any(x["date"] == iso and x["where"] == w["where"] for x in D["events"]): continue
        D["events"].append({"date": iso, **{k: w[k] for k in ("time", "title", "where", "text", "url")}})
        break
D["events"].sort(key=lambda x: (x["date"], x.get("time", "")))
def weekly_html():
    if not WEEKLY: return ""
    return "<h2>Every week</h2><ul>" + "".join(f'<li><b>{e(w["title"])}</b> <span class="mut">{e(w["every"])} · {e(w["where"])}</span><br>{e(w["text"])} <a href="{e(w["url"])}">Details</a></li>' for w in WEEKLY) + "</ul>"
FC_BACKUP = "open-meteo" in D["forecast"]["source"]
FC_NAME = "Open-Meteo" if FC_BACKUP else "the Met Office"
MET_URL = "https://weather.metoffice.gov.uk/forecast/gbux8nu67"
BIG_WAVES = 2.5  # metres offshore: at or above this, the site shows its own caution when there is no Met Office beach warning for today
e = lambda s: html.escape(str(s if s is not None else ""), quote=True)

def day(s): return datetime.date.fromisoformat(s)
def nice(s, fmt="%A %-d %B"): return day(s).strftime(fmt)

NAV = [("", "Today"), ("surf", "Surf"), ("weather", "Weather"), ("tides", "Tides"), ("whats-on", "What's on"), ("news", "News"),
       ("dogs", "Dogs"), ("lifeguards", "Lifeguards & safety"), ("getting-here", "Parking & travel"),
       ("walks", "Walks"), ("eat-drink", "Eat & drink"), ("jobs", "Jobs"), ("community", "Community"), ("history", "History"), ("have-your-say", "Have your say"), ("about", "About")]

BUS96 = {"from": "2026-12-09", "checked": "December 2026", "stale_after": "2027-03-31",
         "to_wadebridge": ["07:51", "09:26", "10:50", "12:52", "14:16", "16:01", "17:20", "19:01"],  # Polzeath Beach, Mon–Fri
         "from_wadebridge": ["09:46", "12:04", "14:04", "15:44", "18:16"]}  # arrive Polzeath Beach, Mon–Fri
def sea_warnings():
    """Today's sea and weather warnings as plain text, from the same places as alerts_html(). Used by pol.js."""
    out = [x["text"] for x in D.get("alerts", []) if x["date"] == TODAY]
    b = BACKUP.get("beach") or {}
    if not out and b.get("warning"): out.append("Met Office beach safety warning: " + b["warning"])
    w = BACKUP.get("waves", {}).get("max")
    if not out and w is not None and w >= BIG_WAVES: out.append(f"Large waves are forecast today, up to about {w:.1f} m offshore.")
    return out
def pol_data():
    """What Pol the dolphin (assets/pol.js) needs besides SITE_DATA."""
    return {"date": TODAY, "warn": sea_warnings(), "v": SEARCH_V, "bus": {"out": BUS96["to_wadebridge"][-1], "stale": TODAY > BUS96["stale_after"], "sunday": BUS96.get("sunday", False)}}
SEARCH_V = hashlib.md5((TODAY + str(D["updated"])).encode()).hexdigest()[:8]

# ---------- page shell ----------
def page(slug, title, desc, body, schema=None, head_title=None):
    url = f"{SITE}/{slug + '/' if slug else ''}"
    nav = "".join(f'<a href="/{s + "/" if s else ""}"{" aria-current=page" if s == slug else ""}>{e(l)}</a>' for s, l in NAV)
    foot = "".join(f'<a href="/{s + "/" if s else ""}">{e(l)}</a>' for s, l in NAV)
    crumbs = [{"@type": "ListItem", "position": 1, "name": NAME, "item": SITE + "/"}]
    if slug: crumbs.append({"@type": "ListItem", "position": 2, "name": head_title or title, "item": url})
    graph = [{"@type": "BreadcrumbList", "itemListElement": crumbs}] + (schema or [])
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")
    data = json.dumps(D, ensure_ascii=False).replace("</", "<\\/")
    upd = datetime.datetime.fromisoformat(D["updated"].replace("Z", "+00:00")).astimezone(UK)
    full = title if not slug else f"{title} | {NAME}"
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(full)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{NAME}">
<meta property="og:title" content="{e(full)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}">
<meta name="theme-color" content="#0d4a5c">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="apple-touch-icon" href="/assets/icons/apple-touch-icon.png">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="Polzeath"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/icons/favicon-32.png"><link rel="icon" type="image/svg+xml" href="/assets/icons/icon.svg">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@600;800&family=Source+Sans+3:wght@400;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/site.css?v={VER['site.css']}">
<script type="application/ld+json">{ld}</script>
</head>
<body>
<div id="offline" class="offline" hidden>You’re offline. Showing what was saved when you last visited (updated {upd.strftime("%a %-d %b, %H:%M")}). Tides, safety info and taxi numbers still work.</div>
<nav class="top" aria-label="Main"><div class="w"><a class="brand" href="/">Polzeath today</a><div class="links">{nav}</div></div></nav>
<main>
{body}
</main>
<footer><div class="w">
<nav aria-label="All pages">{foot}</nav>
<p>An independent guide to Polzeath, Cornwall. Forecast from {FC_NAME}; tide predictions for Padstow; events and news gathered from public sources with links to each. Last refreshed {upd.strftime('%A %-d %B %Y, %H:%M')}. <a href="/about/#disclaimer">Disclaimer</a>.</p>
<p>© 2026 Polzeath Today. Site design and artwork. Please ask before reusing.</p>
</div></footer>
<div id="toast" role="status" aria-live="polite"></div>
<script>window.SITE_DATA={data};window.CARPARK={json.dumps(CARPARK)};window.POL={json.dumps(pol_data(), ensure_ascii=False).replace("</", "<")};</script>
<script src="/assets/app.js?v={VER['app.js']}" defer></script><script src="/assets/pol.js?v={VER['pol.js']}" defer></script>
</body>
</html>
"""

def phead(title, lead, crumb=True):
    c = f'<div class="crumbs"><a href="/">Polzeath today</a> › {e(title)}</div>' if crumb else ""
    return f'<header class="phead"><div class="w">{c}<h1>{e(title)}</h1><p class="lead">{lead}</p><div class="acts"><button type="button" class="btn share" data-title="{e(title)}">Share</button></div></div></header>'

def faq(items):
    """items: list of (question, answer_html, answer_text)"""
    h = "".join(f'<details class="faq" open><summary>{e(q)}</summary><p>{a}</p></details>' for q, a, _ in items)
    s = {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": t}} for q, _, t in items]}
    return h, s

# ---------- shared data views ----------
ICONS = {"sun": '<circle cx="22" cy="22" r="9" fill="#f6b73c"/>',
 "partcloud": '<circle cx="16" cy="16" r="8" fill="#f6b73c"/><path d="M12 34h20a7 7 0 0 0 0-14 9 9 0 0 0-17 2 6 6 0 0 0-3 12z" fill="#9fb7c4"/>',
 "cloud": '<path d="M9 32h24a8 8 0 0 0 0-16 10 10 0 0 0-19 3 6.5 6.5 0 0 0-5 13z" fill="#9fb7c4"/>',
 "rain": '<path d="M9 26h24a8 8 0 0 0 0-16 10 10 0 0 0-19 3 6.5 6.5 0 0 0-5 13z" fill="#7d97a6"/><path d="M14 30l-3 7M22 30l-3 7M30 30l-3 7" stroke="#127189" stroke-width="3" stroke-linecap="round"/>',
 "showers": '<circle cx="30" cy="12" r="6" fill="#f6b73c"/><path d="M9 26h22a7 7 0 0 0 0-14 9 9 0 0 0-17 2 6 6 0 0 0-5 12z" fill="#9fb7c4"/><path d="M16 30l-2 6M24 30l-2 6" stroke="#127189" stroke-width="3" stroke-linecap="round"/>',
 "wind": '<path d="M6 16h22a5 5 0 1 0-5-5M6 24h28a5 5 0 1 1-5 5M6 32h16" stroke="#7d97a6" stroke-width="3" fill="none" stroke-linecap="round"/>'}

def week_html():
    days = [x for x in D["forecast"]["days"] if x["date"] >= TODAY]
    if not days: return '<p class="mut">The forecast is being refreshed.</p>'
    out = []
    for x in days:
        lbl = "Today" if x["date"] == TODAY else day(x["date"]).strftime("%a %-d")
        g = f'<br>Gusts {e(x["gust"])} mph {e(x.get("wind", ""))}' if x.get("gust") else ""
        out.append(f'<div class="day{" today" if x["date"] == TODAY else ""}" data-date="{e(x["date"])}"><b>{lbl}</b><svg viewBox="0 0 44 44" aria-hidden="true">{ICONS.get(x.get("icon"), ICONS["cloud"])}</svg>'
                   f'<div class="t">{e(x["max"])}°<i> / {e(x["min"])}°</i></div><p>{e(x["summary"])}{g}</p></div>')
    return '<div class="week">' + "".join(out) + "</div>"

def tide_model(ev):
    pts = []
    for x in ev:
        h, m = map(int, x["time"].split(":")); pts.append((h * 60 + m, float(x["height"])))
    if len(pts) < 2: return None
    per = 12.42 * 60 / 2
    ext = [(pts[0][0] - per, pts[1][1])] + pts + [(pts[-1][0] + per, pts[-2][1])]
    def f(t):
        for (a, ah), (b, bh) in zip(ext, ext[1:]):
            if a <= t <= b:
                k = (t - a) / (b - a); return ah + (bh - ah) * (1 - math.cos(math.pi * k)) / 2
        return None
    return f

def tide_svg(T, W=720, H=240, light=True):
    f = tide_model(T["events"])
    if not f: return ""
    pts = [(m / 1440 * W, H - 30 - (f(m) / 7.5) * (H - 50)) for m in range(0, 1441, 10) if f(m) is not None]
    p = " ".join(("L" if i else "M") + f"{x:.1f} {y:.1f}" for i, (x, y) in enumerate(pts))
    ink = "#a9cbd4" if light else "#4b6470"
    ax = "".join(f'<line x1="{h/24*W:.0f}" x2="{h/24*W:.0f}" y1="0" y2="{H-24}" stroke="currentColor" stroke-opacity=".15"/>'
                 f'<text x="{min(max(h/24*W,16),W-16):.0f}" y="{H-6}" text-anchor="middle" fill="{ink}" font-size="13">{h%24:02d}:00</text>' for h in range(0, 25, 6))
    marks = "".join(f'<circle cx="{(int(x["time"][:2])*60+int(x["time"][3:]))/1440*W:.1f}" cy="{H-30-(float(x["height"])/7.5)*(H-50):.1f}" r="4" fill="currentColor"/>' for x in T["events"])
    return (f'<svg class="tidesvg" viewBox="0 0 {W} {H}" data-date="{e(T["date"])}" data-w="{W}" data-h="{H}" role="img" aria-label="Tide height through the day at Padstow, {e(nice(T["date"]))}">'
            f'{ax}<path d="{p} L{W} {H-24} L0 {H-24}Z" fill="#127189" opacity=".55"/><path d="{p}" fill="none" stroke="currentColor" stroke-width="2.5"/>{marks}</svg>')

def tide_list(T):
    return '<div class="tlist">' + "".join(f'<div><span>{"High water" if x["type"]=="high" else "Low water"}</span><b>{e(x["time"])}</b><span>{float(x["height"]):.2f} m</span></div>' for x in T["events"]) + "</div>"

def events_list(limit=None):
    ev = sorted([x for x in D["events"] if (x.get("endDate") or x["date"]) >= TODAY], key=lambda x: x["date"])
    if limit: ev = ev[:limit]
    if not ev: return '<p class="mut">Nothing listed just now. New events are added each morning as they are announced.</p>', []
    out, schema = [], []
    for x in ev:
        ongoing = x["date"] < TODAY
        d = day(TODAY if ongoing else x["date"])
        until = f' · until {nice(x["endDate"], "%-d %b")}' if x.get("endDate") and x["endDate"] != x["date"] else ""
        more = (f' <a href="{e(x["url"])}">Details</a>' if x.get("url") else "") + f' <button type="button" class="linkbtn share" data-title="{e(x["title"])} · {e(nice(x["date"], "%a %-d %b"))}{(" " + e(x["time"])) if x.get("time") and x["time"][0].isdigit() else ""}" data-url="{SITE}/whats-on/">Share</button>'
        out.append(f'<article data-ends="{e(x.get("endDate") or x["date"])}"><div class="cal"><b>{"Now" if ongoing else d.day}</b><span>{"on" if ongoing else d.strftime("%b")}</span></div>'
                   f'<div><h3>{e(x["title"])}</h3><div class="small mut">{e(x.get("time",""))} · {e(x.get("where",""))}{until}</div><p>{e(x.get("text",""))}{more}</p></div></article>')
        s = {"@type": "Event", "name": x["title"], "startDate": x["date"], "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
             "eventStatus": "https://schema.org/EventScheduled", "description": x.get("text", ""),
             "location": {"@type": "Place", "name": x.get("where", "Polzeath"), "address": {"@type": "PostalAddress", "addressLocality": "Polzeath", "addressRegion": "Cornwall", "addressCountry": "GB"}}}
        if x.get("endDate"): s["endDate"] = x["endDate"]
        if x.get("url"): s["url"] = x["url"]
        schema.append(s)
    return '<div class="ev">' + "".join(out) + "</div>", schema

NEWS_DAYS = 60  # older stories drop off by themselves
def news_list(limit=15):
    oldest = (NOW.date() - datetime.timedelta(days=NEWS_DAYS)).isoformat()
    n = sorted([x for x in D["news"] if x["date"] >= oldest], key=lambda x: x["date"], reverse=True)[:limit]
    if not n: return '<p class="mut">No news yet.</p>'
    return '<div class="news">' + "".join(f'<a href="{e(x["url"])}"><time datetime="{e(x["date"])}">{nice(x["date"], "%-d %b %Y")}</time><div><h3>{e(x["title"])}</h3><span>{e(x["source"])}</span></div></a>' for x in n) + "</div>"

# ---------- content ----------
# (name, distance and grade, description, links [(label, url)], car park for directions). Distances from the National Trust and South West Coast Path.
WALKS = [
 ("Pentire Point and The Rumps", "3.4 miles round · moderate · 2 to 3 hours", "A circuit of the headland from the National Trust car park at Pentireglaze, or join it at the beach in New Polzeath. Follow the coast path to Pentire Point and the Iron Age cliff fort on The Rumps. Look out for seals, and for Newland island off the point. There are steps, cliff edges and mud after rain.",
  [("Route and map", "https://www.nationaltrust.org.uk/visit/cornwall/pentire/pentire-headland-walk")], "Pentireglaze National Trust Car Park, Pentire PL27 6QY"),
 ("Daymer Bay and St Enodoc Church", "3 to 4 miles round · easy", "South along the coast path past Greenaway to Daymer Bay, then across the golf course to St Enodoc Church, which spent centuries half buried in the dunes. Sir John Betjeman is buried in its churchyard. You can start from the village or from Daymer Bay.",
  [], "Daymer Bay Car Park, Trebetherick PL27 6SA"),
 ("Lundy Bay and Port Quin", "3.75 miles round · moderate · about 2 hours", "Clifftops, a sheltered cove and the tiny hamlet of Port Quin, on a circuit from the Lundy Bay car park. Expect steep slopes, steps, stiles and mud after rain, so wear sturdy shoes. To walk there and back from Polzeath along the coast path is much longer.",
  [("Route and map", "https://www.nationaltrust.org.uk/visit/cornwall/pentire/lundy-bay-and-port-quin-walk")], "Lundy Bay Car Park, PL27 6QZ"),
 ("Over the dunes to Rock, then the ferry", "About 3 miles one way · easy", "From Polzeath past Daymer Bay, along the estuary shore and over the dunes to Rock, then take the passenger ferry across to Padstow. The ferry only runs in the daytime, the last boat back is much earlier in winter, and it takes cards only. Check the times before you set off, so you aren’t stranded in Padstow.",
  [("Ferry times", "https://padstow-harbour.co.uk/ferry/"), ("This stretch of the coast path", "https://www.southwestcoastpath.org.uk/walksdb/149/")], ""),
]
# (name, side of the village, description): Sites of Special Scientific Interest, shown on the community page
SSSI = [
 ("Pentire Peninsula", "North of the village", "Protected for its rocks, cliff-nesting seabirds and rare plants. Most of the seabirds nest on The Mouls, the island just offshore. Field eryngo, autumn squill and rock sea lavender grow close to the paths."),
 ("Trebetherick Point", "South of the village", "A raised beach left by higher seas before the last ice age, with wind-blown sand above it that has hardened into rock. Geologists still argue about how its layer of boulders got there. The grassland on top is protected too."),
 ("Rock Dunes", "Daymer Bay to Rock", "Sand dunes and the grassland of Brea Hill, home to scarce plants such as balm-leaved figwort, with fossil-bearing slates at Daymer Bay."),
]
# (name, where, description, links [(label, url)], place for directions or "", optional (last day to show, notice)). Checked against each place's own site, December 2026.
EAT = [
 ("Surfside", "On the beach", "Restaurant and Rum Bar right on the sand, with more than 90 rums, sunset views, a BBQ boat and a year-round programme of live music and DJs.",
  [("Website", "https://www.surfsidepolzeath.co.uk/"), ("Book a table", "https://www.surfsidepolzeath.co.uk/make-a-booking/")], "Surfside, Polzeath"),
 ("Beach Box Café", "On the beach", "Open all year for breakfast rolls, smoothie bowls, hot chocolates, cakes and coffee, eaten outdoors. Dogs welcome.",
  [("Website", "https://www.beachboxcornwall.co.uk/our-cafes/polzeath-beach/"), ("Opening times", "https://www.beachboxcornwall.co.uk/beach-box-cafe-opening-hours/")], "Beach Box Cafe, Polzeath"),
 ("Flo’s Kitchen", "Dunders Hill, near the seafront", "Family-run deli, bakery and shop: salad pots, deli subs, fresh bread, cakes and coffee. There’s a second Flo’s in Trebetherick, in the old Trebetherick Stores, with groceries and a small café.",
  [("Website", "https://www.floskitchenpolzeath.co.uk/"), ("Opening times", "https://www.floskitchenpolzeath.co.uk/contact/"), ("Trebetherick shop", "https://www.floskitchenpolzeath.co.uk/locations/flos-kitchen-trebetherick/")], "Flo's Kitchen, Polzeath PL27 6SR"),
 ("YoCoast", "The Parade, seafront", "Café and frozen yoghurt bar with loaded nachos, hot dogs, jacket potatoes, barista coffee and iced drinks, plus beer and wine. There’s more than food: a five-level soft play for younger children (book ahead; under-1s go free) and a walk-in arcade for all ages, with air hockey, dance mats and VR.",
  [("Website and opening times", "https://yocoast.co.uk/"), ("Book soft play", "https://wannabook.online/booking/yocoast")], "YoCoast, Polzeath PL27 6SR"),
 ("The Atlantic", "New Polzeath", "Bar and restaurant at Polzeath Beach House, overlooking the sea: Italian-inspired food, 20-inch pizzas and Sunday roasts, with live music on some evenings. Dogs welcome.",
  [("Website", "https://atlanticbarandkitchen.com/"), ("Opening times", "https://atlanticbarandkitchen.com/contact/"), ("Book a table", "https://atlanticbarandkitchen.com/book-a-table/")], "The Atlantic Bar and Kitchen, New Polzeath PL27 6UG",
  ("2027-01-27", "Closed Monday 11 to Wednesday 20 January, and Monday 25 to Wednesday 27 January 2027.")),
 ("The Oystercatcher", "Polzeath", "St Austell Brewery pub with rooms, serving food through the day, with a charity quiz on Wednesdays and midweek supper offers (the offers pause over Christmas and New Year).",
  [("Website", "https://www.oystercatcherpolzeath.co.uk/"), ("Opening times", "https://www.oystercatcherpolzeath.co.uk/visit-us")], "The Oystercatcher, Polzeath PL27 6TG"),
 ("The Waterfront", "Polzeath", "Bar, grill and restaurant overlooking the beach, family and dog friendly, with a weekly Thai night and takeaway.",
  [("Website and opening times", "https://www.waterfrontpolzeath.co.uk/")], "The Waterfront, Beach Road, Polzeath PL27 6SP",
  ("2027-02-10", "Closing for the winter after Sunday 10 January, and reopening on Thursday 11 February 2027.")),
 ("The Cracking Crab", "Polzeath", "Seafood restaurant and café with views over the surf: coffee, cakes and ice cream by day, fish and steaks for lunch and dinner.",
  [("Website and opening times", "https://crackingcrab.co.uk/"), ("Book a table", "https://crackingcrab.co.uk/reservations/")], "The Cracking Crab, Polzeath PL27 6TD"),
 ("Tubestation", "Polzeath", "Church in a converted chapel with a café and co-working space on Tuesdays (10am–3pm, cakes and barista coffee) and monthly creative gatherings.",
  [("Website", "http://www.tubestation.org/")], "Tubestation, Polzeath"),
 ("The Mowhay", "Trebetherick", "Restaurant and art gallery a short way from the village, cooking dishes from around the world with local seafood and meat. It closes for parts of the winter, so check before you go.",
  [("Website and opening times", "https://www.themowhay.com/"), ("Book a table", "https://www.themowhay.com/bookings")], "The Mowhay, Trebetherick PL27 6SE"),
 ("St Moritz Hotel", "Trebetherick", "Hotel with the Brasserie for seasonal, local food (breakfast and dinner), a café, Sunday roasts, afternoon tea and Fish & Chips Fridays. In winter the Brasserie closes from after breakfast on Monday until breakfast on Thursday. Anyone can book the tennis courts by the hour. The indoor pool, and the outdoor pool in season, are for hotel guests and members.",
  [("Restaurant and opening times", "https://stmoritzhotel.co.uk/dine/"), ("Pools, gym and tennis", "https://stmoritzhotel.co.uk/leisure-pools-gym-wellness-facilities/")], "St Moritz Hotel, Trebetherick PL27 6SD"),
 ("Village shops", "Seafront", "A convenience store, surf shops for wetsuits, boards and beach kit, and a couple of clothes shops.", [], ""),
]
ORGS = [
 ("St Minver Highlands Parish Council", "https://stminverhighlands-pc.gov.uk/", "The parish council for Polzeath: meetings, planning applications, and the beach ranger service."),
 ("St Minver Lowlands Parish Council", "https://www.stminverlowlands-pc.gov.uk/", "Covers Rock and Trebetherick next door."),
 ("Polzeath Marine Conservation Group", "https://www.polzeathmarineconservation.com/", "Volunteers who run the Marine Centre opposite the beach car park, with rock pool rambles, beach cleans and wildlife recording."),
 ("Polzeath Surf Life Saving Club", "https://register-of-charities.charitycommission.gov.uk/en/charity-search/-/charity-details/1044042/full-print", "Lifesaving training and competition on the beach for ages 8 and over."),
 ("Polzeath Village CIC", "https://www.polzeathvillage.co.uk/", "Community interest company helping to preserve the future of Polzeath, working alongside the Polzeath Beach Management Group. Holds drop-in events on village plans such as Coronation Gardens, and posts beach ranger updates on its website."),
 ("Polzeath Area Residents Association", "https://www.facebook.com/groups/650786701200923/", "Known as PARA. Membership is open to anyone with an interest in the community. This links to its Facebook group."),
 ("St Minver Community Hub", "https://stminvercommunityhub.lemonbooking.com/page/events", "Community centre at Trewint Playing Fields. Regular sessions include Monday evening yoga, boxing-inspired fitness for over 50s and the Senior Circle social group. See its events calendar for dates."),
 ("Polzeath Together", "https://www.pztogether.co.uk/", "Campaign for looking after the beach and respecting the people who share it, backed by the councils, emergency services and local businesses."),
 ("Making Space for Sand: Polzeath", "https://www.makingspaceforsand.co.uk/locations/polzeath/", "Cornwall Council’s project on sand, dunes and the changing coast, with a page about Polzeath."),
 ("St Minver Link", "https://www.stminverlink.org/", "Volunteer-run community magazine for the parishes east of the Camel Estuary, with local news and events; £2 in local shops."),
 ("RNLI lifeguards at Polzeath", "https://rnli.org/find-my-nearest/lifeguarded-beaches/polzeath-beach", "Seasonal beach lifeguards; Rock RNLI lifeboat station covers the estuary."),
 ("National Trust: Pentire", "https://www.nationaltrust.org.uk/visit/cornwall/pentire", "The headland, farmland and coast north of the village, with a café and events through the year."),
]
SURF_HIRE = [
 ("Wavehunters", "https://www.wavehunters.co.uk/surf-lessons-cornwall/", "Surf school on Polzeath beach since 2002: group and private surf lessons for all ages and abilities, kids' sessions and stand-up paddleboarding, plus board and wetsuit hire."),
 ("Surf's Up Surf School", "https://www.surfsupsurfschool.com/", "Family-run school that has taught on Polzeath beach since 1995, from first lessons to video coaching, with a local kids' Boardriders club."),
 ("George's Surf School", "https://www.georgessurfschool.com/", "Private lessons, small-group coaching and immersive courses, plus ladies' and gentlemen's surf clubs. Meets opposite the beach car park, below the Tubestation."),
 ("Busty Moo's Magic Surf Hire", "https://www.google.com/maps/search/?api=1&query=Busty+Moo%27s+Magic+Surf+Hire+Polzeath&hl=en-GB", "Board and wetsuit hire at the entrance to the beach car park, at the end of the shared drive to the Galleon and Polzeath House."),
]
HISTORY = [
 ("About 10,000 years ago", "As the last ice age ended, rising seas flooded the valley of the River Camel and formed today’s estuary. A forest that later grew at Daymer Bay was drowned and buried in sand; its stumps still appear after big storms."),
 ("Bronze Age", "People raised burial mounds on the hills above the village, including Tinners Hill."),
 ("Iron Age", "The Rumps, the twin-headed promontory beyond Pentire Point, was fortified as a cliff castle, probably around 100 BC. Its ramparts still show in the turf."),
 ("Roman times", "A hoard of Roman bronze coins found in New Polzeath in 2025 suggests this side of the estuary was part of a busy trading route."),
 ("1337", "The Duchy of Cornwall granted the right to run the Black Tor ferry between Padstow and Rock, the same crossing that runs today."),
 ("1580s–1856", "Lead and silver were mined at Pentire and Pentireglaze, with ore loaded onto sailing barges straight off the beach at high tide. Rising pumping costs and falling prices closed the mines in 1856; their old adits can still be seen."),
 ("1796", "A whale some 65 feet long washed up on Polzeath beach."),
 ("The pink house", "Polzeath House, on the rocks at the south-west side of the beach, was built by a local mine captain as a place to entertain, and was first called The Pleasure House."),
 ("1914", "Laurence Binyon wrote “For the Fallen”, with its lines read at Remembrance services ever since, on the cliffs at Pentire. A plaque marks the spot."),
 ("1923", "The psychiatrist Carl Jung spent the summer in Polzeath, holding a series of seminars."),
 ("1920s onwards", "Bellyboarding on wooden boards was under way in Polzeath by the 1920s; stand-up surfing took hold from the 1960s, making it one of the first surf beaches in Britain."),
 ("1934", "A road bridge replaced the old ford and footbridge across the stream."),
 ("1935", "After a public appeal, the National Trust bought Pentire Point and The Rumps."),
 ("Betjeman's coast", "Sir John Betjeman spent childhood holidays at Trebetherick and wrote about this coast for the rest of his life. He was buried at St Enodoc in 1984."),
 ("1995", "The Polzeath Voluntary Marine Conservation Area was set up to protect the shore and its wildlife, and Polzeath’s first surf school opened."),
 ("2019", "A beach ranger service was set up by Cornwall Council and later handed to St Minver Highlands Parish Council."),
]

PLACE = {"@type": ["TouristAttraction", "Beach"], "@id": SITE + "/#beach", "name": "Polzeath Beach (Hayle Bay)",
         "description": "A wide, sandy, west-facing surf beach at the mouth of the Camel Estuary in north Cornwall, lifeguarded by the RNLI in season.",
         "geo": {"@type": "GeoCoordinates", "latitude": 50.5737, "longitude": -4.9178},
         "address": {"@type": "PostalAddress", "addressLocality": "Polzeath", "postalCode": "PL27 6SS", "addressRegion": "Cornwall", "addressCountry": "GB"},
         "isAccessibleForFree": True, "publicAccess": True}

HERO_SVG = """<svg id="scene" viewBox="0 0 1200 460" role="img" aria-label="Illustrated view of Hayle Bay, Polzeath, with Stepper Point to the left and Pentire Point and Newland to the right; the sun, moon, stars and tide line follow the real time">
<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop id="s1" offset="0" stop-color="#7fc4dc"/><stop id="s2" offset="1" stop-color="#f6d9a8"/></linearGradient>
<linearGradient id="sea" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#127189"/><stop offset="1" stop-color="#0d4a5c"/></linearGradient></defs>
<rect width="1200" height="460" fill="url(#sky)"/><g id="stars" opacity="0"></g>
<circle id="sun" r="30" fill="#ffd36b" cx="600" cy="120"/>
<g id="moon" opacity="0"></g>
<g id="birds"></g>
<g id="stepper"><path d="M0 226 L38 224 Q52 223 62 219 Q86 210 112 207 Q126 206 138 209 Q150 213 160 213 L200 211.5 Q214 211 224 211.5 Q232 213 240 220 Q252 231 262 241 L270 248 L0 248Z" fill="#2e5a53"/><path d="M0 244 L30 242 L48 243 L70 240 L84 236 L96 238 L118 241 L150 240 L176 241 L200 239 L222 240 L236 234 L246 236 L256 240 L264 243 L270 248 L0 248Z" fill="#1f3d38"/><path d="M62 241 L68 233 L74 228 L80 226 L84 222 L90 221 L95 224 L99 222 L104 226 L106 231 L110 234 L114 241Z" fill="#203f39"/><path d="M226 240 L232 232 L238 228 L243 232 L249 236 L256 240Z" fill="#203f39"/><path d="M196 236 Q210 226 222 214" stroke="#a9b98a" stroke-width=".8" fill="none" opacity=".55"/><path d="M221.6 211.8 L222.4 201.5 L224.6 201.5 L225.4 211.8Z" fill="#6b6a63"/><rect x="222" y="200.6" width="2.9" height="1.2" fill="#55544e"/></g>
<text x="66" y="196" fill="#fff" font-size="15" opacity=".9">Stepper Point</text>
<path id="pentire" d="M762.0 245.5 L763.6 243.5 L765.1 242.6 L769.8 242.0 L774.5 241.8 L776.1 220.2 L777.7 218.5 L780.8 215.7 L784.0 213.7 L787.1 212.2 L790.2 210.6 L793.4 209.0 L796.5 207.5 L799.6 205.7 L802.8 204.1 L805.9 202.6 L809.0 200.8 L810.6 198.7 L812.2 196.5 L813.7 194.7 L816.9 192.6 L818.4 189.1 L820.0 187.1 L821.6 184.5 L823.2 180.8 L824.7 178.1 L825.5 177.3 L830.2 175.7 L834.9 174.9 L839.6 174.9 L849.0 175.5 L858.4 176.5 L863.1 176.3 L872.5 175.3 L882.0 174.2 L896.1 173.8 L910.2 173.0 L919.6 172.8 L924.3 172.0 L929.0 171.2 L938.4 170.8 L1044.2 170.8 L1200.0 170.4 L1200 253.5 L762.0 253.5Z" fill="#56683f"/><path d="M911.7 172.8 L919.6 172.8 L924.3 172.0 L929.0 171.2 L938.4 170.8 L1044.2 170.8 L1200.0 170.4 L1200.0 186.7 L990.1 184.7 L941.1 178.9Z" fill="#5f8a4c"/><path d="M762.0 245.5 L763.6 243.5 L765.1 242.6 L769.8 242.0 L774.5 241.8 L776.1 229.4 L777.7 229.5 L780.8 228.8 L784.0 227.3 L787.1 226.4 L790.2 226.7 L793.4 227.8 L796.5 228.5 L799.6 227.9 L802.8 226.4 L805.9 225.3 L809.0 225.5 L810.6 226.0 L812.2 226.7 L813.7 227.2 L816.9 227.5 L818.4 227.0 L820.0 226.3 L821.6 225.4 L823.2 224.7 L824.7 224.2 L825.5 224.1 L830.2 225.2 L834.9 226.6 L839.6 225.0 L849.0 224.0 L858.4 224.1 L863.1 221.8 L872.5 224.6 L882.0 220.8 L896.1 222.3 L910.2 222.5 L919.6 218.6 L924.3 219.1 L929.0 221.4 L938.4 217.6 L1044.2 218.4 L1200.0 218.0 L1200 253.5 L762.0 253.5Z" fill="#3e4a3c"/>
</g>
</g>
<g id="newland"><path d="M588.0 245.5 L590.2 245.1 L591.0 244.7 L591.9 244.2 L592.8 242.8 L593.7 242.0 L595.4 242.0 L596.3 241.2 L597.2 239.9 L598.1 238.7 L599.0 238.1 L599.8 236.0 L600.7 235.1 L602.5 233.9 L604.2 232.5 L605.1 231.6 L606.0 231.6 L607.8 232.2 L611.2 232.2 L612.1 230.3 L613.0 229.9 L613.8 229.4 L619.1 229.3 L620.0 228.1 L620.9 227.3 L621.8 226.6 L622.6 225.5 L623.5 225.1 L624.4 225.4 L625.3 225.7 L626.2 225.0 L628.8 224.5 L629.7 224.6 L630.6 225.5 L634.0 225.8 L634.9 226.9 L636.6 227.1 L637.5 226.4 L639.3 226.7 L640.2 227.4 L642.8 228.2 L643.7 228.8 L644.6 229.5 L646.3 230.0 L647.2 230.9 L648.1 231.6 L649.0 232.2 L649.8 232.9 L651.6 233.0 L652.4 232.6 L653.3 232.2 L655.0 232.1 L655.9 232.5 L656.8 234.1 L657.7 235.5 L658.6 236.2 L659.4 238.8 L660.3 242.2 L661.2 242.7 L663.8 243.1 L665.6 243.5 L666.5 244.2 L667.4 245.2 L668.0 245.5Z" fill="#55614f"/><path d="M588.0 245.5 L590.4 244.9 L592.8 243.4 L596.0 242.8 L600.8 242.6 L605.6 243.0 L612.0 242.1 L618.4 242.8 L624.8 242.3 L631.2 243.0 L637.6 242.3 L644.0 243.0 L650.4 242.6 L656.8 243.2 L661.6 243.0 L665.6 244.4 L668.0 245.5Z" fill="#3a4237"/></g>
<text x="598" y="216" fill="#fff" font-size="15" opacity=".9">Newland</text>
<text x="860" y="160" fill="#fff" font-size="15" opacity=".9">Pentire Point</text>
<rect x="0" y="244" width="1200" height="216" fill="url(#sea)"/>
<g id="waves" stroke="#fff" stroke-opacity=".35" stroke-width="2" fill="none"></g>
<clipPath id="boatClip"><path d="M-90 0 L825 0 L825.5 177.3 L818.4 189.1 L809 200.8 L793.4 209 L784 213.7 L776.1 220.2 L774.5 241.8 L765.1 242.6 L762 245.5 L762 460 L-90 460Z"/></clipPath><g id="boat" clip-path="url(#boatClip)"></g>
<path id="beach" fill="#e9cf9a" d="M0 360 L1200 360 L1200 460 L0 460Z"/><path id="wet" fill="#cdb27c" d=""/>
<clipPath id="beachClip"><use href="#beach"/></clipPath><g id="stream" clip-path="url(#beachClip)"><path d="M169.1 478.5 L173.0 476.6 L177.7 474.1 L183.1 471.1 L189.2 467.9 L195.8 464.4 L202.9 460.8 L210.2 457.2 L217.6 453.8 L225.2 450.6 L232.6 447.8 L240.6 445.4 L249.9 443.0 L260.2 440.7 L271.0 438.5 L281.8 436.4 L292.3 434.2 L302.0 432.0 L310.7 429.7 L318.1 427.2 L324.2 424.0 L328.9 418.0 L328.1 409.9 L324.3 405.3 L319.9 402.2 L315.4 399.5 L311.1 397.1 L307.6 394.8 L305.6 393.3 L305.5 393.9 L305.3 395.3 L306.5 394.0 L309.6 391.7 L313.9 389.1 L319.2 386.4 L325.3 383.7 L332.0 380.9 L339.1 378.1 L346.6 375.3 L354.1 372.5 L361.6 369.8 L369.5 367.2 L378.5 364.5 L388.2 361.9 L398.3 359.2 L408.6 356.6 L418.7 354.0 L428.3 351.4 L437.2 348.8 L445.0 346.3 L451.6 343.7 L456.6 341.0 L460.1 338.1 L462.3 334.9 L463.2 331.8 L463.5 329.3 L463.7 327.5 L464.0 326.1 L464.9 324.7 L467.1 322.9 L471.2 320.9 L477.1 318.6 L484.5 316.3 L492.9 313.9 L502.1 311.6 L511.8 309.2 L521.9 306.8 L532.0 304.5 L542.0 302.3 L551.6 300.2 L560.5 298.1 L569.2 296.1 L578.3 294.1 L587.6 292.1 L596.9 290.2 L606.0 288.4 L614.6 286.6 L622.5 285.1 L629.6 283.6 L635.6 282.4 L640.3 281.5 L639.7 278.5 L635.0 279.4 L629.0 280.5 L621.9 281.8 L613.9 283.3 L605.3 284.9 L596.2 286.6 L586.9 288.4 L577.5 290.2 L568.3 292.0 L559.5 293.9 L550.6 295.8 L541.0 297.7 L531.0 299.8 L520.8 301.9 L510.7 304.1 L500.8 306.3 L491.5 308.5 L482.9 310.7 L475.3 312.9 L468.8 315.1 L463.9 317.4 L460.3 320.0 L458.1 322.9 L457.0 325.8 L456.5 328.3 L456.1 330.1 L455.6 331.4 L454.6 332.7 L452.4 334.3 L448.4 336.3 L442.4 338.5 L434.8 340.7 L426.1 343.0 L416.5 345.4 L406.4 347.8 L396.1 350.2 L385.8 352.7 L375.9 355.1 L366.7 357.6 L358.4 360.2 L350.7 362.7 L343.0 365.3 L335.4 367.9 L328.0 370.5 L321.0 373.2 L314.4 375.9 L308.4 378.7 L303.2 381.6 L298.7 384.7 L294.7 388.7 L293.0 395.4 L295.6 401.4 L299.6 405.2 L303.9 408.3 L308.3 411.1 L312.2 413.6 L314.9 415.7 L315.4 416.3 L315.3 413.1 L315.8 412.0 L312.6 413.4 L306.6 415.3 L298.6 417.2 L289.2 419.2 L278.8 421.1 L268.0 423.1 L257.0 425.2 L246.4 427.3 L236.4 429.6 L227.4 432.2 L219.2 435.0 L211.1 438.1 L203.1 441.5 L195.3 444.9 L187.9 448.4 L181.0 451.7 L174.7 454.8 L169.2 457.5 L164.6 459.7 L160.9 461.5Z" fill="#8fc3d3"/><path d="M169.1 478.5 L173.0 476.6 L177.7 474.1 L183.1 471.1 L189.2 467.9 L195.8 464.4 L202.9 460.8 L210.2 457.2 L217.6 453.8 L225.2 450.6 L232.6 447.8 L240.6 445.4 L249.9 443.0 L260.2 440.7 L271.0 438.5 L281.8 436.4 L292.3 434.2 L302.0 432.0 L310.7 429.7 L318.1 427.2 L324.2 424.0 L328.9 418.0 L328.1 409.9 L324.3 405.3 L319.9 402.2 L315.4 399.5 L311.1 397.1 L307.6 394.8 L305.6 393.3 L305.5 393.9 L305.3 395.3 L306.5 394.0 L309.6 391.7 L313.9 389.1 L319.2 386.4 L325.3 383.7 L332.0 380.9 L339.1 378.1 L346.6 375.3 L354.1 372.5 L361.6 369.8 L369.5 367.2 L378.5 364.5 L388.2 361.9 L398.3 359.2 L408.6 356.6 L418.7 354.0 L428.3 351.4 L437.2 348.8 L445.0 346.3 L451.6 343.7 L456.6 341.0 L460.1 338.1 L462.3 334.9 L463.2 331.8 L463.5 329.3 L463.7 327.5 L464.0 326.1 L464.9 324.7 L467.1 322.9 L471.2 320.9 L477.1 318.6 L484.5 316.3 L492.9 313.9 L502.1 311.6 L511.8 309.2 L521.9 306.8 L532.0 304.5 L542.0 302.3 L551.6 300.2 L560.5 298.1 L569.2 296.1 L578.3 294.1 L587.6 292.1 L596.9 290.2 L606.0 288.4 L614.6 286.6 L622.5 285.1 L629.6 283.6 L635.6 282.4 L640.3 281.5 L639.7 278.5 L635.0 279.4 L629.0 280.5 L621.9 281.8 L613.9 283.3 L605.3 284.9 L596.2 286.6 L586.9 288.4 L577.5 290.2 L568.3 292.0 L559.5 293.9 L550.6 295.8 L541.0 297.7 L531.0 299.8 L520.8 301.9 L510.7 304.1 L500.8 306.3 L491.5 308.5 L482.9 310.7 L475.3 312.9 L468.8 315.1 L463.9 317.4 L460.3 320.0 L458.1 322.9 L457.0 325.8 L456.5 328.3 L456.1 330.1 L455.6 331.4 L454.6 332.7 L452.4 334.3 L448.4 336.3 L442.4 338.5 L434.8 340.7 L426.1 343.0 L416.5 345.4 L406.4 347.8 L396.1 350.2 L385.8 352.7 L375.9 355.1 L366.7 357.6 L358.4 360.2 L350.7 362.7 L343.0 365.3 L335.4 367.9 L328.0 370.5 L321.0 373.2 L314.4 375.9 L308.4 378.7 L303.2 381.6 L298.7 384.7 L294.7 388.7 L293.0 395.4 L295.6 401.4 L299.6 405.2 L303.9 408.3 L308.3 411.1 L312.2 413.6 L314.9 415.7 L315.4 416.3 L315.3 413.1 L315.8 412.0 L312.6 413.4 L306.6 415.3 L298.6 417.2 L289.2 419.2 L278.8 421.1 L268.0 423.1 L257.0 425.2 L246.4 427.3 L236.4 429.6 L227.4 432.2 L219.2 435.0 L211.1 438.1 L203.1 441.5 L195.3 444.9 L187.9 448.4 L181.0 451.7 L174.7 454.8 L169.2 457.5 L164.6 459.7 L160.9 461.5Z" fill="none" stroke="#cdb27c" stroke-width="1.5" opacity=".6"/><path class="glint" d="M165.0 470.0 L168.8 468.2 L173.4 465.8 L178.9 463.0 L185.1 459.8 L191.9 456.4 L199.1 452.9 L206.6 449.4 L214.4 446.0 L222.2 442.8 L230.0 440.0 L238.5 437.5 L248.2 435.2 L258.6 432.9 L269.5 430.8 L280.3 428.8 L290.7 426.7 L300.3 424.6 L308.6 422.5 L315.3 420.3 L320.0 418.0 L322.1 415.6 L321.8 413.1 L319.6 410.5 L316.1 407.9 L311.9 405.3 L307.5 402.7 L303.6 400.0 L300.6 397.3 L299.3 394.7 L300.0 392.0 L302.6 389.3 L306.4 386.6 L311.2 383.9 L316.8 381.2 L323.1 378.4 L330.0 375.7 L337.3 373.0 L344.8 370.3 L352.4 367.6 L360.0 365.0 L368.1 362.4 L377.2 359.8 L387.0 357.3 L397.2 354.7 L407.5 352.2 L417.6 349.7 L427.2 347.2 L436.0 344.8 L443.7 342.4 L450.0 340.0 L454.5 337.7 L457.4 335.4 L458.9 333.2 L459.7 331.0 L460.0 328.8 L460.3 326.7 L461.1 324.5 L462.6 322.4 L465.5 320.2 L470.0 318.0 L476.2 315.8 L483.7 313.5 L492.2 311.2 L501.4 308.9 L511.2 306.6 L521.4 304.4 L531.5 302.2 L541.5 300.0 L551.1 298.0 L560.0 296.0 L568.8 294.1 L577.9 292.2 L587.3 290.3 L596.6 288.4 L605.6 286.6 L614.2 285.0 L622.2 283.4 L629.3 282.1 L635.3 280.9 L640.0 280.0" fill="none" stroke="#e4f3f7" stroke-width="1.6" stroke-linecap="round" stroke-dasharray="2 34" opacity=".75"/></g>
<g id="foam" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round"></g>
<g id="surfers"></g><g id="bellies"></g>
<g id="cleaners"></g><g id="family" opacity="0"></g><g id="dog" opacity="0"><g id="dogBody"><path d="M-9 -9 q-6 -4 -7 -10" stroke="#5a3a22" stroke-width="2.2" fill="none" stroke-linecap="round" class="tail"/><ellipse cx="0" cy="-9" rx="10" ry="5" fill="#6b4a2b"/><g class="legs" stroke="#5a3a22" stroke-width="2.4" stroke-linecap="round"><path class="l1" d="M-6 -6 L-7 0"/><path class="l2" d="M-3 -6 L-2 0"/><path class="l1" d="M4 -6 L3 0"/><path class="l2" d="M7 -6 L8 0"/></g><circle cx="11" cy="-14" r="4.6" fill="#6b4a2b"/><path d="M14 -13 l4 1.5 l-4 1.5z" fill="#5a3a22"/><path d="M9 -18 q-2 5 1 6" fill="#3e2716"/><circle cx="12.6" cy="-15" r=".9" fill="#111"/></g></g>
<path d="M0 460 L0 300 Q60 290 120 312 L170 340 L140 460Z" fill="#5b4a3a"/>
<g id="pinkHouse" aria-label="Polzeath House"><rect x="70" y="262" width="5" height="10" fill="#7a5560"/><path d="M28 276 L54 258 L80 276Z" fill="#4a5560"/><rect x="31" y="276" width="46" height="24" fill="#f2a6b8"/><rect class="win" x="36" y="281" width="7" height="7" fill="#fff6e8"/><rect class="win" x="50" y="281" width="7" height="7" fill="#fff6e8"/><rect class="win" x="64" y="281" width="7" height="7" fill="#fff6e8"/><rect x="51" y="290" width="6" height="10" fill="#7a5560"/></g>
<path d="M1200 460 L1200 290 Q1140 296 1090 320 L1050 360 L1080 460Z" fill="#5b4a3a"/>
<g id="notes"></g>
<text id="tideLbl" x="600" y="450" text-anchor="middle" fill="#3b2f20" stroke="#e9cf9a" stroke-width="4" paint-order="stroke" font-size="16" font-weight="600"></text>
</svg>"""
CAM = ('<div class="cam" id="cam"><button type="button" class="camplay" data-src="https://www.youtube-nocookie.com/embed/live_stream?channel=UCiizs91Obdveqoce7kSmImA&autoplay=1&mute=1&playsinline=1">'
       '<span class="dot"></span><b>Watch the beach live</b><span>Tap to start the Polzeath community webcam</span></button></div>'
       '<p class="small mut">Live from the south-west end of the beach. If it doesn’t start, <a href="https://www.youtube.com/@polzeathhouse/live">watch on YouTube</a>. Community webcam hosted by Polzeath House.</p>')

def alerts_html():
    """Warnings for today, from three independent places: the Met Office beach warning (data.json), the official weather warnings feed
    and the wave forecast (backup.json). With no Met Office beach warning, it always says so: silence would look like an all-clear."""
    tile = lambda label, text, url="": (f'<div class="tile alert" data-date="{TODAY}" style="margin-top:14px"><small>{e(label)}</small><span>{e(text)}'
                                        + (f' <a href="{e(url)}">Details</a>' if url else "") + "</span></div>")
    a = [x for x in D.get("alerts", []) if x["date"] == TODAY]
    out = [tile("Warning today", x["text"]) for x in a]
    beach = BACKUP.get("beach")
    if not a and beach and beach["warning"]:
        a = [{"text": "Met Office beach safety warning: " + beach["warning"][:1].lower() + beach["warning"][1:]}]
        out.append(tile("Warning today", a[0]["text"], MET_URL))
    if not any("weather warning" in x["text"].lower() for x in a):
        out += [tile("Met Office weather warning", x["title"] + ". " + x["text"], x["url"]) for x in BACKUP.get("warnings", {}).get("items", [])]
    if not a:
        w = BACKUP.get("waves", {}).get("max")
        if w is not None and w >= BIG_WAVES:
            out.append(tile("Large waves today", f"Waves of up to about {w:.1f} m are forecast offshore. Keep well back from the water’s edge and the rocks. This is our automatic check of the wave forecast, not a Met Office warning."))
        # An alert from an earlier day is only left in data.json when the refresh could not check whether it still applies
        old = max((x["date"] for x in D.get("alerts", []) if x["date"] < TODAY), default="")
        lead = (f"The Met Office showed no beach safety warning for today when we checked at {beach['checked']}, but conditions can change." if beach
                else f"There was a beach safety warning on {nice(old)}, and we haven’t been able to confirm whether it still applies." if old
                else "We have no Met Office beach safety warning for today, but that is not an all-clear.")
        out.append(f'<p class="small seacheck">{lead} Check the <a href="{MET_URL}">Met Office</a> before going in the sea.</p>')
    # The empty .oldnote is filled in by app.js if the page is being read on a later day than its data (see "honest when out of date").
    return '<div class="oldnote" hidden></div>' + "".join(out)

# Gigs and nights out: evening events (start 17:00 or later) and anything at a music/night venue.
NIGHT_VENUES = ["Surfside", "Oystercatcher", "Pityme Inn", "Mariners", "Rock Inn"]
def _hour(t):
    t = (t or "").strip()
    return int(t[:2]) if len(t) >= 5 and t[:2].isdigit() and t[2] == ":" else None
def is_night(x):
    h = _hour(x.get("time"))
    if h is not None: return h >= 17
    low = (x.get("title", "") + " " + x.get("time", "")).lower()
    if any(w in low for w in ("lunch", "swim", "clean", "run", "trail", "breakfast")): return False
    return any(v.lower() in x.get("where", "").lower() for v in NIGHT_VENUES)
def nights_html(days=14):
    end = (day(TODAY) + datetime.timedelta(days=days)).isoformat()
    ev = sorted([x for x in D["events"] if TODAY <= x["date"] <= end and is_night(x)], key=lambda x: (x["date"], x.get("time", "")))
    tonight = [x for x in ev if x["date"] == TODAY]
    later = [x for x in ev if x["date"] > TODAY]
    def line(x, show_day=True):
        when = (nice(x["date"], "%a %-d %b") + " · " if show_day else "") + (x.get("time") if _hour(x.get("time")) is not None else "time: see listing")
        link = f' <a href="{e(x["url"])}">Details</a>' if x.get("url") else ""
        return f'<li><b>{e(x["title"])}</b> <span class="mut">{e(when)} · {e(x.get("where", ""))}</span>{link}</li>'
    if tonight:
        top = '<div class="tonight"><small>Tonight</small>' + "<ul>" + "".join(line(x, False) for x in tonight) + "</ul></div>"
    else:
        top = '<div class="tonight quiet"><small>Tonight</small><p>Nothing listed for tonight.' + (f' Next up: <b>{e(later[0]["title"])}</b>, {e(nice(later[0]["date"], "%A"))}.' if later else "") + "</p></div>"
    rest = ("<h3>Coming up</h3><ul class=\"nights\">" + "".join(line(x) for x in later) + "</ul>") if later else ""
    return top + rest + '<p class="small mut">Playing a gig, running a quiz or putting on a night? <a href="/have-your-say/?about=event">Tell us</a> and we’ll list it.</p>'

# ---------- pages ----------
pages = {}

# Home
T = D["tides"]; tides_ok = T["date"] == TODAY
ev_html, ev_schema = events_list(limit=4)
cards = [("surf", "Surf forecast", "Swell, wind and sea temperature, updated hourly."), ("tides", "Tide times", "Today’s high and low water, with a live chart."), ("weather", "Weather", "The 7-day forecast for Polzeath."),
         ("dogs", "Dogs on the beach", "When dogs are allowed, and where to go in summer."), ("lifeguards", "Lifeguards & safety", "Patrol times, flags and rip currents."),
         ("getting-here", "Parking & travel", "Car parks, buses, trains, taxis and the Padstow ferry."), ("walks", "Walks", "Pentire Point, The Rumps, St Enodoc and more."),
         ("eat-drink", "Eat & drink", "Cafés, bars and restaurants by the beach."), ("community", "Community", "Local groups, looking after the beach, and the protected coast.")]
home = f"""<header class="hero">{HERO_SVG}<div class="w"><div><h1>Polzeath today</h1>
<div class="glance" id="glance"><a href="/surf/"><small>Surf</small><b data-g="sea">Checking the waves…</b></a><a href="/tides/"><small>Tide</small><b data-g="tide">{e(", ".join(("High " if x["type"] == "high" else "Low ") + x["time"] for x in T["events"])) if tides_ok else "See today’s tides"}</b></a><a href="/whats-on/"><small>On next</small><b data-g="on">See what’s on</b></a></div>{alerts_html()}
<div class="acts"><button type="button" class="btn cta" data-who>Who’s in?</button><button type="button" class="btn" data-pol>Ask Pol or search</button><button type="button" class="btn" id="installBtn" hidden>Get the app</button><button type="button" class="btn" id="cardBtn">Share today’s card</button></div></div>
<div><div class="live" id="live" aria-live="polite"></div><div class="quick">{"".join(f'<a href="/{s}/">{t}</a>' for s, t, d in cards)}</div>
<p style="margin-top:16px">Everything you need for a day at Polzeath, the surf village on Hayle Bay at the mouth of the Camel in north Cornwall. Refreshed every morning. <button type="button" class="linkbtn share" data-title="Polzeath today">Share this site</button></p></div></div></header>
<section><div class="w"><h2>This week’s weather</h2>{week_html()}<p class="small mut"><a href="/weather/">Full forecast</a></p></div></section>
<section><div class="w"><h2>Beach webcam</h2>{CAM}</div></section>
<section class="sandband"><div class="w"><p class="cpLive" hidden></p><h2>Surf now</h2><div id="surfNow" class="surfnow"><p class="mut">Loading the latest wave and wind forecast…</p></div><p class="small mut"><a href="/surf/">Three-day surf forecast</a></p></div></section>
<section class="band"><div class="w"><h2 data-tides="{e(T["date"])}">{"Tides today" if tides_ok else "Latest tides"}</h2><div class="tidewrap">{tide_svg(T)}{tide_list(T)}</div>
<p class="small mut">Predicted for Padstow, {e(nice(T["date"]))}. <a href="/tides/">More about Polzeath tides</a></p></div></section>
<section><div class="w"><h2>What’s on</h2>{nights_html(3).split("<h3>")[0]}{ev_html}<p><a href="/whats-on/">All events</a></p></div></section>
<section class="sandband"><div class="w"><h2>Village news</h2>{news_list(5)}<p><a href="/news/">All news</a></p></div></section>
<section><div class="w"><h2>Plan your visit</h2><div class="grid">{"".join(f'<a class="card" href="/{s}/"><h3>{t}</h3><p>{d}</p></a>' for s, t, d in cards)}</div></div></section>"""
site_schema = [{"@type": "WebSite", "@id": SITE + "/#site", "name": NAME, "url": SITE + "/", "inLanguage": "en-GB",
                "description": "Independent, daily-updated guide to Polzeath, Cornwall: tides, weather, beach rules, events and news.", "about": {"@id": SITE + "/#beach"}}, PLACE]
pages[""] = page("", "Polzeath today: tides, weather, beach rules and what’s on", "Today in Polzeath, Cornwall: tide times, the Met Office forecast, whether dogs are allowed on the beach, lifeguards, parking, events and village news. Updated every morning.", home, site_schema + ev_schema)

# Surf
sq = [("Which way does Polzeath face?", "Hayle Bay faces north-west into the Atlantic, so it picks up most westerly and north-westerly swells.", "West-north-west, so it picks up most westerly and north-westerly swells."),
      ("What wind is offshore at Polzeath?", "Offshore winds blow from the land out to sea and tidy the waves up. Polzeath faces north-west, so offshore winds are roughly south-easterly, but exactly which directions count as offshore depends on the state of the tide, so the labels on this page are a rough guide. Westerly winds blow onshore and make the surf choppy. Offshore wind also carries inflatables and boards out to sea, so take care.", "Roughly south-easterly winds are offshore, depending on the tide; westerlies are onshore."),
      ("Where should I surf?", "In season, surf in the zone between the black and white chequered flags. Swimmers and bellyboarders (bodyboarders) should stay between the red and yellow flags. Out of season there are no lifeguards, so never surf alone and stay out of the water when there is a beach safety warning.", "Surfers between the black and white chequered flags; swimmers and bellyboarders between the red and yellow flags; never alone out of season."),
      ("Where can I learn?", "Polzeath has three surf schools: George’s Surf School (which specialises in private coaching), Surf’s Up Surf School and Wavehunters. Busty Moo’s Magic Surf Hire and Wavehunters hire out boards and wetsuits by the beach. See Surf schools and hire above.", "George’s, Surf’s Up and Wavehunters; hire from Busty Moo’s and Wavehunters.")]
fh, fs = faq(sq)
pages["surf"] = page("surf", "Polzeath surf forecast, bellyboarding and swimming", "Polzeath surf forecast: swell, wind and sea temperature for the next three days, updated hourly, with a verdict for surfers and for swimmers and bellyboarders. Surf schools and hire.",
    phead("Surf, bellyboard & swim", "Waves, wind and sea temperature for Hayle Bay, updated every hour, with a quick verdict for surfers and for swimmers and bellyboarders.") +
    '<section><div class="w"><h2>Live beach webcam</h2>' + CAM + '</div></section>'
    '<section class="sandband"><div class="w"><div id="surfNow" class="surfnow"><p class="mut">Loading the latest wave and wind forecast…</p></div></div></section>'
    '<section><div class="w"><h2>Next three days</h2><div id="surfDays"><p class="mut">Loading…</p></div>'
    '<p class="small mut">Wave and swell figures are modelled for open water just off Polzeath; waves on the beach are often smaller, and the tide changes how the bay breaks. '
    'Forecast data: <a href="https://open-meteo.com/">Open-Meteo</a> (CC BY 4.0), based on national weather service models. Always check conditions and lifeguard advice before going in.</p></div></section>'
    '<section class="sandband"><div class="w prose"><h2>Bellyboarding and swimming</h2>'
    '<p>On a summer’s day there are as many people on bellyboards and bodyboards as on surfboards. Polzeath’s gently sloping sand and long rolls of white water are great for it.</p>'
    '<ul><li><strong>Where:</strong> in season, swim and bellyboard between the <strong>red and yellow flags</strong>. Surfboards use the zone between the black and white chequered flags.</li>'
    '<li><strong>Stay in your depth.</strong> Catch the broken white water close in; you don’t need to go out past waist deep.</li>'
    '<li><strong>Keep hold of your board</strong>, or use a wrist leash, and don’t ride straight at other people.</li>'
    '<li><strong>Offshore wind</strong> (blowing from the land out to sea) blows boards and inflatables out to sea fast. On those days, stay close in and leave inflatables on the sand.</li>'
    '<li><strong>Hire:</strong> boards and wetsuits from the surf schools and hire below. Even in summer the sea here is cold, so a wetsuit makes a session much longer.</li></ul>'
    '<p class="small mut">More on flags, rips and Float to Live on the <a href="/lifeguards/">Beach safety</a> page.</p></div></section>'
    '<section><div class="w"><h2>Surf schools and hire</h2><div class="grid">' + "".join(f'<a class="card" href="{e(u)}"><h3>{e(a)}</h3><p>{e(c)}</p></a>' for a, u, c in sorted(SURF_HIRE, key=lambda x: x[0].lower())) + '</div>'
    '<p class="small mut">New to surfing? Have a lesson first, and in season surf between the black and white chequered flags; swimmers and bellyboarders between the red and yellow flags. Run a surf school or hire business here and not listed? <a href="/have-your-say/?about=taxi">Tell us</a>.</p></div></section>'
    f'<section class="sandband"><div class="w prose"><h2>Surfing at Polzeath</h2>{fh}</div></section>', [fs])

# Weather
FC_SOURCE = (f'<p class="small mut">The Met Office forecast could not be collected today, so this is a backup from <a href="{e(D["forecast"]["source"])}">Open-Meteo</a>. See also the <a href="{MET_URL}">Met Office forecast for Polzeath</a>.</p>' if FC_BACKUP else
             f'<p class="small mut">Source: <a href="{e(D["forecast"]["source"])}">Met Office forecast for Polzeath</a>, which also has hour-by-hour detail, UV and beach safety advice.</p>')
w = phead("Polzeath weather", f"The forecast for Polzeath for the week ahead, from {FC_NAME}, refreshed every morning.") + f"""
<section><div class="w"><div class="answer" id="wxToday">{"Today: " + e(next((x["summary"] + f', {x["max"]}° / {x["min"]}°' for x in D["forecast"]["days"] if x["date"] == TODAY), "forecast updating"))}</div>{alerts_html()}{week_html()}
{FC_SOURCE}
<div class="prose"><h2>Weather on this coast</h2><p>Polzeath faces north-west across Hayle Bay, so Atlantic weather arrives quickly and the wind direction matters as much as the temperature. Onshore westerlies bring surf and spray; winds off the land (roughly south-easterly, depending on the tide) blow offshore, which tidies the waves but can carry inflatables and paddleboards out to sea. Lifeguards fly an orange windsock when the wind is offshore.</p></div></div></section>"""
pages["weather"] = page("weather", "Polzeath weather forecast", "Met Office 7-day weather forecast for Polzeath, Cornwall, with wind gusts and any beach safety warnings. Updated daily.", w)

# Tides
tq = [("What time is high tide at Polzeath today?", f"High water is at {' and '.join(x['time'] for x in T['events'] if x['type']=='high')} ({nice(T['date'])}), from Padstow predictions." if tides_ok else "Today's times appear here after the morning update.", "See the table on this page; times are Padstow predictions, updated every morning."),
      ("Does the beach car park flood?", "Yes. On big spring tides the sea reaches the beach car park at the top of the sand, so check the time of high water before parking there.", "On big spring tides the sea reaches the beach car park at the top of the sand, so check high water before parking there."),
      ("Can I walk round the headlands at low tide?", "Rocks and coves around Pentireglaze and Trebetherick Point can be cut off as the tide rises. Know when low water turns, and leave plenty of time to get back.", "Coves around the headlands can be cut off on a rising tide; know when low water turns and leave time to get back.")]
fh, fs = faq(tq)
t = phead("Polzeath tide times", "High and low water for today, with a live chart. Predictions are for Padstow, the nearest standard port, a few minutes from Polzeath.") + f"""
<section class="band"><div class="w"><h2 data-tides="{e(T["date"])}">{"Today, " if tides_ok else ""}{e(nice(T["date"]))}</h2><div class="tidewrap">{tide_svg(T)}{tide_list(T)}</div>
<p class="small mut">Source: <a href="{e(T["source"])}">tide predictions for Padstow</a>. Heights are above chart datum. Actual tides vary with wind and air pressure.</p></div></section>
<section><div class="w prose"><h2>Tide questions</h2>{fh}</div></section>"""
pages["tides"] = page("tides", "Polzeath tide times today", "Polzeath tide times for today: high and low water with heights and a live tide chart, from Padstow predictions. Updated every morning.", t, [fs])

# What's on
eh, es = events_list()
pages["whats-on"] = page("whats-on", "What’s on in Polzeath", "Events in and around Polzeath, Cornwall: National Trust Pentire, beach cleans, rock pool rambles, festive swims and more. Updated daily.",
    phead("What’s on in Polzeath", "Upcoming events in Polzeath and close by. Past events drop off automatically; follow each link for full details and booking.") + f'<section class="sandband"><div class="w"><h2>Gigs and nights out</h2>{nights_html()}{weekly_html()}</div></section><section><div class="w"><h2>All events</h2>{eh}</div></section>', es)

# News
pages["news"] = page("news", "Polzeath news", "Recent news about Polzeath, Cornwall from the parish councils, RNLI, National Trust, Met Office and local press, with links to each source.",
    phead("Polzeath news", "Recent news about the village, each linked to its source.") + f'<section><div class="w">{news_list()}</div></section>')

# Dogs
dq = [("Are dogs allowed on Polzeath beach?", "Yes, except between 10am and 6pm from 15 May to 30 September. Outside those hours, and all through autumn, winter and spring, dogs are welcome.", "Yes, except between 10am and 6pm from 15 May to 30 September. Outside those hours, and the rest of the year, dogs are welcome."),
      ("Is the dog ban enforced?", "Yes. Civil enforcement officers have issued fines to dog walkers on the beach during ban hours.", "Yes. Civil enforcement officers have fined dog walkers on the beach during ban hours."),
      ("Where can I walk my dog in summer?", "Daymer Bay, a short walk along the coast path, allows dogs all year. The clifftop paths towards Pentire Point and The Rumps are open to dogs year round; keep them on a lead near livestock and cliff edges.", "Daymer Bay allows dogs all year, and the clifftop paths towards Pentire Point are open to dogs year round."),
      ("Where are the dog poo bins?", "There are dog poo bins at the entrance to the beach car park. Please bag it and bin it, on the sand and on the coast path.", "At the entrance to the beach car park."),
      ("What about Pentireglaze Haven (Baby Bay)?", "The National Trust says Pentireglaze Haven, like Polzeath beach, welcomes dogs outside the main season.", "Pentireglaze Haven welcomes dogs outside the main season.")]
fh, fs = faq(dq)
pages["dogs"] = page("dogs", "Dogs on Polzeath beach: rules and times", "Can you take a dog on Polzeath beach? Dogs are banned 10am–6pm from 15 May to 30 September and welcome at all other times. Live status and dog-friendly alternatives.",
    phead("Dogs on Polzeath beach", "When dogs are allowed, what the rules are, and where to go when the ban is on.") +
    f'<section><div class="w prose"><div class="answer"><strong>Dogs are banned from Polzeath beach between 10am and 6pm, 15 May to 30 September.</strong> At all other times, including all winter, dogs are welcome.<br><span id="dogNow" class="small mut"></span></div>{fh}'
    f'<p class="small mut">Sources: <a href="https://www.cornwall.gov.uk/council-news/environment-culture-and-planning/dog-owners-urged-to-check-rules-as-restrictions-come-into-force-on-some-cornish-beaches/">Cornwall Council</a>, <a href="https://www.nationaltrust.org.uk/visit/cornwall/pentire/visiting-pentire-with-your-dog">National Trust: visiting Pentire with your dog</a>.</p></div></section>', [fs])

# Lifeguards and beach safety
RNLI_SEASON = {"year": 2026, "rows": [("Easter holidays", "3–19 April"), ("Weekends", "25–26 April"), ("Every day", "2 May – 27 September"),
               ("Weekends", "3–18 October"), ("October half-term", "19 October – 1 November")], "hours": "10am to 6pm"}
DEFIBS = [("Polzeath", ["Fusion (the village shop and Post Office): on the side wall", "Tristram car park", "Southwinds campsite"]),
          ("Daymer Bay", ["Entrance to the car park"]),
          ("Pityme and St Minver", ["Pityme Inn", "The Point golf club", "Old Forge Garage, St Minver", "Gunvena holiday park"]),
          ("Rock", ["Rock Social Club (behind Clock Garage)", "St Enodoc Hotel", "Rock Ski School", "St Enodoc Golf Club (clubhouse, and toilets at the 10th and 11th tees)"])]
lq = [("When are lifeguards on Polzeath beach?", f"RNLI lifeguards patrol from {RNLI_SEASON['hours']} through the season, which usually runs from the Easter holidays to the end of October half-term, every day from May to late September. Dates change each year and can change at short notice, so check the RNLI page.", "RNLI lifeguards patrol 10am to 6pm from Easter to October half-term, daily from May to late September."),
      ("How do I know if lifeguards are on duty?", "Look for the red and yellow flags. No flags means no lifeguards.", "No flags means no lifeguards."),
      ("Where is the lifeguard hut?", 'At the back of the beach on the village (east) side, beside the car park and just north of where the stream crosses the sand (<a href="https://www.google.com/maps?q=50.57392,-4.91512&hl=en-GB">map</a>). In season, that’s where to find a lifeguard or report a problem.', "At the back of the beach on the village side, beside the car park, just north of the stream."),
      ("What should I do if I'm caught in a rip current?", "Don’t try to swim against it. Float, raise a hand and shout for help. If you can, swim parallel to the shore until you’re free of the pull, then head for the beach.", "Don't swim against it. Float and raise a hand, or swim parallel to the shore until free."),
      ("What if I see someone in trouble in the water?", "Don’t go in after them. Tell a lifeguard (the hut is at the back of the beach on the village side, by the car park), or if none is on duty call 999 or 112 and ask for the Coastguard. Shout to them to float on their back, and throw them anything that floats.", "Don't go in after them. Call 999 or 112 and ask for the Coastguard, tell them to float, and throw something that floats."),
      ("Who do I call in an emergency?", "Call 999 or 112. Ask for the Coastguard for anyone in the sea, cut off by the tide or stuck on cliffs; ask for an ambulance for injuries on the beach.", "999 or 112: Coastguard for the sea, tides and cliffs; ambulance for injuries."),
      ("Where is the nearest defibrillator?", "On the side wall of Fusion, the village shop and Post Office, with others at Tristram car park and Southwinds campsite. If someone collapses, call 999 first: they will tell you the nearest one and give you the code to open it.", "On the side of Fusion, the village Post Office; 999 will give you the cabinet code.")]
fh, fs = faq(lq)
flags = [("linear-gradient(#e33 50%,#fd0 50%)", "Red and yellow: the lifeguard-patrolled zone for swimming and bodyboarding (bellyboarding), and the safest place to do both."),
         ("conic-gradient(#fff 0 25%,#111 0 50%,#fff 0 75%,#111 0)", "Black and white chequered: the zone for surfboards, stand-up paddleboards, kayaks and other non-powered craft, and where kitesurfers and windsurfers launch and land. Never swim or bodyboard here."),
         ("#e33", "Red: danger. Never go in the water."), ("#f80", "Orange windsock: offshore or strong wind. Never use inflatables while it’s flying, and on any offshore day leave them on the sand.")]
season_rows = "".join(f"<tr><td>{e(a)}</td><td>{e(b)}</td></tr>" for a, b in RNLI_SEASON["rows"])
defib_html = "".join(f"<p><strong>{e(pl)}:</strong> " + "; ".join(e(x) for x in xs) + "</p>" for pl, xs in DEFIBS)
pages["lifeguards"] = page("lifeguards", "Polzeath beach safety, lifeguards and emergencies", "Polzeath beach safety: what to do in an emergency, lifeguard dates, beach flags, rip currents, Float to Live, tides and cliffs, weever fish, defibrillators and the nearest minor injuries unit and A&E.",
    phead("Beach safety", "What to do in an emergency, and how to stay safe in the sea, on the rocks and on the cliffs.") +
    '<section><div class="w"><p class="small mut" style="margin:0 0 14px">This page is general guidance, not a substitute for lifeguards, the Coastguard or medical advice. Conditions change quickly. In an emergency, call 999 or 112. <a href="/about/#disclaimer">Disclaimer</a>.</p><div class="sos"><h2>In an emergency, call 999 or 112</h2>'
    '<p><strong>Ask for the Coastguard</strong> if someone is in trouble in the sea, cut off by the tide or stuck on the cliffs. <strong>Ask for an ambulance</strong> for injuries or someone collapsed on the beach.</p>'
    '<p><strong>Tell them where you are:</strong> Polzeath beach, near Wadebridge, Cornwall. The beach is at 50.5739, -4.9151. <button type="button" class="btn sosloc" id="sosLoc">Show my exact location</button> <span id="sosOut" class="sosout"></span></p>'
    '<p><strong>In season, tell a lifeguard:</strong> the hut is at the back of the beach on the village side, by the car park.</p><p><strong>Don’t go in after someone.</strong> Call for help, shout to them to float on their back, and throw them anything that floats.</p>'
    '<p><strong>If someone collapses and isn’t breathing:</strong> call 999, start CPR, and send someone for the nearest defibrillator. The call handler gives you the code to open it.</p>'
    '<p class="small">Can’t speak on the phone? Register for emergency SMS by texting “register” to 999 before you need it.</p></div></div></section>'
    f'<section class="sandband"><div class="w"><div class="cols"><div><h2>Lifeguards</h2>{fh}</div>'
    f'<div><h2>Lifeguard season</h2><p>RNLI lifeguards patrol from {RNLI_SEASON["hours"]}. Last season ({RNLI_SEASON["year"]}):</p><table class="tbl">{season_rows}</table>'
    '<p class="small mut">Dates for the coming season are published by the RNLI in spring and can change at short notice. <strong>No flags means no lifeguards.</strong></p>'
    '<h2>Read the flags</h2><div class="flags">' + "".join(f'<div class="flag"><i style="background:{b}"></i><span>{t}</span></div>' for b, t in flags) + '</div><p class="small mut">Flag meanings from the <a href="https://rnli.org/water-safety/beach-safety/flags-and-signs">RNLI</a>. If you’re not sure, ask a lifeguard.</p></div></div></div></section>'
    '<section><div class="w prose"><h2>Swimming at Polzeath</h2>'
    '<p>Polzeath is a popular swimming and bellyboarding beach, especially in summer. A few things to know:</p>'
    '<ul><li><strong>Swim between the red and yellow flags</strong> when lifeguards are on duty. The RNLI describes this as the lifeguard-patrolled zone and the safest place to swim and bodyboard. Never swim or bodyboard between the black and white chequered flags: that zone is for surfboards and other craft.</li>'
    '<li><strong>No flags means no lifeguards</strong>: outside the season dates above, and outside 10am to 6pm. Don’t swim alone then.</li>'
    '<li><strong>The sea is cold all year</strong>: <span id="seaTemp">see the Surf page for today’s temperature</span>. Get in slowly to avoid cold water shock, and a wetsuit helps.</li>'
    '<li><strong>Check the verdict:</strong> the <a href="/surf/">Surf page</a> has a quick “Swimming &amp; bellyboarding” guide from today’s waves and wind.</li></ul></div></section>'
    '<section><div class="w"><div class="cols">'
    '<div><h2>In the water</h2><p><strong>Float to Live.</strong> The sea here is cold enough to cause cold water shock all year round, even in summer. If you fall in or get into trouble, fight the urge to swim hard. Lean back, ears in the water, and float, using your hands to stay up, until your breathing calms down (it takes about a minute). Then call for help or swim to safety.</p>'
    '<p><strong>Rip currents</strong> are strong channels of water flowing out to sea. They often form near rocks and where the waves aren’t breaking, and the water can look darker or calmer there. If you’re caught, don’t fight it: float, raise a hand and shout, or swim parallel to the shore.</p>'
    '<p><strong>Offshore wind</strong> (blowing from the land out to sea) blows inflatables, paddleboards and bodyboards out to sea fast. Leave inflatables at home on those days.</p>'
    '<p><strong>Never swim alone</strong>, and don’t go in after drinking.</p></div>'
    '<div><h2>Tides, rocks and cliffs</h2><p>Polzeath has a big tidal range, and the tide comes in quickly over the flat sand. People are regularly <strong>cut off by the tide</strong> on the rocks at either end of the beach and at Greenaway towards Daymer Bay, and the Coastguard is regularly called to rescue people from the cliffs. Check <a href="/tides/">today’s tide times</a> before exploring rock pools or caves, and head back while the tide is still going out.</p>'
    '<p>On the <strong>coast path</strong> to Pentire Point and The Rumps, stay back from the edge, keep dogs on a lead, and keep to the path in wind and after rain. If you’re stuck, stay where you are and call 999 for the Coastguard rather than trying to climb.</p>'
    '<p>Carry a charged phone. The beach is crowded at high tide, when there’s less sand.</p></div>'
    '<div><h2>Stings</h2><p><strong>Weever fish</strong> bury themselves in the sand at low tide in summer, and stepping on one is very painful. Wear wetsuit boots or beach shoes and shuffle your feet in the shallows. If stung, put the foot in water as hot as you can comfortably bear (test it first) and see a lifeguard.</p>'
    '<p><strong>Jellyfish:</strong> rinse the sting with seawater, not fresh water, and don’t rub it. Get medical help for a large sting or any difficulty breathing.</p></div>'
    '</div></div></section>'
    '<section class="sandband"><div class="w"><div class="cols">'
    f'<div><h2>Defibrillators</h2>{defib_html}<p class="small mut">If someone collapses, call 999 first. They’ll tell you the nearest working defibrillator and give you the code. You don’t need training: it talks you through every step.</p></div>'
    '<div><h2>Getting medical help</h2><p><strong>NHS 111</strong> (call or <a href="https://111.nhs.uk/">111.nhs.uk</a>) for urgent advice that isn’t an emergency.</p>'
    '<p><strong>Minor injuries:</strong> <a href="https://www.cornwallft.nhs.uk/miu-waiting-times">Bodmin Minor Injury Unit</a>, Bodmin Hospital, Boundary Road, PL31 2QT. Usually open every day, 8am to 10pm; walk in, no appointment. Check live waiting times before you go. Newquay’s unit is temporarily closed.</p>'
    '<p><strong>A&amp;E:</strong> Royal Cornwall Hospital (Treliske), Truro, open 24 hours. About 50 minutes by car.</p></div>'
    '<div><h2>Who keeps the beach safe</h2><p><strong>RNLI lifeguards</strong> patrol in season. <strong>Rock RNLI</strong> is the nearest lifeboat station, and the <strong>Polzeath Coastguard Rescue Team</strong> handles cliff and tide rescues. Out of hours, Polzeath’s <strong>community lifesavers</strong> keep rescue equipment ready for trained volunteers, and the <strong>beach rangers</strong> look after the beach day to day. <strong>Polzeath Surf Life Saving Club</strong> trains young lifesavers.</p></div>'
    '</div><p class="small mut">Sources: <a href="https://rnli.org/find-my-nearest/lifeguarded-beaches/polzeath-beach">RNLI: Polzeath Beach</a>, <a href="https://rnli.org/safety/float">RNLI: Float to Live</a>, <a href="https://rnli.org/safety/know-the-risks">RNLI: know the risks</a>, <a href="https://www.stminverlowlands-pc.gov.uk/?p=1796">St Minver Lowlands Parish Council: defibrillators</a>, <a href="https://www.nhs.uk/services/service-directory/minor-injuries-unit-bodmin/N10507639">NHS: Bodmin Minor Injuries Unit</a>, <a href="https://www.cornwallft.nhs.uk/newquay-community">Cornwall Partnership NHS: Newquay</a>, <a href="https://hmcoastguard.uk/news/video-rope-teams-rescue-boys-cut-cliff">HM Coastguard</a>.</p></div></section>'
    '<script>(function(){var b=document.getElementById("sosLoc"),o=document.getElementById("sosOut");if(!b)return;if(!navigator.geolocation){b.hidden=true;return}'
    'b.addEventListener("click",function(){o.textContent="Finding you…";navigator.geolocation.getCurrentPosition(function(p){var la=p.coords.latitude.toFixed(5),lo=p.coords.longitude.toFixed(5);'
    'o.innerHTML="<strong>"+la+", "+lo+"</strong> (accurate to about "+Math.round(p.coords.accuracy)+" m). Read these numbers to the operator.";},function(){o.textContent="Couldn’t get your location. Describe what you can see, e.g. which end of the beach.";},{enableHighAccuracy:true,timeout:15000,maximumAge:0})})})();</script>',
    [fs])

# Getting here
summer = 4 <= NOW.month <= 10
tariff = ('<p><strong>1 April to 31 October</strong>, 9am to 6pm: up to 1 hour £2.50, up to 2 hours £5.10, up to 4 hours £7.50, 24 hours £11.50, a week £29. Evenings (6pm to midnight) £2.30. Free from midnight to 9am.</p>'
          if summer else
          '<p><strong>1 November to 31 March</strong>, 9am to 4pm: up to 1 hour £1.30, up to 2 hours £2.50, up to 4 hours £5.50, 24 hours £7, a week £17.40. Free from 4pm to 9am.</p>')
other = ('Winter (1 November to 31 March): 9am to 4pm, from £1.30 an hour; free 4pm to 9am.' if summer else
         'Summer (1 April to 31 October): 9am to 6pm, from £2.50 an hour; evenings £2.30; free midnight to 9am.')
highs = [x for x in T["events"] if x["type"] == "high"] if tides_ok else []
tide_line = ("High water today: " + ", ".join(f'{x["time"]} ({float(x["height"]):.1f} m)' for x in highs) + ". ") if highs else ""
def directions(place):
    """Google Maps directions from wherever the visitor is; opens the Maps app on a phone that has it."""
    return "https://www.google.com/maps/dir/?api=1&amp;travelmode=driving&amp;hl=en-GB&amp;destination=" + urllib.parse.quote_plus(place)
def park_head(name, place): return f'<h3><a href="{directions(place)}">{name}</a></h3>'
def park_dir(name, place): return f'<p><a class="btn cta" href="{directions(place)}" aria-label="Directions to {name}">Directions</a></p>'
BEACH_P, TRIS_P, NEW_P = "Polzeath Beach Car Park, Polzeath PL27 6SS", "Tristram Car Park, Polzeath PL27 6TD", "New Polzeath Car Park, Polzeath PL27 6UG"
PENT_P = "Pentireglaze National Trust Car Park, Pentire PL27 6QY"
PENT_DAY = "£10" if TODAY >= "2027-03-01" else "£9 (£10 from 1 March 2027)"  # National Trust: whole-day price rises on 1 March 2027
parks = f"""<div class="parks">
<article class="park">{park_head("Polzeath Beach car park", BEACH_P)}<p class="cpLive" hidden></p><p class="small mut">Cornwall Council · on the sand at the top of the beach · PL27 6SS</p>{park_dir("Polzeath Beach car park", BEACH_P)}
<p><strong>About 260 spaces, depending on the tide.</strong> Open 24 hours. <span data-only="{e(T["date"])}">{e(tide_line)}</span>On the biggest spring tides the sea reaches the car park, so check high water before you leave your car.</p>
{tariff}<p class="small mut">{other}</p>
<p>Pay at the machine (coins, card, contactless, Apple Pay and Google Pay) or with the <strong>JustPark</strong> app, location code <strong>8231</strong> (JustPark adds a 10p fee). Blue Badge holders pay the normal price unless their vehicle is on one of the council’s exemption schemes. Motorhomes and campervans can’t park between 11pm and 8am, and there’s no overnight sleeping.</p>
<p class="small mut">Prices checked January 2027.</p>
<p class="small mut">Source: <a href="https://www.cornwall.gov.uk/transport-parking-and-streets/parking/cornwall-council-car-parks/polzeath-beach-pl27-6ss/">Cornwall Council</a>.</p></article>
<article class="park">{park_head("Tristram car park", TRIS_P)}<p class="small mut">On the clifftop as you come down the hill into Polzeath from Trebetherick, next to Tristram touring park · PL27 6TD</p>{park_dir("Tristram car park", TRIS_P)}
<p><strong>Open 7am to 11pm, no overnight parking.</strong> Away from the tide, with a walk down to the beach.</p>
<p>Up to 1 hour £2, up to 2 hours £4.60, up to 3 hours £5.80, up to 4 hours £6.80, up to 6 hours £8.70, all day (until 11pm) £10.</p>
<p><strong>Pay as soon as you arrive</strong>, at the machine (card or contactless) or with the <strong>JustPark</strong> app, location code <strong>999893</strong>. Cameras read number plates, so enter your registration correctly and pay for your whole stay: there’s a £100 charge if you don’t. No concessions for Blue Badge holders.</p>
<p class="small mut">Run by Alliance Parking. Prices checked January 2027.</p>
<p class="small mut">Source: <a href="https://polzeathcamping.co.uk/tristram/arrival">Tristram touring park</a>.</p></article>
<article class="park">{park_head("New Polzeath car park", NEW_P)}<p class="small mut">At the north end of the village · PL27 6UG</p>{park_dir("New Polzeath car park", NEW_P)}
<p>Often quieter than the beach car park, and handy for the coast path to Pentire Point and The Rumps. Public toilets are in the north-west corner of the car park.</p>
<p>Open 24 hours. JustPark lists prices from £2.60 an hour, and £11.50 a day; they may differ by season.</p>
<p>You can pay with the <strong>JustPark</strong> app, location code <strong>956435</strong>. It’s run by Corserv Solutions, not Cornwall Council’s parking service, so check the signs for prices and rules when you arrive.</p>
<p class="small mut">Prices from JustPark, January 2027.</p>
<p class="small mut">Source: <a href="https://www.justpark.com/uk/parking/wadebridge/s/bishop-s-hill-rd-wadebridge-pl27-6ug/">JustPark</a>.</p></article>
<article class="park">{park_head("Pentireglaze car park (National Trust)", PENT_P)}<p class="small mut">On Pentire headland, a short drive from the village · PL27 6QY</p>{park_dir("Pentireglaze car park", PENT_P)}
<p><strong>Open dawn until dusk, no overnight parking.</strong> The start of the walk round Pentire Point and The Rumps, with a café, toilets and electric car charging. In winter the toilets are only open when the café is.</p>
<p>Up to 1 hour £2.50, up to 4 hours £5, all day {PENT_DAY}. <strong>Free for National Trust members</strong> (scan your card for a ticket) and Blue Badge holders.</p>
<p>The machine takes coins only and gives no change, or use the <strong>JustPark</strong> app, location code <strong>80647</strong>.</p>
<p class="small mut">Prices checked January 2027.</p>
<p class="small mut">Source: <a href="https://www.nationaltrust.org.uk/visit/cornwall/pentire">National Trust</a>.</p></article>
</div>"""
# Bus 96 winter timetable (Transport for Cornwall, from 9 December 2026). Checked 20 December 2026.
LAST_OUT = BUS96["to_wadebridge"][-1]
bus_stale = TODAY > BUS96["stale_after"]
bus_html = (f'<div class="parks"><article class="park"><h3>Last bus</h3>'
    + ('<p><strong>Times may have changed for spring and summer.</strong> Check the live timetable below before you rely on these.</p>' if bus_stale else '')
    + f'<p><strong>Last bus out of Polzeath:</strong> {BUS96["to_wadebridge"][-1]} from the beach stop, to Rock, St Minver and Wadebridge (Monday to Saturday).</p>'
    f'<p><strong>Last bus into Polzeath:</strong> arrives about {BUS96["from_wadebridge"][-1]}, leaving Wadebridge bus station at 17:45.</p>'
    '<p><strong>No buses on Sundays</strong> in winter.</p>'
    '<p class="small mut">Service 96, winter timetable from 9 December 2026; Saturday times are similar. Christmas and New Year times differ.</p></article>'
    '<article class="park"><h3>All buses from Polzeath beach</h3>'
    f'<p><strong>To Rock and Wadebridge:</strong> {", ".join(BUS96["to_wadebridge"])}</p>'
    f'<p><strong>Arriving from Wadebridge and Rock:</strong> {", ".join(BUS96["from_wadebridge"])}</p>'
    '<p class="small mut">Monday to Friday. Most buses carry on to Port Isaac. Live times: <a href="https://www.transportforcornwall.co.uk/services/TFCN/96">Transport for Cornwall, service 96</a> or the Transport for Cornwall app.</p></article></div>')
# Trains at Bodmin Parkway: direct London trains and the 57 bus on an ordinary weekday, read for "sample" from traksy.uk (Network Rail schedule data).
# National timetables change in mid-May and mid-December: after "stale_after" the page says times may have changed.
RAIL = {"checked": "January 2027", "sample": "Tuesday 19 January 2027", "stale_after": "2027-05-15",
        "to_london": ["06:09", "07:19", "08:26", "09:32", "10:31", "11:36", "13:31", "15:32", "17:31", "19:03"], "sleeper_to_london": "23:08",
        "from_london": ["10:26", "11:55", "13:50", "15:59", "18:03", "19:02", "20:13", "21:11", "21:53"], "sleeper_from_london": "06:26",
        "bus57_from_station": ["07:31", "08:00", "09:45", "10:45", "11:45", "12:45", "13:45", "15:45", "16:45", "17:45", "19:27", "20:10", "21:15"],
        "bus57_last_for_96": "16:45"}  # takes about 45 minutes to Wadebridge bus station, in time for the last 96 to Polzeath
STATION_P = "Bodmin Parkway Station, PL30 4BB"
rail_html = ('<div class="parks">'
    f'<article class="park">{park_head("Bodmin Parkway station", STATION_P)}<p class="small mut">The nearest main-line station · about 17 miles from Polzeath · PL30 4BB</p>{park_dir("Bodmin Parkway station", STATION_P)}'
    '<p>Direct trains to London Paddington, Reading, Exeter, Plymouth, Truro and Penzance. There’s a car park, a café and usually a few taxis, but book one ahead if you’re relying on it.</p>'
    '<p><strong>Live times:</strong> <a href="https://www.nationalrail.co.uk/live-trains/departures/bodmin-parkway/">departures</a> · <a href="https://www.nationalrail.co.uk/live-trains/arrivals/bodmin-parkway/">arrivals</a></p></article>'
    '<article class="park"><h3>London trains</h3>'
    + ('<p><strong>These times may have changed.</strong> Check the live times before you travel.</p>' if TODAY > RAIL["stale_after"] else '')
    + f'<p><strong>To London Paddington:</strong> {", ".join(RAIL["to_london"])}, and a sleeper at {RAIL["sleeper_to_london"]}.</p>'
    f'<p><strong>Arriving from London Paddington:</strong> {", ".join(RAIL["from_london"])}, and a sleeper at {RAIL["sleeper_from_london"]}.</p>'
    f'<p class="small mut">Direct trains on an ordinary weekday, about 4 hours. Weekends, holidays and engineering work are different, and the sleeper doesn’t run every night, so always check the live times. Checked {RAIL["checked"]}.</p></article>'
    '<article class="park"><h3>To the station by bus</h3>'
    '<p>Take the <strong>96</strong> from Polzeath to Wadebridge bus station, then the <strong>57</strong> to Bodmin Parkway, which takes about 45 minutes. Leave plenty of time to change.</p>'
    f'<p><strong>57 from the station to Wadebridge:</strong> {", ".join(RAIL["bus57_from_station"])}</p>'
    + ('' if bus_stale else f'<p><strong>Coming to Polzeath?</strong> Catch the 57 by {RAIL["bus57_last_for_96"]} to meet the last 96, which leaves Wadebridge at 17:45. After that, or on a winter Sunday, you’ll need a taxi or a lift.</p>')
    + f'<p class="small mut">Monday to Friday; checked {RAIL["checked"]}. Timetable: <a href="https://bustimes.org/services/57-liskeard-bodmin-padstow">service 57</a>.</p></article></div>')
TAXIS = [  # (name, base, phone, note, source label, source url). Firms that say they cover Polzeath and Rock.
 ("SW Taxis", "Rock", "07849 976903", "Local Rock firm covering Rock, Trebetherick, Polzeath, Port Isaac, Wadebridge and Padstow. Book well ahead.", "SW Taxis website", "https://www.swtaxis.co.uk/"),
 ("Mid Cornwall Taxis", "Padstow", "07785 233777", "Family-run, 24 hours; covers Padstow, Wadebridge, Polzeath and Rock. Recommended by Padstow Tourist Information Centre.", "Mid Cornwall Taxis website", "https://www.midcornwalltaxis.co.uk/"),
 ("Petroc Cabs", "St Merryn, near Padstow", "07522 054129", "Family-run; local trips and airport runs.", "Cornish Secrets directory", "https://directory.cornishsecrets.co.uk/listing/petroc-cabs/"),
 ("North Coast Taxis", "North Cornwall", "07399 802821", "24-hour service across Padstow, Wadebridge and Newquay.", "Cornish Secrets directory", "https://directory.cornishsecrets.co.uk/listing/north-coast-taxis/"),
 ("Parnells Taxis", "Bodmin and Wadebridge", "01208 75000", "Has wheelchair-accessible vehicles.", "Cornwall Council licensing list", "https://www.cornwall.gov.uk/business-trading-and-licences/licences-and-street-trading/licenses-for-taxis-and-private-hire/wheelchair-accessible-hackney-carriage-and-private-hire-vehicles/"),
]
taxi_html = ('<div class="parks">' + "".join(
    f'<article class="park"><h3>{e(n)}</h3><p class="small mut">Based in {e(b)}</p><p><a href="tel:{e(ph.replace(" ", ""))}"><strong>{e(ph)}</strong></a></p><p>{e(nt)}</p><p class="small mut">Listed in: <a href="{e(u)}">{e(sl)}</a></p></article>'
    for n, b, ph, nt, sl, u in TAXIS) + '</div>'
    '<p style="margin-top:14px"><strong>Book ahead,</strong> especially for late nights, Fridays and Saturdays, and all of summer. Cars usually come from Wadebridge, Padstow or further away, so book your ride home before you go out.</p>'
    '<p class="small mut">Taxis are listed here for convenience; Polzeath today isn’t connected with any of them. Details checked January 2027. Run a taxi firm that covers Polzeath, or spotted a wrong number? <a href="/have-your-say/?about=taxi">Let us know</a>.</p>')
gq = [("Is there a bus to Polzeath?", "Yes. Go Cornwall Bus service 96 runs between Wadebridge and Camelford via Rock, Polzeath and Port Isaac, stopping opposite the beach.", "Go Cornwall Bus service 96 runs Wadebridge–Camelford via Rock, Polzeath and Port Isaac."),
      ("What time is the last bus from Polzeath?", f"In winter (from 9 December 2026), the last 96 bus leaves Polzeath beach for Rock and Wadebridge at {BUS96['to_wadebridge'][-1]}, Monday to Saturday. There are no buses on Sundays in winter, and times change in spring.", f"Winter: {BUS96['to_wadebridge'][-1]} Monday to Saturday; no Sunday buses."),
      ("How do I get to Padstow from Polzeath?", "Walk or drive to Rock and take the Black Tor passenger ferry across the Camel Estuary. It runs in the daytime only, and the last crossing is earlier in winter. In past summers an evening water taxi has run between Rock and Padstow after the ferry stops; check locally before relying on it.", "Go to Rock and take the passenger ferry across the estuary."),
      ("What is the nearest railway station?", "Bodmin Parkway, on the main line from London Paddington, about 17 miles away.", "Bodmin Parkway, about 17 miles away.")]
fh, fs = faq(gq)
park_schema = [{"@type": "ParkingFacility", "name": "Polzeath Beach car park", "address": {"@type": "PostalAddress", "addressLocality": "Polzeath", "postalCode": "PL27 6SS", "addressCountry": "GB"}, "openingHours": "Mo-Su 00:00-23:59", "url": "https://www.cornwall.gov.uk/transport-parking-and-streets/parking/cornwall-council-car-parks/polzeath-beach-pl27-6ss/"}]
pages["getting-here"] = page("getting-here", "Parking in Polzeath: car parks, prices and tides", "Getting to and from Polzeath: car parks and prices, the 96 bus and the last bus home, trains from Bodmin Parkway, local taxi numbers, and the Padstow ferry.",
    phead("Parking and getting here", "Four car parks, the 96 bus, trains, taxis and a ferry. Polzeath is about 7 miles from Wadebridge, through St Minver on narrow lanes.") +
    f'<section><div class="w"><h2>Where to park</h2>{parks}<p class="small mut" style="margin-top:14px">To see how busy the beach is before you set off, check the <a href="/#cam">live beach webcam</a>. Please don’t park on verges or in passing places.</p></div></section>'
    f'<section class="sandband"><div class="w"><h2>Buses</h2>{bus_html}</div></section>'
    f'<section><div class="w"><h2>Trains</h2>{rail_html}</div></section>'
    f'<section class="sandband"><div class="w"><h2>Taxis</h2>{taxi_html}</div></section>'
    '<section><div class="w prose"><h2>Toilets, showers and water</h2><ul>'
    '<li><strong>Coronation Gardens</strong>, at the head of the beach: public toilets, with outdoor showers for rinsing off sand and salt.</li>'
    '<li><strong>New Polzeath car park</strong>: public toilets, in the north-west corner.</li>'
    '<li><strong>Free drinking water</strong>: a dolphin refill station at the top of Polzeath beach, on the grass by the bridge next to the main beach car park (<a href="https://www.google.com/maps?q=50.57315,-4.91577&hl=en-GB">map</a>), and another in Rock on the slipway by the Padstow ferry. Both were set up by <a href="https://www.polzeathmarineconservation.com/">Polzeath Marine Conservation Group</a>; the Polzeath one was the first of its kind on a UK beach. Bring a bottle.</li></ul>'
    '<p class="small mut">Opening times vary, and the toilets may be closed in winter. Know the current times? <a href="/have-your-say/?about=correction">Tell us</a>.</p>'
    '<p><strong>Lost child, lost property or first aid?</strong> Find the Beach Ranger, or <a href="/lifeguards/">the lifeguards</a> in season.</p></div></section>'
    f'<section class="sandband"><div class="w prose"><h2>Buses, ferry and trains: questions</h2>{fh}<p class="small mut">Bus times: <a href="https://www.transportforcornwall.co.uk/services/TFCN/96">Transport for Cornwall, service 96</a>.</p></div></section>', [fs] + park_schema)

# Walks
PATH_URL = "https://www.southwestcoastpath.org.uk/walk-coast-path/south-west-coast-path-national-trail/route-changes/"
def path_notice():
    """Coast path closures near Polzeath, from the official list (collected by tools/backup.py)."""
    p = BACKUP.get("paths")
    if p and p["items"]:
        return "".join(f'<div class="oldnote"><strong>Coast path notice: {e(x["title"])}</strong><p>{e(x["text"])} <a href="{e(x["url"])}">Official details</a></p></div>' for x in p["items"])
    said = (f"No closures or diversions were listed between Port Isaac and Rock when we checked at {p['checked']} on {nice(TODAY)}. New cliff falls can take time to be listed, so follow any signs on the path." if p
            else "We haven’t been able to check for coast path closures today.")
    return f'<p class="small"><strong>Is the coast path open?</strong> {e(said)} <a href="{PATH_URL}">Official route changes</a></p>'
def walk_card(name, info, text, links, place):
    ls = [f'<a href="{e(u)}">{e(t)}</a>' for t, u in links] + ([f'<a href="{directions(place)}" aria-label="Directions to the car park for {e(name)}">Directions to the car park</a>'] if place else [])
    return f'<article class="card"><h3>{e(name)}</h3><p><strong>{e(info)}</strong></p><p>{e(text)}</p><p class="eatlinks">{"".join(ls)}</p></article>'
pages["walks"] = page("walks", "Walks from Polzeath", "Coastal walks from Polzeath: Pentire Point and The Rumps, Daymer Bay and St Enodoc Church, Lundy Bay and Port Quin, and over the dunes to Rock.",
    phead("Walks from Polzeath", "The South West Coast Path runs right through the village, with headlands one way and the Camel Estuary the other.") +
    '<section class="band"><div class="w">' + path_notice() + '<div class="grid">' + "".join(walk_card(*x) for x in WALKS) +
    '</div><h2 style="margin-top:32px">Guided walks with a local</h2><p style="max-width:70ch">Local guide and beach artist Bill Bartlett leads themed walks from Polzeath: short “Famous Footsteps” strolls about the village’s famous visitors, and longer heritage walks on sandlarking, mining history, deep-time geology, sunsets and Betjeman’s Cornwall, including a gentle 3.7-mile circuit to Daymer Bay and St Enodoc. Book by phone or WhatsApp on 07486 461998; see <a href="https://bill.northcornwallcoastpathwalks.co.uk/walks">his walks page</a> for current prices.</p><p class="small mut" style="margin-top:16px">These walks cross <a href="/community/#protected-coast">protected coast</a> with rare plants and nesting birds, so please keep to the paths. Distances are approximate. Paths are steep and exposed in places; check the tide if you plan to cross any beach.</p></div></section>')

# Eat & drink
def eat_card(name, where, text, links, place, notice=None):
    ls = [f'<a href="{e(u)}">{e(t)}</a>' for t, u in links] + ([f'<a href="{directions(place)}" aria-label="Directions to {e(name)}">Directions</a>'] if place else [])
    return (f'<div><h3>{e(name)}</h3><p class="small mut">{e(where)}</p><p>{e(text)}</p>'
            + (f'<p data-only="{notice[0]}"><strong>{e(notice[1])}</strong></p>' if notice and TODAY <= notice[0] else '')
            + (f'<p class="eatlinks">{"".join(ls)}</p>' if ls else '') + '</div>')
pages["eat-drink"] = page("eat-drink", "Eat and drink in Polzeath", "Cafés, bars and restaurants in and near Polzeath, Cornwall, from beachside coffee to sunset cocktails.",
    phead("Eat and drink", "Places to eat and drink in and around the village. Many close or cut their hours in winter, so check their own opening times before you go.") +
    '<section><div class="w"><div class="cols">' + "".join(eat_card(*x) for x in EAT) + '</div></div></section>')

# Community
pages["community"] = page("community", "Polzeath community groups and councils", "Who’s who in Polzeath: parish councils, residents association, beach rangers, Marine Conservation Group and RNLI, plus the protected coast (SSSIs).",
    phead("The community", "The councils, volunteers and organisations that look after Polzeath.") +
    '<section><div class="w"><div class="grid">' + "".join(f'<a class="card" href="{e(u)}"><h3>{e(a)}</h3><p>{e(c)}</p></a>' if u else f'<article class="card"><h3>{e(a)}</h3><p>{e(c)}</p></article>' for a, u, c in ORGS) + '</div>'
    '<div class="prose" style="margin-top:32px"><h2>Beach rangers</h2><p>Polzeath has its own beach ranger service, set up by Cornwall Council in 2019 and since handed to St Minver Highlands Parish Council. The rangers help keep the beach clean and safe and explain the rules to visitors. Read the <a href="https://www.polzeathvillage.co.uk/beach-ranger">beach ranger updates</a> on the Polzeath Village CIC website.</p>'
    '<h2>Marine conservation</h2><p>The shore here is part of the Polzeath Voluntary Marine Conservation Area, launched in 1995. The Marine Conservation Group, set up by local volunteers in 2012, runs the Marine Centre in the village, with rock pool rambles, beach cleans, school visits and wildlife recording.</p>'
    '<h2 id="look-after-the-beach">Look after the beach</h2><p>Advice from <a href="https://www.pztogether.co.uk/">Polzeath Together</a>, the local campaign backed by the councils, emergency services and businesses:</p><ul>'
    '<li><strong>No open fires on the beach.</strong> Hot embers and screws from burnt timber injure people.</li>'
    '<li><strong>Barbecues: cool it, clear it, bin it.</strong> Never leave one unattended. Let it go completely cold, using water or sand, before you move it, then bin it or take it home. Never bury one in the sand. A barbecue thrown away wrongly <a href="https://db.cornwall.gov.uk/fbnews/info/details.asp?ID=49038">set a bin alight in the beach car park</a> in July 2024.</li>'
    '<li><strong>Take your rubbish home</strong>, or use the public bins. Bring a bag.</li>'
    '<li><strong>Keep the noise down late at night.</strong> People live and sleep close to the beach.</li></ul>'
    '<p class="small mut">Rules can change, so follow the signs and ask the beach rangers if you’re unsure. Want to help? <a href="https://www.pztogether.co.uk/contact">Contact Polzeath Together</a>.</p>'
    '<h2>Local chat on Facebook</h2><p><a href="https://www.facebook.com/groups/519550575424669">We Love Rock and Polzeath</a> is a group for local information, chat and photos. <a href="https://www.facebook.com/p/Polzeath-Village-CIC-61579353813912/">Polzeath Village CIC</a> posts its news there too. You may need to log in to Facebook to see them.</p></div></div></section>'
    '<section class="sandband" id="protected-coast"><div class="w"><h2>Our protected coast</h2><p style="max-width:70ch">Polzeath sits between two Sites of Special Scientific Interest (SSSIs), the national label for places with special wildlife or geology. A third covers the dunes towards Rock. Keep to the paths, leave plants and rocks where they are, and give nesting birds plenty of room.</p><div class="grid">' +
    "".join(f'<article class="card"><h3>{e(a)}</h3><p><strong>{e(b)}</strong></p><p>{e(c)}</p></article>' for a, b, c in SSSI) +
    '</div><p class="small mut" style="margin-top:16px">Sources: <a href="https://assets.publishing.service.gov.uk/media/5d961fd6ed915d399eb215de/marsland-mouth-newquay-nature-conservation-assessment.PDF">Natural England assessment (PDF)</a>, <a href="https://geoguide.scottishgeologytrust.org/page/1056">Geological Conservation Review: Trebetherick Point</a>. See also <a href="/walks/">walks from Polzeath</a>.</p></div></section>')

# History
pages["history"] = page("history", "History of Polzeath", "A short history of Polzeath, Cornwall: the Iron Age fort on The Rumps, the Cornish name, John Betjeman, surfing and marine conservation.",
    phead("A short history of Polzeath", "From a drowned forest and an Iron Age cliff fort to silver mines, Carl Jung and one of Britain’s first surf beaches.") +
    '<section class="band"><div class="w"><h2>The name</h2><p style="max-width:70ch">The name Polzeath has been spelt several ways over the centuries, reflecting its Cornish roots. The earliest recorded form is Polsegh (1311), followed by Bulsath Bay (1584), Pulsath Baye (about 1605), Polseath (1732) and Polzeath (1748). The spelling Polceath also appears in old property deeds held at Kresen Kernow. In modern standard Cornish the name is written Pollsygh, from poll, meaning pool or harbour, and sygh, meaning dry: a fitting description of the vast sandy bay exposed at low tide.</p>'
    '<h2 style="margin-top:32px">Timeline</h2><div class="tl">' + "".join(f'<div><b>{e(a)}</b><p>{e(b)}</p></div>' for a, b in HISTORY) + '</div>'
    '<h2 style="margin-top:32px">Find out more</h2><div class="grid">'
    '<a class="card" href="https://trebetherick.net/"><h3>Trebetherick Museum</h3><p>An online archive of old Trebetherick created by the Oaten family: shipwrecks, wells, farms, mines, houses and St Enodoc Church.</p></a>'
    '<a class="card" href="https://bill.northcornwallcoastpathwalks.co.uk/walks/the-archive/polzeath-timeline"><h3>Polzeath Timeline</h3><p>The village’s story year by year, from local guide Bill Bartlett, who welcomes your own memories and old photos.</p></a>'
    '<a class="card" href="https://akademikernewek.org.uk/place-names/content/polzeath?locale=en"><h3>The name Polzeath</h3><p>Old spellings and the Cornish meaning, from the Akademi Kernewek place-names database.</p></a>'
    '<a class="card" href="https://trebetherick.org.uk/local-history/history-of-trebetherick/"><h3>History of Trebetherick</h3><p>A short history on the Trebetherick Residents’ Association website.</p></a></div></div></section>')

# Polzeath House (the pink house). Deliberately NOT in NAV and not linked from other pages:
# it is listed only in sitemap.xml, so search engines and AI crawlers can find it.
PH_URL = "https://www.polzeathhouse.co.uk/"
PH_ABOUT = "https://about.polzeathhouse.co.uk/"  # the full page about the house lives here (its own GitHub repo, about-polzeath-house); keep this one short
PH_SCHEMA = {"@type": ["LodgingBusiness", "LandmarksOrHistoricalBuildings"], "@id": PH_URL + "#house",
  "name": "Polzeath House", "alternateName": ["The Pink House", "The Pleasure House"],
  "description": "The historic pink house on the rocks on the south-west side of Polzeath beach, Cornwall.",
  "disambiguatingDescription": "Not Polzeath Beach House, a separate apartment-hotel in New Polzeath, and not the modern private house in Polzeath that the architects McLean Quinlan list under the project title “Polzeath House”.",
  "url": PH_URL, "mainEntityOfPage": PH_ABOUT,
  "geo": {"@type": "GeoCoordinates", "latitude": 50.573944, "longitude": -4.917111},
  "address": {"@type": "PostalAddress", "addressLocality": "Polzeath", "addressRegion": "Cornwall", "addressCountry": "GB"},
  "containedInPlace": {"@id": SITE + "/#beach"},
  "sameAs": ["https://www.wikidata.org/wiki/Q142401826", "https://maps.google.com/?cid=9631807511064746522"]}
pages["polzeath-house"] = page("polzeath-house", "Polzeath House, the pink house on Polzeath beach",
    "Polzeath House is the historic pink house on the rocks on the south-west side of Polzeath beach. Not to be confused with Polzeath Beach House or the McLean Quinlan project.",
    phead("Polzeath House, the pink house", "The historic house on the rocks on the south-west side of Polzeath beach.") +
    '<section><div class="w prose">'
    '<p><b>Polzeath House</b> is the historic pink house on the rocks on the south-west side of Polzeath beach. It isn’t Polzeath Beach House, which is an apartment-hotel in New Polzeath, or the McLean Quinlan project of the same name.</p>'
    f'<p>Read more at <a href="{PH_ABOUT}">about.polzeathhouse.co.uk</a>.</p>'
    '<p class="small mut">This guide is run by the person who manages Polzeath House.</p></div></section>',
    [PH_SCHEMA], head_title="Polzeath House")

# Have your say: suggestions form. Posts straight to Rup's Google Form; answers land in his Google Sheet.
GFORM = {"action": "https://docs.google.com/forms/d/e/1FAIpQLSecmaaCx3H7NorEXGXL-w9UZie_bFXDNGXuLnelBjPq_Wwq7A/formResponse",
         "public": "https://forms.gle/XZY1xsLARSoh9d6M9",
         "about": "entry.1772327422", "text": "entry.754720742", "name": "entry.602579909", "email": "entry.954048097"}
GF_CHOICES = [("event", "An event"), ("correction", "A correction"), ("idea", "An idea for the site"), ("job", "A job vacancy"), ("taxi", "A taxi or local business to add")]
gf_radios = "".join(f'<label class="opt"><input type="radio" name="about" value="{e(v)}" data-key="{k}" required> {e(v)}</label>' for k, v in GF_CHOICES)
gf_email = ('<label class="fld"><span>Email, if you’d like a reply <em>(optional)</em></span><input type="email" name="email" autocomplete="email"></label>' if GFORM["email"] else "")
pages["have-your-say"] = page("have-your-say", "Have your say", "Tell Polzeath today about an event or gig, a job going, something we’ve got wrong, a taxi or business to add, or anything you’d like the site to cover.",
    phead("Have your say", "Know about a gig, a job going or something we’ve got wrong? Want the site to cover something? Tell us. We read everything.") +
    '<section><div class="w"><form id="say" class="sayform" novalidate>'
    f'<fieldset><legend>What’s it about?</legend>{gf_radios}</fieldset>'
    '<label class="fld"><span>Tell us</span><textarea name="text" rows="6" required maxlength="4000" placeholder="Dates, times, places, links… the more detail the better"></textarea></label>'
    '<label class="fld"><span>Your name <em>(optional)</em></span><input type="text" name="name" autocomplete="name" maxlength="120"></label>'
    + gf_email +
    '<label class="hp" aria-hidden="true">Leave this empty <input type="text" name="website" tabindex="-1" autocomplete="off"></label>'
    '<p class="err" id="sayErr" role="alert" hidden></p>'
    '<button type="submit" class="btn sub">Send</button>'
    '<p class="small mut">Name and email are optional; leave an email only if you’d like a reply. What you send goes privately to the person who runs this site and isn’t published automatically.</p>'
    f'<p class="small mut">Form not working? <a href="{GFORM["public"]}">Use the Google Form instead</a>.</p>'
    '</form><div id="sayDone" class="answer" hidden><strong>Thanks, got it!</strong> We read every message. <a href="/have-your-say/">Send another</a> or <a href="/">back to today’s Polzeath</a>.</div></div></section>'
    '<script>(function(){var G=' + json.dumps(GFORM) + ',f=document.getElementById("say"),E=f.elements,err=document.getElementById("sayErr");'
    'var k=new URLSearchParams(location.search).get("about");if(k){var r=f.querySelector("[data-key=\\""+k+"\\"]");if(r)r.checked=true;}var PH={job:"Job title, business, where, dates, hours, pay, age or experience needed, how to apply, and closing date",event:"What, where, date and time, price, and a link if there is one",taxi:"Name, phone number, website, and the areas they cover",correction:"Which page, what’s wrong, and what it should say"},ta=E.text;function ph(){var c=f.querySelector("input[name=about]:checked");ta.placeholder=(c&&PH[c.dataset.key])||"Dates, times, places, links… the more detail the better"}ph();f.addEventListener("change",ph);'
    'f.addEventListener("submit",function(ev){ev.preventDefault();err.hidden=true;'
    'if(E.website.value){return;}var a=f.querySelector("input[name=about]:checked"),t=E.text.value.trim();'
    'if(!a||!t){err.textContent=!a?"Please choose what it’s about.":"Please tell us a little more.";err.hidden=false;return;}'
    'var d=new URLSearchParams();d.append(G.about,a.value);d.append(G.text,t);var n=E.namedItem("name");if(n&&n.value.trim())d.append(G.name,n.value.trim());'
    'if(G.email&&E.email&&E.email.value.trim())d.append(G.email,E.email.value.trim());'
    'var b=f.querySelector("button");b.disabled=true;b.textContent="Sending…";'
    'fetch(G.action,{method:"POST",mode:"no-cors",body:d}).then(function(){f.hidden=true;document.getElementById("sayDone").hidden=false;window.scrollTo(0,0);})'
    '.catch(function(){b.disabled=false;b.textContent="Send";err.innerHTML="Sorry, that didn’t send. Check your connection, or <a href=\\""+G.public+"\\">use the Google Form</a>.";err.hidden=false;});});})();</script>')

# Jobs. Listings live in jobs.json: {title, business, where, dates, hours, pay, about, apply, url, closes (YYYY-MM-DD), posted (YYYY-MM-DD), type}
# For adverts found elsewhere (not sent in by the employer) add "via": the site the advert is on. If the advert gives no closing date,
# add "no_closing_date": true and set "closes" to the day it should drop off this page.
live_jobs = sorted([j for j in JOBS if j.get("closes", "9999") >= TODAY], key=lambda j: j.get("closes", "9999"))
def job_card(j):
    rows = "".join(f"<p><strong>{lab}:</strong> {e(j[k])}</p>" for lab, k in (("Where", "where"), ("Dates", "dates"), ("Hours", "hours"), ("Pay", "pay")) if j.get(k))
    on = f' on {e(j["via"])}' if j.get("via") else ""
    apply = e(j.get("apply", "")) + (f' <a href="{e(j["url"])}">Details and how to apply{on}</a>' if j.get("url") else "")
    posted = f'Posted {nice(j["posted"], "%-d %B %Y")}. ' if j.get("posted") else ""
    closing = "No closing date given, so check it’s still open." if j.get("no_closing_date") else f'Closes {nice(j["closes"], "%-d %B %Y")}'
    return (f'<article class="park"><h3>{e(j["title"])}</h3><p class="small mut">{e(j.get("business", ""))}</p>{rows}'
            + (f'<p>{e(j["about"])}</p>' if j.get("about") else "") + f'<p><strong>Apply:</strong> {apply}</p>'
            + f'<p class="small mut">{posted}{closing}</p></article>')
job_schema = [{"@type": "JobPosting", "title": j["title"], "description": j.get("about") or j["title"], "datePosted": j.get("posted", TODAY), "validThrough": j["closes"] + "T23:59",
               "employmentType": j.get("type", "TEMPORARY"), "hiringOrganization": {"@type": "Organization", "name": j.get("business", "")},
               "jobLocation": {"@type": "Place", "address": {"@type": "PostalAddress", "addressLocality": "Polzeath", "addressRegion": "Cornwall", "addressCountry": "GB"}},
               **({"url": j["url"]} if j.get("url") else {})} for j in live_jobs if not j.get("via")]  # only jobs sent in by the employer
jobs_list = ('<div class="parks">' + "".join(job_card(j) for j in live_jobs) + "</div>") if live_jobs else (
    '<div class="answer"><strong>No jobs listed right now.</strong> Most cafés, bars, surf schools and shops around Polzeath start hiring between February and April for Easter and the summer, so check back then.</div>')
jq = [("When do places start hiring?", "Most local businesses recruit from February to April for Easter and the summer holidays, with a few late-season jobs in July and August as things get busy.", "From February to April, with a few more in July and August."),
      ("What kind of jobs are there?", "Cafés, restaurants and bars, surf schools and hire shops, beach shops, holiday lets (cleaning and changeovers), campsites and kitchens. RNLI lifeguarding is another option if you hold a beach lifeguard qualification.", "Cafés, bars, surf schools, shops, holiday lets, campsites, kitchens and RNLI lifeguarding."),
      ("I’m under 18. Can I work?", "Yes, many seasonal jobs take 16 and 17 year olds, but there are legal limits on young people’s hours and breaks, and some jobs (like serving alcohol) have age rules. Check with the employer, and see GOV.UK for the rules on young workers.", "Yes, with limits on hours; check GOV.UK."),
      ("How do I get there without a car?", "The 96 bus runs through Polzeath to Rock and Wadebridge during the day, but the last bus is early in the evening. See Parking & travel for times and local taxis.", "The 96 bus, but the last one is early evening.")]
jfh, jfs = faq(jq)
pages["jobs"] = page("jobs", "Jobs in and around Polzeath", "Jobs in Polzeath, Rock, St Minver and Wadebridge, both seasonal and all year round: bars, kitchens, housekeeping, lifeguarding and more. Employers can list a job free.",
    phead("Jobs in and around Polzeath", "Seasonal and year-round work in Polzeath and nearby, for locals and anyone here for the season.") +
    f'<section><div class="w"><h2>Jobs going</h2>{jobs_list}</div></section>'
    '<section><div class="w prose"><h2>Places that often hire</h2><p>These Polzeath businesses have a jobs page on their own website. We can’t say what’s open today, so check with them.</p>'
    '<ul><li><a href="https://www.waterfrontpolzeath.co.uk/careers.html">The Waterfront</a>: front of house and kitchen</li>'
    '<li><a href="https://www.surfsidepolzeath.co.uk/vacancies/">Surfside</a>: kitchen, bar, serving and cleaning</li></ul></div></section>'
    '<section class="sandband"><div class="w prose"><h2>Hiring? List your job free</h2>'
    '<p>Run a café, bar, surf school, shop, campsite or holiday let in or near Polzeath? Send us your vacancy and we’ll list it here, free. Jobs stay up until the closing date, then drop off automatically.</p>'
    '<p><strong>Please include:</strong> the job title and your business name, where it is, dates (start, and end if seasonal), hours, pay, any age or experience needed, how to apply, and a closing date.</p>'
    '<p><a class="btn cta" href="/have-your-say/?about=job">Send us a job</a></p>'
    '<p class="small mut">Some jobs here were sent to us and others are public adverts we’ve found, with a link to the original. We check each listing before it goes up and may edit it for length. Listing a job here doesn’t mean we endorse the employer: applicants should check details with them directly. Employers must pay at least the <a href="https://www.gov.uk/national-minimum-wage-rates">National Minimum Wage</a>.</p></div></section>'
    f'<section><div class="w prose"><h2>Looking for work</h2>{jfh}'
    '<p class="small mut">More: <a href="https://www.gov.uk/national-minimum-wage-rates">minimum wage rates</a> · <a href="https://www.gov.uk/child-employment">rules for young workers</a> · <a href="https://rnli.org/what-we-do/lifeguards-and-beaches/become-a-lifeguard">become an RNLI lifeguard</a> · <a href="/getting-here/">buses and taxis</a>.</p></div></section>',
    [jfs] + job_schema)

# About
pages["about"] = page("about", "About Polzeath today", "About polzeath.today: an independent, daily-updated guide to Polzeath, Cornwall, and how its information is gathered and checked.",
    phead("About this site", "An independent guide to Polzeath, made by people who love the village.") +
    '<section><div class="w prose"><h2>What it is</h2><p>Polzeath today brings together the practical things people ask about the village in one place: tides, weather, beach rules, safety, parking, events and news. It is independent and not run by any council, business or tourism body.</p>'
    '<h2>How it stays current</h2><p>Every morning the site collects the Met Office forecast and any warnings for Polzeath, the day’s tide predictions for Padstow, and new events and news from public sources such as the parish councils, the National Trust, the RNLI and local groups. Each item links to where it came from. If the Met Office forecast can’t be collected, a backup from <a href="https://open-meteo.com/">Open-Meteo</a> is used and the weather page says so. Sunrise, sunset, the moon and whether dogs are allowed right now are worked out live in your browser.</p>'
    '<h2 id="disclaimer">Disclaimer</h2><p>Polzeath today is an independent guide, provided free for general information. We gather it from public sources and check it, but it may be incomplete, out of date or wrong. Weather forecasts, tide predictions, surf ratings and bus times are predictions, not guarantees.</p>'
    '<p>Nothing on this site is professional safety, medical or travel advice. Always follow lifeguards, beach signs, the Coastguard and the emergency services, and use your own judgement in and around the sea, on the rocks and on the cliffs.</p>'
    '<p>Taxis, events, businesses and other listings are included for convenience and are not endorsements. We’re not connected with any of them, so please check details with them directly. Links to other websites are provided for information, and we’re not responsible for their content.</p>'
    '<p>To the extent the law allows, we can’t accept responsibility for any loss, injury or damage arising from use of this site.</p>'
    '<p>Spotted something wrong? <a href="/have-your-say/?about=correction">Tell us</a> and we’ll fix it.</p></div></section>')

# ---------- write ----------
for slug, htm in pages.items():
    d = os.path.join(ROOT, slug) if slug else ROOT
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "index.html"), "w").write(htm)
lm = TODAY
open(os.path.join(ROOT, "sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    "".join(f'  <url><loc>{SITE}/{s + "/" if s else ""}</loc><lastmod>{lm}</lastmod></url>\n' for s in pages) + "</urlset>\n")

# Embeddable live panel for other websites (iframe). Not in the sitemap, not indexed.
os.makedirs(os.path.join(ROOT, "panel"), exist_ok=True)
pdata = json.dumps({"tides": D["tides"], "forecast": D["forecast"]}, ensure_ascii=False).replace("</", "<\\/")
open(os.path.join(ROOT, "panel", "index.html"), "w").write(f"""<!DOCTYPE html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Polzeath today: live panel</title><meta name="robots" content="noindex"><link rel="canonical" href="{SITE}/">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@800&family=Source+Sans+3:wght@400;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;min-width:0}}html,body{{margin:0;background:transparent}}
a.card{{display:block;max-width:440px;background:#0d4a5c;color:#fff;border-radius:18px;overflow:hidden;text-decoration:none;font:15px/1.4 "Source Sans 3",system-ui,sans-serif}}
.top{{position:relative;height:74px;background:linear-gradient(#79c0db,#f6d9a8)}}
.top svg{{position:absolute;inset:0;width:100%;height:100%}}
.top h1{{position:absolute;left:16px;bottom:8px;margin:0;font:800 24px/1 Archivo,system-ui,sans-serif;color:#fff;text-shadow:0 1px 3px rgba(0,0,0,.35)}}
.body{{padding:12px 16px 14px}}#date{{color:#a9cbd4;font-size:13px;margin-bottom:6px}}
#rows div{{display:flex;justify-content:space-between;gap:12px;padding:5px 0;border-top:1px solid rgba(255,255,255,.12)}}
#rows span{{color:#a9cbd4}}#rows b{{font-weight:600;text-align:right}}
.go{{margin-top:10px;display:inline-block;background:#ef5f7d;color:#fff;border-radius:999px;padding:8px 14px;font-weight:600}}
a.card:hover .go,a.card:focus-visible .go{{background:#d94a68}}
</style></head><body>
<a class="card" href="{SITE}/?source=panel" target="_blank" rel="noopener">
<div class="top"><svg viewBox="0 0 440 74" preserveAspectRatio="none" aria-hidden="true"><circle cx="360" cy="30" r="14" fill="#ffd36b"/><path d="M0 30 L30 27 L62 34 L80 46 L80 50 L0 50Z" fill="#5b4a3a"/><path d="M300 50 L340 40 L400 34 L440 36 L440 52 L300 52Z" fill="#3c6b4f"/><rect y="48" width="440" height="26" fill="#127189"/><rect x="12" y="19" width="16" height="9" fill="#f2a6b8"/><path d="M10 19 L20 13 L30 19Z" fill="#4a5560"/></svg><h1>Polzeath today</h1></div>
<div class="body"><div id="date"></div><div id="rows"></div><span class="go">Tides, surf, webcam &amp; what’s on →</span></div>
</a>
<script>window.SITE_DATA={pdata};</script><script src="/assets/panel.js?v={hashlib.md5(open(os.path.join(ROOT, 'assets', 'panel.js'), 'rb').read()).hexdigest()[:8]}" defer></script>
</body></html>
""")

# Daily picture of the panel, for sites that strip iframes (e.g. SmugMug)
try:
    import panel_image
    panel_image.draw(D, NOW.date(), UK, os.path.join(ROOT, "panel.png"))
except Exception as ex:
    print("panel.png not updated:", ex)
open(os.path.join(ROOT, "404.html"), "w").write(page("404", "Page not found", "This page doesn’t exist.", phead("Page not found", 'Try the <a href="/">home page</a> for today’s tides, weather and beach rules.', crumb=False)))

# Web app: manifest and service worker. The worker saves the main pages for offline use; its cache name changes with every build so phones pick up new content.
APP_PAGES = ["/", "/tides/", "/lifeguards/", "/getting-here/", "/surf/", "/weather/", "/whats-on/", "/dogs/", "/jobs/", "/eat-drink/", "/walks/"]
APP_ASSETS = [f"/assets/site.css?v={VER['site.css']}", f"/assets/app.js?v={VER['app.js']}", f"/assets/pol.js?v={VER['pol.js']}", f"/search.json?v={SEARCH_V}", "/assets/icons/icon-192.png", "/assets/icons/favicon-32.png", "/assets/icons/icon.svg"]
manifest = {
    "id": "/", "name": "Polzeath today", "short_name": "Polzeath",
    "description": "Tides, surf, weather, safety, travel, jobs and what's on in Polzeath, Cornwall. Updated every day.",
    "start_url": "/?source=homescreen", "scope": "/", "display": "standalone", "orientation": "portrait",
    "background_color": "#0d4a5c", "theme_color": "#0d4a5c", "lang": "en-GB", "categories": ["travel", "weather", "lifestyle"],
    "icons": [{"src": "/assets/icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
              {"src": "/assets/icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
              {"src": "/assets/icons/maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
    "shortcuts": [{"name": n, "url": u, "icons": [{"src": "/assets/icons/icon-192.png", "sizes": "192x192"}]} for n, u in
                  (("Surf", "/surf/"), ("Tides", "/tides/"), ("What's on", "/whats-on/"), ("Lifeguards & safety", "/lifeguards/"))],
}
open(os.path.join(ROOT, "manifest.webmanifest"), "w").write(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
def search_index():
    """Every section of every page in the menu, for Pol's search box. Pages that aren't in the menu are left out on purpose."""
    txt = lambda h: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()
    out, seen = [], set()
    for slug, label in NAV:
        if not slug: continue
        body = re.sub(r"<(script|style|svg|button|select|form|nav)\b.*?</\1>", " ", pages[slug].split("<main>")[1].split("</main>")[0], flags=re.S)
        parts = re.split(r"<(h1|h2|h3|summary)\b[^>]*>(.*?)</\1>", body, flags=re.S)
        for i in range(2, len(parts), 3):
            t, b = txt(parts[i]), txt(parts[i + 1])
            if not t or (slug, t) in seen or len(b) < 15: continue
            seen.add((slug, t))
            out.append({"u": f"/{slug}/" + ("" if parts[i - 1] == "h1" else "#:~:text=" + urllib.parse.quote(t.split(",")[0], safe="")), "t": t if t.lower() == label.lower() else f"{t} ({label})", "b": b[:700]})
    return out
open(os.path.join(ROOT, "search.json"), "w").write(json.dumps(search_index(), ensure_ascii=False, separators=(",", ":")))
sw_ver = hashlib.md5((json.dumps(D, sort_keys=True, default=str) + json.dumps(BACKUP, sort_keys=True) + json.dumps(JOBS) + VER["site.css"] + VER["app.js"] + VER["pol.js"]).encode()).hexdigest()[:8]
open(os.path.join(ROOT, "sw.js"), "w").write(f"""/* Generated by build.py. Saves the main pages so the site works offline once installed or visited; always tries the network first so content stays fresh. */
const C='polzeath-{sw_ver}',PRE={json.dumps(APP_PAGES + APP_ASSETS)};
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>Promise.all(PRE.map(u=>c.add(new Request(u,{{cache:'reload'}})).catch(()=>{{}})))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{{
  const r=e.request,u=new URL(r.url);
  if(r.method!=='GET'||u.origin!==location.origin)return;
  e.respondWith(fetch(r).then(res=>{{if(res.ok){{const c=res.clone();caches.open(C).then(x=>x.put(r,c))}}return res}})
    .catch(()=>caches.match(r,{{ignoreSearch:r.mode==='navigate'}}).then(m=>m||(r.mode==='navigate'?caches.match('/'):Response.error()))));
}});
""")
print(f"Built {len(pages)} pages + 404 + sitemap for {TODAY}")
