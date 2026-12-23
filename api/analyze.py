import json, re, math, time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler
from urllib.request import Request, urlopen
from urllib.parse import quote_plus, urlparse, unquote
from html import unescape

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9"}
STOP = set("the a an and or of for in on to with near me best top how what is are do does can i you your my our we it this that from at by be will should".split())
KNOWN_AREAS = {
 "denver": ["Aurora","Lakewood","Arvada","Westminster","Thornton","Centennial","Boulder","Littleton","Englewood","Parker","Castle Rock","Broomfield","Brighton","Commerce City","Wheat Ridge","Golden","Highlands Ranch","Lone Tree","Greenwood Village","Cherry Creek"],
 "london": ["Westminster","Camden","Islington","Hackney","Southwark","Lambeth","Wandsworth","Ealing","Haringey","Croydon","Bromley","Greenwich","Tower Hamlets","Newham","Brent","Hammersmith","Kensington","Richmond","Kingston","Hounslow"],
 "manchester": ["Salford","Stockport","Trafford","Oldham","Rochdale","Bury","Bolton","Wigan","Tameside","Altrincham","Didsbury","Chorlton","Withington","Levenshulme","Prestwich","Sale","Urmston","Eccles","Ashton-under-Lyne","Middleton"],
 "sydney": ["Parramatta","North Sydney","Chatswood","Bondi","Manly","Newtown","Surry Hills","Hornsby","Ryde","Blacktown","Liverpool","Cronulla","Randwick","Mosman","Balmain","Leichhardt","Marrickville","Ashfield","Burwood","Strathfield"],
 "auckland": ["Manukau","North Shore","Waitakere","Henderson","Takapuna","Newmarket","Ponsonby","Mount Eden","Grey Lynn","Remuera","Epsom","Onehunga","Otahuhu","Papakura","Albany","Botany","Howick","Pakuranga","Mission Bay","Devonport"],
 "dubai": ["Deira","Bur Dubai","Jumeirah","Al Barsha","Dubai Marina","JLT","Business Bay","Downtown Dubai","Al Qusais","Karama","Satwa","Mirdif","JVC","Arabian Ranches","Palm Jumeirah","Al Nahda","International City","Discovery Gardens","Motor City","Sports City"],
}
DEFAULT_INDS = ["dentists","lawyers","plumbers","electricians","restaurants","real estate agents","roofers","hvac companies","cleaning companies","gyms","salons","auto repair shops","chiropractors","accountants","home builders"]
ENGINE_HOSTS = ("brave.com","ecosia.org","yahoo.com","mojeek.com","bing.com","microsoft.com","msn.com","duckduckgo.com","google.","youtube.com","facebook.com","instagram.com","linkedin.com","wikipedia.org","yelp.com","trustpilot.com","reddit.com","hackerone.com","buttondown.email","medium.com","quora.com","pinterest.com")

def fetch(url, timeout=10):
    try:
        with urlopen(Request(url, headers=UA), timeout=timeout) as r:
            return r.read().decode("utf-8", "ignore")
    except Exception:
        return ""

def autocomplete(q):
    txt = fetch("https://suggestqueries.google.com/complete/search?client=firefox&hl=en&q=" + quote_plus(q), 8)
    try:
        return json.loads(txt)[1]
    except Exception:
        return []

def core_service(kw, loc):
    s = kw.lower()
    if loc:
        s = re.sub(r"\b(in|near|at)\s+" + re.escape(loc.lower()) + r"\b", "", s)
        s = re.sub(r"\b" + re.escape(loc.lower()) + r"\b", "", s)
    return re.sub(r"\s+", " ", s).strip() or kw.lower()

def tokens(s):
    return [w for w in re.sub(r"[^a-z0-9 ]", " ", s.lower()).split() if len(w) > 2 and w not in STOP]

def serp(q):
    engines = [
        "https://search.brave.com/search?q=" + quote_plus(q),
        "https://www.bing.com/search?q=" + quote_plus(q) + "&count=10",
        "https://html.duckduckgo.com/html/?q=" + quote_plus(q),
        "https://www.mojeek.com/search?q=" + quote_plus(q),
    ]
    out = []
    for url in engines:
        html = fetch(url, 10)
        if not html:
            continue
        links = re.findall(r'href="(https?://[^"]+)"[^>]*>(.*?)</a>', html, re.I | re.S)
        for href, title in links:
            href = unescape(href)
            if "uddg=" in href:
                m = re.search(r"uddg=([^&]+)", href)
                if m: href = unquote(m.group(1))
            host = urlparse(href).netloc.lower().replace("www.", "")
            if not host or any(h in host for h in ENGINE_HOSTS):
                continue
            t = unescape(re.sub(r"<[^>]+>", "", title)).strip()
            if len(t) < 8 or t.lower() in ("website", "settings"):
                continue
            if host not in [o["host"] for o in out]:
                out.append({"host": host, "url": href, "title": t[:120]})
            if len(out) >= 10:
                break
        if len(out) >= 5:
            break
    return out

def page_meta(host):
    html = fetch("https://" + host + "/", 8)
    if not html:
        return {}
    title = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.I | re.S)
    clean = lambda m: unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()[:140] if m else ""
    return {"title": clean(title), "h1": clean(h1)}

def cluster(items):
    docs = [tokens(i["kw"]) for i in items]
    df = {}
    for d in docs:
        for t in set(d): df[t] = df.get(t, 0) + 1
    vecs = []
    for d in docs:
        v = {}
        for t in d: v[t] = v.get(t, 0) + math.log(1 + len(items) / df.get(t, 1))
        vecs.append(v)
    def cos(a, b):
        dot = sum(a[t] * b.get(t, 0) for t in a)
        na = math.sqrt(sum(x * x for x in a.values())); nb = math.sqrt(sum(x * x for x in b.values()))
        return dot / (na * nb) if na and nb else 0
    used = [False] * len(items); clusters = []
    order = sorted(range(len(items)), key=lambda i: (-items[i]["score"], len(items[i]["kw"])))
    for i in order:
        if used[i]: continue
        used[i] = True; group = [i]
        for j in order:
            if not used[j] and len(group) < 14 and cos(vecs[i], vecs[j]) >= 0.22:
                used[j] = True; group.append(j)
        clusters.append([items[x] for x in group])
    return clusters

def page_type(kw, loc, areas, inds):
    k = kw.lower()
    if re.search(r"^(how|what|why|is)\b|how much|how long|worth it|checklist|mistakes|case study", k): return "support"
    if loc and any(a.lower() in k for a in areas) and loc.lower() not in k: return "area"
    if any(i.lower().rstrip("s") in k for i in inds): return "industry"
    if re.search(r"cost|pricing|packages|reviews|best|top rated|company|agency|near me", k): return "commercial"
    return "service"

def analyze(data):
    t0 = time.time()
    kw = (data.get("keyword") or "").strip(); loc = (data.get("location") or "").strip()
    site = re.sub(r"^https?://", "", (data.get("site") or "").strip()).split("/")[0].replace("www.", "")
    areas = [a.strip() for a in (data.get("areas") or "").split(",") if a.strip()] or KNOWN_AREAS.get(loc.lower(), [])
    inds = [a.strip() for a in (data.get("industries") or "").split(",") if a.strip()] or DEFAULT_INDS
    core = core_service(kw, loc); L = (" in " + loc) if loc else ""
    items = {}; fetched = 0
    def add(k, src, score):
        k = re.sub(r"\s+", " ", k.lower()).strip()
        if len(k) < 4: return
        if k in items: items[k]["score"] += score
        else: items[k] = {"kw": k, "src": src, "score": score}
    add(kw, "main", 10)
    for m in ["", "best ", "affordable ", "top rated ", "professional "]:
        for t in ["", " near me", " company", " agency", " expert", " consultant", " services", " cost", " pricing", " packages", " reviews", " for small businesses"]:
            add(m + core + L + t, "generated", 1)
    if re.search(r"seo|marketing", core):
        for s in ["google business profile optimization","google maps ranking","local citations building","review management","local keyword research","location pages","near me search optimization","local link building","local seo audit","multi location seo","local schema markup"]:
            add(s + L, "service", 2)
    for i in inds: add(core + " for " + i + L, "industry", 2)
    for a in areas[:20]:
        add(core + " in " + a, "area", 2); add("best " + core + " in " + a, "area", 1)
    for k in ["how much does "+core+" cost","how long does "+core+" take to work","is "+core+" worth it","how to choose a "+core+" company","what does "+core+" include",core+" checklist",core+" mistakes to avoid"]:
        add(k, "support", 2)
    expansions = [kw, core+L, core+" near me", "best "+core+L, core+" cost", core+" for", "how much does "+core+" cost",
                  "how to choose "+core, core+" vs", core+" company", core+" agency", core+" services", core+" packages",
                  core+" reviews", core+" for small", core+" expert"]
    expansions += [core+" for "+i for i in inds[:6]] + [core+" in "+a for a in areas[:6]]
    expansions += [core+" "+c for c in "abcdefgh"]
    with ThreadPoolExecutor(max_workers=10) as ex:
        for sugg in ex.map(autocomplete, expansions):
            for s in sugg:
                fetched += 1; add(s, "Google Autocomplete", 3)
    queries = [kw, "best "+core+L, core+" near me"]
    comp_map = {}
    with ThreadPoolExecutor(max_workers=3) as ex:
        for qi, results in enumerate(ex.map(serp, queries)):
            for pos, r in enumerate(results):
                if site and r["host"] == site: continue
                c = comp_map.setdefault(r["host"], {"host": r["host"], "url": r["url"], "count": 0, "best": 99, "titles": []})
                c["count"] += 1; c["best"] = min(c["best"], pos + 1)
                if r["title"] not in c["titles"]: c["titles"].append(r["title"])
    comps = sorted(comp_map.values(), key=lambda c: (-c["count"], c["best"]))[:10]
    with ThreadPoolExecutor(max_workers=5) as ex:
        for c, meta in zip(comps[:5], ex.map(page_meta, [c["host"] for c in comps[:5]])):
            c.update(meta)
    planner = {}
    for line in (data.get("planner") or "").splitlines():
        parts = [p.strip().strip('"') for p in re.split(r"[,\t]", line)]
        if len(parts) >= 2 and "keyword" not in parts[0].lower():
            planner[parts[0].lower()] = {"volume": parts[1], "competition": parts[2] if len(parts) > 2 else ""}
    item_list = list(items.values())
    clusters = cluster(item_list)
    pages = [{"page": kw.title(), "kw": kw.lower(), "type": "pillar",
              "support": [i["kw"] for i in sorted(item_list, key=lambda x: -x["score"])[:6]],
              "intent": "Transactional", "priority": 100, "why": "Main money page. Baki sab pages is ko support karen gay."}]
    seen = {kw.lower()}
    why_map = {"service": "Service page: is service ko alag page par target karo.",
               "commercial": "Commercial page: kharidne wale log ye search karte hain, priority zyada.",
               "industry": "Industry page: is niche ke clients ke liye alag page, un ki problems ke sath.",
               "area": "Area page: is area ke logon ke liye alag page, local proof ke sath.",
               "support": "Supporting content: sawal ka jawab do, money page ko link do."}
    for c in clusters:
        head = sorted(c, key=lambda x: (-x["score"], len(x["kw"])))[0]
        if head["kw"] in seen: continue
        seen.add(head["kw"])
        typ = page_type(head["kw"], loc, areas, inds)
        score = min(98, 40 + head["score"] * 2 + min(20, len(c) * 2) + {"commercial":14,"service":10,"industry":8,"area":7,"support":3}[typ])
        p = {"page": head["kw"].title(), "kw": head["kw"], "type": typ,
             "support": [i["kw"] for i in sorted(c, key=lambda x: -x["score"])[1:7]],
             "intent": "Informational" if typ == "support" else "Transactional" if typ == "commercial" else "Commercial",
             "priority": score, "why": why_map[typ]}
        if head["kw"] in planner: p.update(planner[head["kw"]])
        pages.append(p)
    pages.sort(key=lambda p: -p["priority"])
    pages = pages[:60]
    area_plans = []
    for a in areas[:20]:
        area_plans.append({"area": a, "pages": [
            {"page": (core+" in "+a).title(), "type": "area pillar", "kw": core+" in "+a.lower()},
            {"page": ("best "+core+" in "+a).title(), "type": "commercial", "kw": "best "+core+" in "+a.lower()},
            {"page": (core+" cost in "+a).title(), "type": "commercial", "kw": core+" cost in "+a.lower()},
            {"page": (core+" near "+a).title(), "type": "area", "kw": core+" near "+a.lower()},
        ] + [{"page": (core+" for "+i+" in "+a).title(), "type": "industry", "kw": core+" for "+i+" in "+a.lower()} for i in inds[:3]] +
        [{"page": ("how to choose "+core+" in "+a).title(), "type": "support", "kw": "how to choose "+core+" in "+a.lower()}]})
    return {"keyword": kw, "location": loc, "seconds": round(time.time() - t0, 1), "fetched": fetched,
            "keywords": len(item_list), "clusters": len(clusters), "pages": pages, "competitors": comps,
            "areaPlans": area_plans, "areas": areas,
            "clusterList": [{"head": sorted(c, key=lambda x: -x["score"])[0]["kw"],
                             "keywords": [i["kw"] for i in sorted(c, key=lambda x: -x["score"])[:14]],
                             "sources": sorted(set(i["src"] for i in c))} for c in clusters[:30]]}

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
            if not (data.get("keyword") or "").strip():
                raise ValueError("Pehle main keyword likho.")
            result = analyze(data); code = 200
        except Exception as e:
            result = {"error": str(e)}; code = 400
        body = json.dumps(result).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers(); self.wfile.write(body)
