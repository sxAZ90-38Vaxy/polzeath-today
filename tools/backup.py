#!/usr/bin/env python3
"""Backup data for polzeath.today, collected by GitHub Actions (.github/workflows/backup-data.yml), not by Claude.
Writes backup.json: a 7-day forecast, today's biggest waves and official Met Office weather warnings for Cornwall.
build.py uses the forecast only when the Met Office one in data.json is not today's. It never touches data.json.
Each source is independent: if one fails, its previous values stay, with their own date, and build.py ignores old ones."""
import datetime, json, os, re, sys, time, urllib.request
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(ROOT, "backup.json")
FORECAST = ("https://api.open-meteo.com/v1/forecast?latitude=50.574&longitude=-4.918&daily=weather_code,temperature_2m_max,"
            "temperature_2m_min,wind_gusts_10m_max&wind_speed_unit=mph&timezone=Europe%2FLondon&forecast_days=7")
WAVES = "https://marine-api.open-meteo.com/v1/marine?latitude=50.60&longitude=-4.98&daily=wave_height_max&timezone=Europe%2FLondon&past_days=7&forecast_days=2"
WARNINGS = "https://weather.metoffice.gov.uk/public/data/PWSCache/WarningsRSS/Region/sw"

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
    for name, fn in (("forecast", forecast), ("waves", waves), ("warnings", warnings)):
        try: b[name] = fn(today)
        except Exception as ex:
            failed.append(name); print(f"::warning::{name} not updated: {type(ex).__name__}: {ex}")
    if len(failed) == 3: sys.exit("No source could be read")
    b["updated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    json.dump(b, open(FILE, "w"), indent=1, ensure_ascii=False)
    print(json.dumps(b, indent=1))
if __name__ == "__main__": main()
