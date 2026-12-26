"""Actualiza las tarjetas del perfil. Solo biblioteca estandar y datos publicos."""
import json, math, os, random, re, subprocess, sys, tempfile, urllib.request
from html import escape
USER = "russokun"
SKIP = re.compile(r"(^|/)(node_modules|dist|build|vendor|\.expo|target)/|lock(\.json|\.yaml|b)?$|\.(min\.(js|css)|svg|csv|json|map|png|jpe?g)$")

def graphql(query):
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": query}).encode(),
                                 {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    data = json.load(urllib.request.urlopen(req))
    if "errors" in data: sys.exit(str(data["errors"]))
    return data["data"]["user"]

def lines_of_code(names):
    add = rem = 0
    for name in names:
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "clone", "-q", "--no-checkout", f"https://github.com/{USER}/{name}", tmp], check=True)
            log = subprocess.run(["git", "-C", tmp, "log", "--no-merges", "--numstat", "--format=",
                                  "-i", "-E", "--author=russokun|agustin ?russo"],
                                 check=True, capture_output=True, text=True, errors="replace").stdout
        for row in log.splitlines():
            parts = row.split("\t")
            if len(parts) == 3 and parts[0].isdigit() and not SKIP.search(parts[2]):
                add += int(parts[0]); rem += int(parts[1])
    return add, rem

def fetch():
    u = graphql('{user(login:"%s"){repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC){totalCount nodes{name isFork}}'
                'contributionsCollection{contributionCalendar{totalContributions}}}}' % USER)
    own = [r["name"] for r in u["repositories"]["nodes"] if not r["isFork"] and r["name"] != USER]
    add, rem = lines_of_code(own)
    return {"repos": u["repositories"]["totalCount"],
            "contributions": u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
            "added": add, "removed": rem}

def globe(color):
    random.seed(7); n, pts = 110, []
    for i in range(n):
        y = 1 - 2 * (i + .5) / n; r = math.sqrt(1 - y * y); a = i * math.pi * (3 - 5 ** .5)
        pts.append((math.cos(a) * r, y, math.sin(a) * r))
    edges = sorted({tuple(sorted((i, j))) for i, p in enumerate(pts)
                    for j in sorted(range(n), key=lambda j: math.dist(p, pts[j]))[1:5]})
    frames = []
    for f in range(37):
        t = 2 * math.pi * f / 36; q = []
        for x, y, z in pts:
            x, z = x * math.cos(t) + z * math.sin(t), -x * math.sin(t) + z * math.cos(t)
            y, z = y * .95 - z * .31, y * .31 + z * .95
            q.append((round(170 + x * 135 * (1 + z * .14)), round(215 + y * 135 * (1 + z * .14))))
        frames.append(q)
    def path(values, style):
        return (f'<path d="{values[0]}" fill="none" stroke="{color}" {style}><animate attributeName="d" dur="36s" '
                f'repeatCount="indefinite" values="{";".join(values)}"/></path>')
    return (path(["".join(f"M{q[a][0]} {q[a][1]}L{q[b][0]} {q[b][1]}" for a, b in edges) for q in frames], 'stroke-width=".8" opacity=".4"')
            + path(["".join(f"M{x} {y}h0" for x, y in q) for q in frames], 'stroke-width="3.5" stroke-linecap="round"'))

def card(s, theme, lang):
    bg, fg, key, mute, line = {"dark": ("#0b0f24", "#e6edf3", "#7dd3fc", "#8b98a9", "#232a4d"),
                              "light": ("#f6f8fa", "#1f2328", "#0550ae", "#59636e", "#d1d9e0")}[theme]
    es = lang == "es"
    num = lambda n: f"{n:,}".replace(",", "." if es else ",")
    rows = [("agustin@russokun", None),
            ("Rol" if es else "Role", "Desarrollador Full-Stack" if es else "Full-Stack Developer"),
            ("Estudio" if es else "Studying", "Ingeniería Comercial, PUCV" if es else "Business Engineering, PUCV"),
            ("Trabajo" if es else "Work", "Nexarflow · DentaMeet CTO"),
            ("Ubicación" if es else "Location", "Viña del Mar, Chile"),
            ("Código desde" if es else "Coding since", "2023"), ("Stack", "TypeScript, React, Expo, Java, Python"),
            ("Infra", "n8n, Dokploy, Vercel"), ("Construyendo" if es else "Building", "DentaMeet, Ficha, PayRight"),
            ("Premio" if es else "Award", "La Bendita Hackathon 2025"), ("GitHub", None),
            ("Repos públicos" if es else "Public repos", f'{s["repos"]}'),
            ("Contribuciones" if es else "Contributions", num(s["contributions"]) + (" en el último año" if es else " in the last year")),
            ("Líneas de código" if es else "Lines of code",
             f'{num(s["added"])}++  {num(s["removed"])}--  ({"público" if es else "public"})')]
    out, y = "", 46
    for k, v in rows:
        if v is None:
            out += f'<text x="345" y="{y}" fill="{key}" font-weight="700">{k}</text><path d="M{345 + len(k) * 10} {y - 5}H835" stroke="{line}"/>'
        else:
            out += f'<text x="345" y="{y}" fill="{key}">{k}<tspan fill="{mute}">:</tspan></text><text x="500" y="{y}" fill="{fg}">{escape(v)}</text>'
        y += 27
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="860" height="430" viewBox="0 0 860 430" role="img" '
            f'aria-label="Agustin Russo, full-stack. Code, create, innovate." '
            f'font-family="ui-monospace,SFMono-Regular,Consolas,Menlo,monospace" font-size="15">'
            f'<rect width="860" height="430" rx="14" fill="{bg}"/>{globe(key)}'
            f'<text x="170" y="402" text-anchor="middle" fill="{mute}" font-size="13" letter-spacing="1">CODE • CREATE • INNOVATE</text>{out}</svg>')

if __name__ == "__main__":
    stats = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else fetch()
    os.makedirs("assets", exist_ok=True)
    for theme in ("dark", "light"):
        for lang in ("es", "en"):
            open(f"assets/card-{lang}-{theme}.svg", "w", encoding="utf-8").write(card(stats, theme, lang))
    print(stats)
