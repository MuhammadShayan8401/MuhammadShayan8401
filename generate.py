#!/usr/bin/env python3
"""Generates the living-garden SVGs for a GitHub profile README.

Real data: weather (Open-Meteo, no key), contributions/languages/repos (GitHub GraphQL).
No GITHUB_TOKEN set -> sample data, so you can preview locally.
"""
import os, json, math, random, urllib.request, datetime as dt
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "MuhammadShayan8401")
CITY = os.environ.get("CITY", "Karachi, Pakistan")
LAT = float(os.environ.get("LAT", "24.8607"))
LON = float(os.environ.get("LON", "67.0011"))
TZ = os.environ.get("TZ_NAME", "Asia/Karachi")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_PAT")
OUT = os.environ.get("OUT_DIR", "assets")
os.makedirs(OUT, exist_ok=True)

LANG_COLORS = {"TypeScript": "#3178c6", "JavaScript": "#f1e05a", "Python": "#3572A5", "Vue": "#41b883",
               "Markdown": "#7b8fd0", "HTML": "#e34c26", "CSS": "#8e5bd0", "Java": "#b07219",
               "Jupyter Notebook": "#da5b0b", "C++": "#f34b7d", "C": "#888888", "Shell": "#89e051"}
LANG_ABBR = {"TypeScript": "TS", "JavaScript": "JS", "Markdown": "M↓", "Jupyter Notebook": "NB", "Python": "Py"}


# ----------------------------------------------------------------- data
def http_json(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def get_weather():
    try:
        d = http_json(f"https://api.open-meteo.com/v1/forecast?latitude={LAT}&longitude={LON}"
                      f"&current=temperature_2m,weather_code,is_day&timezone={TZ.replace('/', '%2F')}")
        c = d["current"]
        return round(c["temperature_2m"]), c["weather_code"], bool(c["is_day"]), dt.datetime.fromisoformat(c["time"])
    except Exception:
        return 5, 3, False, dt.datetime.now()


def gql(query):
    return http_json("https://api.github.com/graphql", json.dumps({"query": query}).encode(),
                     {"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"})["data"]["user"]


def get_github():
    if not TOKEN:  # sample data for local preview
        rnd = random.Random(7)
        weeks, d0 = [], dt.date.today() - dt.timedelta(days=364)
        d0 -= dt.timedelta(days=(d0.weekday() + 1) % 7)
        for w in range(53):
            days = []
            for i in range(7):
                day = d0 + dt.timedelta(days=w * 7 + i)
                days.append({"date": day.isoformat(),
                             "contributionCount": 0 if day > dt.date.today() or rnd.random() < .35 else rnd.randint(1, 14)})
            weeks.append({"contributionDays": days})
        langs = [("TypeScript", 41), ("JavaScript", 29), ("Vue", 18), ("Markdown", 6), ("HTML", 3)]
        repos = [("vitest", "Next generation testing framework powered by Vite", "TypeScript", 17542),
                 ("slidev", "Presentation Slides for Developers", "TypeScript", 49669),
                 ("unocss", "The instant on-demand atomic CSS engine", "TypeScript", 18994)]
        return weeks, sum(x["contributionCount"] for w in weeks for x in w["contributionDays"]), langs, repos
    u = gql('{user(login:"%s"){contributionsCollection{contributionCalendar{totalContributions '
            'weeks{contributionDays{contributionCount date}}}}'
            'repositories(first:100,ownerAffiliations:OWNER,isFork:false,orderBy:{field:STARGAZERS,direction:DESC})'
            '{nodes{name description stargazerCount primaryLanguage{name} languages(first:5,orderBy:{field:SIZE,direction:DESC})'
            '{edges{size node{name}}}}}}}' % USER)
    cal = u["contributionsCollection"]["contributionCalendar"]
    nodes = u["repositories"]["nodes"]
    tot = {}
    for n in nodes:
        for e in n["languages"]["edges"]:
            tot[e["node"]["name"]] = tot.get(e["node"]["name"], 0) + e["size"]
    s = sum(tot.values()) or 1
    langs = [(k, round(v * 100 / s)) for k, v in sorted(tot.items(), key=lambda x: -x[1])[:5]]
    repos = [(n["name"], n["description"] or "", (n["primaryLanguage"] or {}).get("name", ""), n["stargazerCount"])
             for n in nodes[:3]]
    return cal["weeks"], cal["totalContributions"], langs, repos


# ----------------------------------------------------------------- weather mapping
def describe(code):
    if code == 0: return "CLEAR", 0, None
    if code in (1, 2): return "PARTLY CLOUDY", 2, None
    if code == 3: return "CLOUDY", 4, None
    if code in (45, 48): return "FOGGY", 3, "fog"
    if 51 <= code <= 57: return "DRIZZLE", 4, "rain"
    if 61 <= code <= 67 or 80 <= code <= 82: return "RAINY", 4, "rain"
    if 71 <= code <= 77 or 85 <= code <= 86: return "SNOWY", 4, "snow"
    if code >= 95: return "STORMY", 4, "rain"
    return "CLOUDY", 3, None


# ----------------------------------------------------------------- scene
def scene(weeks, total):
    temp, code, is_day, now = get_weather()
    label, ncl, precip = describe(code)
    W, H = 778, 372
    rnd = random.Random(USER)
    night = not is_day
    sky = ("#090d26", "#1a2150") if night else ("#4f93d8", "#cfe6fb")
    hill1, hill2 = ("#2b3459", "#222a4b") if night else ("#6fae6c", "#549454")
    ground, ground2 = ("#3b3f1b", "#2a2a14") if night else ("#5f7f2e", "#47621f")
    cloud = "#4b5578" if night else "#ffffff"
    stem, leaf = ("#1d4a22", "#1f5a26") if night else ("#2f7a35", "#3b9442")
    flower, big = ("#8b3a2f", "#7a4118") if night else ("#d6513f", "#e08a2e")
    p = []
    a = p.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
    a(f'<defs><clipPath id="r"><rect width="{W}" height="{H}" rx="14"/></clipPath>'
      f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{sky[0]}"/><stop offset="1" stop-color="{sky[1]}"/></linearGradient>'
      '<mask id="m"><rect width="800" height="400" fill="#fff"/><circle cx="581" cy="81" r="15" fill="#000"/></mask></defs>')
    a('<g clip-path="url(#r)">')
    a(f'<rect width="{W}" height="{H}" fill="url(#sky)"/>')
    if night:
        for _ in range(95):
            a(f'<circle cx="{rnd.uniform(4, W-4):.1f}" cy="{rnd.uniform(4, 215):.1f}" r="{rnd.choice([.8, 1, 1.2, 1.6]):.1f}" fill="#fff" opacity="{rnd.uniform(.4, 1):.2f}"/>')
        a('<circle cx="572" cy="88" r="17" fill="#f6efd9" mask="url(#m)"/>')
    else:
        a('<circle cx="560" cy="85" r="46" fill="#ffe27a" opacity=".35"/><circle cx="560" cy="85" r="24" fill="#ffd54a"/>')
    a(f'<path d="M0 235 Q 190 160 380 215 T 778 205 V 330 H0Z" fill="{hill1}"/>')
    a(f'<path d="M0 275 Q 220 215 420 262 T 778 250 V 330 H0Z" fill="{hill2}"/>')
    # clouds
    spots = [(20, 70, 1.3), (305, 125, 1.1), (440, 40, .9), (560, 48, .8)][:max(ncl, 0)]
    for cx, cy, s in spots:
        a(f'<g transform="translate({cx} {cy}) scale({s})" fill="{cloud}" opacity="{0.95 if not night else 1}">'
          '<ellipse cx="0" cy="0" rx="36" ry="12"/><ellipse cx="30" cy="-10" rx="28" ry="14"/><ellipse cx="62" cy="2" rx="30" ry="11"/></g>')
    # house
    hl = "#ffd45e" if night else "#cfe3f5"
    a(f'<g transform="translate(610 238)"><polygon points="-4,22 28,-2 60,22" fill="{"#2c3050" if night else "#7a5a45"}"/>'
      f'<rect x="2" y="20" width="52" height="38" fill="{"#3b4068" if night else "#caa98a"}"/>'
      f'<rect x="12" y="28" width="12" height="14" fill="{hl}"/><rect x="34" y="30" width="9" height="28" fill="{"#262a45" if night else "#6b4b3a"}"/></g>')
    # ground
    a(f'<rect y="315" width="{W}" height="30" fill="{ground}"/><rect y="345" width="{W}" height="30" fill="{ground2}"/>')
    # plants: one per week (last 52)
    counts = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks][-52:]
    mx = max(counts) or 1
    top4 = sorted(range(len(counts)), key=lambda i: -counts[i])[:4]
    n = len(counts)
    for i, c in enumerate(counts):
        x = 14 + i * (W - 28) / max(n - 1, 1) + rnd.uniform(-3, 3)
        base = 322 + rnd.uniform(-5, 6)
        h = 26 + 78 * math.sqrt(c / mx) if c else 14
        if i in top4: h += 30
        top = base - h
        a(f'<path d="M{x:.1f} {base:.1f} Q {x+rnd.uniform(-3,3):.1f} {base-h/2:.1f} {x:.1f} {top:.1f}" stroke="{stem}" stroke-width="2" fill="none"/>')
        for k in range(1, int(h // 14)):
            ly = base - k * 14
            side = 1 if k % 2 else -1
            a(f'<ellipse cx="{x+side*5:.1f}" cy="{ly:.1f}" rx="5" ry="2" fill="{leaf}" transform="rotate({-side*28} {x+side*5:.1f} {ly:.1f})"/>')
        if i in top4:
            a(f'<circle cx="{x:.1f}" cy="{top:.1f}" r="{rnd.randint(22,28)}" fill="{big}"/>')
        elif c:
            a(f'<circle cx="{x:.1f}" cy="{top:.1f}" r="{3.5 + 3*c/mx:.1f}" fill="{flower}"/>')
    # cat
    a('<g transform="translate(262 336)" fill="#050505"><ellipse cx="14" cy="-9" rx="12" ry="7"/><circle cx="28" cy="-15" r="6"/>'
      '<polygon points="24,-19 25,-27 29,-20"/><polygon points="29,-20 33,-26 34,-18"/>'
      '<path d="M3 -10 Q -8 -14 -5 -28" stroke="#050505" stroke-width="3" fill="none"/>'
      '<rect x="6" y="-4" width="3" height="6"/><rect x="20" y="-4" width="3" height="6"/></g>')
    # weather overlays
    if precip == "rain":
        for _ in range(90):
            x, y = rnd.uniform(0, W), rnd.uniform(0, 310)
            a(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x-4:.0f}" y2="{y+12:.0f}" stroke="#9ec1ff" stroke-width="1" opacity=".55"/>')
    elif precip == "snow":
        for _ in range(70):
            a(f'<circle cx="{rnd.uniform(0,W):.0f}" cy="{rnd.uniform(0,320):.0f}" r="1.8" fill="#fff" opacity=".85"/>')
    elif precip == "fog":
        a(f'<rect y="170" width="{W}" height="150" fill="#fff" opacity=".16"/>')
    # text
    tm = now.strftime("%I:%M %p").lstrip("0")
    a(f'<text x="24" y="35" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="12" font-weight="700" letter-spacing="1.2" fill="#fff">'
      f'{escape(CITY.upper())} · {temp}°C · {label} · {tm}</text>')
    a(f'<text x="754" y="357" text-anchor="end" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="11" font-weight="700" fill="#fff">'
      f'each plant is a week of contributions · {total:,} this year</text>')
    a(f'<text x="24" y="357" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="10" fill="#c9d1d9" opacity=".8">@{escape(USER)}</text>')
    a('</g></svg>')
    return "\n".join(p)


# ----------------------------------------------------------------- top repos
def repos_card(repos):
    W, row = 1008, 107
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{row*len(repos)+14}" viewBox="0 0 {W} {row*len(repos)+14}">',
         '<style>.n{font:700 26px -apple-system,Segoe UI,Helvetica,Arial,sans-serif;fill:#fff}'
         '.d{font:16px -apple-system,Segoe UI,Helvetica,Arial,sans-serif;fill:#8b949e}'
         '.i{font:13px ui-monospace,Menlo,Consolas,monospace;fill:#6e7681}'
         '.l{font:14px ui-monospace,Menlo,Consolas,monospace;fill:#8b949e}'
         '.s{font:14px ui-monospace,Menlo,Consolas,monospace;fill:#c9d1d9}</style>',
         f'<rect width="{W}" height="{row*len(repos)+14}" fill="#0d1117"/>']
    for i, (name, desc, lang, stars) in enumerate(repos):
        y = 12 + i * row
        p.append(f'<text class="i" x="70" y="{y+30}">{i+1:02d}</text>')
        p.append(f'<text class="n" x="104" y="{y+36}">{escape(name)}</text>')
        p.append(f'<text class="d" x="104" y="{y+68}">{escape(desc[:70])}</text>')
        if lang:
            p.append(f'<circle cx="779" cy="{y+27}" r="5" fill="{LANG_COLORS.get(lang, "#8b949e")}"/>')
            p.append(f'<text class="l" x="792" y="{y+32}">{escape(lang)}</text>')
        p.append(f'<text class="s" x="889" y="{y+68}">★ {stars:,}</text>')
        if i < len(repos) - 1:
            p.append(f'<line x1="76" y1="{y+row-6}" x2="945" y2="{y+row-6}" stroke="#1c2430"/>')
    p.append('</svg>')
    return "\n".join(p)


# ----------------------------------------------------------------- shared card chrome
def grass(W, H, rnd):
    out = []
    for i in range(0, W, 38):
        x, h = i + rnd.randint(0, 20), rnd.randint(12, 26)
        out.append(f'<path d="M{x} {H} Q {x+4} {H-h*0.6} {x+rnd.randint(-2,6)} {H-h}" stroke="#3f7a3a" stroke-width="2" fill="none" opacity=".8"/>')
    return "".join(out)


def card_open(W, H, gid):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<defs><clipPath id="c{gid}"><rect width="{W}" height="{H}" rx="24"/></clipPath>'
            f'<linearGradient id="g{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1e2d4a"/><stop offset="1" stop-color="#25472b"/></linearGradient></defs>'
            f'<style>.t{{font:700 14px ui-monospace,Menlo,Consolas,monospace;letter-spacing:1.5px;fill:#7ec26a}}'
            f'.b{{font:700 17px -apple-system,Segoe UI,Helvetica,Arial,sans-serif;fill:#fff}}'
            f'.p{{font:600 15px -apple-system,Segoe UI,Helvetica,Arial,sans-serif;fill:#a8d5a0}}'
            f'.k{{font:12px ui-monospace,Menlo,Consolas,monospace;letter-spacing:1px;fill:#a8c8a0}}'
            f'.v{{font:700 28px -apple-system,Segoe UI,Helvetica,Arial,sans-serif;fill:#fff}}</style>'
            f'<g clip-path="url(#c{gid})"><rect width="{W}" height="{H}" fill="url(#g{gid})"/>')


def garden_beds(langs):
    W, H = 880, 286
    rnd = random.Random(1)
    p = [card_open(W, H, "a"), '<text class="t" x="35" y="62">✿ GARDEN BEDS</text>']
    for i, (name, pct) in enumerate(langs):
        y = 103 + i * 36
        col = LANG_COLORS.get(name, "#8b949e")
        ab = LANG_ABBR.get(name, name[:2])
        dark = name in ("JavaScript",)
        p.append(f'<rect x="35" y="{y-12}" width="24" height="24" rx="4" fill="{col}"/>')
        p.append(f'<text x="47" y="{y+5}" text-anchor="middle" font-family="sans-serif" font-size="11" font-weight="800" fill="{"#111" if dark else "#fff"}">{escape(ab)}</text>')
        p.append(f'<text class="b" x="68" y="{y+6}">{escape(name)}</text>')
        p.append(f'<rect x="230" y="{y-9}" width="540" height="18" rx="9" fill="#3f5240"/>')
        p.append(f'<rect x="230" y="{y-9}" width="{max(540*pct/100*(100/max(langs[0][1],1)),14):.0f}" height="18" rx="9" fill="{col}"/>')
        p.append(f'<text class="p" x="845" y="{y+5}" text-anchor="end">{pct}%</text>')
    p.append(grass(W, H, rnd) + '</g></svg>')
    return "\n".join(p)


def growing_season(weeks):
    W, H = 880, 263
    rnd = random.Random(2)
    days = [d for w in weeks for d in w["contributionDays"]]
    today = dt.date.today().isoformat()
    past = [d for d in days if d["date"] <= today]
    # streaks
    cur, seq = 0, past[::-1]
    for i, d in enumerate(seq):
        if d["contributionCount"] > 0: cur += 1
        elif i == 0: continue
        else: break
    best = run = 0
    for d in past:
        run = run + 1 if d["contributionCount"] > 0 else 0
        best = max(best, run)
    seeds = sum(d["contributionCount"] for d in days)
    last = weeks[-26:]
    mx = max([d["contributionCount"] for w in last for d in w["contributionDays"]] or [1]) or 1
    cols = ["#2c4634", "#3e6a32", "#5b9a3e", "#7ec152", "#f7d070"]
    p = [card_open(W, H, "b"), '<text class="t" x="35" y="53">✿ GROWING SEASON · 26 WEEKS</text>']
    for c, w in enumerate(last):
        for r, d in enumerate(w["contributionDays"]):
            n = d["contributionCount"]
            lv = 0 if n == 0 else min(4, max(1, math.ceil(3.2 * n / mx)))
            if n == mx and n > 0: lv = 4
            p.append(f'<rect x="{36+c*18.5:.1f}" y="{86+r*18.5:.1f}" width="15" height="15" rx="3" fill="{cols[lv]}"/>')
    for i, (lab, val) in enumerate([("WATERED IN A ROW", f"{cur} days"), ("LONGEST BLOOM", f"{best} days"), ("SEEDS THIS YEAR", f"{seeds:,}")]):
        y = 94 + i * 58
        p.append(f'<text class="k" x="540" y="{y}">{lab}</text><text class="v" x="540" y="{y+30}">{val}</text>')
    p.append(grass(W, H, rnd) + '</g></svg>')
    return "\n".join(p)


if __name__ == "__main__":
    weeks, total, langs, repos = get_github()
    files = {"scene.svg": scene(weeks, total), "top-repos.svg": repos_card(repos),
             "garden-beds.svg": garden_beds(langs), "growing-season.svg": growing_season(weeks)}
    for name, svg in files.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(svg)
    print("wrote", ", ".join(files))
