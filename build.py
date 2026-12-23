#!/usr/bin/env python3
"""Static site builder. Usage: python build.py [data.csv]  (standard library only)"""
import csv, html, json, os, re, shutil, sys, datetime
from collections import defaultdict
from pathlib import Path

BASE = os.environ.get("BASE_URL", "https://global-machinery-equipment-hub.onrender.com").rstrip("/")
SRC = sys.argv[1] if len(sys.argv) > 1 else "data.csv"
OUT = Path("dist"); PER_LIST = 150; LIMIT = 24 * 1024
BRAND = "Global Industrial Machinery, CNC & Commercial Equipment Cost Hub"

# field: accepted CSV headers (first match wins). Add your own header names here.
ALIASES = {
 "name": "machine_name machine equipment_name name product_name",
 "category": "category industrial_category",
 "city": "city location_city", "country": "country location_country",
 "location": "location",
 "slug": "slug url_slug",
 "price": "price_usd machine_price_usd base_price_usd machine_price price",
 "low": "price_low_usd min_price_usd price_min low_price",
 "high": "price_high_usd max_price_usd price_max high_price",
 "install": "installation_cost_usd install_cost_usd installation_cost",
 "power": "power_kw power_load_kw power_load power_requirement",
 "space": "floor_space_sqm floor_space_sqft floor_space space_required",
 "output": "monthly_output monthly_output_potential output_capacity",
 "profit": "monthly_net_profit_usd monthly_profit_usd net_monthly_profit_usd monthly_profit",
 "revenue": "monthly_revenue_usd monthly_revenue",
 "opex": "monthly_operating_cost_usd monthly_opex_usd operating_cost",
 "payback": "payback_months roi_months break_even_months roi_payback_months",
 "hours": "operating_hours_per_day daily_hours",
 "certs": "certifications certification",
 "steps": "procurement_checklist",
 "updated": "last_verified last_updated price_date",
}
REQUIRED = ["name", "category", "price"]

def num(v):
    m = re.search(r"-?\d+(\.\d+)?", str(v or "").replace(",", ""))
    return float(m.group()) if m else 0.0
def slugify(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:120] or "item"
def e(s): return html.escape(str(s), quote=True)
def money(v): return f"${v:,.0f}"

def load():
    if not os.path.exists(SRC): sys.exit(f"ERROR: {SRC} not found. Put it next to build.py.")
    with open(SRC, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f)
        heads = {h.strip().lower().replace(" ", "_"): h for h in rd.fieldnames or []}
        cmap = {k: next((heads[a] for a in v.split() if a in heads), None) for k, v in ALIASES.items()}
        missing = [k for k in REQUIRED if not cmap[k]]
        if missing: sys.exit(f"ERROR: no column for {missing}.\nYour headers: {rd.fieldnames}\nEdit ALIASES.")
        unused = [k for k, v in cmap.items() if not v]
        if unused: print("Note: no column found for:", ", ".join(unused))
        rows, seen, skipped = [], set(), 0
        for raw in rd:
            r = {k: (raw.get(c) or "").strip() if c else "" for k, c in cmap.items()}
            price = num(r["price"])
            if not r["name"] or not r["category"] or price <= 0: skipped += 1; continue
            r["loc"] = r["location"] or ", ".join(x for x in (r["city"], r["country"]) if x) or "Global"
            s = base = slugify(r["slug"] or f"{r['name']}-{r['loc']}"); i = 2
            while s in seen or s == "index" or s.startswith(("hub-", "all-guides", "sitemap")):
                s = f"{base}-{i}"; i += 1
            seen.add(s); r["slug"] = s
            r["p"] = price; r["inst"] = num(r["install"]); r["capex"] = price + r["inst"]
            r["m"] = num(r["profit"]) or (num(r["revenue"]) - num(r["opex"]) if num(r["revenue"]) else 0)
            if not r["m"] and num(r["payback"]): r["m"] = r["capex"] / num(r["payback"])
            r["be"] = r["capex"] / r["m"] if r["m"] > 0 else 0
            r["h"] = min(24, max(4, num(r["hours"]) or 8))
            rows.append(r)
    if skipped: print(f"Skipped {skipped} rows (missing name/category/price)")
    if not rows: sys.exit("ERROR: no usable rows.")
    return rows

CSS = """:root{--bg:#f4f6f8;--card:#fff;--ink:#101820;--mut:#52606d;--line:#d5dce3;--a:#ea580c}
[data-theme=dark]{--bg:#0d141b;--card:#152029;--ink:#eef3f7;--mut:#9fb0bf;--line:#2a3945}
*{box-sizing:border-box}body{margin:0;font:16px/1.55 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:var(--ink);background:radial-gradient(60rem 24rem at 50% -8rem,color-mix(in srgb,var(--a) 18%,transparent),transparent),var(--bg)}
a{color:inherit}h1,h2,h3{letter-spacing:-.025em;line-height:1.18}h1{font-size:clamp(1.7rem,5vw,2.8rem)}
nav{position:sticky;top:0;z-index:2;display:flex;gap:12px;flex-wrap:wrap;padding:12px 16px;background:color-mix(in srgb,var(--card) 70%,transparent);backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}
nav b{margin-right:auto}main,footer{max-width:1080px;margin:auto;padding:16px}
.bento{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(240px,1fr))}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px;margin:12px 0;min-width:0}.bento .card{margin:0}
a.card{text-decoration:none;transition:border-color .2s}a.card:hover{border-color:var(--a)}
.pill{display:inline-block;border:1px solid var(--line);border-radius:99px;padding:3px 11px;margin:3px;font-size:.85rem}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%}th,td{border:1px solid var(--line);padding:9px;text-align:left}
button,input,select,textarea,.btn{font:inherit;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:9px;padding:8px 12px}
input[type=search],textarea{width:100%}input[type=range]{width:100%;accent-color:var(--a)}
.btn{display:inline-block;margin:4px;border-color:var(--a);text-decoration:none}
.bar{height:14px;background:var(--line);border-radius:9px;overflow:hidden;margin:4px 0 12px}.bar i{display:block;height:100%;width:0;background:var(--a);transition:width .8s}.bar.cap i{background:var(--mut)}
dialog{color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:14px;width:min(560px,94vw)}dialog label{display:block;margin:8px 0}dialog input{width:100%}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
@media print{nav,footer,.noprint,dialog{display:none!important}body{background:#fff;color:#000}.card{break-inside:avoid;background:#fff}}"""

CONFIG = {"brandName": BRAND, "tagline": "Compare machinery price, installation and payback before you buy",
 "customDomain": BASE, "primaryAffiliateUrl": "https://alibaba.com",
 "secondaryAffiliateUrl": "https://indiamart.com", "tertiaryAffiliateUrl": "https://wise.com",
 "conciergeUrl": "https://wa.me/?text=I%20need%20a%20machinery%20quote", "adSenseHtml": "",
 "promoCode": "FACTORY2026", "accentColor": "#ea580c", "defaultTheme": "light",
 "rates": {"USD": 1, "INR": 84.5, "EUR": 0.92, "GBP": 0.79, "AED": 3.67, "CNY": 7.25}}

JS = r"""(()=>{const $=s=>document.querySelector(s),all=s=>document.querySelectorAll(s);
const store={get(k){try{return localStorage.getItem(k)}catch(e){return null}},set(k,v){try{localStorage.setItem(k,v)}catch(e){}},del(k){try{localStorage.removeItem(k)}catch(e){}}};
let C=Object.assign({},window.CONFIG);try{Object.assign(C,JSON.parse(store.get('cfg')||'{}'))}catch(e){}
const R=document.documentElement;
function apply(){R.style.setProperty('--a',C.accentColor);R.dataset.theme=store.get('theme')||C.defaultTheme;
all('[data-c]').forEach(n=>n.textContent=C[n.dataset.c]);
all('[data-href]').forEach(n=>n.href=C[n.dataset.href]);
/* adSenseHtml is owner-supplied markup */
all('.ad').forEach(n=>{n.innerHTML=C.adSenseHtml||'';n.querySelectorAll('script').forEach(o=>{const s=document.createElement('script');[...o.attributes].forEach(a=>s.setAttribute(a.name,a.value));s.text=o.text;o.replaceWith(s)})})}
apply();
$('#theme').onclick=()=>{store.set('theme',R.dataset.theme==='dark'?'light':'dark');apply()};
all('.today').forEach(n=>n.textContent=new Date().toLocaleDateString(undefined,{dateStyle:'long'}));
function studio(){let d=$('#studio');if(!d){d=document.createElement('dialog');d.id='studio';document.body.append(d)}
d.innerHTML='<h2>Owner Studio</h2><p>Preview changes on this device. To publish, download config.js and replace dist/config.js.</p>';
const f={};for(const k in window.CONFIG){const l=document.createElement('label'),i=document.createElement(k==='adSenseHtml'||k==='rates'?'textarea':'input');i.value=k==='rates'?JSON.stringify(C[k]):C[k];l.append(k,i);d.append(l);f[k]=i}
const read=()=>{const o={};for(const k in f)o[k]=f[k].value;try{o.rates=JSON.parse(o.rates)}catch(e){alert('Rates must be valid JSON');return null}return o};
const btn=(t,fn)=>{const b=document.createElement('button');b.textContent=t;b.onclick=fn;d.append(b)};
btn('Apply Live Preview',()=>{const o=read();if(o){C=o;store.set('cfg',JSON.stringify(o));apply();calc()}});
btn('Download Ready config.js',()=>{const o=read();if(!o)return;const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['window.CONFIG='+JSON.stringify(o,null,2)+';'],{type:'text/javascript'}));a.download='config.js';a.click()});
btn('Reset',()=>{store.del('cfg');location.reload()});btn('Close',()=>d.close());d.showModal()}
$('#owner').onclick=studio;
const box=$('#calc');
function calc(){if(!box)return;const D=box.dataset,cur=$('#cur').value,rate=C.rates[cur]||1,h=+$('#hrs').value;
const cap=+D.capex,m=+D.monthly*h/+D.hours,net=m*36-cap,fmt=v=>new Intl.NumberFormat(undefined,{style:'currency',currency:cur,maximumFractionDigits:0}).format(v*rate);
$('#hv').textContent=h;$('#oc').textContent=fmt(cap);$('#om').textContent=fmt(m);$('#ob').textContent=m>0?(cap/m).toFixed(1)+' months':'No break-even';$('#on').textContent=fmt(net);
const top=Math.max(cap,net,1);$('#bc').style.width=cap/top*100+'%';$('#bp').style.width=Math.max(0,net)/top*100+'%'}
if(box){$('#cur').onchange=calc;$('#hrs').oninput=calc;calc()}
const q=$('#q');if(q){let idx;q.oninput=async()=>{const out=$('#hits');try{idx=idx||await(await fetch('search-index.json')).json()}catch(e){out.textContent='Search needs the site served over http.';return}
const w=q.value.toLowerCase().split(/\s+/).filter(Boolean);out.textContent='';if(!w.length)return;
idx.filter(x=>w.every(t=>x[0].toLowerCase().includes(t))).slice(0,10).forEach(x=>{const a=document.createElement('a');a.className='pill';a.href=x[1]+'.html';a.textContent=x[0];out.append(a)})}}
if(new URLSearchParams(location.search).get('admin')==='1')studio()})();"""

def page(path, title, desc, body, schema):
    url = f"{BASE}/" + ("" if path == "index.html" else path)
    ld = json.dumps({"@context": "https://schema.org", "@graph": schema}, ensure_ascii=False).replace("<", "\\u003c")
    doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc[:158])}"><link rel="canonical" href="{url}"><link rel="stylesheet" href="styles.css">
<script type="application/ld+json">{ld}</script></head><body>
<nav><b data-c="brandName">{e(BRAND)}</b><a href="index.html">Home</a><a href="all-guides.html">All guides</a><button id="theme">Light / Dark</button><button id="owner">⚙ Owner Studio</button></nav>
<main>{body}<div class="ad noprint"></div></main>
<footer><p>Figures are indicative estimates, not quotes. Confirm price, specifications and certification with the supplier. Sourcing links may earn us a commission.</p></footer>
<script src="config.js"></script><script src="app.js"></script></body></html>"""
    (OUT / path).write_text(doc, encoding="utf-8")
    size = len(doc.encode())
    if size >= LIMIT: print(f"WARNING: {path} is {size} bytes (limit {LIMIT})")

def crumbs(*items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": f"{BASE}/{u}"} for i, (n, u) in enumerate(items, 1)]}

def link(r): return f'<a class="card" href="{r["slug"]}.html"><b>{e(r["name"])}</b><br>{e(r["loc"])}<br>{money(r["p"])}</a>'

def progress(capex, monthly):
    net = monthly * 36 - capex; top = max(capex, net, 1)
    return (f'<p>Total capex</p><div class="bar cap"><i id="bc" style="width:{capex/top*100:.0f}%"></i></div>'
            f'<p>3-year net profit after capex</p><div class="bar"><i id="bp" style="width:{max(0,net)/top*100:.0f}%"></i></div>')

def detail(r, related, hub):
    n, loc = r["name"], r["loc"]; path = r["slug"] + ".html"
    be = f'{r["be"]:.1f} months' if r["be"] else "not available"
    title = f"{n} Price, Specs & ROI in {loc} (2026 Buyer Guide)"
    answer = (f"A {n} in {loc} costs about {money(r['p'])}. With installation of {money(r['inst']) if r['install'] else 'an unquoted amount'}, "
              f"known capex is {money(r['capex'])}. Estimated payback is {be}.")
    steps = [s.strip(" -•") for s in re.split(r"[|;\n]+|(?:^|\s)\d+[.)]\s", r["steps"]) if s.strip(" -•")][:10]
    cells = [("Machine price", money(r["p"])), ("Installation cost", money(r["inst"]) if r["install"] else "Ask supplier"),
             ("Power load", r["power"] or "Ask supplier"), ("Floor space", r["space"] or "Ask supplier"),
             ("Monthly output potential", r["output"] or "Ask supplier"), ("ROI payback", be)]
    faqs = [(f"How much does a {n} cost in {loc}?", answer),
            (f"How long does a {n} take to break even in {loc}?", f"The estimate is {be} at {r['h']:g} operating hours a day. Actual results depend on demand, margins and downtime."),
            (f"What power and space does a {n} need?", f"Power: {r['power'] or 'confirm with supplier'}. Floor space: {r['space'] or 'confirm with supplier'}."),
            (f"Which certifications should I check before buying a {n}?", f"{'Listed: ' + r['certs'] + '. ' if r['certs'] else ''}Ask the supplier for certificates for the exact model and verify them with the issuer.")]
    body = f"""<p><a href="index.html">Home</a> / <a href="{hub}">{e(r['category'])}</a></p><h1>{e(title)}</h1>
<section class="card" aria-label="Direct Answer"><h2>Quick answer</h2><p>{e(answer)}</p></section>
<p>Page viewed <span class="today">today</span>. Price data dated: {e(r['updated'] or 'not stated')}.</p>
<p><span class="pill">{e(r['category'])}</span>{''.join(f'<span class="pill">{e(c.strip())}</span>' for c in re.split('[,|;/]', r['certs']) if c.strip())}</p>
<section class="card"><h2>How much does {e(n)} cost to buy and install in {e(loc)}?</h2><div class="scroll"><table><thead><tr><th>Measure</th><th>{e(n)}</th></tr></thead><tbody>{''.join(f'<tr><th>{a}</th><td>{e(b)}</td></tr>' for a,b in cells)}</tbody></table></div></section>
<section class="card" id="calc" data-capex="{r['capex']}" data-monthly="{r['m']}" data-hours="{r['h']}"><h2>Monthly profit and break-even ROI calculator</h2>
<label>Currency <select id="cur"><option>USD<option>INR<option>EUR<option>GBP<option>AED<option>CNY</select></label>
<label><p>Daily operating hours: <b id="hv">{r['h']:g}</b></p><input id="hrs" type="range" min="4" max="24" step="0.5" value="{r['h']}"></label>
<div class="bento"><p>Total capex<br><b id="oc">{money(r['capex'])}</b></p><p>Monthly net cashflow<br><b id="om">{money(r['m'])}</b></p><p>Break-even<br><b id="ob">{be}</b></p><p>3-year net profit<br><b id="on">{money(r['m']*36-r['capex'])}</b></p></div>
{progress(r['capex'], r['m'])}<p>Assumes cashflow scales evenly with hours. Excludes tax, financing and ramp-up.</p><button class="noprint" onclick="print()">Print quote and spec sheet / save PDF</button></section>
<section class="card"><h2>Factory power, space and commissioning checklist</h2><ol>{''.join(f'<li>{e(s)}</li>' for s in steps) or '<li>Confirm power supply, foundation, floor space and commissioning terms with the supplier.</li>'}</ol></section>
<section class="card"><h2>Buyer questions</h2>{''.join(f'<h3>{e(q)}</h3><p>{e(a)}</p>' for q,a in faqs)}</section>
<p class="noprint"><a class="btn" data-href="primaryAffiliateUrl" rel="sponsored noopener">Search Alibaba</a><a class="btn" data-href="secondaryAffiliateUrl" rel="sponsored noopener">Search IndiaMART</a><a class="btn" data-href="tertiaryAffiliateUrl" rel="sponsored noopener">Send payment with Wise</a><a class="btn" data-href="conciergeUrl" rel="noopener">Request sourcing quote</a> Code: <b data-c="promoCode">FACTORY2026</b></p>
<section class="noprint"><h2>Related guides</h2><div class="bento">{''.join(map(link, related))}</div></section>"""
    low, high = num(r["low"]) or r["p"], num(r["high"]) or r["p"]
    product = {"@type": "Product", "name": n, "category": r["category"], "description": answer,
        "offers": {"@type": "AggregateOffer", "priceCurrency": "USD", "lowPrice": low, "highPrice": high}}
    if r["certs"]: product["hasCertification"] = [{"@type": "Certification", "name": c.strip()} for c in re.split("[,|;/]", r["certs"]) if c.strip()]
    schema = [product,
        {"@type": "WebPage", "name": title, "url": f"{BASE}/{path}", "speakable": {"@type": "SpeakableSpecification", "cssSelector": ["h1", "[aria-label='Direct Answer']"]}},
        crumbs(("Home", ""), (r["category"], hub), (n, path)),
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}]
    if steps: schema.append({"@type": "HowTo", "name": f"How to procure a {n}", "step": [{"@type": "HowToStep", "text": s} for s in steps]})
    page(path, title, answer, body, schema)

def listing(stem, heading, items):
    chunks = [items[i:i+PER_LIST] for i in range(0, len(items), PER_LIST)]
    name = lambda i: f"{stem}.html" if i == 0 else f"{stem}-{i+1}.html"
    for i, c in enumerate(chunks):
        pager = "".join(f'<a class="pill" href="{name(j)}">{j+1}</a>' for j in sorted({0, max(0,i-1), min(len(chunks)-1,i+1), len(chunks)-1}))
        h = heading + (f", page {i+1}" if i else "")
        body = f'<h1>{e(h)}</h1><p>{pager}</p><ul class="card">' + "".join(f'<li><a href="{r["slug"]}.html">{e(r["name"])}, {e(r["loc"])}</a></li>' for r in c) + f"</ul><p>{pager}</p>"
        page(name(i), h, f"{heading}: prices and payback estimates.", body, [crumbs(("Home", ""), (h, name(i)))])
    return [name(i) for i in range(len(chunks))]

def main():
    rows = load()
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    cats, by_name, by_loc = defaultdict(list), defaultdict(list), defaultdict(list)
    for r in rows:
        cats[r["category"]].append(r)
        for group, key in ((by_name, r["name"]), (by_loc, r["loc"])):
            r.setdefault("pos", []).append(len(group[key])); group[key].append(r)
    (OUT/"styles.css").write_text(CSS, encoding="utf-8")
    (OUT/"app.js").write_text(JS, encoding="utf-8")
    (OUT/"config.js").write_text("window.CONFIG=" + json.dumps(CONFIG, indent=2) + ";", encoding="utf-8")
    urls, hubs, used = [""], {}, set()
    for cat, items in sorted(cats.items()):
        stem = base = "hub-" + slugify(cat); i = 2
        while stem in used or re.search(r"-\d+$", stem): stem = f"{base}-x{'x'*i}"; i += 1
        used.add(stem); pages = listing(stem, f"{cat} machinery costs", items)
        hubs[cat] = pages[0]; urls += pages
    urls += listing("all-guides", "All machinery guides", rows)
    for i, r in enumerate(rows):
        related, got = [], {r["slug"]}
        for group, key, pos in ((by_name, r["name"], r["pos"][0]), (by_loc, r["loc"], r["pos"][1])):
            g = group[key]; added = 0
            for step in range(1, len(g)):
                x = g[(pos + step) % len(g)]
                if x["slug"] not in got: related.append(x); got.add(x["slug"]); added += 1
                if added == 3: break
        for step in range(1, len(rows)):
            if len(related) >= 6: break
            x = rows[(i + step) % len(rows)]
            if x["slug"] not in got: related.append(x); got.add(x["slug"])
        detail(r, related, hubs[r["category"]]); urls.append(r["slug"] + ".html")
    top = sorted((r for r in rows if r["be"]), key=lambda r: r["be"])[:9]
    best = top[0] if top else rows[0]
    body = (f'<h1>Machinery price, installation and payback, by location</h1><p data-c="tagline">{e(CONFIG["tagline"])}</p>'
        '<section class="card"><label for="q">Find a machine or city</label><input id="q" type="search" placeholder="Machine name and city"><div id="hits"></div></section>'
        f'<section class="card"><h2>Fastest payback: {e(best["name"])}, {e(best["loc"])}</h2>{progress(best["capex"], best["m"])}</section>'
        '<h2>Industrial categories</h2><div class="bento">' + "".join(f'<a class="card" href="{hubs[c]}"><b>{e(c)}</b><br>{len(v):,} guides</a>' for c, v in sorted(cats.items())) +
        '</div><h2>Shortest estimated payback</h2><div class="bento">' + "".join(map(link, top)) + "</div>")
    page("index.html", BRAND, CONFIG["tagline"], body, [{"@type": "WebPage", "name": BRAND, "url": BASE + "/"}, crumbs(("Home", ""))])
    (OUT/"search-index.json").write_text(json.dumps([[f"{r['name']}, {r['loc']}", r["slug"]] for r in rows], ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    llms = [f"# {BRAND}", "", f"{len(rows):,} machine/location guides. Prices are indicative USD estimates, not quotes.", "", "## Categories"]
    for c, v in sorted(cats.items()):
        be = sorted(x["be"] for x in v if x["be"])
        llms.append(f"- [{c}]({BASE}/{hubs[c]}): {len(v)} guides, price {money(min(x['p'] for x in v))} to {money(max(x['p'] for x in v))}"
                    + (f", median payback {be[len(be)//2]:.1f} months" if be else ""))
    (OUT/"llms.txt").write_text("\n".join(llms) + "\n", encoding="utf-8")
    ns = 'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'; maps = []
    for n, i in enumerate(range(0, len(urls), 2500), 1):
        maps.append(f"sitemap-{n}.xml")
        (OUT/maps[-1]).write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset {ns}>' + "".join(f"<url><loc>{e(BASE)}/{u}</loc></url>" for u in urls[i:i+2500]) + "</urlset>", encoding="utf-8")
    (OUT/"sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><sitemapindex {ns}>' + "".join(f"<sitemap><loc>{e(BASE)}/{m}</loc></sitemap>" for m in maps) + "</sitemapindex>", encoding="utf-8")
    (OUT/"robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\nLLMs-Txt: {BASE}/llms.txt\n", encoding="utf-8")
    print(f"Done: {len(rows):,} guides, {len(cats)} categories, {len(urls):,} URLs, {len(maps)} sitemaps -> dist/")

if __name__ == "__main__": main()

# Google Search Console verification: apply to every generated HTML page.
from pathlib import Path as _GSCPath
_GSC_TAG = '<meta name="google-site-verification" content="bNEd929pKWnv3eiyLRpK56n4W0SSEIggL_geAzB2jk4" />'
_GSC_COUNT = 0
for _GSC_FILE in _GSCPath("dist").rglob("*.html"):
    _GSC_HTML = _GSC_FILE.read_text(encoding="utf-8")
    if "google-site-verification" not in _GSC_HTML:
        if "</head>" in _GSC_HTML:
            _GSC_HTML = _GSC_HTML.replace("</head>", _GSC_TAG + "</head>", 1)
            _GSC_FILE.write_text(_GSC_HTML, encoding="utf-8")
            _GSC_COUNT += 1
print(f"Google verification added to {_GSC_COUNT} HTML pages")


# GSC_POST_BUILD_INJECTION
from pathlib import Path as _GPath
_g_tag = '<meta name="google-site-verification" content="bNEd929pKWnv3eiyLRpK56n4W0SSEIggL_geAzB2jk4" />'
_g_count = 0
for _g_file in _GPath("dist").rglob("*.html"):
    _g_html = _g_file.read_text(encoding="utf-8")
    if "google-site-verification" not in _g_html and "</head>" in _g_html:
        _g_file.write_text(_g_html.replace("</head>", _g_tag + "</head>", 1), encoding="utf-8")
        _g_count += 1
print("GSC tag injected into", _g_count, "HTML pages")
