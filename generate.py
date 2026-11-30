#!/usr/bin/env python3
"""Generates the living-garden SVGs for a GitHub profile README.

Real data: weather (Open-Meteo, no key), contributions/languages/repos (GitHub GraphQL).
Sun / moon position, sunrise, sunset and moon phase are computed locally from LAT/LON + clock.
No GITHUB_TOKEN set -> sample contribution data, so you can preview locally.

Test helpers (optional env vars): FAKE_TIME=2026-11-30T12:00  FAKE_CODE=61  FAKE_TEMP=22
"""
import os, re, json, math, random, urllib.parse, urllib.request, datetime as dt
from zoneinfo import ZoneInfo
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "MuhammadShayan8401")
CITY = os.environ.get("CITY", "Karachi, Pakistan")
LAT = float(os.environ.get("LAT", "24.8607"))
LON = float(os.environ.get("LON", "67.0011"))
TZ = os.environ.get("TZ_NAME", "Asia/Karachi")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_PAT")
OUT = os.environ.get("OUT_DIR", "assets")
FAKE_TIME = os.environ.get("FAKE_TIME")
FAKE_CODE = os.environ.get("FAKE_CODE")
FAKE_TEMP = os.environ.get("FAKE_TEMP", "22")
# Everything below is read from your GitHub profile on each run. Set LOCATION only to override the profile location.
LOCATION = os.environ.get("LOCATION")
README_PATH = os.environ.get("README_PATH", "README.md")
ASSET_BASE = os.environ.get("ASSET_BASE", "assets")  # where the README looks for the images
# Projects to feature first, in order. Names are matched loosely against your repos
# ("aeterna" finds "Aeterna-AI-Interior-Designer"). Then come your pinned repos, then the rest by stars / recent push.
FEATURED = [x.strip() for x in os.environ.get("FEATURED", "").split(",") if x.strip()]
TOP_REPOS = int(os.environ.get("TOP_REPOS", "4"))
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
    """-> (temp_c or None, weather_code or None)"""
    if FAKE_CODE is not None:
        return int(FAKE_TEMP), int(FAKE_CODE)
    try:
        d = http_json(f"https://api.open-meteo.com/v1/forecast?latitude={LAT}&longitude={LON}"
                      f"&current=temperature_2m,weather_code&timezone={TZ.replace('/', '%2F')}")
        c = d["current"]
        return round(c["temperature_2m"]), int(c["weather_code"])
    except Exception:
        return None, None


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
        langs = [("HTML", 85), ("Jupyter Notebook", 6), ("Python", 4), ("JavaScript", 2), ("TypeScript", 1)]
        gh = f"https://github.com/{USER}/"
        repos = [("Aeterna-AI-Interior-Designer", "AI Interior Designer is a full-stack AI SaaS prototype that transforms room photos…", "JavaScript", 3, gh + "Aeterna-AI-Interior-Designer"),
                 ("flyrank-ml-internship", "FlyRank ML Engineering Internship Projects and Assignments", "Jupyter Notebook", 0, gh + "flyrank-ml-internship"),
                 ("shayan-portfolio", "Personal developer portfolio built with Next.js showcasing projects, skills, and ex…", "JavaScript", 0, gh + "shayan-portfolio")]
        profile = {"name": "Muhammad Shayan Ahmed", "bio": "Open-Source SWE Building Intelligent Systems with Generative AI",
                   "location": "Karachi, Pakistan", "website": "https://shayan-portfolio-eight.vercel.app/", "socials": []}
        return (weeks, sum(x["contributionCount"] for w in weeks for x in w["contributionDays"]), langs, repos, profile)
    u = gql('{user(login:"%s"){name bio location websiteUrl twitterUsername '
            'socialAccounts(first:10){nodes{provider url}} '
            'pinnedItems(first:6,types:REPOSITORY){nodes{... on Repository{name url description stargazerCount primaryLanguage{name color}}}} '
            'contributionsCollection{contributionCalendar{totalContributions '
            'weeks{contributionDays{contributionCount date}}}}'
            'repositories(first:100,ownerAffiliations:OWNER,isFork:false,orderBy:{field:STARGAZERS,direction:DESC})'
            '{nodes{name url description stargazerCount pushedAt primaryLanguage{name color} languages(first:5,orderBy:{field:SIZE,direction:DESC})'
            '{edges{size node{name color}}}}}}}' % USER)
    cal = u["contributionsCollection"]["contributionCalendar"]
    nodes = u["repositories"]["nodes"]
    tot = {}
    for n in nodes:
        for e in n["languages"]["edges"]:
            tot[e["node"]["name"]] = tot.get(e["node"]["name"], 0) + e["size"]
            if e["node"].get("color"):
                LANG_COLORS[e["node"]["name"]] = e["node"]["color"]   # GitHub's own colour for each language
    s = sum(tot.values()) or 1
    langs = [(k, round(v * 100 / s)) for k, v in sorted(tot.items(), key=lambda x: -x[1])[:5]]

    def row(n):
        pl = n.get("primaryLanguage") or {}
        if pl.get("color"):
            LANG_COLORS[pl["name"]] = pl["color"]
        return (n["name"], n.get("description") or "", pl.get("name", ""), n["stargazerCount"],
                n.get("url") or f"https://github.com/{USER}/{n['name']}")

    squash = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
    mine = [(row(n), n.get("pushedAt") or "") for n in nodes]
    featured = []
    for want in FEATURED:                                               # 1) your named projects, in your order
        w = squash(want)
        for r_, _ in mine:
            if w and w in squash(r_[0]) and r_ not in featured:
                featured.append(r_)
                break
    pinned = [row(n) for n in u["pinnedItems"]["nodes"] if n]          # 2) your pinned repos
    rest = [r_ for r_, _ in sorted(mine, key=lambda x: (x[0][3], x[1]), reverse=True)]  # 3) stars, then latest push
    repos = []
    for r_ in featured + pinned + rest:
        if r_ not in repos:
            repos.append(r_)
    repos = repos[:TOP_REPOS]
    site = (u.get("websiteUrl") or "").strip()
    if site and not site.startswith(("http://", "https://")):
        site = "https://" + site
    socials = [(x["provider"], x["url"]) for x in u["socialAccounts"]["nodes"]]
    if u.get("twitterUsername") and not any(p == "TWITTER" for p, _ in socials):
        socials.append(("TWITTER", f"https://x.com/{u['twitterUsername']}"))
    profile = {"name": u.get("name") or USER, "bio": u.get("bio") or "", "location": u.get("location") or "",
               "website": site, "socials": socials}
    return cal["weeks"], cal["totalContributions"], langs, repos, profile


# ----------------------------------------------------------------- profile -> place, README
def geocode(loc):
    for q in dict.fromkeys([loc, loc.split(",")[0].strip()]):
        if not q:
            continue
        try:
            d = http_json("https://geocoding-api.open-meteo.com/v1/search?count=1&language=en&format=json&name="
                          + urllib.parse.quote(q))
            if d.get("results"):
                return d["results"][0]
        except Exception:
            pass
    return None


def apply_place(location):
    """Point weather, sunrise/sunset and the header at the location from your profile."""
    global LAT, LON, TZ, CITY
    if not location:
        print("no profile location; keeping defaults:", CITY)
        return
    r = geocode(location)
    if not r:
        print("could not geocode", repr(location), "; keeping defaults:", CITY)
        return
    LAT, LON = float(r["latitude"]), float(r["longitude"])
    TZ = r.get("timezone") or TZ
    CITY = ", ".join(x for x in (r.get("name"), r.get("country")) if x)
    print("place:", CITY, LAT, LON, TZ)


SOCIAL_NAMES = {"LINKEDIN": "LinkedIn", "TWITTER": "X", "HUGGING_FACE": "Hugging Face", "YOUTUBE": "YouTube",
                "MASTODON": "Mastodon", "FACEBOOK": "Facebook", "INSTAGRAM": "Instagram", "TWITCH": "Twitch",
                "REDDIT": "Reddit", "NPM": "npm", "DEVTO": "DEV", "ORCID": "ORCID", "BLUESKY": "Bluesky"}


def hemi(v, pos, neg):
    return f"{abs(v):.4f}° {pos if v >= 0 else neg}"


def write_readme(profile):
    # Images live on the `output` branch (set ASSET_BASE to its raw URL). The README text only changes when your
    # profile changes, so the workflow does not add a commit to your main branch on every refresh.
    base = ASSET_BASE.rstrip("/")
    bust = "" if base.startswith("http") else "?v=" + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M")
    bio = (profile.get("bio") or "").strip().rstrip(".")
    intro = f"{bio}. " if bio else ""
    links = [f"[GitHub](https://github.com/{USER})"]
    if profile.get("website"):
        links.append(f"[Website]({profile['website']})")
    for prov, url in profile.get("socials", [])[:5]:
        if prov != "GENERIC":
            links.append(f"[{SOCIAL_NAMES.get(prov, prov.replace('_', ' ').title())}]({url})")
    text = (
        f'<img src="{base}/scene.gif{bust}" alt="Living scene: the sky over {escape(CITY)}, a garden that grows with my commits" width="100%" />\n\n'
        f"### {profile.get('name') or USER}\n\n"
        f"{intro}The sky above is the sky over {hemi(LAT, 'N', 'S')}, {hemi(LON, 'E', 'W')} right now. "
        "The garden grows with my contributions: one plant a week, taller when I ship more.\n\n"
        + " · ".join(links) + "\n\n"
        + f'<a href="https://github.com/{USER}?tab=repositories"><img src="{base}/top-repos.png{bust}" alt="Top repositories" width="100%" /></a>\n\n'
        + f'<a href="https://github.com/{USER}?tab=repositories"><img src="{base}/garden-beds.gif{bust}" alt="Garden beds: languages" width="100%" /></a>\n\n'
        + f'<img src="{base}/growing-season.gif{bust}" alt="Growing season: 26 weeks of contributions" width="100%" />\n')
    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(text)


# ----------------------------------------------------------------- sky maths
def tz_offset_min(day):
    return ZoneInfo(TZ).utcoffset(dt.datetime.combine(day, dt.time(12))).total_seconds() / 60


def sun_times(day):
    """Local (naive) sunrise / sunset for LAT, LON (NOAA approximation)."""
    n = day.timetuple().tm_yday
    g = 2 * math.pi / 365 * (n - 1)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                    - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    lat = math.radians(LAT)
    c = math.cos(math.radians(90.833)) / (math.cos(lat) * math.cos(decl)) - math.tan(lat) * math.tan(decl)
    ha = math.degrees(math.acos(max(-1, min(1, c))))
    off = tz_offset_min(day)
    base = dt.datetime.combine(day, dt.time(0))
    rise = base + dt.timedelta(minutes=720 - 4 * (LON + ha) - eqt + off)
    sett = base + dt.timedelta(minutes=720 - 4 * (LON - ha) - eqt + off)
    return rise, sett


def moon_age(now):
    utc = now - dt.timedelta(minutes=tz_offset_min(now.date()))
    return ((utc - dt.datetime(2000, 1, 6, 18, 14)).total_seconds() / 86400) % 29.530588853


def hx(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(hx(a), hx(b)))


def describe(code):
    if code is None: return "", 1, None
    if code == 0: return "CLEAR", 0, None
    if code in (1, 2): return "PARTLY CLOUDY", 2, None
    if code == 3: return "CLOUDY", 4, None
    if code in (45, 48): return "FOGGY", 3, "fog"
    if 51 <= code <= 57: return "DRIZZLE", 4, "rain"
    if 61 <= code <= 67 or 80 <= code <= 82: return "RAINY", 4, "rain"
    if 71 <= code <= 77 or 85 <= code <= 86: return "SNOWY", 4, "snow"
    if code >= 95: return "THUNDERSTORM", 4, "storm"
    return "CLOUDY", 3, None


# (night, day)
PAL = {
    "sky_t": ("#090d26", "#4a98dd"), "sky_b": ("#1a2150", "#b5dcf5"),
    "hill1": ("#2b3459", "#b9a468"), "hill2": ("#222a4b", "#8f8a54"),
    "ground": ("#3b3f1b", "#86a23a"), "ground2": ("#2a2a14", "#667636"),
    "cloud": ("#4b5578", "#ffffff"), "stem": ("#1d4a22", "#3a9a40"), "leaf": ("#1f5a26", "#43a84a"),
    "flower": ("#8b3a2f", "#e0553f"), "crown": ("#7a4118", "#e07f2e"), "trunk": ("#4a2a14", "#6e4024"),
    "wall": ("#3b4068", "#f2e6c9"), "roof": ("#2c3050", "#b5483a"), "door": ("#262a45", "#7a3f26"),
    "window": ("#ffd45e", "#7aaad8"), "cat": ("#050505", "#1d1d1d"),
}


def anim(attr, typ, values, dur, extra=""):
    t = f' type="{typ}"' if typ else ""
    tag = "animateTransform" if typ else "animate"
    return f'<{tag} attributeName="{attr}"{t} values="{values}" dur="{dur}s" repeatCount="indefinite" {extra}/>'


# ----------------------------------------------------------------- scene
def scene(weeks, total):
    now = (dt.datetime.fromisoformat(FAKE_TIME) if FAKE_TIME
           else dt.datetime.now(ZoneInfo(TZ)).replace(tzinfo=None))
    temp, code = get_weather()
    label, ncl, precip = describe(code)
    rise, sett = sun_times(now.date())
    is_day = rise <= now <= sett

    # daylight factor L (0 night .. 1 day) with ~30 min twilight either side of sunrise/sunset
    d = min((now - rise).total_seconds(), (sett - now).total_seconds()) / 60
    if now < rise: d = (now - rise).total_seconds() / 60
    if now > sett: d = (sett - now).total_seconds() / 60
    L = max(0.0, min(1.0, 0.5 + d / 60))
    twi = max(0.0, 1 - abs(d) / 45)  # warm tint strength near sunrise/sunset
    pal = {k: mix(v[0], v[1], L) for k, v in PAL.items()}

    sky_t, sky_b = pal["sky_t"], pal["sky_b"]
    sky_t = mix(sky_t, "#3a3f8f", twi * .7)
    sky_b = mix(sky_b, "#f6a65a", twi * .85)
    gray = {0: 0, 1: .1, 2: .2, 3: .45}.get(code if code in (0, 1, 2, 3) else -1, .55 if code else 0)
    if gray:
        sky_t = mix(sky_t, mix("#232838", "#76849a", L), gray)
        sky_b = mix(sky_b, mix("#2e3446", "#b9c2cd", L), gray)
    cloud = pal["cloud"] if not gray else mix(pal["cloud"], mix("#3a4260", "#aab3bf", L), gray * .8)

    W, H = 778, 372
    rnd = random.Random(USER)
    p, a = [], None
    a = p.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
    a(f'<defs><clipPath id="r"><rect width="{W}" height="{H}" rx="16"/></clipPath>'
      f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{sky_t}"/>'
      f'<stop offset="1" stop-color="{sky_b}"/></linearGradient></defs>')
    a('<g clip-path="url(#r)">')
    a(f'<rect width="{W}" height="{H}" fill="url(#sky)"/>')

    # stars (fade out with daylight)
    if L < 1:
        a(f'<g opacity="{(1 - L) * (0.35 if gray else 1):.2f}">')
        for i in range(95):
            r = rnd.choice([.8, 1, 1.2, 1.6])
            op = rnd.uniform(.4, 1)
            tw = (f'<animate attributeName="opacity" values="{op:.2f};{op * .25:.2f};{op:.2f}" '
                  f'dur="{rnd.choice([2, 4, 8])}s" begin="-{rnd.uniform(0, 5):.1f}s" repeatCount="indefinite"/>') if i % 4 == 0 else ""
            a(f'<circle cx="{rnd.uniform(4, W-4):.1f}" cy="{rnd.uniform(4, 215):.1f}" r="{r}" fill="#fff" opacity="{op:.2f}">{tw}</circle>')
        a('</g>')

    # sun or moon travelling along an arc from east to west
    if is_day:
        t = (now - rise) / (sett - rise)
    else:
        prev_ss = sett - dt.timedelta(days=1) if now < rise else sett
        next_sr = rise if now < rise else rise + dt.timedelta(days=1)
        t = (now - prev_ss) / (next_sr - prev_ss)
    t = max(0.0, min(1.0, t))
    bx = 90 + t * (W - 180)
    by = 238 - (170 if is_day else 150) * math.sin(math.pi * t)
    veil = 1 - gray * .75
    if is_day:
        a(f'<g opacity="{veil:.2f}"><circle cx="{bx:.0f}" cy="{by:.0f}" r="40" fill="{mix("#ffe8a0", "#9cc8ea", .55)}" opacity=".55">'
          f'<animate attributeName="r" values="38;44;38" dur="8s" repeatCount="indefinite"/></circle>'
          f'<circle cx="{bx:.0f}" cy="{by:.0f}" r="19" fill="#ffd54a"/></g>')
    else:
        age = moon_age(now)
        k = (1 - math.cos(2 * math.pi * age / 29.530588853)) / 2  # illuminated fraction
        shift = 2 * 17 * k
        dx = -shift if age < 29.53 / 2 else shift  # waxing: lit on the right
        a(f'<defs><mask id="mm"><rect x="0" y="0" width="{W}" height="{H}" fill="#fff"/>'
          f'<circle cx="{bx + dx:.1f}" cy="{by - 4:.1f}" r="17" fill="#000"/></mask></defs>')
        a(f'<g opacity="{veil:.2f}"><circle cx="{bx:.1f}" cy="{by:.1f}" r="17" fill="#f6efd9" mask="url(#mm)"/></g>')

    # hills
    a(f'<path d="M0 250 C 120 214 260 226 380 240 S 560 160 700 184 S 770 200 778 206 V330 H0Z" fill="{pal["hill1"]}"/>')
    a(f'<path d="M0 262 C 150 236 300 246 420 262 S 640 230 778 250 V330 H0Z" fill="{pal["hill2"]}"/>')

    # clouds drift slowly
    spots = [(20, 70, 1.3), (305, 125, 1.1), (440, 40, .9), (560, 48, .8), (150, 150, .9)][:max(ncl, 0)]
    for i, (cx, cy, s) in enumerate(spots):
        a(f'<g>{anim("transform", "translate", "0 0;22 0;0 0", 16, f"begin=\"-{i * 4}s\"")}'
          f'<g transform="translate({cx} {cy}) scale({s})" fill="{cloud}" opacity=".95">'
          '<ellipse cx="0" cy="0" rx="36" ry="12"/><ellipse cx="30" cy="-10" rx="28" ry="14"/>'
          '<ellipse cx="62" cy="2" rx="30" ry="11"/></g></g>')

    # house
    a(f'<g transform="translate(610 238)"><polygon points="-4,22 28,-2 60,22" fill="{pal["roof"]}"/>'
      f'<rect x="2" y="20" width="52" height="38" fill="{pal["wall"]}"/>'
      f'<rect x="12" y="28" width="12" height="14" fill="{pal["window"]}"/>'
      f'<rect x="34" y="30" width="9" height="28" fill="{pal["door"]}"/></g>')

    # ground
    a(f'<rect y="315" width="{W}" height="30" fill="{pal["ground"]}"/><rect y="345" width="{W}" height="30" fill="{pal["ground2"]}"/>')

    # plants: one per week (last 52); the 4 biggest weeks become trees. They sway in the wind.
    counts = [sum(dd["contributionCount"] for dd in w["contributionDays"]) for w in weeks][-52:]
    mx = max(counts) or 1
    top4 = sorted(range(len(counts)), key=lambda i: -counts[i])[:4]
    n = len(counts)
    trees = []
    for i, c in enumerate(counts):
        x = 14 + i * (W - 28) / max(n - 1, 1) + rnd.uniform(-3, 3)
        base = 322 + rnd.uniform(-5, 6)
        tree = i in top4
        h = (26 + 78 * math.sqrt(c / mx) if c else 14) + (30 if tree else 0)
        top = base - h
        # wind blows in from the left: everything leans right and a gust travels left -> right (4 s period)
        amp = .6 if tree else rnd.uniform(2.0, 3.4)
        sway = anim("transform", "rotate",
                    f"{-amp*.3:.2f} {x:.1f} {base:.1f};{amp*1.7:.2f} {x:.1f} {base:.1f};{-amp*.3:.2f} {x:.1f} {base:.1f}",
                    4, f'begin="{x / W * 2 - 4:.2f}s" calcMode="spline" keyTimes="0;.5;1" keySplines=".45 0 .55 1;.45 0 .55 1"')
        a('<g>' + sway)
        if tree:
            a(f'<line x1="{x:.1f}" y1="{base:.1f}" x2="{x:.1f}" y2="{top:.1f}" stroke="{pal["trunk"]}" stroke-width="6"/>')
            a(f'<circle cx="{x:.1f}" cy="{top:.1f}" r="{rnd.randint(22, 28)}" fill="{pal["crown"]}"/>')
            trees.append((x, top, base))
        else:
            a(f'<path d="M{x:.1f} {base:.1f} Q {x+rnd.uniform(-3,3):.1f} {base-h/2:.1f} {x:.1f} {top:.1f}" stroke="{pal["stem"]}" stroke-width="2" fill="none"/>')
            for kk in range(1, int(h // 14)):
                ly = base - kk * 14
                side = 1 if kk % 2 else -1
                a(f'<ellipse cx="{x+side*5:.1f}" cy="{ly:.1f}" rx="5" ry="2" fill="{pal["leaf"]}" transform="rotate({-side*28} {x+side*5:.1f} {ly:.1f})"/>')
            if c:
                a(f'<circle cx="{x:.1f}" cy="{top:.1f}" r="{3.5 + 3*c/mx:.1f}" fill="{pal["flower"]}"/>')
        a('</g>')

    # leaves drift off the trees and fall to the right, carried by the wind (8 s per fall, staggered)
    for (tx, ty, tb) in trees:
        for k in range(3):
            sx, sy = tx + rnd.uniform(-16, 16), ty + rnd.uniform(0, 16)
            fall = (tb + 6) - sy
            pts = [(0, 0), (rnd.uniform(14, 24), fall * .25), (rnd.uniform(8, 16), fall * .5),
                   (rnd.uniform(34, 48), fall * .75), (rnd.uniform(52, 70), fall)]
            vals = ";".join(f"{px:.1f} {py:.1f}" for px, py in pts)
            late = -(k * 2.7 + rnd.uniform(0, 1.2))
            a(f'<g transform="translate({sx:.1f} {sy:.1f})"><g>'
              + anim("transform", "translate", vals, 8, f'begin="{late:.2f}s"')
              + f'<ellipse rx="3.4" ry="1.8" fill="{pal["crown"]}">'
              + anim("transform", "rotate", "0;200;-60;260;360", 8, f'begin="{late:.2f}s"')
              + anim("opacity", None, "0;1;1;1;0", 8, f'begin="{late:.2f}s" keyTimes="0;.08;.5;.9;1"')
              + '</ellipse></g></g>')

    # cat: walks across, leaves the picture on the right and walks back in from the left
    cat = pal["cat"]
    legs = "".join(
        f'<rect x="{lx}" y="-6" width="3" height="7" fill="{cat}">'
        + anim("transform", "rotate", f"{s_} {lx+1.5} -6;{-s_} {lx+1.5} -6;{s_} {lx+1.5} -6", .75) + '</rect>'
        for lx, s_ in ((-9, 22), (-5, -22), (6, -22), (10, 22)))
    a('<g>' + anim("transform", "translate", f"-45 337;{W + 45} 337;{W + 45} 337", 16,
                   'keyTimes="0;.88;1"')
      + f'<g fill="{cat}"><ellipse cx="0" cy="-9" rx="12" ry="7"/><circle cx="14" cy="-15" r="6"/>'
        '<polygon points="10,-19 11,-27 15,-20"/><polygon points="15,-20 19,-26 20,-18"/>'
        + legs +
        f'<g><path d="M-11 -10 Q -22 -14 -19 -28" stroke="{cat}" stroke-width="3" fill="none"/>'
        + anim("transform", "rotate", "-8 -11 -10;10 -11 -10;-8 -11 -10", 1.5) + '</g></g></g>')

    # weather overlays
    if precip in ("rain", "storm"):
        lines = [(rnd.uniform(0, W), rnd.uniform(0, 320)) for _ in range(95)]
        a('<g>' + anim("transform", "translate", "0 0;0 320", .64 if precip == "storm" else .8))
        for x, y in lines:
            for yy in (y, y - 320):
                a(f'<line x1="{x:.0f}" y1="{yy:.0f}" x2="{x-2:.0f}" y2="{yy+11:.0f}" stroke="#a9c6ff" stroke-width="1" opacity=".5"/>')
        a('</g>')
        if precip == "storm":
            a(f'<rect width="{W}" height="{H}" fill="#fff" opacity="0"><animate attributeName="opacity" '
              'values="0;0;0;.55;0;.3;0;0;0;0" dur="8s" repeatCount="indefinite"/></rect>')
    elif precip == "snow":
        a('<g>' + anim("transform", "translate", "0 0;0 320", 8))
        for _ in range(60):
            x, y = rnd.uniform(0, W), rnd.uniform(0, 320)
            for yy in (y, y - 320):
                a(f'<circle cx="{x:.0f}" cy="{yy:.0f}" r="1.8" fill="#fff" opacity=".85"/>')
        a('</g>')
    elif precip == "fog":
        a(f'<rect y="170" width="{W}" height="150" fill="#fff" opacity=".16">'
          '<animate attributeName="opacity" values=".1;.22;.1" dur="8s" repeatCount="indefinite"/></rect>')

    # text (sizes chosen so it stays readable when the image is scaled down on a phone)
    tm = now.strftime("%I:%M %p").lstrip("0")
    bits = [CITY.upper(), f"{temp}°C" if temp is not None else "", label]
    head = " · ".join(b for b in bits if b)
    mono = 'font-family="ui-monospace,Menlo,Consolas,monospace"'
    a(f'<text x="24" y="38" {mono} font-size="17" font-weight="700" letter-spacing="1" fill="#fff">{escape(head)}</text>')
    a(f'<text x="{W-24}" y="40" text-anchor="end" {mono} font-size="24" font-weight="800" fill="#fff">{escape(tm)}</text>')
    a(f'<text x="{W-24}" y="{H-14}" text-anchor="end" {mono} font-size="14" font-weight="700" fill="#fff">'
      f'{total:,} contributions this year</text>')
    a(f'<text x="24" y="{H-14}" {mono} font-size="14" fill="#fff" opacity=".75">@{escape(USER)}</text>')
    a('</g></svg>')
    return "\n".join(p)


# ----------------------------------------------------------------- top repos
def repos_card(repos):
    W, row = 1008, 107
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{row*len(repos)+14}" viewBox="0 0 {W} {row*len(repos)+14}">',
         '<style>.n{font:700 30px -apple-system,Segoe UI,Helvetica,Arial,sans-serif;fill:#fff}'
         '.d{font:19px -apple-system,Segoe UI,Helvetica,Arial,sans-serif;fill:#8b949e}'
         '.i{font:15px ui-monospace,Menlo,Consolas,monospace;fill:#6e7681}'
         '.l{font:17px ui-monospace,Menlo,Consolas,monospace;fill:#8b949e}'
         '.s{font:17px ui-monospace,Menlo,Consolas,monospace;fill:#c9d1d9}</style>',
         f'<rect width="{W}" height="{row*len(repos)+14}" rx="16" fill="#0d1117"/>']
    for i, (name, desc, lang, stars, _url) in enumerate(repos):
        y = 12 + i * row
        p.append(f'<text class="i" x="70" y="{y+30}">{i+1:02d}</text>')
        p.append(f'<text class="n" x="104" y="{y+36}">{escape(name)}</text>')
        p.append(f'<text class="d" x="104" y="{y+68}">{escape(desc if len(desc) <= 64 else desc[:63].rstrip() + "…")}</text>')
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
    """Grass blades along the bottom edge; wind blows in from the left, so they lean right in a wave."""
    out = []
    for i in range(0, W, 22):
        x, h = i + rnd.randint(0, 14), rnd.randint(14, 30)
        sway = anim("transform", "rotate", f"-2 {x} {H};13 {x} {H};-2 {x} {H}", 4,
                    f'begin="{x / W * 2 - 4:.2f}s" calcMode="spline" keyTimes="0;.5;1" keySplines=".45 0 .55 1;.45 0 .55 1"')
        out.append(f'<path d="M{x} {H} Q {x+4} {H-h*0.6} {x+rnd.randint(-2,6)} {H-h}" stroke="#3f7a3a" stroke-width="2" '
                   f'fill="none" opacity=".85">{sway}</path>')
    return "".join(out)


def card_open(W, H, gid):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<defs><clipPath id="c{gid}"><rect width="{W}" height="{H}" rx="24"/></clipPath>'
            f'<linearGradient id="g{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1e2d4a"/><stop offset="1" stop-color="#25472b"/></linearGradient></defs>'
            f'<style>.t{{font:700 17px ui-monospace,Menlo,Consolas,monospace;letter-spacing:1.5px;fill:#7ec26a}}'
            f'.b{{font:700 20px -apple-system,Segoe UI,Helvetica,Arial,sans-serif;fill:#fff}}'
            f'.p{{font:600 18px -apple-system,Segoe UI,Helvetica,Arial,sans-serif;fill:#a8d5a0}}'
            f'.k{{font:14px ui-monospace,Menlo,Consolas,monospace;letter-spacing:1px;fill:#a8c8a0}}'
            f'.v{{font:700 32px -apple-system,Segoe UI,Helvetica,Arial,sans-serif;fill:#fff}}</style>'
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
        p.append(f'<text x="47" y="{y+5}" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="800" fill="{"#111" if dark else "#fff"}">{escape(ab)}</text>')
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


def main():
    weeks, total, langs, repos, profile = get_github()
    apply_place(LOCATION or profile.get("location"))
    files = {"scene.svg": scene(weeks, total), "top-repos.svg": repos_card(repos),
             "garden-beds.svg": garden_beds(langs), "growing-season.svg": growing_season(weeks)}
    for name, svg in files.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(svg)
    write_readme(profile)
    print("wrote", ", ".join(files), "+", README_PATH)


if __name__ == "__main__":
    main()
