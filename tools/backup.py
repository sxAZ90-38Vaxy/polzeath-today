#!/usr/bin/env python3
"""Backup data for polzeath.today, collected by GitHub Actions (.github/workflows/backup-data.yml), not by Claude.
Writes backup.json: the Met Office 7-day forecast and beach safety warning, Padstow tides, a second forecast and today's biggest waves
from Open-Meteo, official Met Office weather warnings for Cornwall, and coast path closures near Polzeath. It never touches data.json.
build.py uses the forecasts and tides only when those in data.json are not today's, and shows the warnings whenever data.json has none.
Each source is independent: if one fails, its previous values stay, with their own date, and build.py ignores old ones."""
import datetime, html, json, os, re, sys, time, urllib.request
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(ROOT, "backup.json")
FORECAST = ("https://api.open-meteo.com/v1/forecast?latitude=50.574&longitude=-4.918&daily=weather_code,temperature_2m_max,"
            "temperature_2m_min,wind_gusts_10m_max&wind_speed_unit=mph&timezone=Europe%2FLondon&forecast_days=7")
WAVES = "https://marine-api.open-meteo.com/v1/marine?latitude=50.60&longitude=-4.98&daily=wave_height_max&timezone=Europe%2FLondon&past_days=7&forecast_days=2"
WARNINGS = "https://weather.metoffice.gov.uk/public/data/PWSCache/WarningsRSS/Region/sw"

MET = "https://weather.metoffice.gov.uk/forecast/gbux8nu67?new-design=false&date="  # the older design, used for the forecast
MET_NEW = "https://weather.metoffice.gov.uk/forecast/gbux8nu67"  # the current design, used for the beach safety advice
PATHS = "https://www.southwestcoastpath.org.uk/walk-coast-path/south-west-coast-path-national-trail/route-changes/"
TIDES = "https://www.tidetimes.co.uk/padstow-tide-times"

def get(url):
    for n in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "polzeath.today backup data"})
            return urllib.request.urlopen(req, timeout=30).read()
        except Exception:
            if n == 2: raise
            time.sleep(15 * (n + 1))

def words(code):
    """WMO weather code -> (summary, icon)"""
    for codes, out in (((0,), ("Sunny", "sun")), ((1, 2), ("Sunny intervals", "partcloud")), ((3,), ("Overcast", "cloud")),
                       ((45, 48), ("Fog", "cloud")), ((51, 53, 55, 56, 57), ("Drizzle", "rain")), ((61, 66), ("Light rain", "rain")),
                       ((63,), ("Rain", "rain")), ((65, 67), ("Heavy rain", "rain")), ((71, 73, 75, 77), ("Snow", "cloud")),
                       ((80,), ("Light showers", "showers")), ((81,), ("Showers", "showers")), ((82,), ("Heavy showers", "showers")),
                       ((85, 86), ("Snow showers", "showers")), ((95, 96, 99), ("Thunderstorms", "rain"))):
        if code in codes: return out
    raise ValueError(f"unknown weather code {code}")

def text(h): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()

def met_icon(summary):
    w = summary.lower()
    for words_, icon in ((("shower",), "showers"), (("rain", "drizzle", "thunder", "sleet", "hail"), "rain"), (("sunny intervals", "partly"), "partcloud"),
                         (("sunny", "clear"), "sun"), (("cloud", "overcast", "fog", "mist", "snow"), "cloud")):
        if any(x in w for x in words_): return icon
    raise ValueError(f"unknown Met Office summary {summary!r}")

_met = {}
def met_page(today):
    """The Met Office page, checked to be today's, split into {date: that day's tab}"""
    if not _met:
        page = get(MET + today).decode("utf-8")
        parts = re.split(r'<li class="day-tab[^"]*" id="dayTab\d+" data-date="(\d{4}-\d\d-\d\d)">', page)
        tabs = {d: t.split('id="viewport-container"')[0] for d, t in zip(parts[1::2], parts[2::2])}
        if not tabs or min(tabs) != today: raise ValueError(f"Met Office page starts on {min(tabs, default='no date')}")
        _met.update(page=page, tabs=tabs)
    return _met["page"], _met["tabs"]

def met_forecast(today):
    page, tabs = met_page(today); days = []
    for i in range(7):
        date = (datetime.date.fromisoformat(today) + datetime.timedelta(days=i)).isoformat()
        t = tabs[date]
        summary = html.unescape(re.search(r'alt="([^"]+?);?" class="tab-icon"', t)[1])
        summary = re.sub(r" (day|night)$", "", summary).replace("Light shower", "Light showers").replace("Heavy shower", "Heavy showers").replace("showerss", "showers")
        temp = lambda k: int(re.search(k + r" (?:day|night)time temperature: (-?\d+)", t)[1])
        sec = re.search(rf'<div id="{date}" class="forecast-table-section">(.*?)(?=<div id="\d{{4}}-\d\d-\d\d" class="forecast-table-section">|<div id="tide-day-0"|\Z)', page, re.S)[1]
        row = re.search(r'wind-gust-unit.*?</tr>', sec, re.S)
        gusts = [int(x) for x in re.findall(r'<div class="bold" data-unit="windSpeed" data-mph="(\d+)"', row[0])] if row else []
        x = {"date": date, "summary": summary, "icon": met_icon(summary), "max": temp("Maximum"), "min": temp("Minimum")}
        if gusts: x["gust"] = max(gusts)
        days.append(x)
    return {"date": today, "source": "https://weather.metoffice.gov.uk/forecast/gbux8nu67", "days": days}

# The Sea and Wind panels always say something. These openings are everyday advice or "nothing to say", not warnings.
# Anything else, including wording not seen before, counts as a warning, so that a new phrase is never mistaken for an all-clear.
MILD = ("enjoy the sea safely", "no wave safety advice", "no wind safety advice", "the wind may affect your control", "the wind and waves may affect your control")

def beach_advice(page, today):
    """Today's (sea, wind) safety advice from the current Met Office design, in the Met Office's words"""
    parts = re.split(r'<div id="overview-container-(\d{4}-\d\d-\d\d)"', page)
    if len(parts) < 3 or parts[1] != today: raise ValueError(f"Met Office beach page starts on {parts[1] if len(parts) > 1 else 'no date'}")
    out = []
    for kind in ("sea", "wind"):
        card = re.search(rf'<a class="card {kind}-card".*?</a>', parts[2], re.S)
        advice = card and re.search(r'<div class="card-text-body[^"]*">(.*?)</div>', card[0], re.S)
        if not advice or not text(advice[1]): raise ValueError(f"{kind} safety advice not found")
        if f"No {'wave' if kind == 'sea' else 'wind'} data" in card[0]: raise ValueError(f"no {kind} data for today")
        out.append(text(advice[1]))
    return out

def beach(today):
    """The Met Office beach safety warning for today, or None when it gives only everyday advice. Anything unreadable is an error, never "no warning"."""
    found = [x for x in beach_advice(get(MET_NEW).decode("utf-8"), today) if not x.lower().startswith(MILD)]
    return {"date": today, "checked": datetime.datetime.now(ZoneInfo("Europe/London")).strftime("%H:%M"), "warning": " ".join(found) or None}

# Places on the coast path between Port Isaac and the Rock ferry. (Newquay has its own West and East Pentire.)
NEAR = re.compile(r"\b(Port Isaac|Port Quin|Portquin|Porteath|Lundy Bay|Epphaven|(?<!West )(?<!East )Pentire|Pentireglaze|The Rumps|Polzeath|Trebetherick|Greenaway|Daymer|St Enodoc|Brea Hill|Rock)\b")

def paths(today):
    """Closures and diversions near Polzeath on the official South West Coast Path list."""
    page = get(PATHS).decode("utf-8", "replace")
    items = re.findall(r'<h3><a href="(/walk-coast-path/[^"]*/route-changes/\d+/)">(.*?)</a></h3>\s*<p>(.*?)</p>', page, re.S)
    if len(items) < 5 or "North Cornwall" not in page: raise ValueError("coast path list not recognised")
    near = [{"title": text(t), "text": text(b), "url": "https://www.southwestcoastpath.org.uk" + u} for u, t, b in items
            if NEAR.search(text(t) + " " + text(b)) and "route improvement" not in text(t).lower()]
    return {"date": today, "checked": datetime.datetime.now(ZoneInfo("Europe/London")).strftime("%H:%M"), "items": near}

def tides(today):
    page = get(TIDES).decode("utf-8", "replace"); d = datetime.date.fromisoformat(today)
    m = re.search(rf"<h2>{d:%A} {d.day}(?:st|nd|rd|th) {d:%B}, {d.year}</h2>(.*?)(?=<h2|\Z)", page, re.S)
    if not m: raise ValueError("tide page is not today's")
    ev = [{"type": k.lower(), "time": t, "height": float(h)} for k, t, h in re.findall(
        r"<dt>(High|Low) Tide:</dt>\s*<dd>(\d\d:\d\d)</dd>\s*<dt>Height:</dt>\s*<dd>([\d.]+)m</dd>", m[1])]
    if not 3 <= len(ev) <= 5 or [e["time"] for e in ev] != sorted(e["time"] for e in ev) or any(a["type"] == b["type"] for a, b in zip(ev, ev[1:])):
        raise ValueError(f"tide times look wrong: {ev}")
    return {"date": today, "source": TIDES, "events": ev}

def forecast(today):
    d = json.loads(get(FORECAST))["daily"]
    days = []
    for i, date in enumerate(d["time"]):
        s, icon = words(d["weather_code"][i])
        days.append({"date": date, "summary": s, "icon": icon, "max": round(d["temperature_2m_max"][i]),
                     "min": round(d["temperature_2m_min"][i]), "gust": round(d["wind_gusts_10m_max"][i])})
    if len(days) != 7 or days[0]["date"] != today: raise ValueError(f"unexpected days: {d['time']}")
    return {"date": today, "source": "https://open-meteo.com/", "days": days}

def waves(today):
    d = json.loads(get(WAVES))["daily"]
    print("daily biggest waves (m):", dict(zip(d["time"], d["wave_height_max"])))
    return {"date": today, "max": round(float(d["wave_height_max"][d["time"].index(today)]), 1)}

def warnings(today):
    raw = get(WARNINGS)
    root = ET.fromstring(raw)
    if root.tag != "rss" or root.find("channel") is None: raise ValueError("not the warnings feed")
    items = []
    for it in root.iter("item"):
        t = lambda k: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", it.findtext(k) or "")).strip()
        print("warning in feed:", t("title"), "|", t("description"))
        if "cornwall" in (t("title") + t("description")).lower():
            link = t("link")
            items.append({"title": t("title"), "text": t("description"),
                          "url": link if link.startswith("https://") else "https://weather.metoffice.gov.uk/warnings-and-advice/uk-warnings"})
    return {"date": today, "items": items}

def main():
    now = datetime.datetime.now(ZoneInfo("Europe/London")); today = now.date().isoformat()
    try: b = json.load(open(FILE))
    except Exception: b = {}
    failed = []
    for name, fn in (("met", met_forecast), ("beach", beach), ("tides", tides), ("paths", paths), ("forecast", forecast), ("waves", waves), ("warnings", warnings)):
        try: b[name] = fn(today)
        except Exception as ex:
            failed.append(name); print(f"::warning::{name} not updated: {type(ex).__name__}: {ex}")
    if len(failed) == 7: sys.exit("No source could be read")
    b["updated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    json.dump(b, open(FILE, "w"), indent=1, ensure_ascii=False)
    print(json.dumps(b, indent=1))
if __name__ == "__main__": main()
