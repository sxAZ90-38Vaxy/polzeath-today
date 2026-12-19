"""Draws panel.png: a daily picture of the live panel, for sites (like SmugMug) that can't embed frames.
Called by build.py. Shows today's tides, weather, sunset and the dog rule; links are added by the host page."""
import os, math, datetime, subprocess
from PIL import Image, ImageDraw, ImageFont

def font(name, size, fallback):
    try:
        path = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True, timeout=5).stdout.strip()
        if path: return ImageFont.truetype(path, size)
    except Exception: pass
    try: return ImageFont.truetype(fallback, size)
    except Exception: return ImageFont.load_default()

def sunset(day, lat=50.5737, lon=-4.9178):
    """Approximate sunset (UTC) for the date, NOAA formula."""
    n = day.timetuple().tm_yday
    g = 2 * math.pi / 365 * (n - 1)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    dec = 0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g)
    ha = math.degrees(math.acos(math.cos(math.radians(90.833)) / (math.cos(math.radians(lat)) * math.cos(dec)) - math.tan(math.radians(lat)) * math.tan(dec)))
    mins = 720 - 4 * (lon - ha) - eqt
    return datetime.datetime(day.year, day.month, day.day, tzinfo=datetime.timezone.utc) + datetime.timedelta(minutes=mins)

def draw(D, today, uk, out):
    S = 2; W, H = 440 * S, 330 * S
    im = Image.new("RGB", (W, H), "#0d4a5c"); d = ImageDraw.Draw(im)
    # top scene
    top = 80 * S
    for y in range(top):
        t = y / top; c = tuple(int(a + (b - a) * t) for a, b in zip((121, 192, 219), (246, 217, 168)))
        d.line([(0, y), (W, y)], fill=c)
    d.ellipse([360 * S - 15 * S, 28 * S, 360 * S + 15 * S, 58 * S], fill="#ffd36b")
    d.polygon([(0, 30 * S), (30 * S, 27 * S), (62 * S, 34 * S), (80 * S, 50 * S), (0, 50 * S)], fill="#5b4a3a")
    d.polygon([(300 * S, 54 * S), (340 * S, 44 * S), (400 * S, 38 * S), (W, 40 * S), (W, 56 * S), (300 * S, 56 * S)], fill="#3c6b4f")
    d.rectangle([0, 52 * S, W, top], fill="#127189")
    d.rectangle([12 * S, 19 * S, 28 * S, 28 * S], fill="#f2a6b8"); d.polygon([(10 * S, 19 * S), (20 * S, 13 * S), (30 * S, 19 * S)], fill="#4a5560")
    title = font("Archivo Black", 26 * S, "DejaVuSans-Bold.ttf")
    d.text((16 * S, 72 * S), "Polzeath today", font=title, fill="white", anchor="ls")
    # rows
    small = font("Inter", 13 * S, "DejaVuSans.ttf"); lab = font("Inter", 15 * S, "DejaVuSans.ttf"); val = font("Inter:bold", 15 * S, "DejaVuSans-Bold.ttf")
    y = top + 22 * S
    d.text((16 * S, y), today.strftime("%A %-d %B"), font=small, fill="#a9cbd4", anchor="ls")
    T = D.get("tides", {}); highs = lows = "–"
    if T.get("date") == today.isoformat():
        highs = "  ·  ".join(e["time"] for e in T["events"] if e["type"] == "high") or "–"
        lows = "  ·  ".join(e["time"] for e in T["events"] if e["type"] == "low") or "–"
    fc = next((x for x in D.get("forecast", {}).get("days", []) if x["date"] == today.isoformat()), None)
    weather = (fc["summary"], f', {fc["max"]}°') if fc else ("–", "")
    ss = sunset(today).astimezone(uk).strftime("%H:%M")
    summer = (today.month, today.day) >= (5, 15) and today.month < 10
    dogs = "Not 10am–6pm" if summer else "Allowed all day"
    rows = [("High water", highs), ("Low water", lows), ("Weather", weather), ("Sunset", ss), ("Dogs on beach", dogs)]
    y += 12 * S
    for k, v in rows:
        d.line([(16 * S, y), (W - 16 * S, y)], fill="#2a6273", width=S)
        tail = ""
        if isinstance(v, tuple): v, tail = v
        if d.textlength(v + tail, font=val) > W - 150 * S:
            words = v.split()
            while words and d.textlength(" ".join(words) + "…" + tail, font=val) > W - 150 * S: words.pop()
            v = " ".join(words).rstrip(",") + "…"
        v = v + tail
        d.text((16 * S, y + 22 * S), k, font=lab, fill="#a9cbd4", anchor="ls")
        d.text((W - 16 * S, y + 22 * S), v, font=val, fill="white", anchor="rs")
        y += 31 * S
    # button
    btn = "Surf, webcam & what’s on  →"; bf = font("Inter:bold", 15 * S, "DejaVuSans-Bold.ttf")
    bw = d.textlength(btn, font=bf) + 28 * S; by = y + 10 * S
    d.rounded_rectangle([16 * S, by, 16 * S + bw, by + 34 * S], radius=17 * S, fill="#ef5f7d")
    d.text((30 * S, by + 23 * S), btn, font=bf, fill="white", anchor="ls")
    # rounded corners
    mask = Image.new("L", (W, H), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, H - 1], radius=18 * S, fill=255)
    outim = Image.new("RGBA", (W, H), (0, 0, 0, 0)); outim.paste(im, (0, 0), mask)
    outim.save(out)
