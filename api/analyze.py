import json, re, math, time, base64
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
 "austin": ["Round Rock","Cedar Park","Pflugerville","Georgetown","Leander","San Marcos","Kyle","Buda","Lakeway","West Lake Hills","Dripping Springs","Hutto","Taylor","Manor","Del Valle","Liberty Hill","Sunset Valley","Rollingwood","Bee Cave","Lago Vista"],
 "spokane": ["Spokane Valley","Liberty Lake","Cheney","Airway Heights","Medical Lake","Millwood","Mead","Colbert","Nine Mile Falls","Deer Park","Post Falls","Coeur d'Alene","Hayden","Rathdrum","Greenacres","Veradale","Otis Orchards","Fairchild","Latah","Spangle"],
 "houston": ["Katy","Sugar Land","The Woodlands","Pearland","Pasadena","Conroe","Spring","Cypress","Humble","League City","Missouri City","Stafford","Bellaire","Memorial","River Oaks","Montrose","Heights","Clear Lake","Kingwood","Tomball"],
 "dallas": ["Plano","Irving","Garland","Frisco","McKinney","Arlington","Richardson","Allen","Carrollton","Denton","Mesquite","Grand Prairie","Lewisville","Flower Mound","Addison","Highland Park","University Park","Coppell","Rockwall","Wylie"],
 "phoenix": ["Scottsdale","Tempe","Mesa","Chandler","Gilbert","Glendale","Peoria","Surprise","Goodyear","Avondale","Buckeye","Queen Creek","Paradise Valley","Fountain Hills","Cave Creek","Anthem","Litchfield Park","Tolleson","El Mirage","Sun City"],
 "chicago": ["Evanston","Oak Park","Skokie","Naperville","Aurora","Joliet","Schaumburg","Cicero","Arlington Heights","Bolingbrook","Palatine","Skokie","Des Plaines","Orland Park","Tinley Park","Oak Lawn","Berwyn","Mount Prospect","Wheaton","Downers Grove"],
 "miami": ["Hialeah","Coral Gables","Miami Beach","Doral","Kendall","Homestead","Aventura","North Miami","Miami Gardens","Sweetwater","Cutler Bay","Palmetto Bay","Pinecrest","Key Biscayne","South Miami","West Miami","Miami Lakes","Opa-locka","Florida City","Sunny Isles Beach"],
 "seattle": ["Bellevue","Redmond","Kirkland","Renton","Kent","Federal Way","Auburn","Everett","Tacoma","Shoreline","Bothell","Issaquah","Sammamish","Burien","SeaTac","Tukwila","Mercer Island","Lakewood","Lynnwood","Edmonds"],
 "toronto": ["Mississauga","Brampton","Markham","Vaughan","Richmond Hill","Oakville","Burlington","Milton","Pickering","Ajax","Whitby","Oshawa","Scarborough","North York","Etobicoke","East York","York","Don Mills","Leaside","The Beaches"],
 "vancouver": ["Burnaby","Richmond","Surrey","Coquitlam","Langley","Delta","North Vancouver","West Vancouver","New Westminster","Port Coquitlam","Port Moody","Maple Ridge","White Rock","Tsawwassen","Kitsilano","Mount Pleasant","Commercial Drive","Yaletown","Gastown","Kerrisdale"],
 "birmingham": ["Solihull","Sutton Coldfield","Wolverhampton","Dudley","Walsall","West Bromwich","Coventry","Redditch","Bromsgrove","Halesowen","Stourbridge","Kings Heath","Moseley","Edgbaston","Harborne","Erdington","Acocks Green","Yardley","Handsworth","Bournville"],
 "leeds": ["Bradford","Wakefield","Huddersfield","Halifax","Harrogate","York","Dewsbury","Batley","Pudsey","Horsforth","Wetherby","Otley","Ilkley","Morley","Rothwell","Garforth","Chapel Allerton","Headingley","Roundhay","Beeston"],
 "glasgow": ["Paisley","East Kilbride","Hamilton","Motherwell","Clydebank","Bearsden","Milngavie","Newton Mearns","Giffnock","Clarkston","Bishopbriggs","Kirkintilloch","Cumbernauld","Coatbridge","Airdrie","Rutherglen","Cambuslang","Shawlands","Partick","Hyndland"],
 "brisbane": ["Ipswich","Logan","Redland","Moreton Bay","Caboolture","Redcliffe","Springfield","Southport","Fortitude Valley","New Farm","Paddington","Toowong","Indooroopilly","Chermside","Carindale","Sunnybank","Mount Gravatt","Wynnum","Sandgate","Ashgrove"],
 "perth": ["Fremantle","Joondalup","Mandurah","Rockingham","Midland","Armadale","Cannington","Scarborough","Subiaco","Victoria Park","Morley","Balcatta","Osborne Park","Innaloo","Cockburn","Kwinana","Belmont","Bayswater","Wanneroo","Stirling"],
 "lahore": ["DHA","Gulberg","Johar Town","Model Town","Cantt","Bahria Town","Wapda Town","Valencia Town","Askari","Faisal Town","Allama Iqbal Town","Sabzazar","Samanabad","Ichhra","Shadbagh","Baghbanpura","Mughalpura","Garhi Shahu","Lakshmi Chowk","Anarkali"],
 "karachi": ["Clifton","DHA","Gulshan-e-Iqbal","North Nazimabad","PECHS","Bahadurabad","Federal B Area","Malir","Korangi","Landhi","Saddar","Lyari","Orangi Town","Baldia Town","Gulistan-e-Johar","Scheme 33","Bahria Town Karachi","Buffer Zone","Nazimabad","Shah Faisal Colony"],
 "islamabad": ["F-6","F-7","F-8","F-10","F-11","G-6","G-7","G-9","G-10","G-11","G-13","I-8","I-9","I-10","E-11","D-12","Bani Gala","Bahria Town","DHA Islamabad","PWD"],
}
DEFAULT_INDS = ["dentists","lawyers","plumbers","electricians","restaurants","real estate agents","roofers","hvac companies","cleaning companies","gyms","salons","auto repair shops","chiropractors","accountants","home builders"]
ENGINE_HOSTS = ("brave.com","ecosia.org","yahoo.com","mojeek.com","bing.com","microsoft.com","msn.com","duckduckgo.com","google.","youtube.com","facebook.com","instagram.com","linkedin.com","wikipedia.org","yelp.com","trustpilot.com","reddit.com","hackerone.com","buttondown.email","medium.com","quora.com","pinterest.com","angi.com","yellowpages.com","bbb.org","thumbtack.com","homeadvisor.com","checkatrade.com","mybuilder.com","bark.com","houzz.com","tripadvisor.com","amazon.","ebay.","walmart.com","bestbuy.com","merriam-webster.com","dictionary.com","indeed.com","glassdoor.com","crunchbase.com","yelp.","foursquare.com","mapquest.com","superpages.com","manta.com","chamberofcommerce.com","dictionary.","cambridge.org","rottentomatoes.com","clutch.co","g2.com","goodfirms.co","expertise.com","newsbreak.com","fox5","cnn.com","bbc.","forbes.com","wikipedia.","wikihow.com","homeguide.com","designrush.com","newsletter","sortlist.com","themanifest.com","upcity.com","seoreseller","semrush.com","ahrefs.com","moz.com","searchengineland.com","searchenginejournal.com",".gov","usnews.com","wikipedia","visit","tourism","chamber","britannica.com","austintexas.org")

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
    out = []
    def push(href, title):
        host = urlparse(href).netloc.lower().replace("www.", "")
        t = unescape(re.sub(r"<[^>]+>", " ", title or "")).strip()
        t = re.sub(r"\s+", " ", t)
        if not host or any(h in host for h in ENGINE_HOSTS):
            return
        if host not in [o["host"] for o in out]:
            out.append({"host": host, "url": href, "title": (t or host)[:120]})
    engines = [
        "https://www.bing.com/search?q=" + quote_plus(q) + "&count=20",
        "https://lite.duckduckgo.com/lite/?q=" + quote_plus(q),
        "https://search.brave.com/search?q=" + quote_plus(q),
        "https://html.duckduckgo.com/html/?q=" + quote_plus(q),
        "https://www.mojeek.com/search?q=" + quote_plus(q),
    ]
    for url in engines:
        if len(out) >= 10:
            break
        html = fetch(url, 10)
        if not html:
            continue
        links = re.findall(r'href="(https?://[^"]+)"[^>]*>(.*?)</a>', html, re.I | re.S)
        for href, title in links:
            href = unescape(href)
            if "uddg=" in href:
                m = re.search(r"uddg=([^&]+)", href)
                if m: href = unquote(m.group(1))
            if "bing.com/ck/a" in href:
                m = re.search(r"[?&]u=a1([^&]+)", href)
                if m:
                    try: href = base64.urlsafe_b64decode(m.group(1) + "==").decode("utf-8", "ignore")
                    except Exception: continue
            t = unescape(re.sub(r"<[^>]+>", "", title)).strip()
            if len(t) < 8 or t.lower() in ("website", "settings"):
                continue
            push(href, t)
            if len(out) >= 10:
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

def discover_areas(loc, core):
    # Any city, any niche: ask Google Autocomplete "{core} in a", "{core} in b"...
    # and read the place names people actually search with this service.
    seeds = [core + " in " + c for c in "abcdefghijklmnopqrstuvwxyz"]
    seeds += [core + " near " + loc, "best " + core + " in " + loc + " "]
    found = []
    bad = {"me","near","tx","texas","uk","usa","us","ca","ny","fl","area","areas","city","town","county","state","cost","price","reviews","company","services","service","best","cheap","affordable","emergency","open","now","today"}
    with ThreadPoolExecutor(max_workers=10) as ex:
        for sugg in ex.map(autocomplete, seeds):
            for s in sugg:
                m = re.search(r"\bin\s+([a-z][a-z ]{2,30})$", s.lower().strip())
                if not m: continue
                name = m.group(1).strip()
                words = name.split()
                if words and words[-1] in bad: words = words[:-1]
                if not (1 <= len(words) <= 3): continue
                if any(w in bad or w in core.split() for w in words): continue
                title = " ".join(words).title()
                if title.lower() != loc.lower() and title not in found:
                    found.append(title)
    # Keep only places actually near the target city (geocode distance check).
    def geo(name):
        try:
            d = json.loads(fetch("https://nominatim.openstreetmap.org/search?format=json&limit=1&q=" + quote_plus(name), 8) or "[]")
            return (float(d[0]["lat"]), float(d[0]["lon"])) if d else None
        except Exception:
            return None
    base = geo(loc)
    if not base:
        return []
    near = []
    with ThreadPoolExecutor(max_workers=5) as ex:
        for name, g in zip(found[:40], ex.map(geo, found[:40])):
            if g and ((g[0]-base[0])**2 + (g[1]-base[1])**2) ** 0.5 < 0.7:
                near.append(name)
            if len(near) >= 20: break
    return near

def analyze(data):
    t0 = time.time()
    kw = (data.get("keyword") or "").strip(); loc = (data.get("location") or "").strip()
    site = re.sub(r"^https?://", "", (data.get("site") or "").strip()).split("/")[0].replace("www.", "")
    core = core_service(kw, loc); L = (" in " + loc) if loc else ""
    areas = [a.strip() for a in (data.get("areas") or "").split(",") if a.strip()] or KNOWN_AREAS.get(loc.lower(), [])
    if loc and not areas:
        areas = discover_areas(loc, core)
    marketing = bool(re.search(r"seo|marketing|agency|advertis|web design|branding", core))
    inds = [a.strip() for a in (data.get("industries") or "").split(",") if a.strip()] or (DEFAULT_INDS if marketing else [])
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
    core_toks = set(tokens(core)) or set(tokens(kw))
    junk_geo = {"india","chandigarh","pakistan","lahore","karachi","delhi","mumbai","bangalore","hyderabad","chennai","pune","ahmedabad","jaipur","kolkata","noida","gurgaon","philippines","bangladesh","nepal","sri","lanka"}
    if loc:
        junk_geo -= set(loc.lower().split())
    with ThreadPoolExecutor(max_workers=10) as ex:
        for sugg in ex.map(autocomplete, expansions):
            for s in sugg:
                fetched += 1
                st = set(tokens(s))
                # Keep only suggestions about this service, and drop other
                # countries/cities that autocomplete mixes in.
                if core_toks and not (st & core_toks):
                    continue
                if st & junk_geo:
                    continue
                add(s, "Google Autocomplete", 3)
    queries = [core+L, "best "+core+L, core+" company"+L, core+" services"+L, (loc+" "+core) if loc else core+" near me", core+" near "+loc if loc else core+" near me"]
    comp_map = {}
    with ThreadPoolExecutor(max_workers=3) as ex:
        for qi, results in enumerate(ex.map(serp, queries)):
            for pos, r in enumerate(results):
                if site and r["host"] == site: continue
                c = comp_map.setdefault(r["host"], {"host": r["host"], "url": r["url"], "count": 0, "best": 99, "titles": []})
                c["count"] += 1; c["best"] = min(c["best"], pos + 1)
                if r["title"] not in c["titles"]: c["titles"].append(r["title"])
    comps_all = sorted(comp_map.values(), key=lambda c: (-c["count"], c["best"]))
    if loc:
        place_toks = [loc.lower()] + [a.lower() for a in areas[:20]]
        def relevant(c):
            blob = (c["host"] + " " + c["url"] + " " + " ".join(c["titles"])).lower()
            return any(t in blob for t in place_toks) and any(t in blob for t in core_toks)
        comps = [c for c in comps_all if relevant(c)][:10]
    else:
        comps = comps_all[:10]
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
