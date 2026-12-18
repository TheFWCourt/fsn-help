#!/usr/bin/env python3
"""Build the Family Shopping Network help site.

One codebase, one translation file per language:
  site/config.json        settings shared by every language (languages, email, free list cap, App Store links)
  site/i18n/<lang>.json   every word on the site, one file per language
  site/build.py           this script: the page layouts

English pages are written to the repository root (index.html, privacy.html, ...), so the
addresses the app and App Store Connect already use keep working. Other languages go in
their own folder (es/, fr/). A key missing from a translation falls back to English.

Run:  python3 site/build.py        (from the repository root; standard library only)

To add a language, copy site/i18n/en.json to site/i18n/<code>.json, translate the values,
and add the code to "languages" in site/config.json. Screenshots named img/<code>-*.jpg and
img/g-<code>-*.jpg are used when they exist; otherwise the English ones are shown.
"""
import html
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CFG = json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8"))
LANGS = CFG["languages"]
DEFAULT = CFG["default_language"]


def load(lang):
    return json.load(open(os.path.join(HERE, "i18n", lang + ".json"), encoding="utf-8"))


def merge(base, over):
    """English is the base; a translation only overrides the keys it has."""
    if isinstance(base, dict) and isinstance(over, dict):
        out = dict(base)
        for k, v in over.items():
            out[k] = merge(base.get(k), v) if k in base else v
        return out
    return base if over in (None, "") and base not in (None, "") else over


EN = load(DEFAULT)
T = {l: (EN if l == DEFAULT else merge(EN, load(l))) for l in LANGS}


def num(n, lang):
    s = f"{n:,}"
    return s.replace(",", T[lang]["meta"].get("thousands", ","))


def fill(s, lang):
    return (s.replace("{free_cap}", str(CFG["free_cap"]))
             .replace("{barcodes}", num(CFG["built_in_barcodes"], lang))
             .replace("{relay_days}", str(CFG["relay_days"]))
             .replace("{recipes}", str(CFG["free_recipes"]))
             .replace("{email}", CFG["email"]))


def md(s, lang):
    """Escape, then allow **bold** and [text](link) in translation strings."""
    s = html.escape(fill(s, lang), quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)

    def link(m):
        href = m.group(2)
        ext = href.startswith("http")
        return f'<a href="{html.escape(href)}"' + (' rel="noopener"' if ext else "") + f">{m.group(1)}</a>"
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, s)


def esc(s, lang):
    return html.escape(fill(s, lang))


def prefix(lang):
    return "" if lang == DEFAULT else "../"


def page_url(lang, page):
    name = "" if page == "index" else page + ".html"
    return CFG["base_url"] + ("" if lang == DEFAULT else lang + "/") + name


def img(lang, name):
    """Screenshot for this language, or the English one if there isn't one yet."""
    p = name.replace("{l}", lang)
    if not os.path.exists(os.path.join(ROOT, "img", p)):
        p = name.replace("{l}", DEFAULT)
    return prefix(lang) + "img/" + p


CSS = open(os.path.join(HERE, "site.css"), encoding="utf-8").read()

# Runs before the page draws. A #es or #fr on any address (the app and old links use these),
# or a choice saved from the language selector, opens that language. On the English pages
# only, a first visit follows the browser's language. Anything unsupported stays English.
# Privacy and Terms skip that browser guess while any translation of them still carries
# legal_note (waiting for a human check), so the links in the app and the App Store
# open the English text.
LANG_JS = """(function(){var L=%s,D="%s",cur="%s",page="%s",up="%s",auto=%s;
function go(l){location.replace(up+(l===D?"":l+"/")+page+location.search)}
var h=(location.hash||"").slice(1).toLowerCase(),s=null;try{s=localStorage.getItem("fsn-lang")}catch(e){}
if(L.indexOf(h)>-1){try{localStorage.setItem("fsn-lang",h)}catch(e){}if(h!==cur)go(h);return}
if(cur!==D)return;
if(s&&L.indexOf(s)>-1){if(s!==cur)go(s);return}
if(!auto)return;
var n=((navigator.languages&&navigator.languages[0])||navigator.language||D).slice(0,2).toLowerCase();
if(n!==cur&&L.indexOf(n)>-1)go(n)})();
document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest("[data-setlang]");if(a){try{localStorage.setItem("fsn-lang",a.getAttribute("data-setlang"))}catch(x){}}});"""

NAV = ["index", "features", "how-it-works", "questions", "support", "privacy"]
FOOT = ["whats-new", "terms", "privacy", "support"]


def store_buttons(lang):
    c = T[lang]["common"]
    out = []
    if CFG.get("app_store_url"):
        out.append(f'<a class="btn" href="{html.escape(CFG["app_store_url"])}">{esc(c["store_get"], lang)}</a>')
    if CFG.get("mac_app_store_url"):
        out.append(f'<a class="btn" href="{html.escape(CFG["mac_app_store_url"])}">{esc(c["store_get_mac"], lang)}</a>')
    if not out:
        out.append(f'<span class="btn soft">{esc(c["store_soon"], lang)}</span>')
    return '<div class="btns">' + "".join(out) + "</div>"


def shell(lang, page, body):
    t, c = T[lang], T[lang]["common"]
    p = t[page]
    up = prefix(lang)
    fname = "index.html" if page == "index" else page + ".html"
    alts = "".join(f'<link rel="alternate" hreflang="{T[l]["meta"]["html_lang"]}" href="{page_url(l, page)}">' for l in LANGS)
    alts += f'<link rel="alternate" hreflang="x-default" href="{page_url(DEFAULT, page)}">'
    nav = "".join(
        f'<a href="{"index.html" if n == "index" else n + ".html"}"' + (' class="on" aria-current="page"' if n == page else "") + f">{esc(c['nav'][n], lang)}</a>"
        for n in NAV)
    langs = '<span class="sep" aria-hidden="true"> · </span>'.join(
        (f'<b aria-current="true" lang="{T[l]["meta"]["html_lang"]}">{html.escape(T[l]["meta"]["name"])}</b>' if l == lang else
         f'<a href="{up}{"" if l == DEFAULT else l + "/"}{fname}" hreflang="{T[l]["meta"]["html_lang"]}" lang="{T[l]["meta"]["html_lang"]}" data-setlang="{l}">{html.escape(T[l]["meta"]["name"])}</a>')
        for l in LANGS)
    foot = " · ".join(f'<a href="{n}.html">{esc(c["nav"][n], lang)}</a>' for n in FOOT)
    unchecked = page in CFG.get("legal_pages", []) and any(T[l]["common"].get("legal_note") for l in LANGS if l != DEFAULT)
    js = LANG_JS % (json.dumps(LANGS), DEFAULT, lang, "" if page == "index" else fname, up, "false" if unchecked else "true")
    return f"""<!doctype html>
<html lang="{t['meta']['html_lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(p['title'], lang)}</title>
<meta name="description" content="{esc(p['description'], lang)}">
<link rel="canonical" href="{page_url(lang, page)}">{alts}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(c['site_name'], lang)}">
<meta property="og:title" content="{esc(p['title'], lang)}">
<meta property="og:description" content="{esc(p['description'], lang)}">
<meta property="og:locale" content="{t['meta']['og_locale']}">
<meta property="og:image" content="{CFG['base_url']}img/icon/fsn-512.png">
<meta name="theme-color" content="#fbfaff">
<link rel="icon" type="image/png" sizes="32x32" href="{up}img/icon/fsn-32.png">
<link rel="apple-touch-icon" href="{up}img/icon/fsn-180.png">
<script>{js}</script>
<style>{CSS}</style>
</head>
<body class="p-{page}">
<header>
<a class="brand" href="index.html"><img src="{up}img/icon/fsn-64.png" width="32" height="32" alt=""><span>{esc(c['site_name'], lang)}</span></a>
<nav aria-label="{esc(c['menu_label'], lang)}">{nav}</nav>
<p class="langs" aria-label="{esc(c['language_label'], lang)}">{langs}</p>
</header>
<main>
{body}
</main>
<footer><span>{esc(c['footer_by'], lang)} · <a href="mailto:{CFG['email']}">{CFG['email']}</a></span><span>{foot}</span></footer>
</body>
</html>
"""


def legal_note(lang):
    c = T[lang]["common"]
    if lang == DEFAULT or not c.get("legal_note"):
        return ""
    return f'<p class="legal">{md(c["legal_note"], lang)} <a href="../{{fname}}" data-setlang="{DEFAULT}">{esc(c["legal_note_link"], lang)}</a></p>'


def p_index(lang):
    p = T[lang]["index"]
    cards = "".join(f'<div class="card"><b>{esc(x["b"], lang)}</b><span>{esc(x["s"], lang)}</span></div>' for x in p["cards"])
    return f"""<h1 class="c">{esc(p['h1'], lang)}</h1>
<p class="sub c">{esc(p['sub'], lang)}</p>
{store_buttons(lang)}
<div class="shots"><img class="ph" src="{img(lang, '{l}-list.jpg')}" alt="{esc(p['shot_list'], lang)}"><img class="mac" src="{img(lang, '{l}-mac.jpg')}" alt="{esc(p['shot_mac'], lang)}"><img class="ph" src="{img(lang, '{l}-send.jpg')}" alt="{esc(p['shot_send'], lang)}"></div>
<div class="cards">{cards}</div>
<section class="plans"><h2>{esc(p['plans_h'], lang)}</h2><p>{esc(p['plans_p'], lang)}</p><p><a class="btn soft" href="features.html">{esc(p['plans_link'], lang)}</a></p></section>
<div class="ai"><b>{esc(p['ai_b'], lang)}</b> {esc(p['ai_p'], lang)}</div>"""


def p_features(lang):
    p = T[lang]["features"]

    def lst(items):
        return '<ul class="feat">' + "".join(f'<li><b>{esc(x["b"], lang)}</b><span>{esc(x["s"], lang)}</span></li>' for x in items) + "</ul>"

    def gal(shots, free):
        out = []
        for s in shots:
            name = (f"g-{{l}}-{s['img']}.jpg") if free else s["img"] + ".jpg"
            small = img(lang, name)
            big = small.replace("img/", "img/big/", 1)
            out.append(f'<figure><a href="{big}"><img src="{small}" alt="{esc(s["cap"], lang)}" loading="lazy"></a><figcaption>{esc(s["cap"], lang)}</figcaption></figure>')
        return '<div class="gal">' + "".join(out) + "</div>"
    return f"""<h1>{esc(p['h1'], lang)}</h1>
<p class="sub">{esc(p['sub'], lang)}</p>
<span class="tag free">{esc(p['free_tag'], lang)}</span>
<h2>{esc(p['free_h'], lang)}</h2>
{lst(p['free'])}
{gal(p['free_shots'], True)}
<span class="tag full">{esc(p['full_tag'], lang)}</span>
<h2>{esc(p['full_h'], lang)}</h2>
{lst(p['full'])}
{gal(p['full_shots'], False)}
<p class="small">{esc(p['full_shots_note'], lang)}</p>
<section class="plans"><h2>{esc(p['price_h'], lang)}</h2><p>{esc(p['price_p'], lang)}</p>{store_buttons(lang)}</section>"""


def p_how(lang):
    p = T[lang]["how-it-works"]
    out = [f"<h1>{esc(p['h1'], lang)}</h1>", f'<p class="sub">{esc(p["sub"], lang)}</p>']
    for g in p["guides"]:
        tag = f' <span class="tag full">{esc(g["tag"], lang)}</span>' if g.get("tag") else ""
        out.append(f'<section class="guide"><h2>{esc(g["h"], lang)}{tag}</h2><ol class="steps">'
                   + "".join(f"<li>{md(s, lang)}</li>" for s in g["steps"]) + "</ol>"
                   + (f'<p class="small">{esc(g["note"], lang)}</p>' if g.get("note") else "") + "</section>")
    return "\n".join(out)


def p_questions(lang):
    p = T[lang]["questions"]
    topics = "".join(f'<button class="card" type="button" data-cat="{x["cat"]}"><b>{esc(x["b"], lang)}</b><span>{esc(x["s"], lang)}</span></button>' for x in p["topics"])
    items = "".join(f'<details data-cat="{x["cat"]}"><summary>{esc(x["q"], lang)}</summary><p>{md(x["a"], lang)}</p></details>' for x in p["items"])
    ctx = json.dumps(fill(p["ask_context"], lang))
    say = json.dumps(T[lang]["meta"]["ai_answer_language"])
    subj = json.dumps(p["ask_mail_subject"])
    email = CFG["email"]
    return f"""<h1>{esc(p['h1'], lang)}</h1>
<p class="sub">{esc(p['sub'], lang)}</p>
<input type="search" class="qs" placeholder="{esc(p['search_placeholder'], lang)}" aria-label="{esc(p['search_placeholder'], lang)}">
<div class="cards topics">{topics}</div>
<div class="faq">{items}</div>
<p class="none small" hidden>{esc(p['none'], lang)}</p>
<div class="ask"><h2>{esc(p['ask_h'], lang)}</h2><p>{esc(p['ask_p'], lang)}</p>
<textarea class="qt" placeholder="{esc(p['ask_placeholder'], lang)}" aria-label="{esc(p['ask_h'], lang)}"></textarea>
<div class="row"><a class="btn" data-ai="claude" target="_blank" rel="noopener" href="https://claude.ai/new">{esc(p['ask_claude'], lang)}</a><a class="btn" data-ai="gpt" target="_blank" rel="noopener" href="https://chatgpt.com/">{esc(p['ask_gpt'], lang)}</a><a class="btn soft" data-ai="mail" href="mailto:{email}">{esc(p['ask_mail'], lang)}</a><button class="btn soft" data-ai="copy" type="button" data-done="{esc(p['ask_copied'], lang)}">{esc(p['ask_copy'], lang)}</button></div>
<p class="small">{esc(p['ask_small'], lang)}</p>
<p class="small"><a href="support.html">{esc(p['help_link'], lang)}</a></p></div>
<script>(function(){{var CTX={ctx},SAY={say},SUBJ={subj},M="{email}",d=document;
function q(){{return d.querySelector('.qt').value.trim()}}
function text(){{return CTX+'Please answer in plain words, in '+SAY+'. My question: '+q()}}
function links(){{var e=encodeURIComponent(text());d.querySelector('[data-ai=claude]').href='https://claude.ai/new?q='+e;d.querySelector('[data-ai=gpt]').href='https://chatgpt.com/?q='+e;d.querySelector('[data-ai=mail]').href='mailto:'+M+'?subject='+encodeURIComponent(SUBJ)+'&body='+encodeURIComponent(q())}}
function filter(){{var s=d.querySelector('.qs').value.toLowerCase().trim(),c=d.querySelector('.topics .card.on'),cat=c&&c.getAttribute('data-cat'),n=0,ds=d.querySelectorAll('.faq details');for(var i=0;i<ds.length;i++){{var ok=(!cat||ds[i].getAttribute('data-cat')===cat)&&(!s||ds[i].textContent.toLowerCase().indexOf(s)>-1);ds[i].hidden=!ok;if(ok)n++}}d.querySelector('.none').hidden=n>0}}
d.addEventListener('input',function(e){{if(e.target.classList.contains('qt'))links();if(e.target.classList.contains('qs'))filter()}});
d.addEventListener('click',function(e){{var c=e.target.closest('.topics .card');if(c){{var on=c.classList.contains('on'),all=d.querySelectorAll('.topics .card');for(var i=0;i<all.length;i++){{all[i].classList.remove('on');all[i].setAttribute('aria-pressed','false')}}if(!on){{c.classList.add('on');c.setAttribute('aria-pressed','true')}}filter();return}}
var b=e.target.closest('[data-ai=copy]');if(b){{var t=text(),o=b.textContent;(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(function(){{b.textContent=b.getAttribute('data-done');setTimeout(function(){{b.textContent=o}},1500)}},function(){{}})}}}});
links()}})();</script>"""


def sections(lang, secs):
    return "".join(f'<h2>{esc(s["h"], lang)}</h2><p>{md(s["p"], lang)}</p>' for s in secs)


def ai_box(lang, p):
    return f'<div class="ai box"><h2>{esc(p["ai_h"], lang)}</h2><p>{esc(p["ai_p"], lang)}</p><p class="say">{esc(p["ai_say"], lang)}</p><p class="small">{esc(p["ai_small"], lang)}</p></div>'


def p_support(lang):
    p = T[lang]["support"]
    return f"""<div class="doc"><h1>{esc(p['h1'], lang)}</h1>
<p>{md(p['intro'], lang)}</p>
{ai_box(lang, p)}
{sections(lang, p['sections'])}
<p class="small"><a href="privacy.html">{esc(T[lang]['common']['nav']['privacy'], lang)}</a> · <a href="terms.html">{esc(T[lang]['common']['nav']['terms'], lang)}</a> · <a href="questions.html">{esc(T[lang]['common']['nav']['questions'], lang)}</a></p></div>"""


def p_whats_new(lang):
    p = T[lang]["whats-new"]
    items = "".join(f'<div class="log"><b>{esc(x["b"], lang)}</b>{esc(x["p"], lang)}</div>' for x in p["items"])
    return f'<h1>{esc(p["h1"], lang)}</h1>{items}'


def p_legal(lang, page):
    p = T[lang][page]
    fname = page + ".html"
    note = legal_note(lang).replace("{fname}", fname)
    box = ai_box(lang, p) if "ai_h" in p else ""
    return f"""<div class="doc"><h1>{esc(p['h1'], lang)}</h1>
<p class="small">Featherworks · {esc(p['date'], lang)}</p>
{note}
<p>{md(p['intro'], lang)}</p>
{box}
{sections(lang, p['sections'])}</div>"""


BODY = {
    "index": p_index,
    "features": p_features,
    "how-it-works": p_how,
    "questions": p_questions,
    "support": p_support,
    "whats-new": p_whats_new,
    "privacy": lambda l: p_legal(l, "privacy"),
    "terms": lambda l: p_legal(l, "terms"),
}


def gallery_redirect():
    """Old address: the gallery moved into Features. Keeps the language from the old #fr / #es links."""
    t = EN["gallery"]
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(t['title'])}</title><link rel="canonical" href="{page_url(DEFAULT, 'features')}">
<meta name="robots" content="noindex">
<script>var h=(location.hash||"").slice(1),L={json.dumps(LANGS)};location.replace((L.indexOf(h)>0?h+"/":"")+"features.html"+(L.indexOf(h)>-1?"#"+h:""));</script>
<meta http-equiv="refresh" content="0; url=features.html"></head>
<body><p>{html.escape(t['moved'])} <a href="features.html">features.html</a></p></body></html>
"""


def sitemap():
    rows = []
    for page in CFG["pages"]:
        for l in LANGS:
            alts = "".join(f'<xhtml:link rel="alternate" hreflang="{T[a]["meta"]["html_lang"]}" href="{page_url(a, page)}"/>' for a in LANGS)
            rows.append(f"<url><loc>{page_url(l, page)}</loc>{alts}</url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n")


def main():
    written = []
    for lang in LANGS:
        folder = ROOT if lang == DEFAULT else os.path.join(ROOT, lang)
        os.makedirs(folder, exist_ok=True)
        for page in CFG["pages"]:
            name = "index.html" if page == "index" else page + ".html"
            with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                f.write(shell(lang, page, BODY[page](lang)))
            written.append(os.path.relpath(os.path.join(folder, name), ROOT))
    with open(os.path.join(ROOT, "gallery.html"), "w", encoding="utf-8") as f:
        f.write(gallery_redirect())
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(sitemap())
    print(f"Wrote {len(written)} pages in {len(LANGS)} languages, plus gallery.html and sitemap.xml")


if __name__ == "__main__":
    main()
