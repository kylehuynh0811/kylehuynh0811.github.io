#!/usr/bin/env python3
"""Builds a static Kazdel Thrift Shop site from the live store.
Run:  python build_kazdel_site.py   then open site/index.html
"""
import json, re, html, shutil, pathlib, urllib.request, urllib.error

SHOP = "https://shop.kazdel.com"
FB = "https://www.facebook.com/KazdelShop"
OUT = pathlib.Path("site")

def get(path):
    print("Downloading", path, "...", flush=True)
    req = urllib.request.Request(SHOP + "/wp-json/wc/store/v1/" + path,
                                 headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

def get_all(path, size=30):
    """Small batches, so the server is less likely to fail."""
    items, page = [], 1
    while True:
        try:
            batch = get(f"{path}?per_page={size}&page={page}")
        except urllib.error.HTTPError as error:
            if error.code != 500:
                raise
            print("Batch failed, trying its products one at a time")
            batch, failed = [], 0
            for n in range((page - 1) * size + 1, page * size + 1):
                try:
                    one = get(f"{path}?per_page=1&page={n}")
                except urllib.error.HTTPError as e:
                    if e.code != 500:
                        raise
                    print("  Skipped product number", n)
                    failed += 1
                    continue
                if not one:
                    break
                batch += one
            if failed == size:
                raise SystemExit("The store's product feed keeps failing. Export a CSV from WordPress instead.")
            items += batch
            if len(batch) + failed < size:
                return items
            page += 1
            continue
        items += batch
        if len(batch) < size:
            return items
        page += 1

def text(s):
    s = re.sub(r"(?i)<br\s*/?>|</p>|</li>", "\n", s or "")
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()

esc = html.escape
def money(n): return f"{n:,}".replace(",", ".") + " ₫"

PER_PAGE = 24   # products shown on each page

CSS = """*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:#191b1f;color:#e8e8e3;font:16px/1.5 system-ui,sans-serif}
.tape{height:12px;background:repeating-linear-gradient(135deg,#f2b705 0 18px,#000 18px 36px)}
main{max-width:1280px;margin:auto;padding:12px clamp(12px,3vw,32px) 40px}a{color:inherit}img{max-width:100%}
.brand{display:block;font-size:clamp(2.6rem,9vw,6.5rem);font-weight:900;line-height:1;text-transform:uppercase;text-decoration:none;margin:16px 0}
.bar,.search,.pager,.links{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.search{flex:1}
input,select,textarea{font:inherit;min-height:44px;padding:8px;background:#24272c;color:inherit;border:1px solid #777;max-width:100%}
.search input{flex:1;min-width:0}
button,.btn,summary{min-height:44px;background:#f2b705;color:#000;border:0;padding:10px 14px;font:600 1rem system-ui;cursor:pointer;text-decoration:none}
button:disabled{opacity:.4}:focus-visible{outline:3px solid #fff;outline-offset:2px}
.menu summary{display:inline-block;margin:10px 0}
nav{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}
nav section{background:#24272c;border-top:4px solid #f2b705;padding:10px 12px}
nav h2{font-size:.95rem;color:#f2b705;margin:0}nav a{display:block;padding:10px 0;text-decoration:none}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:14px}
.card{background:#24272c;padding:10px;border-top:6px solid #f2b705;text-decoration:none;overflow-wrap:anywhere}
.card img{width:100%;aspect-ratio:1;object-fit:cover}
.pager{justify-content:center;margin:24px 0}
.product{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:24px}
.product label{display:block;margin:10px 0}.desc{white-space:pre-line;max-width:65ch}
@media(max-width:600px){.grid{grid-template-columns:repeat(2,1fr);gap:8px}.card{font-size:.9rem}nav{grid-template-columns:1fr 1fr}}"""

JS = r"""const load=()=>{try{return JSON.parse(localStorage.getItem('crate3'))||[]}catch(e){return[]}};
const save=c=>{try{localStorage.setItem('crate3',JSON.stringify(c))}catch(e){}};
const $=id=>document.getElementById(id),vnd=n=>n.toLocaleString('vi-VN')+' ₫';
const sum=c=>vnd(c.reduce((t,i)=>t+i.price*i.qty,0))+(c.some(i=>!i.price)?' + items the shop will price':'');
function add(b){const o=$('option'),c=load(),name=b.dataset.name+(o?' ('+o.value+')':''),
price=+(o?o.selectedOptions[0].dataset.price:b.dataset.amount),qty=Math.max(1,parseInt($('qty').value)||1),old=c.find(i=>i.name==name);
if(old)old.qty+=qty;else c.push({name,price,qty});save(c);b.textContent='Added. Add again?'}
const line=i=>i.name+' x'+i.qty+': '+(i.price?vnd(i.price*i.qty):'ask the shop');
function showCrate(){const box=$('items');if(!box)return;const c=load();box.innerHTML='';
c.forEach((i,k)=>{const row=document.createElement('p'),t=document.createElement('span'),n=document.createElement('input'),x=document.createElement('button');
row.className='bar';t.textContent=line(i);n.type='number';n.min=1;n.value=i.qty;n.setAttribute('aria-label','Quantity for '+i.name);
n.onchange=()=>{i.qty=Math.max(1,parseInt(n.value)||1);save(c);showCrate()};
x.textContent='Remove';x.onclick=()=>{c.splice(k,1);save(c);showCrate()};row.append(t,n,x);box.append(row)});
if(!c.length)box.textContent='Your crate is empty.';$('total').textContent='Total: '+sum(c);$('next').hidden=!c.length}
function showCheckout(){const out=$('order');if(!out)return;const c=load();
out.value=c.length?'Order for Kazdel Thrift Shop\n'+c.map(line).join('\n')+'\nTotal: '+sum(c)+'\nName: '+$('cname').value+'\nPhone: '+$('phone').value+'\nDelivery address or pickup: '+$('addr').value:'Your crate is empty.'}
function copy(){const out=$('order');out.select();navigator.clipboard&&navigator.clipboard.writeText(out.value);$('msg').textContent='Now paste it into a Facebook message. If it did not copy, select the text and copy it.'}
document.addEventListener('input',showCheckout);showCrate();showCheckout();
const grid=document.querySelector('.grid');
if(grid){const plain=t=>t.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase();
const q=grid.dataset.search?plain(new URLSearchParams(location.search).get('q')||''):'';
const all=[...grid.children],found=all.filter(c=>plain(c.textContent).includes(q));
const size=+grid.dataset.size,total=Math.max(1,Math.ceil(found.length/size)),bar=document.querySelector('.pager');
function show(){const n=Math.min(total,Math.max(1,parseInt(location.hash.slice(2))||1));
all.forEach(c=>c.hidden=true);found.slice((n-1)*size,n*size).forEach(c=>c.hidden=false);
bar.innerHTML='';const btn=(label,to,off)=>{const b=document.createElement('button');b.textContent=label;b.disabled=off;
b.onclick=()=>{location.hash='p'+to;scrollTo(0,0)};bar.append(b)};
if(total>1){btn('‹ Prev',n-1,n==1);for(let i=1;i<=total;i++)if(i==1||i==total||Math.abs(i-n)<2)btn(i,i,i==n);btn('Next ›',n+1,n==total)}
if(!found.length)bar.textContent='No products found. Try a shorter word.'}
addEventListener('hashchange',show);show()}"""

# Publisher -> words found in the game's category name. Edit to regroup.
PUBLISHERS = {
    "Hypergryph / Gryphline": ["arknights", "endfield"],
    "HoYoverse": ["honkai", "genshin", "zenless"],
    "Kuro Games": ["wuthering", "punishing", "pgr"],
    "Yostar": ["azur lane"],
    "Nexon": ["blue archive"],
}

def menu(games, root):
    groups = {}
    for slug, name in games:
        key = next((pub for pub, words in PUBLISHERS.items()
                    if any(w in name.lower() for w in words)), "Other")
        groups.setdefault(key, []).append(f'<a href="{root}game/{slug}.html">{esc(name)}</a>')
    return "".join(f'<section><h2>{esc(pub)}</h2>{"".join(groups[pub])}</section>'
                   for pub in [*PUBLISHERS, "Other"] if pub in groups)

def page(path, title, body, games, root):
    (OUT / path).write_text(f"""<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title>
<link rel="stylesheet" href="{root}style.css"><div class="tape"></div><main>
<header><a class="brand" href="{root}index.html">Kazdel Thrift Shop</a>
<div class="bar"><form class="search" action="{root}search.html" role="search"><input type="search" name="q" placeholder="Search products" aria-label="Search products"><button>Search</button></form>
<a class="btn" href="{root}crate.html">Crate</a></div></header>
<details class="menu"><summary>☰ Menu</summary><p><a href="{root}index.html">All products</a></p>
<nav aria-label="Games by publisher">{menu(games, root)}</nav></details>
<h1>{esc(title)}</h1>{body}
<p><a href="{FB}">Facebook</a>, 70/36B Nguyễn Sỹ Sách, Tân Bình, TP.HCM, 085.994.1510</p>
</main><script src="{root}app.js"></script></html>""", encoding="utf-8")

def price(p):
    pr = p["prices"]; unit = 10 ** pr["currency_minor_unit"]
    rng = pr.get("price_range")
    value = int(rng["min_amount"] if rng else pr["price"]) // unit
    return ("From " if rng else "") + (money(value) if value else "Ask the shop")

def cards(products, root):
    out = ""
    for p in products:
        img = p["images"][0]["thumbnail"] if p["images"] else ""
        pic = f'<img loading="lazy" src="{esc(img)}" alt="">' if img else ""
        stock = "" if p["is_in_stock"] else "<br>Sold out"
        out += (f'<a class="card" href="{root}product/{p["id"]}.html">{pic}<br>'
                f'{esc(text(p["name"]))}<br><b>{price(p)}</b>{stock}</a>')
    return f'<div class="grid" data-size="{PER_PAGE}">{out}</div><div class="pager"></div>'

def amount(p):
    pr = p["prices"]; rng = pr.get("price_range")
    return int(rng["min_amount"] if rng else pr["price"]) // 10 ** pr["currency_minor_unit"]

def options(p):
    """One drop-down entry per variation, with its own price and stock."""
    names = {t["slug"]: t["name"] for a in p.get("attributes", []) for t in a.get("terms", [])}
    out = []
    for v in p.get("variations", []):
        label = ", ".join(text(names.get(a["value"], a["value"])) if a["value"]
                          else "any " + a["name"] for a in v["attributes"])
        number = 0
        try:
            info = get(f'products/{v["id"]}')
            number = amount(info)
            detail = price(info) + ("" if info["is_in_stock"] else " (sold out)")
        except Exception:
            detail = "ask the shop for price"
        value = f"{label} - {detail}"
        off = " disabled" if detail.endswith("(sold out)") else ""
        out.append(f'<option value="{esc(label)}" data-price="{number}"{off}>{esc(value)}</option>')
    return f'<label>Option<br><select id="option">{"".join(out)}</select></label>' if out else ""

def build():
    products = get_all("products")
    cats = {c["id"]: c for c in get("products/categories?per_page=100")}
    def top(cid):
        seen = set()
        while cats[cid].get("parent") and cid not in seen:
            seen.add(cid)
            parent = cats[cid]["parent"]
            if parent not in cats:
                try:
                    cats[parent] = get(f"products/categories/{parent}")
                except urllib.error.HTTPError:
                    print("Parent category", parent, "unavailable, using", text(cats[cid]["name"]))
                    break
            cid = parent
        return cid
    groups = {}
    for p in products:
        for cid in {top(c["id"]) for c in p["categories"] if c["id"] in cats}:
            groups.setdefault(cid, []).append(p)
    games = sorted(((cats[c]["slug"], text(cats[c]["name"])) for c in groups), key=lambda g: g[1])
    for d in ("game", "product"):
        (OUT / d).mkdir(parents=True, exist_ok=True)
    (OUT / "style.css").write_text(CSS, encoding="utf-8")
    (OUT / "app.js").write_text(JS, encoding="utf-8")
    page("index.html", "All products", cards(products, ""), games, "")
    for cid, items in groups.items():
        page(f'game/{cats[cid]["slug"]}.html', text(cats[cid]["name"]), cards(items, "../"), games, "../")
    for p in products:
        name = text(p["name"])
        pics = "".join(f'<img src="{esc(i["src"])}" alt="{esc(name)}"> ' for i in p["images"])
        buy = (options(p) + '<label>Quantity<br><input id="qty" type="number" min="1" value="1" inputmode="numeric"></label>'
               f'<button data-name="{esc(name)}" data-amount="{amount(p)}" onclick="add(this)">Add to crate</button>'
               if p["is_in_stock"] else "<b>Sold out</b>")
        desc = text(p.get("short_description")) + "\n\n" + text(p.get("description"))
        body = (f'<div class="product"><div>{pics}</div><div><p><b>{price(p)}</b></p>{buy}'
                f'<p><a href="{esc(p["permalink"])}">View on the store</a></p>'
                f'<p class="desc">{esc(desc.strip())}</p></div></div>')
        page(f'product/{p["id"]}.html', name, body, games, "../")
    page("search.html", "Search results",
         cards(products, "").replace('class="grid"', 'class="grid" data-search="1"'), games, "")
    page("crate.html", "Your crate",
         '<div id="items"></div><p><b id="total"></b></p><a class="btn" id="next" href="checkout.html">Go to checkout</a>', games, "")
    here = pathlib.Path(__file__).parent
    qr = next((f for f in (here / "shop_qr.png", here / "shop_qr.jpg") if f.exists()), None)
    if qr:
        shutil.copy(qr, OUT / qr.name)
        pay = f'<img src="{qr.name}" alt="Shop payment QR code" width="320">'
    else:
        print("No shop_qr.png or shop_qr.jpg found: checkout will have no QR code")
        pay = "<p><b>QR code coming soon. Ask the shop for payment details.</b></p>"
    fields = "".join(f'<label>{label}<br><input id="{i}" type="{t}" autocomplete="{ac}"></label>' for i, label, t, ac in
                     [("cname", "Name", "text", "name"), ("phone", "Phone", "tel", "tel"), ("addr", "Delivery address or “pickup”", "text", "street-address")])
    page("checkout.html", "Checkout",
         f'<div class="product"><div><h2>1. Your details</h2>{fields}<p><textarea id="order" rows="10" style="width:100%" readonly aria-label="Order"></textarea></p>'
         f'<p><button onclick="copy()">Copy order</button> <a class="btn" href="{FB}">Send on Facebook</a></p><p id="msg" role="status"></p></div>'
         f'<div><h2>2. Pay after the shop confirms</h2><p>Wait for the shop to confirm stock and the final total, then scan.</p>{pay}</div></div>', games, "")
    print(f"Built {len(products)} product pages and {len(games)} game pages in {OUT}/")

if __name__ == "__main__":
    build()
