#!/usr/bin/env python3
"""Weekly "landscape" check for polzeath.today, run by GitHub Actions (.github/workflows/landscape.yml), not by Claude.
It never changes the site. It collects facts about the site and the web around Polzeath and writes them to the folder
given by --out (the "landscape" branch, which GitHub Pages does not publish):
  landscape.json  this week's facts          summary.md  the same, for reading
  state.json      what was seen last time, so that the next run can say what changed
  needs-attention.md  only things that are certain and need fixing (the workflow turns this into an issue)
A separate Claude scheduled task reads landscape.json and writes the report with suggestions.
Every part is independent: if one fails it is listed under "failed" and the rest still run. Standard library only."""
import argparse, concurrent.futures as cf, datetime, difflib, hashlib, html, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://polzeath.today"
UA = "polzeath.today weekly check (+https://polzeath.today/about/)"
UK = ZoneInfo("Europe/London")
NOW = datetime.datetime.now(UK); TODAY = NOW.date()

# Pages the site quotes facts from. When their wording changes, the site may need to follow.
WATCH = [
 ("RNLI: Polzeath beach", "https://rnli.org/find-my-nearest/lifeguarded-beaches/polzeath-beach", "lifeguard season dates and hours (RNLI_SEASON in build.py) and safety wording"),
 ("Bus 96", "https://www.transportforcornwall.co.uk/services/TFCN/96", "bus times (BUS96 in build.py)"),
 ("Bus 57", "https://bustimes.org/services/57-liskeard-bodmin-padstow", "station bus times (RAIL in build.py)"),
 ("Beach car park", "https://www.cornwall.gov.uk/transport-parking-and-streets/parking/cornwall-council-car-parks/polzeath-beach-pl27-6ss/", "car park charges and hours"),
 ("Tristram car park", "https://polzeathcamping.co.uk/tristram/arrival", "parking details"),
 ("JustPark listing", "https://www.justpark.com/uk/parking/wadebridge/s/bishop-s-hill-rd-wadebridge-pl27-6ug/", "parking details"),
 ("National Trust: Pentire", "https://www.nationaltrust.org.uk/visit/cornwall/pentire", "car park, cafe and opening times"),
 ("Rock to Padstow ferry", "https://padstow-harbour.co.uk/ferry/", "ferry times and fares"),
 ("Dogs on beaches", "https://www.cornwall.gov.uk/council-news/environment-culture-and-planning/dog-owners-urged-to-check-rules-as-restrictions-come-into-force-on-some-cornish-beaches/", "dog ban dates on the Dogs page"),
 ("Minor injury units", "https://www.cornwallft.nhs.uk/miu-waiting-times", "opening hours on the Lifeguards page"),
 ("Coast path changes", "https://www.southwestcoastpath.org.uk/walk-coast-path/south-west-coast-path-national-trail/route-changes/", "path closures"),
 ("Polzeath Together", "https://www.pztogether.co.uk/", "beach rules quoted on the Community page"),
 ("Polzeath Marine Conservation Group", "https://www.polzeathmarineconservation.com/", "events and Marine Centre opening"),
 ("St Minver Highlands Parish Council", "https://stminverhighlands-pc.gov.uk/", "beach rangers, meetings, consultations"),
 ("St Minver Lowlands Parish Council", "https://www.stminverlowlands-pc.gov.uk/", "meetings, consultations"),
 ("Making Space for Sand: Polzeath", "https://www.makingspaceforsand.co.uk/locations/polzeath/", "dune and coast project (link only on the site)"),
 ("Surfside", "https://www.surfsidepolzeath.co.uk/", "opening"), ("Beach Box", "https://www.beachboxcornwall.co.uk/beach-box-cafe-opening-hours/", "opening times"),
 ("Flo's Kitchen", "https://www.floskitchenpolzeath.co.uk/contact/", "opening times"), ("YoCoast", "https://yocoast.co.uk/", "opening times"),
 ("The Atlantic", "https://atlanticbarandkitchen.com/contact/", "opening times"), ("The Oystercatcher", "https://www.oystercatcherpolzeath.co.uk/visit-us", "opening times"),
 ("The Waterfront", "https://www.waterfrontpolzeath.co.uk/", "opening times"), ("The Cracking Crab", "https://crackingcrab.co.uk/", "opening times"),
 ("The Mowhay", "https://www.themowhay.com/", "opening times"), ("Tubestation", "http://www.tubestation.org/", "cafe and events"),
 ("The Point at Polzeath", "https://www.thepointatpolzeath.co.uk/", "what's on"),
]
# Other places people find Polzeath information. Watched for new pages and new headings, as ideas, not to copy.
PEERS = [
 ("Polzeath Village CIC", "https://www.polzeathvillage.co.uk/"), ("Visit Cornwall: Polzeath", "https://www.visitcornwall.com/destinations/polzeath"),
 ("Cornish Secrets guide", "https://www.cornishsecrets.co.uk/guide/polzeath/"), ("Cornish Horizons beach guide", "https://www.cornishhorizons.co.uk/guides/polzeath-beach-guide"),
 ("Latitude50: Polzeath", "https://www.latitude50.co.uk/explore-cornwall/polzeath"), ("The Beach Guide", "https://www.thebeachguide.co.uk/south-west-england/cornwall/polzeath.htm"),
 ("Surf-forecast: Polzeath", "https://www.surf-forecast.com/breaks/Polzeath"), ("Wikipedia: Polzeath", "https://en.wikipedia.org/wiki/Polzeath"),
 ("St Minver Link", "https://www.stminverlink.org/"), ("Trebetherick Residents' Association", "https://trebetherick.org.uk/"),
 ("CornishStuff: Polzeath", "https://cornishstuff.com/polzeath/"),
]
NEWS = ['Polzeath', '"Trebetherick" OR "Daymer Bay" OR "St Minver" OR "Pentire Point"', '"Rock" Cornwall Camel estuary']
NEWS_PLACES = re.compile(r"\b(Polzeath|Trebetherick|Daymer|St Minver|Pentire|Rock|Port Isaac|Port Quin|St Endellion|Padstow|Wadebridge|Camel)\b")  # the headline must name somewhere local
NEWS_DAYS = 14
SKIP_LINKS = re.compile(r"^https?://(www\.google\.com/maps|maps\.google\.|fonts\.g|www\.facebook\.com|forms\.gle|docs\.google\.com|www\.youtube(-nocookie)?\.com/embed)")
# Moves that are known and fine: old site -> new site. Anything else that lands on a different site is reported.
OK_MOVES = {"endellionfestivals.org.uk": "littleboxoffice.com"}
BBOX = "50.560,-4.945,50.590,-4.895"  # Polzeath, New Polzeath and Trebetherick, for OpenStreetMap

class Blocked(Exception): pass

def fetch(url, timeout=25, tries=2, limit=3_000_000, accept="text/html,application/xhtml+xml,*/*;q=0.8"):
    """-> (status, final_url, bytes). Raises on network errors; HTTP errors are returned as a status with empty bytes."""
    last = None
    for n in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept, "Accept-Language": "en-GB,en;q=0.8"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.geturl(), r.read(limit)
        except urllib.error.HTTPError as ex:
            if ex.code in (500, 502, 503, 504) and n + 1 < tries: time.sleep(5); continue
            return ex.code, ex.geturl() or url, b""
        except Exception as ex:
            last = ex
            if n + 1 < tries: time.sleep(5)
    raise last

def text_lines(page):
    """Visible text of an HTML page as a list of lines, without menus' markup, scripts or styles."""
    page = re.sub(r"(?is)<(script|style|noscript|svg|template|iframe)\b.*?</\1>", " ", page)
    page = re.sub(r"(?i)<(br|/p|/div|/li|/h[1-6]|/tr|/section|/article|/dd|/dt)\b[^>]*>", "\n", page)
    out = []
    for line in html.unescape(re.sub(r"<[^>]+>", " ", page)).split("\n"):
        line = re.sub(r"\s+", " ", line).strip()
        if len(line) > 2: out.append(line[:400])
    return out

def site_of(url):
    """The part of the host that says who owns it: example.co.uk for www.example.co.uk"""
    h = (urllib.parse.urlsplit(url).hostname or "").lower().split(".")
    n = 3 if len(h) > 2 and h[-2] in ("co", "org", "gov", "ac", "nhs", "com", "net") and len(h[-1]) == 2 else 2
    return ".".join(h[-n:])

def decode(b): return b.decode("utf-8", "replace")

# ---------- 1. the site's own pages ----------
def own_pages():
    urls = re.findall(r"<loc>(.*?)</loc>", open(os.path.join(ROOT, "sitemap.xml")).read())
    out = []
    for u in urls:
        slug = u[len(SITE):].strip("/")
        page = open(os.path.join(ROOT, slug, "index.html") if slug else os.path.join(ROOT, "index.html")).read()
        title = html.unescape((re.search(r"<title>(.*?)</title>", page, re.S) or [0, ""])[1])
        desc = html.unescape((re.search(r'<meta name="description" content="([^"]*)"', page) or [0, ""])[1])
        notes = []
        if not 25 <= len(title) <= 65: notes.append(f"title is {len(title)} characters (search results show about 50 to 60)")
        if not 70 <= len(desc) <= 165: notes.append(f"description is {len(desc)} characters (search results show about 120 to 160)")
        h1 = len(re.findall(r"<h1\b", page))
        if h1 != 1: notes.append(f"{h1} main headings (h1)")
        noalt = len([i for i in re.findall(r"<img\b[^>]*>", page) if not re.search(r'\balt="', i)])
        if noalt: notes.append(f"{noalt} image(s) without a text description")
        for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
            try: json.loads(block)
            except Exception as ex: notes.append(f"structured data does not parse: {ex}")
        if 'application/ld+json' not in page: notes.append("no structured data")
        if f'<link rel="canonical" href="{u}"' not in page: notes.append("canonical link missing or different")
        try:
            t = time.time(); status, final, body = fetch(u + ("?" if "?" not in u else "&") + f"check={int(t)}")
            live = {"status": status, "seconds": round(time.time() - t, 2), "bytes": len(body)}
            if status != 200: notes.append(f"live page returned {status}")
        except Exception as ex:
            live = {"error": f"{type(ex).__name__}: {ex}"}; notes.append("live page could not be loaded")
        out.append({"url": u, "title": title, "description": desc, "words": len(" ".join(text_lines(page)).split()), "live": live, "notes": notes})
    return out

# ---------- 2. dated things in the site's own files ----------
def dated_items():
    src = open(os.path.join(ROOT, "build.py")).read(); out = []
    def add(what, date, note):
        days = (datetime.date.fromisoformat(date) - TODAY).days
        out.append({"what": what, "date": date, "days_left": days, "note": note})
    for name, date in re.findall(r'^([A-Z][A-Z0-9_]*)\s*=\s*\{[^\n]*?"stale_after":\s*"(\d{4}-\d\d-\d\d)"', src, re.M):
        add(f"{name} timetable in build.py", date, "after this date the page tells visitors the times may have changed; re-check and update before then")
    for title, date in re.findall(r'"title":\s*"([^"]+)"[^\n]*?"until":\s*"(\d{4}-\d\d-\d\d)"', src):
        add(f"Weekly event: {title}", date, "drops off the site after this date unless the venue has published later dates")
    m = re.search(r'RNLI_SEASON\s*=\s*\{"year":\s*(\d{4})', src)
    if m:
        year = int(m[1]); season = year if TODAY <= datetime.date(year, 11, 1) else year + 1
        if season != year:
            add(f"RNLI lifeguard dates (RNLI_SEASON is for {year})", f"{season}-03-01", f"the {season} dates are needed once the RNLI publishes them; the RNLI Polzeath page is the source")
    d = json.load(open(os.path.join(ROOT, "data.json")))
    ev = sorted(x["date"] for x in d.get("events", []) if x.get("endDate", x["date"]) >= TODAY.isoformat())
    within = lambda n: len([x for x in ev if x <= (TODAY + datetime.timedelta(days=n)).isoformat()])
    venues = {}
    for x in d.get("events", []): venues[x.get("where", "?")] = venues.get(x.get("where", "?"), 0) + 1
    news = sorted((x["date"] for x in d.get("news", [])), reverse=True)
    jobs = json.load(open(os.path.join(ROOT, "jobs.json"))) if os.path.exists(os.path.join(ROOT, "jobs.json")) else []
    return {"deadlines": sorted(out, key=lambda x: x["date"]),
            "events": {"listed": len(ev), "next_14_days": within(14), "next_30_days": within(30), "next_60_days": within(60), "furthest": ev[-1] if ev else None, "by_venue": venues},
            "news": {"items": len(news), "newest": news[0] if news else None, "days_since_newest": (TODAY - datetime.date.fromisoformat(news[0])).days if news else None},
            "jobs": {"listed": len([j for j in jobs if j.get("closes", "9999") >= TODAY.isoformat()])}}

# ---------- 3. links from the site to other sites ----------
def outbound_links():
    found = {}
    for dirpath, _, files in os.walk(ROOT):
        if "/." in dirpath[len(ROOT):] or "panel" in dirpath[len(ROOT):]: continue
        for f in files:
            if f != "index.html": continue
            page = "/" + os.path.relpath(dirpath, ROOT).replace(".", "").strip("/")
            for u in re.findall(r'href="(https?://[^"]+)"', open(os.path.join(dirpath, f)).read()):
                u = html.unescape(u)
                if u.startswith(SITE): continue
                found.setdefault(u, set()).add(page if page != "/" else "/ (home)")
    return found

def check_link(url):
    if SKIP_LINKS.match(url): return {"result": "not checked", "detail": "needs a login or a browser"}
    try: status, final, _ = fetch(url, timeout=25, limit=20_000)
    except Exception as ex:
        dead = "Name or service not known" in str(ex) or "getaddrinfo" in str(ex) or "No address" in str(ex)
        return {"result": "broken" if dead else "could not check", "detail": "the website's address no longer exists" if dead else f"{type(ex).__name__}: {ex}"[:160]}
    if status in (404, 410): return {"result": "broken", "detail": f"page not found ({status})", "final": final}
    if status in (401, 403, 405, 406, 429, 999) or status >= 500: return {"result": "could not check", "detail": f"the site answered {status} (often just refusing automated visits)"}
    if site_of(final) != site_of(url) and OK_MOVES.get(site_of(url)) != site_of(final): return {"result": "moved to another site", "detail": f"now goes to {final}", "final": final}
    path = lambda u: urllib.parse.urlsplit(u).path.rstrip("/")
    if path(url) and not path(final): return {"result": "redirects to home page", "detail": f"the page seems to have gone; it now goes to {final}", "final": final}
    return {"result": "ok", "final": final if final.rstrip("/") != url.rstrip("/") else None}

def links(state):
    found = outbound_links(); results = {}
    by_host = {}
    for u in found: by_host.setdefault(urllib.parse.urlsplit(u).hostname, []).append(u)
    def host_job(urls):  # one site at a time, politely
        out = {}
        for u in urls: out[u] = check_link(u); time.sleep(1)
        return out
    with cf.ThreadPoolExecutor(12) as pool:
        for part in pool.map(host_job, by_host.values()): results.update(part)
    before = state.get("links", {}); problems = []
    for u, r in sorted(results.items()):
        if r["result"] in ("ok", "not checked"): continue
        was = before.get(u, {})
        weeks = was.get("weeks", 0) + 1 if was.get("result") == r["result"] else 1
        r["weeks"] = weeks
        problems.append({"url": u, "on_pages": sorted(found[u]), **r})
    state["links"] = {p["url"]: {"result": p["result"], "weeks": p["weeks"]} for p in problems}
    count = lambda k: len([r for r in results.values() if r["result"] == k])
    return {"checked": len(results), "ok": count("ok"), "not_checked": count("not checked"), "problems": problems}

# ---------- 4. source pages: what changed since last time ----------
def watch(state, items, key, with_headings=False):
    before = state.get(key, {}); now = {}; out = []
    def one(item):
        name, url = item[0], item[1]
        try: status, final, body = fetch(url)
        except Exception as ex: return name, {"name": name, "url": url, "result": "could not read", "detail": f"{type(ex).__name__}: {ex}"[:160]}
        if status != 200 or not body: return name, {"name": name, "url": url, "result": "could not read", "detail": f"the site answered {status}"}
        page = decode(body); lines = text_lines(page)
        r = {"name": name, "url": url, "result": "read", "words": len(" ".join(lines).split()), "_lines": lines}
        if len(item) > 2: r["why"] = item[2]
        if site_of(final) != site_of(url): r["moved_to"] = final
        if with_headings:
            r["title"] = html.unescape(re.sub(r"\s+", " ", (re.search(r"(?is)<title[^>]*>(.*?)</title>", page) or [0, ""])[1])).strip()[:150]
            r["_headings"] = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()[:120] for h in re.findall(r"(?is)<h[1-3]\b[^>]*>(.*?)</h[1-3]>", page)][:80]
        years = sorted(set(re.findall(r"\b(20[2-3]\d)\b", " ".join(lines))))
        r["years_mentioned"] = years[-3:]
        return name, r
    with cf.ThreadPoolExecutor(8) as pool: got = list(pool.map(one, items))
    for name, r in got:
        old = before.get(name)
        if r["result"] != "read":
            if old: now[name] = old  # keep the last good copy to compare with next time
            out.append(r); continue
        lines = r.pop("_lines"); heads = r.pop("_headings", None)
        now[name] = {"lines": lines, "headings": heads, "seen": TODAY.isoformat()}
        if old is None: r["change"] = "first time seen"
        else:
            # ignore lines that only differ in numbers (clocks, counters, dates in footers)
            blur = lambda l: re.sub(r"\d+", "#", l)
            a, b = set(map(blur, old["lines"])), set(map(blur, lines))
            added = [l for l in lines if blur(l) not in a]; removed = [l for l in old["lines"] if blur(l) not in b]
            numbers = [l for l in lines if blur(l) in a and l not in set(old["lines"])]
            if added or removed:
                r["change"] = "wording changed"; r["added"] = added[:15]; r["removed"] = removed[:15]
                r["more"] = max(0, len(added) - 15) + max(0, len(removed) - 15)
            elif numbers: r["change"] = "only numbers changed"; r["numbers_now"] = [l for l in numbers if re.search(r"\b(20\d\d|[ap]m|£|\d\d[:.]\d\d)\b", l, re.I)][:12]
            else: r["change"] = "no change"
            r["compared_with"] = old.get("seen")
            if heads is not None and old.get("headings") is not None:
                r["new_headings"] = [h for h in heads if h not in set(old["headings"])][:20]
        out.append(r)
    state[key] = now
    return out

# ---------- 5. peers' new pages, from their sitemaps ----------
def sitemaps(state):
    before = state.get("sitemaps", {}); now = {}; out = []
    for site in sorted({urllib.parse.urlsplit(u).scheme + "://" + urllib.parse.urlsplit(u).netloc for _, u in PEERS} - {"https://en.wikipedia.org"}):
        try:
            locs = set(); todo = [site + "/sitemap.xml"]
            try:
                _, _, robots = fetch(site + "/robots.txt", timeout=15, tries=1, limit=200_000)
                todo = re.findall(r"(?im)^sitemap:\s*(\S+)", decode(robots)) or todo
            except Exception: pass
            seen = 0
            while todo and seen < 12:
                u = todo.pop(0); seen += 1
                status, _, body = fetch(u, timeout=20, tries=1, limit=8_000_000, accept="application/xml,text/xml,*/*")
                if status != 200: continue
                found = re.findall(r"<loc>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</loc>", decode(body))
                if "<sitemapindex" in decode(body)[:2000]: todo += [f for f in found if re.search(r"page|post|guide|event|news|blog|destination|beach|location", f, re.I)][:10]
                else: locs.update(html.unescape(f) for f in found)
            near = sorted(l for l in locs if re.search(r"polzeath|trebetherick|daymer|pentire|st-?minver|rock-|/rock/|camel", l, re.I))
            if not locs: out.append({"site": site, "result": "no sitemap found"}); now[site] = before.get(site, []); continue
            old = set(before.get(site, []))
            out.append({"site": site, "result": "read", "pages": len(locs), "about_polzeath": len(near), "new_about_polzeath": [l for l in near if l not in old][:25] if site in before else "first time seen"})
            now[site] = near
        except Exception as ex:
            out.append({"site": site, "result": "could not read", "detail": f"{type(ex).__name__}: {ex}"[:160]}); now[site] = before.get(site, [])
    state["sitemaps"] = now
    return out

# ---------- 6. news about the area ----------
def news():
    listed = {x["url"] for x in json.load(open(os.path.join(ROOT, "data.json"))).get("news", [])}
    listed_titles = [x["title"].lower() for x in json.load(open(os.path.join(ROOT, "data.json"))).get("news", [])]
    seen = {}; cutoff = NOW - datetime.timedelta(days=NEWS_DAYS)
    for q in NEWS:
        url = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": f"{q} when:{NEWS_DAYS}d", "hl": "en-GB", "gl": "GB", "ceid": "GB:en"})
        status, _, body = fetch(url, accept="application/rss+xml,application/xml,*/*")
        if status != 200: raise ValueError(f"news feed answered {status}")
        for it in ET.fromstring(body).iter("item"):
            title = it.findtext("title") or ""; src = it.findtext("source") or ""
            try: when = datetime.datetime.strptime(it.findtext("pubDate"), "%a, %d %b %Y %H:%M:%S %Z").replace(tzinfo=datetime.timezone.utc)
            except Exception: continue
            if when < cutoff or not NEWS_PLACES.search(title): continue
            plain = re.sub(r"\s+-\s+" + re.escape(src) + r"$", "", title)
            seen.setdefault(plain.lower(), {"date": when.date().isoformat(), "title": plain, "source": src, "link": it.findtext("link"), "search": q})
    items = sorted(seen.values(), key=lambda x: x["date"], reverse=True)
    for x in items:
        words = set(re.findall(r"[a-z]{5,}", x["title"].lower()))
        x["maybe_already_on_site"] = x["link"] in listed or any(len(words & set(re.findall(r"[a-z]{5,}", t))) >= 3 for t in listed_titles)
    return {"days": NEWS_DAYS, "note": "headlines only, from Google News; the links go through Google. The site's own news rules still apply.", "items": items[:40]}

# ---------- 7. interest in Polzeath, from Wikipedia ----------
def wikipedia():
    end = TODAY - datetime.timedelta(days=1); start = end - datetime.timedelta(days=55)
    api = lambda title, a, b: json.loads(fetch(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/{title}/daily/{a:%Y%m%d}/{b:%Y%m%d}", accept="application/json")[2])
    out = {}
    for title in ("Polzeath", "Daymer_Bay", "Rock,_Cornwall", "Pentire_Head"):
        try:
            views = [x["views"] for x in api(title, start, end)["items"]]
            last, prev = sum(views[-28:]), sum(views[:-28])
            lastyear = sum(x["views"] for x in api(title, end.replace(year=end.year - 1) - datetime.timedelta(days=27), end.replace(year=end.year - 1))["items"])
            out[title] = {"views_last_28_days": last, "previous_28_days": prev, "same_28_days_last_year": lastyear}
        except Exception as ex: out[title] = {"error": f"{type(ex).__name__}: {ex}"[:120]}
    revs = json.loads(fetch("https://en.wikipedia.org/w/api.php?action=query&prop=revisions&titles=Polzeath&rvlimit=8&rvprop=timestamp|comment|size&format=json", accept="application/json")[2])
    page = next(iter(revs["query"]["pages"].values()))
    out["polzeath_article_edits"] = [{"date": r["timestamp"][:10], "comment": r.get("comment", "")[:140], "size": r.get("size")} for r in page.get("revisions", [])
                                     if r["timestamp"][:10] >= (TODAY - datetime.timedelta(days=60)).isoformat()]
    return out

# ---------- 8. businesses and facilities on the map (OpenStreetMap) ----------
def osm(state):
    q = f'[out:json][timeout:40];(nwr["amenity"~"^(cafe|restaurant|pub|bar|fast_food|ice_cream|toilets|parking|drinking_water|defibrillator|bicycle_rental|community_centre|place_of_worship)$"]({BBOX});nwr["shop"]({BBOX});nwr["tourism"~"^(attraction|gallery|museum|information|camp_site|caravan_site|hotel)$"]({BBOX});nwr["leisure"~"^(sports_centre|pitch|playground)$"]({BBOX});nwr["emergency"~"^(defibrillator|lifeguard)$"]({BBOX});nwr["craft"]({BBOX}););out tags center;'
    body = None
    for host in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"):
        try:
            req = urllib.request.Request(host, data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": UA})
            body = json.loads(urllib.request.urlopen(req, timeout=60).read()); break
        except Exception as ex: err = ex
    if body is None: raise err
    now = {}
    for el in body["elements"]:
        t = el.get("tags", {}); kind = t.get("amenity") or t.get("shop") and "shop: " + t["shop"] or t.get("tourism") or t.get("leisure") or t.get("emergency") or t.get("craft") and "craft: " + t["craft"]
        name = t.get("name") or f"(unnamed {kind})"
        now[f'{el["type"]}/{el["id"]}'] = {"name": name, "kind": kind, **{k: t[k] for k in ("opening_hours", "website", "check_date") if k in t}}
    old = state.get("osm"); state["osm"] = now
    pages = " ".join(open(os.path.join(ROOT, p, "index.html")).read().lower() for p in ("eat-drink", "community", "surf", "getting-here", "lifeguards", "walks", "history", "jobs"))
    plain = lambda s: re.sub(r"[^a-z0-9 ]", "", html.unescape(s).lower().replace("&", "and").replace("’", "").replace("'", ""))
    pages = plain(re.sub(r"<[^>]+>", " ", pages))
    def on_site(name):
        n = re.sub(r"^the ", "", plain(name)); n = re.sub(r" (polzeath|cafe|restaurant|bar|ltd)$", "", n).strip()
        return bool(n) and n in pages
    named = sorted({(v["name"], v["kind"]) for v in now.values() if not v["name"].startswith("(")})
    out = {"things": len(now), "named": len(named), "by_kind": {}, "named_but_not_mentioned_on_site": [{"name": n, "kind": k} for n, k in named if not on_site(n) and k not in ("parking", "toilets")]}
    for v in now.values(): out["by_kind"][v["kind"]] = out["by_kind"].get(v["kind"], 0) + 1
    if old is None: out["change"] = "first time seen"
    else:
        out["added_to_map"] = [now[k] for k in now if k not in old]; out["removed_from_map"] = [old[k] for k in old if k not in now]
        out["changed_on_map"] = [{"name": now[k]["name"], "was": old[k], "now": now[k]} for k in now if k in old and old[k] != now[k]][:20]
    return out

# ---------- 9. speed and quality scores (Google PageSpeed) ----------
def pagespeed():
    out = {}
    for path in ("/", "/whats-on/"):
        url = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed?" + urllib.parse.urlencode(
            [("url", SITE + path), ("strategy", "mobile")] + [("category", c) for c in ("performance", "accessibility", "best-practices", "seo")]
            + ([("key", os.environ["PAGESPEED_KEY"])] if os.environ.get("PAGESPEED_KEY") else []))
        status, _, body = fetch(url, timeout=90, tries=2, accept="application/json")
        if status != 200: out[path] = {"error": f"Google answered {status}" + (" (too many requests without a key; a free PAGESPEED_KEY secret fixes this)" if status == 429 else "")}; continue
        lh = json.loads(body)["lighthouseResult"]
        out[path] = {"scores": {k: round(v["score"] * 100) for k, v in lh["categories"].items() if v.get("score") is not None},
                     "largest_paint": lh["audits"]["largest-contentful-paint"].get("displayValue"), "layout_shift": lh["audits"]["cumulative-layout-shift"].get("displayValue"),
                     "to_improve": [a["title"] for a in lh["audits"].values() if a.get("score") is not None and a["score"] < 0.5 and a.get("scoreDisplayMode") in ("binary", "numeric", "metricSavings")][:12]}
    return out

# ---------- 10. is the site's own automation healthy? (GitHub) ----------
def automation():
    repo, token = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not repo: raise ValueError("not running on GitHub")
    def api(path):
        req = urllib.request.Request(f"https://api.github.com/repos/{repo}/{path}", headers={"User-Agent": UA, "Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {token}"} if token else {})})
        return json.loads(urllib.request.urlopen(req, timeout=30).read())
    since = (TODAY - datetime.timedelta(days=7)).isoformat(); runs = {}
    for r in api(f"actions/runs?created=%3E%3D{since}&per_page=100")["workflow_runs"]:
        w = runs.setdefault(r["name"], {"runs": 0, "failed": 0, "cancelled": 0}); w["runs"] += 1
        w["cancelled"] += r.get("conclusion") == "cancelled"  # usually a newer run replacing it, not a fault
        w["failed"] += r.get("conclusion") not in ("success", "skipped", "cancelled", None)
    commits = api(f"commits?since={since}T00:00:00Z&per_page=100")
    last7 = {(TODAY - datetime.timedelta(days=n)).isoformat() for n in range(7)}
    refresh_days = sorted({m[1] for m in (re.match(r"Daily data refresh (\d{4}-\d\d-\d\d)", c["commit"]["message"]) for c in commits) if m} & last7)
    issues = [i for i in api(f"issues?state=all&since={since}T00:00:00Z&per_page=50") if "pull_request" not in i]
    return {"last_7_days": {"workflows": runs, "daily_refresh_commits": len(refresh_days), "days_with_a_refresh": refresh_days,
                            "issues": [{"title": i["title"], "state": i["state"], "opened": i["created_at"][:10]} for i in issues]}}

# ---------- write up ----------
def summary(f):
    L = [f"# polzeath.today weekly check, {NOW:%A %-d %B %Y}", "", "Facts only, collected automatically. The report with suggestions is written separately.", ""]
    if f["failed"]: L += ["**Parts that could not run:** " + "; ".join(f"{k} ({v})" for k, v in f["failed"].items()), ""]
    d = f.get("dated")
    if d:
        L += ["## Dates in the site's own files"] + [f"- {x['what']}: {x['date']} ({x['days_left']} days). {x['note']}" for x in d["deadlines"]]
        e = d["events"]; L += [f"- Events listed: {e['listed']} ({e['next_14_days']} in the next 14 days, {e['next_30_days']} in 30, {e['next_60_days']} in 60).",
              f"- News: {d['news']['items']} stories, newest {d['news']['days_since_newest']} days old. Jobs listed: {d['jobs']['listed']}.", ""]
    k = f.get("links")
    if k:
        L += [f"## Links to other sites: {k['checked']} checked, {k['ok']} fine"]
        for p in k["problems"]:
            if p["result"] != "could not check": L.append(f"- **{p['result']}**{' for ' + str(p['weeks']) + ' weeks' if p['weeks'] > 1 else ''}: {p['url']} on {', '.join(p['on_pages'])}. {p.get('detail', '')}")
        hosts = sorted({urllib.parse.urlsplit(p["url"]).hostname for p in k["problems"] if p["result"] == "could not check"})
        if hosts: L.append(f"- Could not check {len(hosts)} site(s), usually because they refuse automated visits: {', '.join(hosts)}")
        L.append("")
    for key, head in (("sources", "## Source pages that changed"), ("peers", "## Other Polzeath pages that changed")):
        if key not in f: continue
        L.append(head); quiet = 0
        for r in f[key]:
            if r["result"] != "read": L.append(f"- {r['name']}: could not read ({r.get('detail', '')})"); continue
            if r.get("change") == "wording changed":
                L.append(f"- **{r['name']}** ({r.get('why', r['url'])}): {len(r['added'])} line(s) added, {len(r['removed'])} removed" + (f", and {r['more']} more" if r.get("more") else ""))
                L += [f"  - added: {a[:200]}" for a in r["added"][:5]] + [f"  - removed: {a[:200]}" for a in r["removed"][:5]]
            elif r.get("change") == "only numbers changed" and r.get("numbers_now"): L.append(f"- {r['name']}: only numbers changed, e.g. {r['numbers_now'][0][:160]}")
            else: quiet += 1
        L += [f"- {quiet} page(s) unchanged or seen for the first time.", ""]
    s = f.get("sitemaps")
    if s:
        new = [(x["site"], u) for x in s if isinstance(x.get("new_about_polzeath"), list) for u in x["new_about_polzeath"]]
        L += ["## New pages about the area on other sites"] + ([f"- {u}" for _, u in new] or ["- None found."]) + [f"- Sitemaps read for {len([x for x in s if x['result'] == 'read'])} of {len(s)} sites.", ""]
    n = f.get("news")
    if n: L += [f"## Headlines in the last {n['days']} days"] + [f"- {x['date']} {x['title']} ({x['source']})" + (" [may already be on the site]" if x["maybe_already_on_site"] else "") for x in n["items"][:20]] + [""]
    o = f.get("osm")
    if o:
        L += [f"## On the map (OpenStreetMap): {o['named']} named places"]
        for key, word in (("added_to_map", "added"), ("removed_from_map", "removed")): L += [f"- {word}: {x['name']} ({x['kind']})" for x in o.get(key, [])]
        L += ["- Named on the map but not mentioned on the site: " + (", ".join(f"{x['name']} ({x['kind']})" for x in o["named_but_not_mentioned_on_site"]) or "none"), ""]
    w = f.get("wikipedia")
    if w: L += ["## Interest (Wikipedia page views, 28 days)"] + [f"- {t.replace('_', ' ')}: {v['views_last_28_days']} (previous 28 days {v['previous_28_days']}, same time last year {v['same_28_days_last_year']})" for t, v in w.items() if isinstance(v, dict) and "views_last_28_days" in v] + [""]
    p = f.get("pagespeed")
    if p: L += ["## Speed and quality on a phone (Google)"] + [f"- {path}: " + (", ".join(f"{k} {v}" for k, v in r["scores"].items()) + f"; main content shows in {r['largest_paint']}" if "scores" in r else r["error"]) for path, r in p.items()] + [""]
    pg = f.get("pages")
    if pg: L += ["## The site's own pages"] + [f"- {x['url']}: {'; '.join(x['notes'])}" for x in pg if x["notes"]] + [f"- {len([x for x in pg if not x['notes']])} of {len(pg)} pages have nothing to note.", ""]
    a = f.get("automation")
    if a:
        x = a["last_7_days"]; L += ["## The site's automation, last 7 days", f"- Daily refresh: {x['daily_refresh_commits']} of 7 days."]
        L += [f"- {name}: {w['runs']} runs, {w['failed']} failed" + (f", {w['cancelled']} cancelled" if w.get("cancelled") else "") + "." for name, w in x["workflows"].items()] + [f"- Issue: {i['title']} ({i['state']}, {i['opened']})" for i in x["issues"]]
    return "\n".join(L) + "\n"

def needs_attention(f):
    """Only things that are certain. Links must have been wrong two weeks running, so one bad day does not raise an alarm."""
    out = []
    for p in f.get("links", {}).get("problems", []):
        if p["result"] != "could not check" and p["weeks"] >= 2: out.append(f"Link {p['result']}: {p['url']} (on {', '.join(p['on_pages'])}). {p.get('detail', '')}")
    for x in f.get("dated", {}).get("deadlines", []):
        if x["days_left"] <= 14: out.append(f"{x['what']}: {'passed on' if x['days_left'] < 0 else 'due by'} {x['date']}. {x['note']}")
    for x in f.get("pages", []):
        if any("live page" in n for n in x["notes"]): out.append(f"{x['url']}: {'; '.join(n for n in x['notes'] if 'live page' in n)}")
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--only", default=""); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); sp = os.path.join(a.out, "state.json")
    try: state = json.load(open(sp))
    except Exception: state = {}
    facts = {"date": TODAY.isoformat(), "collected": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "previous_run": state.get("date"), "failed": {}}
    parts = (("dated", dated_items), ("pages", own_pages), ("links", lambda: links(state)), ("sources", lambda: watch(state, WATCH, "sources")),
             ("peers", lambda: watch(state, PEERS, "peers", with_headings=True)), ("sitemaps", lambda: sitemaps(state)), ("news", news),
             ("wikipedia", wikipedia), ("osm", lambda: osm(state)), ("pagespeed", pagespeed), ("automation", automation))
    for name, fn in parts:
        if a.only and name not in a.only.split(","): continue
        t = time.time()
        try: facts[name] = fn()
        except Exception as ex:
            facts["failed"][name] = f"{type(ex).__name__}: {ex}"[:200]; print(f"::warning::{name} failed: {type(ex).__name__}: {ex}")
        print(f"{name}: {time.time() - t:.0f}s", flush=True)
    if not a.only and len(facts["failed"]) == len(parts): sys.exit("Nothing could be collected")
    state["date"] = TODAY.isoformat()
    json.dump(facts, open(os.path.join(a.out, "landscape.json"), "w"), indent=1, ensure_ascii=False)
    json.dump(state, open(sp, "w"), indent=0, ensure_ascii=False)
    open(os.path.join(a.out, "summary.md"), "w").write(summary(facts))
    open(os.path.join(a.out, "needs-attention.md"), "w").write("\n".join("- " + x for x in needs_attention(facts)))
    print(summary(facts))
if __name__ == "__main__": main()
