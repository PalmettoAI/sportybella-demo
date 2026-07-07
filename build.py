#!/usr/bin/env python3
"""SportyBella demo — static site generator.
Reads data/*.json (real store data), writes index.html, collections/*.html,
products/*.html, js/catalog.js. Run: python3 build.py
"""
import json, html, os, re, pathlib

ROOT = pathlib.Path(__file__).parent
DATA = ROOT / "data"

products_data = json.load(open(DATA / "products.json"))
brand = json.load(open(DATA / "brand.json"))
reviews = json.load(open(DATA / "reviews.json"))

HERO_PRODUCT = products_data["hero"]
PRODUCTS = products_data["products"]
AGG = reviews["aggregate"]            # {'rating': 4.91, 'review_count': 3960, ...}
QUOTES = reviews["quotes"]
PER_PRODUCT = {r["handle"]: r for r in reviews.get("per_product", [])}
COLLECTIONS = brand["collections"]     # 10 sports with images
FREE_SHIP = "49.99"

e = html.escape

def img(src, w):
    if not src: return ""
    return e(src + ("&" if "?" in src else "?") + f"width={w}")

def srcset(src, widths):
    return e(", ".join(f"{src}{'&' if '?' in src else '?'}width={w} {w}w" for w in widths))

def money(p):
    return f"${float(p):.2f}"

EMOJI_RE = re.compile(r"[\U0001F000-\U0001FAFF☀-➿]️?")

def meta_desc(text, limit=155):
    text = EMOJI_RE.sub("", text or "").strip()
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(" ,;.-")
    return cut + "…"

SPORTS = ["baseball","softball","soccer","basketball","volleyball","gymnastics",
          "cheer","dance","track-and-field","tennis"]
SPORT_WORDS = {
    "baseball":["baseball"], "softball":["softball"], "soccer":["soccer"],
    "basketball":["basketball"], "volleyball":["volleyball"], "gymnastics":["gymnast"],
    "cheer":["cheer"], "dance":["dance","ballet"], "track-and-field":["track","run","cross-country","xc"],
    "tennis":["tennis"], "lacrosse":["lacrosse"],
}
def sport_of(p):
    hay = (p["handle"] + " " + p["title"]).lower()
    for s, words in SPORT_WORDS.items():
        if any(w in hay for w in words): return s
    return ""

TYPE_MAP = {
    "bracelets": ["bracelet"], "necklaces": ["necklace"], "earrings": ["earring"],
    "gift-sets": ["gift set", "jewelry set", "bundle", "cosmetic bag"],
    "accessories": ["hair", "zipper", "keychain", "scrunchie", "charm bead"],
}
def type_of(p):
    hay = ((p.get("product_type") or "") + " " + p["title"]).lower()
    for t, words in TYPE_MAP.items():
        if any(w in hay for w in words): return t
    return "accessories"

def is_personalized(p):
    hay = (p["handle"] + " " + p["title"]).lower()
    return "personaliz" in hay or "initial" in hay or "engraved" in hay

def is_gift(p):
    hay = ((p.get("product_type") or "") + " " + p["title"] + " " + p["handle"]).lower()
    return "gift" in hay or "bundle" in hay or "set" in hay

def on_sale(p):
    try:
        return p.get("compare_at_price") and float(p["compare_at_price"]) > float(p["price"])
    except (TypeError, ValueError):
        return False

for p in PRODUCTS + [HERO_PRODUCT]:
    p["sport"] = sport_of(p)
    p["type_slug"] = type_of(p)
    p["personalizable"] = is_personalized(p)
    r = PER_PRODUCT.get(p["handle"])
    p["rating"] = r["rating"] if r else None
    p["rating_count"] = r["count"] if r else None

# order: reviewed bestsellers first, then sale items, then rest
def card_rank(p):
    return (-(p.get("rating_count") or 0), 0 if on_sale(p) else 1, p["title"])
CARD_ORDER = sorted(PRODUCTS, key=card_rank)

STAR = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2l2.9 6.6 7.1.6-5.4 4.7 1.6 7L12 17l-6.2 3.9 1.6-7L2 9.2l7.1-.6z"/></svg>'
CHECK = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" aria-hidden="true"><path d="M20 6L9 17l-5-5"/></svg>'
ARROW = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" aria-hidden="true"><path d="M5 12h14m-6-6 6 6-6 6"/></svg>'
CHEV = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>'
PLUS = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>'

def stars_html(rating, count, link=None):
    if not rating: return ""
    inner = (f'<span class="stars" aria-hidden="true">{STAR}<span class="stars-num">{rating:g}</span></span>'
             f'<span class="stars-num">({count})</span>'
             f'<span class="sr-only">Rated {rating:g} out of 5 stars from {count} reviews</span>')
    return inner

# ---------------------------------------------------------------- catalog.js
catalog = {
    "settings": {"free_ship_cents": 4999, "agg": {"rating": AGG["rating"], "count": AGG["review_count"]}},
    "hero": {k: HERO_PRODUCT.get(k) for k in
             ["handle","title","price","compare_at_price","images","options","sport","product_type","tags","personalizable","rating","rating_count"]},
    "products": [{k: p.get(k) for k in
                  ["handle","title","price","compare_at_price","images","options","sport","product_type","tags","personalizable","rating","rating_count"]}
                 for p in PRODUCTS],
}
(ROOT / "js" / "catalog.js").write_text("window.SB_DATA = " + json.dumps(catalog) + ";\n")

# ---------------------------------------------------------------- shared chrome
def head(title, desc, root):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(meta_desc(desc))}">
<meta name="robots" content="noindex, nofollow">
<link rel="preconnect" href="https://cdn.shopify.com">
<link rel="preload" href="{root}assets/fonts/archivo-var.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}css/main.css">
<link rel="icon" type="image/png" href="https://cdn.shopify.com/s/files/1/2205/5045/files/mainlogo.png?v=1618482216&amp;width=64">
</head>
<body>
<a class="skip-link" href="#main-content">Skip to content</a>
<p class="demo-ribbon">Design preview built by <a href="https://palmettoaiautomation.com">Palmetto AI Automation</a> — demo only, not the live store</p>
"""

def sport_links(root):
    return "".join(
        f'<a href="{root}collections/{c["handle"]}.html">{e(c.get("display_title") or c["title"])}</a>'
        for c in COLLECTIONS)

def type_links(root):
    names = {"bracelets":"Bracelets","necklaces":"Necklaces","earrings":"Earrings",
             "gift-sets":"Gift Sets","accessories":"Accessories"}
    return "".join(f'<a href="{root}collections/type-{slug}.html">{label}</a>' for slug, label in names.items())

def header(root, active=""):
    return f"""
<p class="announce">FREE SHIPPING ON ORDERS OVER <strong>${FREE_SHIP}</strong> &middot; Handmade in the USA</p>
<header class="site-header">
  <div class="wrap header-bar">
    <button class="icon-btn menu-toggle" type="button" data-open-menu aria-label="Open menu" aria-haspopup="dialog">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
    </button>
    <a class="logo" href="{root}index.html" aria-label="SportyBella home">
      <img src="https://cdn.shopify.com/s/files/1/2205/5045/files/mainlogo.png?v=1618482216&amp;width=400" alt="SportyBella" width="200" height="21">
    </a>
    <nav class="main-nav" aria-label="Main">
      <div class="nav-item" data-open="false">
        <button class="nav-link" type="button" aria-expanded="false">Shop by Sport {CHEV}</button>
        <div class="nav-menu">{sport_links(root)}</div>
      </div>
      <div class="nav-item" data-open="false">
        <button class="nav-link" type="button" aria-expanded="false">Shop by Type {CHEV}</button>
        <div class="nav-menu">{type_links(root)}</div>
      </div>
      <a class="nav-link" href="{root}collections/personalized.html">Personalize</a>
      <a class="nav-link" href="{root}collections/gifts.html">Team Gifts</a>
      <a class="nav-link nav-link--sale" href="{root}collections/sale.html">Sale</a>
    </nav>
    <div class="header-actions">
      <button class="icon-btn" type="button" data-open-search aria-label="Search products" aria-haspopup="dialog">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
      </button>
      <button class="icon-btn" type="button" data-open-cart aria-label="Open shopping bag" aria-haspopup="dialog">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 7h12l1.2 13H4.8L6 7Z"/><path d="M9 9V6a3 3 0 0 1 6 0v3"/></svg>
        <span class="cart-count" data-cart-count data-zero="true" aria-hidden="true">0</span>
      </button>
    </div>
  </div>
</header>
<div class="mobile-menu" id="mobile-menu" role="dialog" aria-modal="true" aria-label="Menu">
  <button class="mobile-menu__scrim" tabindex="-1" aria-hidden="true"></button>
  <div class="mobile-menu__panel">
    <div class="mobile-menu__head">
      <img src="https://cdn.shopify.com/s/files/1/2205/5045/files/mainlogo.png?v=1618482216&amp;width=320" alt="SportyBella" width="160" height="17" loading="lazy">
      <button class="icon-btn" type="button" data-close-menu aria-label="Close menu">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>
      </button>
    </div>
    <nav aria-label="Mobile">
      <p style="font-size:var(--fs-xs);font-weight:750;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);padding:8px 6px">Shop by Sport</p>
      <div class="sub">{sport_links(root)}</div>
      <p style="font-size:var(--fs-xs);font-weight:750;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);padding:14px 6px 8px">Shop by Type</p>
      <div class="sub">{type_links(root)}</div>
      <a href="{root}collections/personalized.html">Personalize</a>
      <a href="{root}collections/gifts.html">Team Gifts</a>
      <a href="{root}collections/sale.html" style="color:var(--accent)">Sale</a>
    </nav>
  </div>
</div>
"""

def cart_drawer(root):
    return f"""
<div class="drawer-root" id="cart-drawer" role="dialog" aria-modal="true" aria-label="Shopping bag">
  <button class="drawer-scrim" tabindex="-1" aria-hidden="true"></button>
  <div class="drawer">
    <div class="drawer-head">
      <h2>Your Bag</h2>
      <button class="icon-btn" type="button" data-close-cart aria-label="Close bag">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>
      </button>
    </div>
    <div class="ship-meter">
      <p>You&rsquo;re <strong>${FREE_SHIP}</strong> away from FREE shipping</p>
      <div class="meter-track" role="progressbar" aria-label="Progress toward free shipping" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><div class="meter-fill"></div></div>
    </div>
    <div class="drawer-items"></div>
    <div class="drawer-foot">
      <div class="subtotal-row">
        <span>Subtotal <span class="note">Shipping calculated at checkout</span></span>
        <span data-subtotal>$0.00</span>
      </div>
      <button class="btn btn--big btn--full" type="button" data-checkout>Check Out</button>
      <div class="express-row" aria-label="Express checkout options">
        <button class="express-btn express-btn--shoppay" type="button">Shop<span style="font-weight:400">Pay</span></button>
        <button class="express-btn express-btn--paypal" type="button">PayPal</button>
        <button class="express-btn express-btn--gpay" type="button">G&nbsp;Pay</button>
      </div>
      <div class="trust-row">
        <span>{CHECK} 30-day returns</span>
        <span>{CHECK} 100% money-back guarantee</span>
        <span>{CHECK} Secure checkout</span>
      </div>
    </div>
  </div>
</div>
"""

def search_overlay(root):
    return f"""
<div class="search-root" id="search-overlay" role="dialog" aria-modal="true" aria-label="Search">
  <button class="drawer-scrim" tabindex="-1" aria-hidden="true"></button>
  <div class="search-panel">
    <div class="search-row">
      <input id="search-input" type="search" placeholder="Search &ldquo;baseball bracelet&rdquo;&hellip;" aria-label="Search products" autocomplete="off">
      <button class="icon-btn" type="button" data-close-search aria-label="Close search">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>
      </button>
    </div>
    <p class="search-hint">Results match every word you type &mdash; try a sport + a jewelry type.</p>
    <div class="search-results" role="region" aria-label="Search results" aria-live="polite"></div>
  </div>
</div>
"""

def footer(root):
    year = "2026"
    return f"""
<footer class="site-footer">
  <div class="wrap">
    <div class="footer-grid">
      <div class="footer-brand">
        <img src="https://cdn.shopify.com/s/files/1/2205/5045/files/mainlogo.png?v=1618482216&amp;width=360" alt="SportyBella" width="180" height="19" loading="lazy">
        <p>Sport-specific jewelry, accessories and team gifts for female athletes of all ages &mdash; handmade with love in Massachusetts, USA.</p>
      </div>
      <div class="footer-col">
        <h3>Shop</h3>
        <ul>
          <li><a href="{root}collections/all.html">All Products</a></li>
          <li><a href="{root}collections/personalized.html">Personalized</a></li>
          <li><a href="{root}collections/gifts.html">Team Gifts</a></li>
          <li><a href="{root}collections/sale.html">Sale</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h3>Popular Sports</h3>
        <ul>
          <li><a href="{root}collections/baseball.html">Baseball</a></li>
          <li><a href="{root}collections/softball.html">Softball</a></li>
          <li><a href="{root}collections/soccer.html">Soccer</a></li>
          <li><a href="{root}collections/volleyball.html">Volleyball</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h3>Help</h3>
        <ul>
          <li><a href="{root}pages/shipping-returns.html">Shipping &amp; Returns</a></li>
          <li><a href="{root}pages/jewelry-care.html">Jewelry Care</a></li>
          <li><a href="{root}pages/team-wholesale.html">Team &amp; Wholesale</a></li>
          <li><a href="{root}pages/contact.html">Contact</a></li>
          <li><a href="{root}pages/about.html">About Us</a></li>
        </ul>
      </div>
    </div>
    <div class="footer-legal">
      <span>&copy; {year} SportyBella &middot; Handmade in the USA</span>
      <span>{e(AGG['raw'].get('jdgm_verified_badge_total','3836') if isinstance(AGG.get('raw'), dict) else '3836')} Verified Reviews &middot; {AGG['rating']:g}&#9733;</span>
    </div>
    <p class="footer-made">Made by <a href="https://palmettoaiautomation.com">Palmetto AI Automation</a></p>
  </div>
</footer>
{cart_drawer(root)}
{search_overlay(root)}
<script src="{root}js/catalog.js" defer></script>
<script src="{root}js/store.js" defer></script>
</body>
</html>
"""

# ---------------------------------------------------------------- product card
def product_card(p, root, eager=False, priority=False, heading="h3"):
    src = p["images"][0]["src"] if p.get("images") else ""
    alt = p["images"][0].get("alt") or p["title"]
    sale = on_sale(p)
    price_html = (
        f'<span class="now now--sale">{money(p["price"])}</span><span class="was">{money(p["compare_at_price"])}</span>'
        if sale else f'<span class="now">{money(p["price"])}</span>')
    rating = ""
    if p.get("rating"):
        rating = f'<span style="display:inline-flex;gap:6px;align-items:center">{stars_html(p["rating"], p["rating_count"])}</span>'
    quick_label = "Choose Options" if (p.get("options") or p.get("personalizable")) else "Add to Bag"
    if priority:
        load_attr = 'fetchpriority="high"'
    elif eager:
        load_attr = ''
    else:
        load_attr = 'loading="lazy"'
    return f"""
<article class="card" data-sport="{e(p.get('sport',''))}" data-type="{e(p['type_slug'])}" data-sale="{str(sale).lower()}" data-price="{float(p['price']):.2f}">
  <div class="card-media">
    {'<span class="badge-sale">Sale</span>' if sale else ''}
    <img src="{img(src, 480)}" srcset="{srcset(src, [320, 480, 640])}" sizes="(min-width:1020px) 270px, (min-width:700px) 30vw, 46vw"
         alt="{e(alt)}" width="480" height="480" {load_attr} >
    <button class="card-quick" type="button" data-quick-add="{e(p['handle'])}">{quick_label}</button>
  </div>
  <div class="card-body">
    <{heading} class="card-title"><a href="{root}products/{e(p['handle'])}.html">{e(p['title'])}</a></{heading}>
    {rating}
    <p class="card-price">{price_html}</p>
  </div>
</article>"""

# ---------------------------------------------------------------- homepage
def build_home():
    root = ""
    hero_img = "https://cdn.shopify.com/s/files/1/2205/5045/products/IMG_3413_a30e31a5-5b1c-4164-916f-eab56a0c5e95.png?v=1761916119"
    tiles = "".join(f"""
    <a class="sport-tile" href="collections/{c['handle']}.html">
      <img src="{img((c['image']['src'] if isinstance(c['image'], dict) else c['image']), 420)}"
           srcset="{srcset((c['image']['src'] if isinstance(c['image'], dict) else c['image']), [280, 420, 560])}"
           sizes="(min-width:1200px) 285px, (min-width:640px) 24vw, 46vw" alt="" width="420" height="420" loading="lazy">
      <span class="sport-tile__label">{e(c.get('display_title') or c['title'])} {ARROW}</span>
    </a>""" for c in COLLECTIONS[:8])

    cards = "".join(product_card(p, root) for p in CARD_ORDER[:8])

    quote_cards = ""
    for q in QUOTES[:6]:
        quote_cards += f"""
      <figure class="review-card" role="listitem">
        <span class="stars" aria-hidden="true">{STAR*5}</span>
        <span class="sr-only">5 out of 5 stars</span>
        <blockquote>&ldquo;{e(q['body'])}&rdquo;</blockquote>
        <figcaption>
          {e(q['reviewer'])} <span class="review-verified">{CHECK} Verified buyer</span>
          <span class="review-product">{e(q['product_title'])}</span>
        </figcaption>
      </figure>"""

    faq_pick = [brand["faq"][i] for i in [0,1,2,6,4]]
    faq_html = ""
    for qa in faq_pick:
        ans = qa["answer"].replace("$39.99", f"${FREE_SHIP}")
        ans = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", e(ans))
        faq_html += f"""
      <details>
        <summary>{e(qa['question'])} {PLUS}</summary>
        <p class="faq-a">{ans}</p>
      </details>"""

    page = head("SportyBella — Personalized Sports Jewelry for Girl Athletes",
                "Personalized sports jewelry, bracelets and team gifts for girl athletes. Handmade in the USA. Rated 4.91 stars by 3,960+ sports families.", root)
    page += header(root)
    page += f"""
<main id="main-content" tabindex="-1">

  <section class="hero" aria-label="Welcome">
    <div class="wrap hero-grid">
      <div class="hero-copy">
        <p class="eyebrow">Personalized Sports Jewelry &middot; Handmade in the USA</p>
        <h1 class="display hero-title">The gift every girl athlete <span class="accent-line">actually wears.</span></h1>
        <p class="hero-sub">Sport-specific bracelets, necklaces and team gifts she&rsquo;ll wear to every practice, game and podium &mdash; personalized with her name, number and colors.</p>
        <div class="hero-cta-row">
          <a class="btn btn--big" href="#shop-by-sport">Shop Her Sport</a>
          <a class="hero-proof" href="#reviews">
            <span class="stars" aria-hidden="true">{STAR}</span>
            <strong>{AGG['rating']:g}</strong> &middot; {AGG['review_count']:,} verified reviews
          </a>
        </div>
      </div>
      <div class="hero-media">
        <img src="{img(hero_img, 800)}" srcset="{srcset(hero_img, [480, 700, 900, 1100])}"
             sizes="(min-width:1200px) 540px, (min-width:880px) 44vw, 92vw"
             alt="Athlete raising her hand to the sky wearing a SportyBella volleyball rope bracelet"
             width="800" height="840" fetchpriority="high">
        <p class="hero-chip hero-chip--tl"><span class="stars" aria-hidden="true">{STAR}</span> Loved by 3,960+ families</p>
        <p class="hero-chip hero-chip--br">&#127482;&#127480; Handmade in Massachusetts</p>
      </div>
    </div>
  </section>

  <section class="section section--tint" id="shop-by-sport" aria-labelledby="sbs-h">
    <div class="wrap">
      <div class="section-head">
        <h2 id="sbs-h" class="display">Shop Her Sport</h2>
        <a class="link-more" href="collections/all.html">View all products</a>
      </div>
      <div class="sport-grid">{tiles}</div>
    </div>
  </section>

  <section class="section" aria-labelledby="tf-h">
    <div class="wrap">
      <div class="section-head">
        <h2 id="tf-h" class="display">Team Favorites</h2>
        <a class="link-more" href="collections/all.html">Shop all</a>
      </div>
      <div class="product-grid">{cards}</div>
    </div>
  </section>

  <section class="section section--tint" aria-labelledby="mih-h">
    <div class="wrap hero-grid">
      <div class="hero-media reveal">
        <img src="{img('https://cdn.shopify.com/s/files/1/2205/5045/files/Amazonlistings_13.png?v=1752951436', 700)}"
             srcset="{srcset('https://cdn.shopify.com/s/files/1/2205/5045/files/Amazonlistings_13.png?v=1752951436', [420, 640, 860])}"
             sizes="(min-width:880px) 44vw, 92vw"
             alt="Personalized baseball rope bracelet engraved with the name Logan" width="700" height="735" loading="lazy">
      </div>
      <div class="hero-copy reveal">
        <p class="eyebrow">Make It Hers</p>
        <h2 class="display" style="font-size:var(--fs-xl)">Her name. Her number. Her colors.</h2>
        <p class="hero-sub">Add a name or jersey number to bracelets and necklaces for a one-of-a-kind gift &mdash; engraved by hand in 1&ndash;3 days before it ships.</p>
        <div class="hero-cta-row">
          <a class="btn" href="collections/personalized.html">Personalize a Gift</a>
        </div>
      </div>
    </div>
  </section>

  <section class="section" aria-label="Why shop SportyBella">
    <div class="wrap usp-strip">
      <div class="usp reveal">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M3 7h13v10H3zM16 10h4l1 3v4h-5zM7 20a1.8 1.8 0 1 0 0-3.6A1.8 1.8 0 0 0 7 20Zm11 0a1.8 1.8 0 1 0 0-3.6 1.8 1.8 0 0 0 0 3.6Z"/></svg>
        <div><h3>Free shipping over ${FREE_SHIP}</h3><p>Orders ship in 1&ndash;3 business days &mdash; USPS from ${'{:.2f}'.format(3.99)}.</p></div>
      </div>
      <div class="usp reveal">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M12 3l7 3v5c0 4.4-3 8.4-7 10-4-1.6-7-5.6-7-10V6z"/><path d="m9 12 2 2 4-4"/></svg>
        <div><h3>100% money-back guarantee</h3><p>30-day returns. We stand behind every piece we make.</p></div>
      </div>
      <div class="usp reveal">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M12 21s-7-4.6-9.5-9A5.5 5.5 0 0 1 12 6.5 5.5 5.5 0 0 1 21.5 12C19 16.4 12 21 12 21Z"/></svg>
        <div><h3>Handmade with love in the USA</h3><p>Made in Massachusetts by a small team of sports moms.</p></div>
      </div>
    </div>
  </section>

  <section class="section section--tint" id="reviews" aria-labelledby="rev-h">
    <div class="wrap">
      <div class="section-head">
        <h2 id="rev-h" class="display">{AGG['rating']:g} stars from {AGG['review_count']:,} team families</h2>
        <span class="badge-soft">{CHECK} Verified by Judge.me</span>
      </div>
      <div class="review-rail" role="list" aria-label="Customer reviews">{quote_cards}</div>
    </div>
  </section>

  <section class="section" id="faq" aria-labelledby="faq-h">
    <div class="wrap">
      <div class="section-head" style="justify-content:center"><h2 id="faq-h" class="display">Questions, answered</h2></div>
      <div class="faq">{faq_html}</div>
    </div>
  </section>

  <section class="section section--ink cta-band" aria-labelledby="cta-h">
    <div class="wrap">
      <h2 id="cta-h" class="display">Gearing up a whole team?</h2>
      <p>Team and bulk discounts are available on every sport &mdash; coaches and team moms welcome.</p>
      <a class="btn btn--big" href="collections/gifts.html">Shop Team Gifts</a>
    </div>
  </section>

</main>
"""
    page += footer(root)
    (ROOT / "index.html").write_text(page)

# ---------------------------------------------------------------- collections
def build_collection(slug, title, desc, items, root="../"):
    page = head(f"{title} — SportyBella", desc, root)
    page += header(root)
    cards = "".join(product_card(p, root, eager=(i < 4), priority=(i == 0), heading="h2")
                    for i, p in enumerate(items))
    page += f"""
<main id="main-content" tabindex="-1">
  <div class="wrap">
    <nav class="breadcrumbs" aria-label="Breadcrumb">
      <ol><li><a href="{root}index.html">Home</a></li><li aria-current="page">{e(title)}</li></ol>
    </nav>
    <div class="collection-head">
      <h1 class="display">{e(title)}</h1>
      <p>{e(desc)}</p>
    </div>
    <div class="toolbar">
      <button class="chip" type="button" data-filter="sale" aria-pressed="false">On Sale</button>
      <button class="chip" type="button" data-filter="personalized" aria-pressed="false">Personalized</button>
      <button class="chip" type="button" data-filter="under15" aria-pressed="false">Under $15</button>
      <label class="sr-only" for="sort">Sort products</label>
      <select class="chip" id="sort" data-sort>
        <option value="featured">Featured</option>
        <option value="price-asc">Price: Low to High</option>
        <option value="price-desc">Price: High to Low</option>
      </select>
      <span class="count" data-count aria-live="polite">{len(items)} products</span>
    </div>
    <div class="product-grid" data-grid style="margin-top:var(--sp-5)">{cards}</div>
    <p class="search-empty" data-none hidden>No products match those filters &mdash; try clearing one.</p>
  </div>
</main>
<script>
(function() {{
  var grid = document.querySelector('[data-grid]');
  var cards = Array.prototype.slice.call(grid.children);
  var state = {{ sale: false, personalized: false, under15: false }};
  var personalized = {json.dumps([p['handle'] for p in PRODUCTS + [HERO_PRODUCT] if p['personalizable']])};
  function apply() {{
    var shown = 0;
    cards.forEach(function(c) {{
      var ok = true;
      if (state.sale && c.getAttribute('data-sale') !== 'true') ok = false;
      if (state.under15 && parseFloat(c.getAttribute('data-price')) >= 15) ok = false;
      if (state.personalized) {{
        var link = c.querySelector('.card-title a').getAttribute('href');
        ok = ok && personalized.some(function(h) {{ return link.indexOf(h) !== -1; }});
      }}
      c.hidden = !ok;
      if (ok) shown++;
    }});
    document.querySelector('[data-count]').textContent = shown + ' product' + (shown === 1 ? '' : 's');
    document.querySelector('[data-none]').hidden = shown !== 0;
  }}
  document.querySelectorAll('[data-filter]').forEach(function(btn) {{
    btn.addEventListener('click', function() {{
      var k = btn.getAttribute('data-filter');
      state[k] = !state[k];
      btn.setAttribute('aria-pressed', String(state[k]));
      apply();
    }});
  }});
  document.querySelector('[data-sort]').addEventListener('change', function(ev) {{
    var v = ev.target.value;
    var sorted = cards.slice().sort(function(a, b) {{
      var pa = parseFloat(a.getAttribute('data-price')), pb = parseFloat(b.getAttribute('data-price'));
      if (v === 'price-asc') return pa - pb;
      if (v === 'price-desc') return pb - pa;
      return cards.indexOf(a) - cards.indexOf(b);
    }});
    sorted.forEach(function(c) {{ grid.appendChild(c); }});
  }});
}})();
</script>
"""
    page += footer(root)
    outdir = ROOT / "collections"
    outdir.mkdir(exist_ok=True)
    (outdir / f"{slug}.html").write_text(page)

# ---------------------------------------------------------------- info pages
def build_info_page(slug, title, eyebrow, intro, sections, desc, cta=None, root="../"):
    """sections: list of (heading, body_html) — body_html is pre-escaped."""
    body = ""
    for h, s in sections:
        body += f"<h2>{e(h)}</h2>\n{s}\n"
    cta_html = ""
    if cta:
        cta_html = f'<p style="margin-top:var(--sp-4)"><a class="btn" href="{cta[1]}">{e(cta[0])}</a></p>'
    page = head(f"{title} — SportyBella", desc, root)
    page += header(root)
    page += f"""
<main id="main-content" tabindex="-1">
  <div class="wrap">
    <nav class="breadcrumbs" aria-label="Breadcrumb">
      <ol><li><a href="{root}index.html">Home</a></li><li aria-current="page">{e(title)}</li></ol>
    </nav>
    <div class="collection-head">
      <p class="eyebrow">{e(eyebrow)}</p>
      <h1 class="display">{e(title)}</h1>
      <p>{e(intro)}</p>
    </div>
    <div class="prose">
      {body}
      {cta_html}
    </div>
  </div>
</main>
"""
    page += footer(root)
    outdir = ROOT / "pages"
    outdir.mkdir(exist_ok=True)
    (outdir / f"{slug}.html").write_text(page)

def paras(*texts):
    return "".join(f"<p>{e(t)}</p>" for t in texts if t)

def build_info_pages():
    ship = brand["shipping"]; ret = brand["returns"]
    faq = brand["faq"]

    about_txt = brand["about"]
    about_parts = about_txt.split("My name is Kristina")
    build_info_page("about", "Our Story", "About SportyBella",
        "Sport-specific jewelry and accessories, handmade in Massachusetts for female athletes everywhere.",
        [("Why we exist", paras(about_parts[0].strip())),
         ("From Kristina, our founder", paras(("My name is Kristina" + about_parts[1]).strip() if len(about_parts) > 1 else "")),
        ],
        "SportyBella's story — handmade sports jewelry for female athletes, rated 4.9 stars by thousands of happy customers.",
        cta=("Shop Her Sport", "../index.html#shop-by-sport"))

    rates = ship.get("rates", {})
    rates_html = f"""
<ul>
<li><strong>USPS First Class</strong> — {e(rates.get('usps_first_class_mail','$3.99'))}</li>
<li><strong>FedEx 2-Day</strong> — {e(rates.get('fedex_2_day','$8.75'))}</li>
<li><strong>Express 1-Day</strong> — {e(rates.get('express_1_day','$29.99'))}</li>
<li><strong>FREE standard shipping</strong> on US orders over ${FREE_SHIP}</li>
</ul>"""
    build_info_page("shipping-returns", "Shipping & Returns", "The practical stuff",
        f"Free US shipping over ${FREE_SHIP}, 1–3 day handmade processing, and a 30-day return window.",
        [("Processing time", paras(ship.get("processing_time"), ship.get("holiday_note","").strip("*"))),
         ("Delivery", paras(ship.get("standard_method"), ship.get("standard_delivery"), ship.get("tracking",""))),
         ("Shipping rates", rates_html),
         ("Returns", paras(ret.get("guarantee"), ret.get("window"), ret.get("condition"))),
         ("Personalized items", paras(ret.get("custom_items"))),
         ("Exchanges & refunds", paras(ret.get("exchanges"), ret.get("shipping_charges"), ret.get("return_postage"))),
         ("How to start a return", paras(ret.get("how_to_start", "Email Support@sportybella.com with your order number and we'll take care of you."))),
        ],
        f"Shipping rates, processing times and the 30-day return policy for SportyBella orders. Free US shipping over ${FREE_SHIP}.")

    build_info_page("jewelry-care", "Jewelry Care", "Make it last",
        "Simple habits that keep her jewelry game-ready for seasons, not weeks.",
        [("Care guide", paras(faq[5]["answer"]))],
        "How to care for SportyBella jewelry — protect the plating, keep the shine, make every piece last.")

    build_info_page("team-wholesale", "Team Orders & Wholesale", "Gear up the whole squad",
        "Bulk discounts for teams, plus a wholesale program for shops and organizations.",
        [("Team & bulk discounts", paras(faq[6]["answer"])),
         ("Wholesale", paras("Our wholesale program offers up to 40% off select items for your team or shop. Email Support@sportybella.com and tell us about your organization — we'll get you set up.")),
        ],
        "Team bulk discounts and the SportyBella wholesale program — up to 40% off select items for teams and shops.",
        cta=("Shop Team Gifts", "../collections/gifts.html"))

    build_info_page("contact", "Contact Us", "We're real people",
        "Questions about an order, a custom piece, or a team discount — we answer every message.",
        [("Email", '<p><a href="mailto:Support@sportybella.com"><strong>Support@sportybella.com</strong></a></p>'),
         ("Custom jewelry", paras(faq[3]["answer"])),
         ("Orders & returns", paras("Include your order number and we'll sort it out — see our Shipping & Returns page for the full policy.")),
        ],
        "Contact SportyBella — orders, custom jewelry requests, team discounts and wholesale.",
        cta=("Shipping & Returns", "shipping-returns.html"))

# ---------------------------------------------------------------- product pages
def build_product(p, root="../"):
    images = p.get("images") or []
    main = images[0]["src"] if images else ""
    sale = on_sale(p)
    price_html = (
        f'{money(p["price"])} <span class="was">{money(p["compare_at_price"])}</span> <span class="badge-sale save">Save {money(float(p["compare_at_price"]) - float(p["price"]))}</span>'
        if sale else money(p["price"]))

    thumbs = "".join(
        f'<button type="button" data-thumb="{img(im["src"], 1000)}" aria-current="{"true" if i == 0 else "false"}" aria-label="View image {i+1} of {e(p["title"])}">'
        f'<img src="{img(im["src"], 160)}" alt="" width="160" height="160" loading="lazy"></button>'
        for i, im in enumerate(images[:6]))

    rating_html = ""
    if p.get("rating"):
        rating_html = f'<a class="pdp-rating" href="#pdp-reviews"><span class="stars" aria-hidden="true">{STAR}</span> <strong>{p["rating"]:g}</strong> ({p["rating_count"]} reviews)</a>'
    else:
        rating_html = f'<a class="pdp-rating" href="{root}index.html#reviews"><span class="stars" aria-hidden="true">{STAR}</span> <strong>{AGG["rating"]:g}</strong> store rating &middot; {AGG["review_count"]:,} reviews</a>'

    options_html = ""
    for opt in (p.get("options") or []):
        vals = opt.get("values") or []
        if len(vals) < 2: continue
        pills = "".join(
            f'<label class="pill"><input type="radio" name="opt-{e(opt["name"])}" value="{e(v)}" {"checked" if i == 0 else ""}>{e(v)}</label>'
            for i, v in enumerate(vals))
        options_html += f"""
      <fieldset class="option-group">
        <legend>{e(opt['name'])}</legend>
        <div class="pill-grid">{pills}</div>
      </fieldset>"""

    perso_html = ""
    if p.get("personalizable"):
        perso_html = f"""
      <div class="field">
        <label for="perso">Name or number <span style="color:var(--muted);font-weight:500">(free engraving)</span></label>
        <input type="text" id="perso" maxlength="12" placeholder="e.g. Logan or 07" autocomplete="off">
        <p class="hint">Engraved by hand in Massachusetts &mdash; adds 1&ndash;3 days before shipping. Personalized items are final sale.</p>
      </div>"""

    def clean_feature(f):
        f = re.sub(r"^[^A-Za-z0-9$\"']+", "", f).strip()  # strip emoji/mojibake bullet prefixes
        return f
    feats = [clean_feature(f) for f in (p.get("features") or []) if clean_feature(f)]
    desc = p.get("description") or ""
    # emoji-bulleted descriptions (e.g. "🥍 Unisex 🥍 Adjustable ...") → real bullets
    if not feats and len(re.findall(r"[\U0001F000-\U0001FAFF☀-➿]", desc)) >= 2:
        segs = [s.strip(" -–") for s in re.split(r"[\U0001F000-\U0001FAFF☀-➿]+", desc) if s.strip()]
        feats = [s for s in segs if len(s) < 60]
        long_segs = [s for s in segs if len(s) >= 60]
        desc = " ".join(long_segs) if long_segs else desc
    desc = re.sub(r"\s+", " ", EMOJI_RE.sub(" ", desc)).strip()
    features = "".join(f"<li>{e(f)}</li>" for f in feats)

    others = [x for x in CARD_ORDER if x["handle"] != p["handle"] and (x.get("sport") == p.get("sport") or not p.get("sport"))][:3]
    if len(others) < 3:
        others += [x for x in CARD_ORDER if x["handle"] != p["handle"] and x not in others][:3 - len(others)]
    pairs = "".join(product_card(x, root) for x in others[:3])

    pq = [q for q in QUOTES if q.get("product_handle") == p["handle"]][:4]
    reviews_html = ""
    if pq:
        rc = "".join(f"""
        <figure class="review-card">
          <span class="stars" aria-hidden="true">{STAR*5}</span><span class="sr-only">5 out of 5 stars</span>
          <blockquote>&ldquo;{e(q['body'])}&rdquo;</blockquote>
          <figcaption>{e(q['reviewer'])} <span class="review-verified">{CHECK} Verified buyer</span></figcaption>
        </figure>""" for q in pq)
        reviews_html = f"""
    <section class="section section--tint" id="pdp-reviews" aria-labelledby="pr-h">
      <div class="wrap">
        <div class="section-head"><h2 id="pr-h" class="display" style="font-size:var(--fs-lg)">What buyers say</h2></div>
        <div class="review-rail">{rc}</div>
      </div>
    </section>"""

    page = head(f"{p['title']} — SportyBella",
                (desc or f"{p['title']} — handmade sports jewelry from SportyBella."), root)
    page += header(root)
    page += f"""
<main id="main-content" tabindex="-1">
  <div class="wrap">
    <nav class="breadcrumbs" aria-label="Breadcrumb">
      <ol>
        <li><a href="{root}index.html">Home</a></li>
        {'<li><a href="' + root + 'collections/' + e(p['sport']) + '.html">' + e(p['sport'].replace('-', ' ').title()) + '</a></li>' if p.get('sport') and p['sport'] in [c['handle'] for c in COLLECTIONS] else ''}
        <li aria-current="page">{e(p['title'])}</li>
      </ol>
    </nav>
    <div class="pdp-grid">
      <div class="pdp-media">
        <div class="pdp-main-img">
          <img id="pdp-img" src="{img(main, 1000)}" srcset="{srcset(main, [520, 760, 1000, 1300])}"
               sizes="(min-width:1200px) 630px, (min-width:880px) 52vw, 94vw" alt="{e(images[0].get('alt') or p['title'] if images else p['title'])}"
               width="1000" height="1000" fetchpriority="high">
        </div>
        <div class="pdp-thumbs">{thumbs}</div>
      </div>
      <div class="pdp-info">
        <h1>{e(p['title'])}</h1>
        {rating_html}
        <p class="pdp-price">{price_html}</p>
        {options_html}
        {perso_html}
        <div class="buy-box">
          <div class="qty-row">
            <div class="qty">
              <button type="button" data-q="-1" aria-label="Decrease quantity">&minus;</button>
              <input id="pdp-qty" inputmode="numeric" value="1" aria-label="Quantity" readonly>
              <button type="button" data-q="1" aria-label="Increase quantity">+</button>
            </div>
            <button class="btn btn--big" style="flex:1" type="button" id="pdp-atc">Add to Bag &mdash; <span data-atc-price>{money(p['price'])}</span></button>
          </div>
          <div class="express-row" aria-label="Express checkout options">
            <button class="express-btn express-btn--shoppay" type="button">Shop<span style="font-weight:400">Pay</span></button>
            <button class="express-btn express-btn--paypal" type="button">PayPal</button>
            <button class="express-btn express-btn--gpay" type="button">G&nbsp;Pay</button>
          </div>
        </div>
        <div class="ship-facts">
          <p class="ship-fact">{CHECK} <span><strong>Free US shipping over ${FREE_SHIP}</strong> &mdash; standard shipping from $3.99</span></p>
          <p class="ship-fact">{CHECK} <span><strong>Ships in 1&ndash;3 business days</strong> &mdash; handmade to order in Massachusetts</span></p>
          <p class="ship-fact">{CHECK} <span><strong>30-day returns</strong> &amp; 100% money-back guarantee</span></p>
        </div>
        <div class="pdp-desc">
          <h2>About this piece</h2>
          <p>{e(desc)}</p>
          {f'<ul>{features}</ul>' if features else ''}
        </div>
      </div>
    </div>
  </div>

  <section class="section" aria-labelledby="pw-h">
    <div class="wrap">
      <div class="section-head"><h2 id="pw-h" class="display" style="font-size:var(--fs-lg)">Complete the gift</h2></div>
      <div class="product-grid" style="grid-template-columns:repeat(3,1fr)">{pairs}</div>
    </div>
  </section>
  {reviews_html}
</main>

<div class="sticky-atc" data-show="false">
  <div>
    <span class="s-price" data-atc-price>{money(p['price'])}</span>
    <span class="s-title">{e(p['title'])}</span>
  </div>
  <button class="btn" type="button" id="pdp-atc-sticky">Add to Bag</button>
</div>

<script>
(function() {{
  var HANDLE = {json.dumps(p['handle'])};
  var qtyEl = document.getElementById('pdp-qty');
  document.querySelectorAll('[data-q]').forEach(function(b) {{
    b.addEventListener('click', function() {{
      var v = Math.max(1, parseInt(qtyEl.value, 10) + parseInt(b.getAttribute('data-q'), 10));
      qtyEl.value = v;
      var unit = {json.dumps(float(p['price']))};
      document.querySelectorAll('[data-atc-price]').forEach(function(el) {{
        el.textContent = '$' + (unit * v).toFixed(2);
      }});
    }});
  }});
  document.querySelectorAll('.pdp-thumbs button').forEach(function(t) {{
    t.addEventListener('click', function() {{
      document.getElementById('pdp-img').src = t.getAttribute('data-thumb');
      document.getElementById('pdp-img').srcset = '';
      document.querySelectorAll('.pdp-thumbs button').forEach(function(x) {{ x.setAttribute('aria-current', 'false'); }});
      t.setAttribute('aria-current', 'true');
    }});
  }});
  function variantString() {{
    var parts = [];
    document.querySelectorAll('.option-group').forEach(function(g) {{
      var checked = g.querySelector('input:checked');
      if (checked) parts.push(checked.value);
    }});
    return parts.join(' / ');
  }}
  function add() {{
    var perso = document.getElementById('perso');
    window.SB_ADD(HANDLE, {{
      qty: parseInt(qtyEl.value, 10),
      variant: variantString(),
      personalization: perso ? perso.value.trim() : ''
    }});
  }}
  document.getElementById('pdp-atc').addEventListener('click', add);
  document.getElementById('pdp-atc-sticky').addEventListener('click', add);
  var buyBox = document.querySelector('.buy-box');
  var sticky = document.querySelector('.sticky-atc');
  if ('IntersectionObserver' in window) {{
    new IntersectionObserver(function(en) {{
      sticky.setAttribute('data-show', String(!en[0].isIntersecting));
    }}, {{ rootMargin: '-60px 0px 0px 0px' }}).observe(buyBox);
  }}
}})();
</script>
"""
    page += footer(root)
    outdir = ROOT / "products"
    outdir.mkdir(exist_ok=True)
    (outdir / f"{p['handle']}.html").write_text(page)

# ---------------------------------------------------------------- build all
build_home()

sport_titles = {c["handle"]: (c.get("display_title") or c["title"]) for c in COLLECTIONS}
for c in COLLECTIONS:
    slug = c["handle"]
    items = [p for p in CARD_ORDER if p.get("sport") == slug] or CARD_ORDER[:8]
    title = sport_titles[slug]
    build_collection(slug, f"{title} Jewelry & Gifts",
                     f"Handmade {title.lower()} bracelets, necklaces and team gifts — personalized for her sport.", items)

build_collection("all", "All Products", "Every handmade piece — shop by sport, type or price.", CARD_ORDER + [HERO_PRODUCT])
build_collection("sale", "Sale", "Real markdowns on team favorites — while stock lasts.", [p for p in CARD_ORDER if on_sale(p)])
build_collection("personalized", "Personalized Gifts", "Add her name, initial or jersey number — engraved by hand in Massachusetts.", [p for p in CARD_ORDER + [HERO_PRODUCT] if p["personalizable"]])
build_collection("gifts", "Team Gifts & Bundles", "Gift sets and bundles for players, coaches and team moms — bulk discounts available.", [p for p in CARD_ORDER if is_gift(p)])
for slug in TYPE_MAP:
    label = slug.replace("-", " ").title()
    build_collection(f"type-{slug}", label, f"Handmade {label.lower()} for every sport she plays.",
                     [p for p in CARD_ORDER if p["type_slug"] == slug] or CARD_ORDER[:6])

for p in PRODUCTS + [HERO_PRODUCT]:
    build_product(p)

build_info_pages()

pages = 1 + len(COLLECTIONS) + 5 + len(TYPE_MAP) + len(PRODUCTS) + 1 + 5
print(f"Built {pages} pages + js/catalog.js")
