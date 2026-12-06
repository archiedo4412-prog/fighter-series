"""Generate a self-contained website per business into ./sites/<slug>/index.html.

Run:  python3 build.py
"""
import html
import json
import re
from pathlib import Path
from urllib.parse import quote_plus

from data import BUSINESSES
from icons import icon

ROOT = Path(__file__).parent
OUT = ROOT / "sites"
CSS = (ROOT / "site.css").read_text()
JS = (ROOT / "site.js").read_text()

e = html.escape


def lum(hex_):
    r, g, b = (int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5))
    f = lambda c: c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4
    return .2126 * f(r) + .7152 * f(g) + .0722 * f(b)


RATING = [5.0]


def stars(cls="stars"):
    """Five stars with the unearned ones dimmed (rounded to the nearest whole star)."""
    full = round(RATING[0])
    dim = icon("star").replace('class="ic"', 'class="ic" style="opacity:.28"')
    return f'<span class="{cls}" role="img" aria-label="{RATING[0]:.1f} out of 5">' + icon("star") * full + dim * (5 - full) + "</span>"


def split_words(headline):
    """Wrap each word for the masked reveal, keeping <em> spans intact."""
    out, i = [], 0
    for m in re.finditer(r"<em>(.*?)</em>|([^\s<]+)", headline):
        if m.group(1) is not None:
            for w in m.group(1).split():
                out.append(f'<span class="w"><span style="transition-delay:{.35 + i * .07:.2f}s"><em>{w}</em></span></span>')
                i += 1
        else:
            out.append(f'<span class="w"><span style="transition-delay:{.35 + i * .07:.2f}s">{m.group(2)}</span></span>')
            i += 1
    return " ".join(out)


def page(b):
    RATING[0] = b["rating"]
    t = b["theme"]
    on_accent = "#0b0b0b" if lum(t["accent"]) > .45 else "#ffffff"
    fonts = sorted({t["display"], t["body"]})
    font_q = "&".join(f"family={f.replace(' ', '+')}:wght@400;500;600;700;800" for f in fonts)
    if "Fraunces" in fonts:
        font_q = font_q.replace("family=Fraunces:wght@400;500;600;700;800", "family=Fraunces:opsz,wght@9..144,400..800")
    if "Young Serif" in fonts:
        font_q = font_q.replace("Young+Serif:wght@400;500;600;700;800", "Young+Serif")
    if "Archivo Black" in fonts:
        font_q = font_q.replace("Archivo+Black:wght@400;500;600;700;800", "Archivo+Black")
    if "DM Serif Display" in fonts:
        font_q = font_q.replace("DM+Serif+Display:wght@400;500;600;700;800", "DM+Serif+Display")
    if "Cormorant Garamond" in fonts:
        font_q = font_q.replace("Cormorant+Garamond:wght@400;500;600;700;800", "Cormorant+Garamond:wght@500;600;700")
    display_weight = 400 if t["display"] in ("DM Serif Display", "Young Serif", "Archivo Black") else 700

    phone = b.get("phone")
    tel = f"tel:{phone.replace(' ', '')}" if phone else None
    contact_url = b.get("facebook") or b["google"]
    maps = "https://www.google.com/maps/search/?api=1&query=" + quote_plus(f'{b["name"]} {b.get("address") or b["location"]}')
    rating = f'{b["rating"]:.1f}'

    primary_cta = (f'<a class="btn btn-primary" href="{tel}">{icon("phone")} Call {e(phone)}</a>' if phone
                   else f'<a class="btn btn-primary" href="#contact">{icon("message")} Get a quote {icon("arrow", "ic go")}</a>')
    nav_cta = (f'<a class="btn btn-primary btn-sm desk" href="{tel}">{icon("phone")} Call now</a>' if phone
               else f'<a class="btn btn-primary btn-sm desk" href="#contact">Get a quote</a>')

    # ---- sections ----
    marquee_items = b["areas"] + [b["category"], f'{rating}★ on Google']
    marquee = "".join(f'<span>{e(x)} {icon(b["hero_icon"])}</span>' for x in marquee_items) * 2

    stats = "".join(
        f'<div class="stat" data-reveal style="--i:{i}"><b data-count="{e(v)}">{e(v)}</b><span>{e(l)}</span></div>'
        for i, (v, l) in enumerate(b["stats"]))

    services = "".join(
        f'<article class="card" data-reveal style="--i:{i % 3}"><span class="num">0{i + 1}</span>'
        f'<div class="ico">{icon(ic)}</div><h3>{e(h)}</h3><p>{e(p)}</p></article>'
        for i, (ic, h, p) in enumerate(b["services"]))

    callout = (f'<div class="callout" data-reveal>{icon("tag")}<p>{e(b["price_note"])}</p></div>'
               if b.get("price_note") else "")

    why = "".join(
        f'<div class="why-item" data-reveal><span class="n">0{i + 1}</span><div><h3>{e(h)}</h3><p>{e(p)}</p></div></div>'
        for i, (h, p) in enumerate(b["why"]))

    steps = '<span class="line"></span>' + "".join(
        f'<div class="step"><div class="dot"></div><h3>{e(s)}</h3></div>' for s in b["process"])

    quotes = "".join(
        f'<figure class="q" data-reveal style="--i:{i}">{icon("quote", "ic qm")}<blockquote>“{e(q[0].upper() + q[1:])}”</blockquote>'
        f'<footer>{icon("google")} Google review excerpt</footer></figure>'
        for i, q in enumerate(b["quotes"]))
    themes = "".join(f'<span class="tag">{icon("check")}{e(x)}</span>' for x in b["themes"])

    areas = "".join(f'<span class="area">{icon("pin")}{e(a)}</span>' for a in b["areas"])
    hours = "".join(f"<tr><td>{e(d)}</td><td>{e(h)}</td></tr>" for d, h in b["hours"])
    addr_line = e(b.get("address") or b["location"])

    faq = "".join(
        f'<details data-reveal><summary>{e(q)}<span class="pm">{icon("add")}</span></summary>'
        f'<div class="ans"><p>{e(a)}</p></div></details>' for q, a in b["faq"])

    clines = []
    if phone:
        clines.append(f'<a class="cline" href="{tel}">{icon("phone")}<span><small>Call or text</small><b>{e(phone)}</b></span></a>')
    if b.get("facebook"):
        clines.append(f'<a class="cline" href="{b["facebook"]}" target="_blank" rel="noopener">{icon("message")}<span><small>Message on</small><b>Facebook</b></span></a>')
    clines.append(f'<a class="cline" href="{b["google"]}" target="_blank" rel="noopener">{icon("google")}<span><small>{rating} ★ · {b["reviews"]} reviews</small><b>Google Business Profile</b></span></a>')
    clines.append(f'<a class="cline" href="{maps}" target="_blank" rel="noopener">{icon("map")}<span><small>Find us</small><b>{addr_line}</b></span></a>')

    form_btn = "Send via SMS" if phone else "Prepare my message"
    form_note = ("Opens your phone's messages app with your details filled in." if phone
                 else "We'll copy your message and open their profile so you can paste and send it.")

    cfg = {
        "name": b["name"], "phone": phone, "tz": b["tz"], "open": b.get("open"),
        "effect": b["effect"], "accent": t["accent"], "accent2": t["accent2"], "ink": t["ink"],
        "contactUrl": contact_url,
    }
    status = '<span class="status" hidden><i></i><span></span></span>' if b.get("open") else ""

    ld = {
        "@context": "https://schema.org", "@type": "LocalBusiness", "name": b["name"],
        "description": b["intro"], "areaServed": b["areas"],
        "aggregateRating": {"@type": "AggregateRating", "ratingValue": b["rating"], "reviewCount": b["reviews"]},
    }
    if phone:
        ld["telephone"] = phone
    if b.get("address"):
        ld["address"] = b["address"]

    chip3 = b["stats"][2]
    return f"""<!DOCTYPE html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(b["name"])} | {e(b["category"])} | {e(b["location"])}</title>
<meta name="description" content="{e(b["intro"])}">
<meta name="theme-color" content="{t["bg"]}">
<meta property="og:title" content="{e(b["name"])} | {e(b["tagline"])}">
<meta property="og:description" content="{e(b["intro"])}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='16' fill='{quote_plus(t["accent"])}'/%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?{font_q}&display=swap" rel="stylesheet">
<script type="application/ld+json">{json.dumps(ld)}</script>
<style>
:root{{--bg:{t["bg"]};--surface:{t["surface"]};--ink:{t["ink"]};--muted:{t["muted"]};--accent:{t["accent"]};--accent2:{t["accent2"]};--on-accent:{on_accent};
--font-display:"{t["display"]}";--font-body:"{t["body"]}";--display-weight:{display_weight};--glow-op:{".28" if t["dark"] else ".22"};color-scheme:{"dark" if t["dark"] else "light"}}}
{CSS}
</style>
</head>
<body>
<div class="loader" aria-hidden="true"><div><div class="mono">{"".join(f'<span style="animation-delay:{i*.08:.2f}s">{e(c)}</span>' for i, c in enumerate(b["short"]))}</div><div class="bar"><i></i></div></div></div>
<div class="progress"></div>

<header class="nav"><div class="wrap">
  <a href="#top" class="brand"><span class="badge"><b>{e(b["short"])}</b></span>{e(b["name"])}</a>
  <nav><ul>
    <li><a href="#services">Services</a></li><li><a href="#why">Why us</a></li><li><a href="#reviews">Reviews</a></li>
    <li><a href="#areas">Areas</a></li><li><a href="#faq">FAQ</a></li><li><a href="#contact">Contact</a></li>
  </ul></nav>
  {nav_cta}
  <button class="menu-btn" aria-label="Menu">{icon("menu")}</button>
</div></header>

<main id="top">
<section class="hero">
  <canvas aria-hidden="true"></canvas><div class="glow g1"></div><div class="glow g2"></div>
  <div class="wrap">
    <div>
      <div class="chip-cat fade-up"><span class="dot">{icon(b["hero_icon"])}</span>{e(b["category"])} · {e(b["state"])}</div>
      <h1>{split_words(b["headline"])}</h1>
      <p class="lead fade-up d2">{e(b["intro"])}</p>
      <div class="ctas fade-up d3">{primary_cta}<a class="btn btn-ghost" href="#services">Explore services {icon("arrow", "ic go")}</a></div>
      <div class="meta fade-up d4">{stars()}<span><b style="color:var(--ink)">{rating}</b> from {b["reviews"]} Google reviews</span></div>
    </div>
    <div class="fade-up d3">
      <div class="hero-card">
        <div class="rings"><i></i><i></i><i></i></div>
        <div class="big">{icon(b["hero_icon"])}</div>
        <div class="float-chip c1">{icon("star")}<span><b>{rating} ★</b><small>Google rating</small></span></div>
        <div class="float-chip c2">{icon("pin")}<span><b>{e(b["state"])}</b><small>{e(b["location"].split(",")[0])}</small></span></div>
        <div class="float-chip c3">{icon("check")}<span><b>{e(chip3[0])}</b><small>{e(chip3[1])}</small></span></div>
      </div>
    </div>
  </div>
  <div class="scroll-cue" aria-hidden="true"></div>
</section>

<div class="marquee" aria-hidden="true"><div class="track">{marquee}</div></div>

<section class="stats"><div class="wrap"><div class="grid">{stats}</div></div></section>

<section class="services" id="services"><div class="wrap">
  <div class="head"><div data-reveal><div class="eyebrow">What we do</div><h2>Services built on <em>doing it right.</em></h2></div>
  <p data-reveal>{e(b["tagline"])}. Here's everything {e(b["name"])} can help you with.</p></div>
  <div class="grid">{services}</div>
  {callout}
</div></section>

<section class="why" id="why"><div class="wrap">
  <div class="sticky" data-reveal="left"><div class="eyebrow">Why locals choose us</div><h2>The difference is in the <em>details.</em></h2>
  <p>A {e(b["rating"] >= 4.8 and "near-perfect" or "strong")} {rating}-star reputation across {b["reviews"]} Google reviews doesn't happen by accident.</p></div>
  <div>{why}</div>
</div></section>

<section class="process"><div class="wrap">
  <div class="head"><div data-reveal><div class="eyebrow">How it works</div><h2>Simple from <em>first call</em> to finish.</h2></div></div>
  <div class="steps">{steps}</div>
</div></section>

<section class="reviews" id="reviews"><div class="wrap">
  <div class="score" data-reveal="scale">
    <div class="big">{rating}</div>
    {stars()}
    <p>Average from {b["reviews"]} Google reviews</p>
    <a class="btn" href="{b["google"]}" target="_blank" rel="noopener">{icon("google")} Read every review {icon("arrow", "ic go")}</a>
  </div>
  <div class="quotes">
    <div data-reveal><div class="eyebrow">Reviews</div><h2>Don't take <em>our</em> word for it.</h2></div>
    {quotes}
    <div class="themes" data-reveal><h3>What customers mention most</h3><div class="tags">{themes}</div>
    <p class="fine">Quotes are short excerpts from public Google reviews. Rating and review count as listed on Google, December 2026.</p></div>
  </div>
</div></section>

<section class="info" id="areas"><div class="wrap">
  <div class="panel" data-reveal><div class="radar"></div><div class="eyebrow">Service area</div><h3>Where you'll find us</h3>
    <p>Proudly local to {e(b["location"])}.</p><div class="areas">{areas}</div></div>
  <div class="panel hours" data-reveal style="--i:1"><div class="eyebrow">Hours</div><h3>When to reach us</h3><p></p>
    {status}<table>{hours}</table>
    <div class="addr">{icon("pin")}<div>{addr_line}<br><a href="{maps}" target="_blank" rel="noopener">Open in Google Maps</a></div></div></div>
</div></section>

<section class="faq" id="faq"><div class="wrap">
  <div data-reveal style="margin-bottom:30px"><div class="eyebrow">FAQ</div><h2>Good <em>questions.</em></h2></div>
  {faq}
</div></section>

<section class="contact" id="contact"><div class="wrap">
  <div class="cta-box" data-reveal="scale">
    <div><div class="eyebrow">Get in touch</div><h2>Let's get it <em>sorted.</em></h2>
      <p>Tell us what you need and we'll get back to you with a straight answer.</p>
      <div class="contact-lines">{"".join(clines)}</div></div>
    <form class="quote">
      <div class="row2"><div class="field"><input id="n" name="name" placeholder=" " required><label for="n">Your name</label></div>
      <div class="field"><input id="p" name="phone" type="tel" placeholder=" " required><label for="p">Phone</label></div></div>
      <div class="field"><input id="s" name="suburb" placeholder=" "><label for="s">Suburb</label></div>
      <div class="field"><textarea id="m" name="msg" placeholder=" " required></textarea><label for="m">What do you need done?</label></div>
      <button class="btn btn-primary" type="submit">{form_btn} {icon("arrow", "ic go")}</button>
      <p class="form-note">{form_note}</p>
    </form>
  </div>
</div></section>
</main>

<div class="big-name" aria-hidden="true" style="font-size:min(10rem,{150 / max(len(b["name"]), 8):.1f}vw)">{e(b["name"])}</div>
<footer class="site"><div class="wrap">
  <span>© {e(b["name"])} · {e(b["location"])}</span>
  <span>{rating} ★ on <a href="{b["google"]}" target="_blank" rel="noopener" style="text-decoration:underline">Google</a></span>
</div></footer>

<div class="mbar">{f'<a class="btn btn-primary" href="{tel}">{icon("phone")} Call</a>' if phone else ''}<a class="btn {'btn-ghost' if phone else 'btn-primary'}" href="#contact">{icon("message")} Quote</a></div>
<div class="toast" role="status"></div>
<script id="cfg" type="application/json">{json.dumps(cfg)}</script>
<script>{JS}</script>
</body>
</html>"""


def index_page():
    cards = []
    for i, b in enumerate(BUSINESSES):
        t = b["theme"]
        cards.append(f"""<a class="biz" href="sites/{b['slug']}/index.html" style="--a:{t['accent']};--bg:{t['bg']};--ink:{t['ink']};--i:{i}">
  <span class="n">{i + 1:02d}</span>
  <span class="ico">{icon(b['hero_icon'])}</span>
  <h2>{e(b['name'])}</h2>
  <p>{e(b['category'])}</p>
  <span class="loc">{icon('pin')}{e(b['location'])}</span>
  <span class="rt">★ {b['rating']:.1f} · {b['reviews']} Google reviews</span>
  <span class="go">View site {icon('arrow')}</span>
</a>""")
    return f"""<!DOCTYPE html><html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>10 Australian businesses without websites: concept sites</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box}}body{{margin:0;font-family:Inter,system-ui,sans-serif;background:#0b0b0f;color:#f2f2f5}}
header{{padding:90px 24px 40px;max-width:1200px;margin:auto}}h1{{font-size:clamp(2.4rem,6vw,4.6rem);letter-spacing:-.04em;line-height:1;margin:0 0 18px}}
h1 em{{font-style:normal;background:linear-gradient(90deg,#ff7a2f,#ffcc00,#20c997,#1677ff);-webkit-background-clip:text;background-clip:text;color:transparent}}
header p{{color:#a0a0ab;max-width:60ch;font-size:1.1rem}}
.grid{{max-width:1200px;margin:auto;padding:20px 24px 100px;display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:18px}}
.biz{{position:relative;display:flex;flex-direction:column;gap:8px;padding:28px;border-radius:24px;background:var(--bg);color:var(--ink);text-decoration:none;overflow:hidden;
box-shadow:inset 0 0 0 1px rgba(255,255,255,.08);transition:transform .4s cubic-bezier(.2,.8,.2,1),box-shadow .4s;opacity:0;animation:in .8s calc(var(--i)*70ms) forwards}}
@keyframes in{{from{{transform:translateY(30px)}}to{{opacity:1;transform:none}}}}
.biz:hover{{transform:translateY(-6px);box-shadow:inset 0 0 0 2px var(--a),0 30px 60px -30px var(--a)}}
.biz::after{{content:"";position:absolute;width:220px;height:220px;border-radius:50%;background:var(--a);opacity:.14;right:-80px;top:-80px;transition:transform .6s}}
.biz:hover::after{{transform:scale(1.6)}}
.n{{font-size:.8rem;opacity:.5;font-weight:600}}.ico{{width:52px;height:52px;border-radius:14px;background:var(--a);display:grid;place-items:center;color:#fff;margin:6px 0 10px}}
.ico svg{{width:26px;height:26px}}h2{{margin:0;font-size:1.4rem;letter-spacing:-.02em}}p{{margin:0;opacity:.7}}
.loc,.rt,.go{{display:flex;align-items:center;gap:6px;font-size:.88rem;opacity:.8}}.loc svg,.go svg{{width:16px;height:16px}}.go{{margin-top:12px;font-weight:600;color:var(--a);opacity:1}}
</style></head><body>
<header><h1>Ten Aussie businesses. <em>Zero websites.</em><br>Until now.</h1>
<p>Concept websites built from each business's public Google Business Profile, reviews and directory listings. Click any card to open the site.</p></header>
<main class="grid">{''.join(cards)}</main></body></html>"""


def main():
    OUT.mkdir(exist_ok=True)
    for b in BUSINESSES:
        d = OUT / b["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(page(b))
        print("built", d / "index.html")
    (ROOT / "index.html").write_text(index_page())
    print("built index.html")


if __name__ == "__main__":
    main()
