#!/usr/bin/env python3
"""Build the whole site from _src/.

Sources
  _src/template.html  the page, English text with Greek in data-el attributes
  _src/botm.json      Burgers of the Month, newest first (first entry = this month)

Output
  /index.html, /el/index.html                              home, English and Greek
  /burger-of-the-month/, /el/burger-of-the-month/          archive of every monthly burger
  /burger-of-the-month/<slug>/, same under /el/            one page per burger (a burger that came back keeps one page)
  /404.html, /el/404.html                                  page not found
  /sitemap.xml, /llms.txt

The menu in the Restaurant JSON-LD and in llms.txt is read back from the built
page, so prices and names cannot drift from what visitors see.
"""
import re, json, html, pathlib, datetime
from bs4 import BeautifulSoup

ROOT = pathlib.Path(__file__).parent
tpl = (ROOT / '_src' / 'template.html').read_text(encoding='utf-8')
BURGERS = json.loads((ROOT / '_src' / 'botm.json').read_text(encoding='utf-8'))['burgers']
FAQ = json.loads((ROOT / '_src' / 'faq.json').read_text(encoding='utf-8'))
SCHEDULE = {k: v for k, v in json.loads((ROOT / '_src' / 'schedule.json').read_text(encoding='utf-8')).items() if not k.startswith('_')}
tpl = tpl.replace('/*SCHEDULE*/{}', json.dumps(SCHEDULE, ensure_ascii=False, separators=(',', ':')))
STORIES = {k: v for k, v in json.loads((ROOT / '_src' / 'stories.json').read_text(encoding='utf-8')).items() if not k.startswith('_')}
D = 'https://www.soulbunsandballs.com'
TODAY = datetime.date.today().isoformat()

MONTHS = {
    'en': ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
    'el': ['Ιανουάριος', 'Φεβρουάριος', 'Μάρτιος', 'Απρίλιος', 'Μάιος', 'Ιούνιος', 'Ιούλιος', 'Αύγουστος', 'Σεπτέμβριος', 'Οκτώβριος', 'Νοέμβριος', 'Δεκέμβριος'],
}
MONTHS_EL_ACC = ['Ιανουάριο', 'Φεβρουάριο', 'Μάρτιο', 'Απρίλιο', 'Μάιο', 'Ιούνιο', 'Ιούλιο', 'Αύγουστο', 'Σεπτέμβριο', 'Οκτώβριο', 'Νοέμβριο', 'Δεκέμβριο']
MONTHS_SHORT = {
    'en': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
    'el': ['Ιαν', 'Φεβ', 'Μαρ', 'Απρ', 'Μάι', 'Ιουν', 'Ιουλ', 'Αυγ', 'Σεπ', 'Οκτ', 'Νοε', 'Δεκ'],
}

FLAG_GR = '<svg class="flag" viewBox="0 0 27 18" aria-hidden="true"><rect width="27" height="18" fill="#0d5eaf"/><g fill="#fff"><rect x="10" y="2" width="17" height="2"/><rect x="10" y="6" width="17" height="2"/><rect y="10" width="27" height="2"/><rect y="14" width="27" height="2"/><rect x="4" width="2" height="10"/><rect y="4" width="10" height="2"/></g></svg>'
FLAG_UK = '<svg class="flag" viewBox="0 0 60 30" aria-hidden="true"><clipPath id="t"><path d="M30 15h30v15zv15H0zH0V0zV0h30z"/></clipPath><path d="M0 0v30h60V0z" fill="#012169"/><path d="M0 0l60 30m0-30L0 30" stroke="#fff" stroke-width="6"/><path d="M0 0l60 30m0-30L0 30" clip-path="url(#t)" stroke="#C8102E" stroke-width="4"/><path d="M30 0v30M0 15h60" stroke="#fff" stroke-width="10"/><path d="M30 0v30M0 15h60" stroke="#C8102E" stroke-width="6"/></svg>'

PATHS = {'home': {'en': '/', 'el': '/el/'},
         'archive': {'en': '/burger-of-the-month/', 'el': '/el/burger-of-the-month/'}}
_top3 = ', '.join(b['name'] for b in BURGERS[:3])
META = {
 'home': {
  'en': dict(title='Soul Buns &amp; Balls | Smash Burgers in Kalamata',
    desc='Smash burgers done right. Smash burger bar in the centre of Kalamata, Tuesday–Sunday from 18:00 until sold out. Anagnostara 3 · delivery via Wolt.',
    ogdesc='Smash burgers done right. Smash burger bar in the centre of Kalamata, Tuesday–Sunday from 18:00 until sold out.'),
  'el': dict(title='Soul Buns &amp; Balls | Smash Burgers στην Καλαμάτα',
    desc='Smash burgers done right. Smash burger bar στο κέντρο της Καλαμάτας, Τρίτη–Κυριακή από τις 18:00 έως sold out. Αναγνωσταρά 3 · delivery μέσω Wolt.',
    ogdesc='Smash burgers done right. Smash burger bar στο κέντρο της Καλαμάτας, Τρίτη–Κυριακή από τις 18:00 έως sold out.'),
 },
 'archive': {
  'en': dict(title='Burger of the Month | Soul Buns &amp; Balls, Kalamata',
    desc=f'Every Burger of the Month from Soul Buns &amp; Balls in Kalamata, with photos and ingredients: {_top3} and more.',
    ogdesc='One new burger every month, served for that month only. See all of them, with ingredients.'),
  'el': dict(title='Burger του μήνα | Soul Buns &amp; Balls, Καλαμάτα',
    desc=f'Όλα τα Burgers του μήνα του Soul Buns &amp; Balls στην Καλαμάτα, με φωτογραφίες και υλικά: {_top3} και άλλα.',
    ogdesc='Ένα νέο burger κάθε μήνα, μόνο για εκείνον τον μήνα. Δες τα όλα, με τα υλικά τους.'),
 },
}
LOCALE = {'en': 'en_US', 'el': 'el_GR'}
T = {
 'en': dict(all='All burgers of the month', menu='See the full menu', h1='Burger of the Month',
            intro='Every month we make one new delicious burger, and we serve it for that month only. Here are all of them so far.',
            alt='{name}, {when} Burger of the Month at Soul Buns & Balls, Kalamata', tag='Available all {month}',
            more='More about this burger', ing='Ingredients', details='What is inside', extras='Extras', crumb='Burger of the Month'),
 'el': dict(all='Όλα τα burgers του μήνα', menu='Δες όλο το μενού', h1='Burger του μήνα',
            intro='Κάθε μήνα φτιάχνουμε ένα καινούργιο λαχταριστό burger και το σερβίρουμε μόνο εκείνον τον μήνα. Εδώ είναι όλα μέχρι σήμερα.',
            alt='{name}, Burger του μήνα {when} στο Soul Buns & Balls, Καλαμάτα', tag='Όλο τον {month}',
            more='Περισσότερα για αυτό το burger', ing='Τα υλικά', details='Τι έχει μέσα', extras='Έξτρα', crumb='Burger του μήνα'),
}

# ───────────────────────── Burger of the Month ─────────────────────────
def when(b, lang):
    y, m = b['month'].split('-')
    return f"{MONTHS[lang][int(m) - 1]} {y}"

def story_slug(b):
    """The page a burger's story lives on. A burger that came back shares the page of its first edition."""
    return b.get('story', b['slug'])

def story_key(b):
    return 'story:' + story_slug(b)

def editions(b):
    """Every month this burger was on the menu, oldest first."""
    return sorted((x for x in BURGERS if story_slug(x) == story_slug(b)), key=lambda x: x['month'])

def when_all(b, lang, short=False):
    """'February 2026' for one month, 'February & December 2026' for a burger that came back."""
    eds = editions(b)
    if len(eds) == 1:
        return when(b, lang)
    names = MONTHS_SHORT[lang] if short else MONTHS[lang]
    parts = [(names[int(x['month'][5:7]) - 1], x['month'][:4]) for x in eds]
    if len({y for _, y in parts}) == 1:
        return ' & '.join(mo for mo, _ in parts) + ' ' + parts[0][1]
    return ' & '.join(f'{mo} {y}' for mo, y in parts)

def _plain(t):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t)).strip()

# One page per burger. The newest edition stands for the page: its poster and ingredient list are the ones shown.
STORY_BURGERS = []
for _b in BURGERS:                                  # newest first
    if story_slug(_b) in STORIES and all(story_slug(x) != story_slug(_b) for x in STORY_BURGERS):
        STORY_BURGERS.append(_b)
for _b in STORY_BURGERS:
    _k = story_key(_b)
    PATHS[_k] = {'en': f"/burger-of-the-month/{story_slug(_b)}/", 'el': f"/el/burger-of-the-month/{story_slug(_b)}/"}
    META[_k] = {}
    for _l in ('en', 'el'):
        _lead = html.escape(_plain(STORIES[story_slug(_b)]['lead'][_l]), quote=True)
        _name = html.escape(_b['name'])
        if _l == 'en':
            META[_k][_l] = dict(title=f"{_name}, Burger of the Month {html.escape(when_all(_b, _l, short=True))}",
                                desc=f"{_name}, Burger of the Month {html.escape(when_all(_b, _l))} at Soul Buns &amp; Balls, Kalamata. {_lead}", ogdesc=_lead)
        else:
            META[_k][_l] = dict(title=f"{_name}, Burger του μήνα {html.escape(when_all(_b, _l, short=True))}",
                                desc=f"{_name}, Burger του μήνα {html.escape(when_all(_b, _l))} στο Soul Buns &amp; Balls, Καλαμάτα. {_lead}", ogdesc=_lead)

# Addresses that used to be pages of their own and now live on another burger's page.
# GitHub Pages has no server-side redirects, so each old address keeps a small page that forwards.
MOVED = {'the-oklahoma-original-december': 'the-oklahoma-original'}

def forward_page(lang, target, name):
    label = 'This page has moved:' if lang == 'en' else 'Η σελίδα μεταφέρθηκε:'
    return f'''<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<title>{html.escape(name)} | Soul Buns &amp; Balls</title>
<link rel="canonical" href="{D}{target}">
<meta http-equiv="refresh" content="0; url={target}">
<meta name="robots" content="noindex">
<meta name="viewport" content="width=device-width, initial-scale=1">
</head>
<body>
<p>{label} <a href="{target}">{html.escape(name)}</a></p>
<script>location.replace("{target}" + location.hash);</script>
</body>
</html>
'''

def card(b, lang, heading, current, tag='div', title=None, more=True, first=False, months=None):
    """One burger: poster on the left, month, name and ingredient chips on the right.
    first=True for the poster at the top of a page: it is fetched straight away instead of on scroll.
    months (ready HTML) replaces the single month above the name: a burger that came back shows all its months on its own page."""
    m = int(b['month'].split('-')[1])
    alt = html.escape(T[lang]['alt'].format(name=b['name'], when=when(b, lang)), quote=True)
    load = 'fetchpriority="high"' if first else 'loading="lazy"'
    img = (f'<picture><source type="image/webp" srcset="/{b["image"]}.webp">'
           f'<img src="/{b["image"]}.jpg" alt="{alt}" width="{b["w"]}" height="{b["h"]}" {load} decoding="async"></picture>')
    chips = ''.join(f'<li>{html.escape(i)}</li>' for i in b['ingredients'])
    extra = ''
    if current:
        note = b.get('note', {}).get(lang)
        if note:
            extra += f'\n          <p class="botm-note">{note}</p>'
        month = MONTHS['en'][m - 1] if lang == 'en' else MONTHS_EL_ACC[m - 1]
        extra += f'\n          <span class="tag">{T[lang]["tag"].format(month=month)}</span>'
    if more and story_slug(b) in STORIES:
        extra += f'\n          <p class="more"><a href="{PATHS[story_key(b)][lang]}">{T[lang]["more"]} <span aria-hidden="true">→</span></a></p>'
    ident = f' id="{b["slug"]}"' if tag == 'article' and more else ''
    return f'''<{tag} class="botm"{ident}>
        <figure>{img}</figure>
        <div class="text">
          <p class="eyebrow">{months or html.escape(when(b, lang))}</p>
          <{heading} class="botm-name">{html.escape(title or b["name"])}</{heading}>
          <ul class="ing">{chips}</ul>{extra}
        </div>
      </{tag}>'''

def archive_main(lang):
    t = T[lang]
    parts = []
    for i, b in enumerate(BURGERS):
        parts.append(card(b, lang, 'h2', i == 0, tag='article', first=(i == 0)))
        if i % 4 == 2 and i < len(BURGERS) - 1:
            parts.append(f'<div class="art art-{"fries" if (i // 4) % 2 == 0 else "burger"}" aria-hidden="true"></div>')
    cards = '\n      '.join(parts)
    return f'''
  <div class="wrap archive-head">
    <h1 class="page-title">{t["h1"]}</h1>
    <p>{t["intro"]}</p>
  </div>
  <div class="wrap archive-list">
      {cards}
  </div>
  <div class="wrap archive-foot"><a class="btn-outline" href="{PATHS["home"][lang]}#menu">{t["menu"]}</a></div>
'''

def story_flip(b):
    """Every second burger page is mirrored. Counted from the burger that appeared first, so a page keeps its side when new burgers are added."""
    order = sorted(STORY_BURGERS, key=lambda x: editions(x)[0]['month'])
    return order.index(b) % 2 == 1

def story_main(b, lang):
    """The page of one burger: poster and ingredients, the post text, notes on the ingredients, links to its neighbours."""
    t = T[lang]; st = STORIES[story_slug(b)]
    i = BURGERS.index(b)                            # b is the newest edition of this burger; BURGERS is newest first
    art = 'burger' if story_flip(b) else 'fries'
    def neighbour(step):                            # the month before / after, skipping months without a page of their own
        j = i + step
        while 0 <= j < len(BURGERS):
            if story_slug(BURGERS[j]) in STORIES and story_slug(BURGERS[j]) != story_slug(b):
                return BURGERS[j]
            j += step
        return None
    newer, older = neighbour(-1), neighbour(1)
    several = len(editions(b)) > 1
    months = html.escape(when_all(b, lang))
    if several:                                     # when the line has to break, the year stays with its month
        months = '&nbsp;'.join(months.rsplit(' ', 1))
    crumb_months = f'<span class="unit">{months}</span>' if several else months
    def link(x, cls, arrow_left):
        if not x: return '<span></span>'
        label = (f'← {html.escape(x["name"])}' if arrow_left else f'{html.escape(x["name"])} →')
        return f'<a href="{PATHS[story_key(x)][lang]}"{cls}>{label} <span>{when(x, lang)}</span></a>'
    notes = ''.join(f'\n      <li><strong>{html.escape(n["title"][lang], quote=False)}.</strong> {n[lang]}</li>' for n in st.get('notes', []))
    notes_html = f'\n    <h2>{t["details"]}</h2>\n    <ul class="facts">{notes}\n    </ul>' if notes else ''
    story = st.get('story')
    story_html = ''
    if story:
        paras = ''.join(f'\n    <p>{p}</p>' for p in story[lang])
        story_html = f'\n    <h2>{html.escape(story["title"][lang], quote=False)}</h2>{paras}'
    extras = st.get('extras', {}).get(lang)
    extras_html = f'\n    <p class="extras"><strong>{t["extras"]}.</strong> {extras}</p>' if extras else ''
    return f'''
  <div class="wrap archive-head">
    <p class="crumb{" wide" if several else ""}"><a href="{PATHS["archive"][lang]}">{t["crumb"]}</a> · {crumb_months}</p>
    <h1 class="story-title">{html.escape(b["name"])}</h1>
  </div>
  <div class="wrap archive-list story-card">
      {card(b, lang, 'h2', False, tag='article', title=t["ing"], more=False, first=True, months=months if several else None)}
  </div>
  <div class="story-zone">
  <div class="wrap story">
    <p class="lead">{st["lead"][lang]}</p>{story_html}{notes_html}{extras_html}
    <div class="art art-{art}" aria-hidden="true"></div>
    <div class="story-nav">
      {link(older, '', True)}
      {link(newer, ' class="next"', False)}
    </div>
    <p class="story-all"><a class="btn-outline" href="{PATHS["archive"][lang]}">{t["all"]}</a></p>
  </div>
  </div>
'''

# ───────────────────────── Page not found ─────────────────────────
# GitHub Pages serves /404.html for every address that does not exist. The Greek copy lives at /el/404.html.
PATHS['404'] = {'en': '/404.html', 'el': '/el/404.html'}
NOT_FOUND = {'en': dict(title='Page not found', text='This page does not exist or has moved.'),
             'el': dict(title='Η σελίδα δεν βρέθηκε', text='Αυτή η σελίδα δεν υπάρχει ή έχει μετακινηθεί.')}
META['404'] = {l: dict(title=f"{n['title']} | Soul Buns &amp; Balls", desc=n['text'], ogdesc=n['text']) for l, n in NOT_FOUND.items()}

def notfound_main(lang):
    t = T[lang]; n = NOT_FOUND[lang]
    return f'''
  <div class="wrap archive-head">
    <h1 class="page-title">{n["title"]}</h1>
    <p>{n["text"]}</p>
  </div>
  <div class="wrap nf-links"><a class="btn-outline" href="{PATHS["home"][lang]}#menu">{t["menu"]}</a><a class="btn-outline" href="{PATHS["archive"][lang]}">{t["all"]}</a></div>
'''

# ───────────────────────── Menu, read back from the built page ─────────────────────────
def _price(text):
    m = re.fullmatch(r'(\d+(?:[.,]\d+)?)\s*€', text.strip())
    return float(m.group(1).replace(',', '.')) if m else None

def _spans(node):
    out = []
    for sp in node.find_all('span', recursive=False):
        b = sp.find_all('b')[-1] if sp.find('b') else None
        price = _price(b.get_text()) if b else None
        full = sp.get_text(' ', strip=True)
        name = full[:full.rfind(b.get_text(strip=True))].strip() if b else full
        out.append(dict(name=name, price=price))
    return out

def parse_menu(page_html, lang):
    """→ [{'name': section, 'items': [{'name', 'desc', 'price'}]}] exactly as shown in #menu."""
    menu = BeautifulSoup(page_html, 'html.parser').select_one('#menu')
    sections = []
    for sub in menu.select('p.sub'):
        cur = dict(name=sub.get_text(strip=True), items=[]); sections.append(cur)
        for child in sub.find_next_sibling('div', class_='menu-group').find_all(recursive=False):
            cls = child.get('class', [])
            if 'inline-list' in cls:
                cur['items'] += [dict(i, desc=None) for i in _spans(child)]
            elif 'item' in cls:
                name = child.h3.get_text(strip=True)
                d = child.select_one('p.desc'); desc = d.get_text(strip=True) if d else None
                if child.select_one('.inline-list'):          # e.g. Soul Sauces: its own section
                    sections.append(dict(name=name, items=[dict(i, desc=None) for i in _spans(child.select_one('.inline-list'))]))
                    continue
                if child.select_one('a[href="#botm"]'):       # the monthly special
                    b = BURGERS[0]
                    cur['items'].append(dict(name=name, price=None, desc=f"{desc}. {when(b, lang)}: {b['name']} ({', '.join(b['ingredients'])})"))
                    continue
                variants = _spans(child.select_one('.price'))
                if len(variants) == 1 and not variants[0]['name']:
                    cur['items'].append(dict(name=name, desc=desc, price=variants[0]['price']))
                else:
                    cur['items'] += [dict(name=v['name'], desc=desc, price=v['price']) for v in variants]
    shown = len(re.findall(r'<b>\s*\d+(?:[.,]\d+)?\s*€\s*</b>', str(menu)))
    read = sum(1 for s in sections for i in s['items'] if i['price'] is not None)
    assert shown == read, f'menu: {shown} prices on the page but {read} read'
    return sections

def menu_schema(sections, lang, url):
    def item(i):
        o = {'@type': 'MenuItem', 'name': i['name']}
        if i['desc']: o['description'] = i['desc']
        if i['price'] is not None:
            o['offers'] = {'@type': 'Offer', 'price': f"{i['price']:.2f}", 'priceCurrency': 'EUR'}
        return o
    return {'@type': 'Menu', 'name': 'Soul Buns & Balls menu', 'url': url + '#menu', 'inLanguage': lang,
            'hasMenuSection': [{'@type': 'MenuSection', 'name': s['name'], 'hasMenuItem': [item(i) for i in s['items']]} for s in sections]}

def menu_text(sections):
    lines = []
    for s in sections:
        seen, parts = set(), []
        for i in s['items']:
            p = '' if i['price'] is None else f" {i['price']:g}"
            d = ''
            if i['desc'] and i['desc'] not in seen:
                seen.add(i['desc']); d = f" ({i['desc']})"
            parts.append(f"{i['name']}{p}{d}")
        lines.append(f"{s['name']}: {'; '.join(parts)}.")
    return '\n'.join(lines)


# ───────────────────────── Good to know (about + FAQ) ─────────────────────────
def faq_items(lang, sections):
    burgers = [i for i in sections[0]['items'] if i['price'] is not None]
    assert burgers, 'no burger prices found for the FAQ'
    money = lambda v: (f'{v:.2f}'.replace('.', ',') if lang == 'el' else f'{v:.2f}') + ' €'
    prices = ', '.join(f"{i['name']} {money(i['price'])}" for i in burgers)
    fill = {'{burger_prices}': prices, '{archive}': PATHS['archive'][lang], '{current}': BURGERS[0]['name']}
    out = []
    for it in FAQ['items']:
        a = it['a'][lang]
        for k, v in fill.items(): a = a.replace(k, v)
        out.append((it['q'][lang], a))
    return out

def faq_html(lang, items):
    title = 'Good to know' if lang == 'en' else 'Χρήσιμα'
    qa = '\n'.join(f'          <details class="qa"><summary><h3>{html.escape(q, quote=False)}</h3></summary><p>{a}</p></details>' for q, a in items)
    return (f'  <section id="faq">\n    <div class="wrap">\n      <details class="know">\n        <summary><h2>{title}</h2></summary>\n'
            f'        <p class="about">{FAQ["about"][lang]}</p>\n        <div class="faq">\n{qa}\n        </div>\n      </details>\n    </div>\n  </section>\n')

def faq_schema(lang, items, url):
    return {'@context': 'https://schema.org', '@type': 'FAQPage', '@id': url + '#faq', 'inLanguage': lang,
            'about': {'@id': D + '/#restaurant'},
            'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in items]}

# ───────────────────────── Pages ─────────────────────────
LD_RE = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)

def render(lang, page):
    m = META[page][lang]; other_lang = 'el' if lang == 'en' else 'en'
    url = D + PATHS[page][lang]; home = PATHS['home'][lang]
    s = tpl
    story = next((b for b in STORY_BURGERS if story_key(b) == page), None)
    kind = 'home' if page == 'home' else ('404' if page == '404' else ('story' if story else 'archive'))
    assert '<body>' in s
    s = s.replace('<body>', f'<body class="p-{kind}{" flip" if story and story_flip(story) else ""}">', 1)
    if page != 'home':
        s = re.sub(r'(<main id="top">).*?(</main>)', r'\1<!--ARCHIVE-->\2', s, flags=re.S)
    if lang == 'el':
        # swap every data-el element's inner HTML with the Greek text, innermost first
        def swap(mt):
            return mt.group(1) + re.search(r'\sdata-el="([^"]*)"', mt.group(1)).group(1) + mt.group(4)
        pat = re.compile(r'(<(\w+)[^>]*\sdata-el="[^"]*"[^>]*>)((?:(?!<\2[\s>]).)*?)(</\2>)', re.S)
        prev = None
        while prev != s:
            prev = s; s = pat.sub(swap, s)
    # attributes: data-el-alt, data-el-aria-label, data-el-title, data-el-content carry the Greek value of that attribute
    def attrs(mt):
        tag = mt.group(0)
        for name, value in re.findall(r'\sdata-el-([a-z-]+)="([^"]*)"', tag):
            if lang == 'el':
                tag, n = re.subn(rf'(\s{name}=")[^"]*(")', lambda x: x.group(1) + value + x.group(2), tag, count=1)
                assert n == 1, f'data-el-{name} on a tag without {name}: {tag[:80]}'
        return re.sub(r'\sdata-el-[a-z-]+="[^"]*"', '', tag)
    s = re.sub(r'<[a-zA-Z][^>]*\sdata-el-[a-z-]+="[^"]*"[^>]*>', attrs, s)
    s = re.sub(r'\sdata-el="[^"]*"', '', s)
    s = s.replace('<html lang="en">', f'<html lang="{lang}">')

    # generated content
    if page == 'home':
        more = f'\n      <p class="botm-more"><a class="btn-outline" href="{PATHS["archive"][lang]}">{T[lang]["all"]}</a></p>\n'
        s = re.sub(r'<!--BOTM-CURRENT.*?-->\n', lambda _: card(BURGERS[0], lang, 'h3', True) + more, s, count=1, flags=re.S)
    else:
        s = s.replace('<!--ARCHIVE-->', notfound_main(lang) if page == '404' else (story_main(story, lang) if story else archive_main(lang)))
        s = s.replace('href="#top"', f'href="{home}"')
        for a in ('#menu', '#instagram', '#find-us'):
            s = s.replace(f'href="{a}"', f'href="{home}{a}"')

    # head
    s = re.sub(r'<title>.*?</title>', f'<title>{m["title"]}</title>', s)
    s = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{m["desc"]}">', s)
    s = re.sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{m["title"]}">', s)
    s = re.sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{m["ogdesc"]}">', s)
    s = re.sub(r'<meta name="twitter:title" content="[^"]*">', f'<meta name="twitter:title" content="{m["title"]}">', s)
    s = re.sub(r'<meta property="og:locale" content="[^"]*">', f'<meta property="og:locale" content="{LOCALE[lang]}">', s)
    s = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">', s)
    if page != 'home':
        s = s.replace('<meta property="og:type" content="restaurant.restaurant">', '<meta property="og:type" content="website">')
    if story:
        s = re.sub(r'<meta property="og:image" content="[^"]*">', f'<meta property="og:image" content="{D}/{story["image"]}.jpg">', s)
        s = re.sub(r'<meta property="og:image:width" content="[^"]*">', f'<meta property="og:image:width" content="{story["w"]}">', s)
        s = re.sub(r'<meta property="og:image:height" content="[^"]*">', f'<meta property="og:image:height" content="{story["h"]}">', s)
        s = re.sub(r'<meta property="og:image:alt" content="[^"]*">', f'<meta property="og:image:alt" content="{html.escape(story["name"], quote=True)}">', s)
    en_url, el_url = D + PATHS[page]['en'], D + PATHS[page]['el']
    if page == '404':       # kept out of search results; no canonical or language alternates
        s, n = re.subn(r'<link rel="canonical" href="[^"]*">', '<meta name="robots" content="noindex">', s)
        assert n == 1
        if lang == 'en':    # Greek address or Greek chosen earlier: show the Greek copy
            s = s.replace('<body class="p-404">', '<body class="p-404">\n<script>try{if(location.pathname!==\'/el/404.html\'&&(/^\\/el(\\/|$)/.test(location.pathname)||localStorage.getItem(\'sbb-lang\')===\'el\')){location.replace(\'/el/404.html\');}}catch(e){}</script>', 1)
    else:
        s = re.sub(r'<link rel="canonical" href="[^"]*">',
            f'<link rel="canonical" href="{url}">\n<link rel="alternate" hreflang="en" href="{en_url}">\n<link rel="alternate" hreflang="el" href="{el_url}">\n<link rel="alternate" hreflang="x-default" href="{en_url}">', s)

    # language button becomes a link to the same page in the other language
    other = PATHS[page][other_lang]
    s = re.sub(r'<button type="button" class="lang" id="lang-toggle"[^>]*>[^<]*</button>',
        f'<a class="lang" id="lang-toggle" href="{other}" hreflang="{other_lang}" aria-label="{"Ελληνικά" if lang == "en" else "English"}">{FLAG_GR if lang == "en" else FLAG_UK}</a>', s)
    s = s.replace('.lang{border:1px solid var(--rule);', '.lang{text-decoration:none;display:inline-flex;align-items:center;line-height:0;border:1px solid var(--rule);')
    s = s.replace('/* Hero */', '.flag{width:22px;height:auto;border-radius:2px;display:block}\n\n/* Hero */', 1)
    # replace the in-page toggle script with: remember the choice + first-visit redirect for Greek browsers
    s, n = re.subn(r"  var html=document\.documentElement, btn=document\.getElementById\('lang-toggle'\);\n  var els=.*?btn\.addEventListener\('click',function\(\)\{setLang\(html\.lang==='el'\?'en':'el'\);\}\);\n",
        lambda _: "  var html=document.documentElement;\n"
        "  var lnk=document.getElementById('lang-toggle');\n"
        "  lnk.addEventListener('click',function(){try{localStorage.setItem('sbb-lang',html.lang==='el'?'en':'el');}catch(e){}});\n"
        + (f"  try{{var pref=localStorage.getItem('sbb-lang');if(!pref&&/^el/i.test(navigator.language||'')&&!/bot|crawl|spider/i.test(navigator.userAgent)){{location.replace('{other}'+location.hash);}}}}catch(e){{}}\n" if lang == 'en' else ''),
        s, flags=re.S)
    assert n == 1
    if lang == 'el':
        s = s.replace("b.textContent=(html.lang==='el'?'Έγινε':'Copied')", "b.textContent='Έγινε'")

    # structured data
    sections = None
    ld = json.loads(LD_RE.search(s).group(2))
    if page == 'home':
        sections = parse_menu(s, lang)
        ld['url'] = url
        ld['hasMenu'] = menu_schema(sections, lang, url)
        ld['hasMap'] = 'https://www.google.com/maps/search/?api=1&query=Soul+Buns+%26+Balls%2C+Anagnostara+3%2C+Kalamata'
        ld['foundingDate'] = '2026-01-14'
        special = []
        for c in SCHEDULE.get('closed', []):
            special.append({'@type': 'OpeningHoursSpecification', 'validFrom': c['from'], 'validThrough': c.get('to', c['from']), 'opens': '00:00', 'closes': '00:00'})
        for h in SCHEDULE.get('hours', []):
            spec = {'@type': 'OpeningHoursSpecification', 'validFrom': h['date'], 'validThrough': h['date'], 'opens': h['from']}
            if h.get('to'):
                spec['closes'] = h['to']
            special.append(spec)
        for o in SCHEDULE.get('open', []):
            special.append({'@type': 'OpeningHoursSpecification', 'validFrom': o, 'validThrough': o, 'opens': '18:00'})
        if special:
            ld['specialOpeningHoursSpecification'] = special
        ld['paymentAccepted'] = 'Cash, Credit Card, Debit Card'
        ld['currenciesAccepted'] = 'EUR'
        items = faq_items(lang, sections)
        s = s.replace('<!--FAQ-->\n', faq_html(lang, items))
        s = s.replace('</head>', '<script type="application/ld+json">\n' + json.dumps(faq_schema(lang, items, url), ensure_ascii=False, indent=2) + '\n</script>\n</head>', 1)
        site = {'@context': 'https://schema.org', '@type': 'WebSite', '@id': D + '/#website', 'name': 'Soul Buns & Balls', 'alternateName': ['Soul Buns and Balls', 'soulbunsandballs.com'], 'url': D + '/'}
        s = s.replace('</head>', '<script type="application/ld+json">\n' + json.dumps(site, ensure_ascii=False, indent=2) + '\n</script>\n</head>', 1)
        if lang == 'el':
            ld['description'] = 'Smash burgers done right. Smash burger bar στο κέντρο της Καλαμάτας, Τρίτη–Κυριακή από τις 18:00 έως sold out.'
            ld['inLanguage'] = 'el'
    elif page == '404':
        ld = None
    elif story:
        arch = D + PATHS['archive'][lang]
        ld = {'@context': 'https://schema.org', '@type': 'WebPage', '@id': url + '#page', 'url': url,
              'name': html.unescape(m['title']), 'description': html.unescape(m['desc']), 'inLanguage': lang,
              'primaryImageOfPage': f"{D}/{story['image']}.jpg",
              'about': {'@type': 'Restaurant', '@id': D + '/#restaurant', 'name': 'Soul Buns & Balls', 'url': D + '/'},
              'breadcrumb': {'@type': 'BreadcrumbList', 'itemListElement': [
                  {'@type': 'ListItem', 'position': 1, 'name': 'Soul Buns & Balls', 'item': D + home},
                  {'@type': 'ListItem', 'position': 2, 'name': T[lang]['crumb'], 'item': arch},
                  {'@type': 'ListItem', 'position': 3, 'name': story['name'], 'item': url}]},
              'mainEntity': {'@type': 'MenuItem', 'name': story['name'], 'image': f"{D}/{story['image']}.jpg",
                             'description': f"{when_all(story, lang)}: {', '.join(story['ingredients'])}. " + _plain(STORIES[story_slug(story)]['lead'][lang])}}
    else:
        ld = {'@context': 'https://schema.org', '@type': 'CollectionPage', '@id': url + '#page', 'url': url,
              'name': html.unescape(m['title']), 'description': html.unescape(m['desc']), 'inLanguage': lang,
              'about': {'@type': 'Restaurant', '@id': D + '/#restaurant', 'name': 'Soul Buns & Balls', 'url': D + '/'},
              'mainEntity': {'@type': 'ItemList', 'numberOfItems': len(BURGERS), 'itemListElement': [
                  {'@type': 'ListItem', 'position': i + 1, 'item': {
                      '@type': 'MenuItem', 'name': b['name'], 'description': f"{when(b, lang)}: {', '.join(b['ingredients'])}",
                      'image': f"{D}/{b['image']}.jpg", 'url': (D + PATHS[story_key(b)][lang]) if story_slug(b) in STORIES else f"{url}#{b['slug']}"}}
                  for i, b in enumerate(BURGERS)]}}
    if ld is None:
        s = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', '', s, count=1, flags=re.S)
    else:
        s = LD_RE.sub(lambda mt: mt.group(1) + '\n' + json.dumps(ld, ensure_ascii=False, indent=2) + '\n' + mt.group(3), s, count=1)

    s = re.sub(r'[ \t]*<!--.*?-->\n?', '', s, flags=re.S)      # working notes stay in the template, not in the published page
    assert '<!--' not in s
    assert 'data-el' not in s and 'lang-toggle' in s and '<!--BOTM' not in s and '<!--ARCHIVE' not in s and '<!--FAQ' not in s
    return s, sections

def llms(menu_en, menu_el):
    cur = BURGERS[0]
    story_pages = '\n'.join(f"- {b['name']} ({when_all(b, 'en')}): {D}{PATHS[story_key(b)]['en']}" for b in STORY_BURGERS)
    past = '\n'.join(f"- {when(b, 'en')}: {b['name']} ({', '.join(b['ingredients'])})" for b in BURGERS[1:])
    return f'''# Soul Buns & Balls

> Smash burgers done right. Smash burger bar in the centre of Kalamata, Tuesday–Sunday from 18:00 until sold out.

Independent smash burger bar in Kalamata, Greece. Short menu, fresh daily. No reservations: first come, first served.

- Address: Anagnostara 3, Kalamata 241 00, Greece
- Phone: +30 2721 303682
- Email: soulbunsandballs@gmail.com
- Hours: Tuesday–Sunday from 18:00 until sold out; closed Monday.
- Service: dine in (seats at the bar inside and at the outside bar), takeaway by phone, delivery via Wolt (https://wolt.com/el/grc/kalamata/restaurant/soul-buns-balls)
- Payment: cards and cash
- Open since: 14 January 2026
- Instagram: https://www.instagram.com/soulbunsandballs/
- Tripadvisor: https://www.tripadvisor.com/Restaurant_Review-g668020-d34117468-Reviews-Soul_Buns_Balls-Kalamata_Messenia_Region_Peloponnese.html
- Facebook: https://www.facebook.com/soulbunsandballs/

## Menu (prices in EUR)
{menu_text(menu_en)}

## Burger of the Month, {when(cur, 'en')}
{cur['name']}: {', '.join(cur['ingredients'])}.
One new burger every month, served for that month only.

## Past Burgers of the Month
{past}

## Pages
- Home and menu (English): {D}/
- Home and menu (Greek): {D}/el/
- Burger of the Month archive, with photos (English): {D}/burger-of-the-month/
- Burger of the Month archive (Greek): {D}/el/burger-of-the-month/
{story_pages}

## Στα ελληνικά
Smash burgers done right. Smash burger bar στο κέντρο της Καλαμάτας, Τρίτη–Κυριακή από τις 18:00 έως sold out.
Το Soul Buns & Balls είναι ανεξάρτητο smash burger bar στην Καλαμάτα (Αναγνωσταρά 3, 241 00) και φτιάχνει μόνο μπέργκερ. Ανοιχτά Τρίτη–Κυριακή από τις 18:00 έως sold out· Δευτέρα κλειστά. Χωρίς κρατήσεις. Φαγητό στο μπαρ (μέσα και έξω), πακέτο ή delivery μέσω Wolt. Πληρωμή με κάρτα ή μετρητά. Λειτουργεί από τον Ιανουάριο του 2026. Τηλέφωνο +30 2721 303682.
Burger του μήνα ({when(cur, 'el')}): {cur['name']}.

Μενού (τιμές σε EUR)
{menu_text(menu_el)}
'''

def main():
    menus = {}
    pages = ['home', 'archive'] + [story_key(b) for b in STORY_BURGERS]
    for page in pages:
        for lang in ('en', 'el'):
            out, sections = render(lang, page)
            path = ROOT / PATHS[page][lang].strip('/') / 'index.html'
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(out, encoding='utf-8')
            if sections: menus[lang] = sections
    for lang in ('en', 'el'):                       # not in the sitemap
        (ROOT / PATHS['404'][lang].strip('/')).write_text(render(lang, '404')[0], encoding='utf-8')
        for old, new in MOVED.items():
            target = PATHS['story:' + new][lang]
            name = next(b['name'] for b in STORY_BURGERS if story_slug(b) == new)
            path = ROOT / (PATHS['archive'][lang] + old).strip('/') / 'index.html'
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(forward_page(lang, target, name), encoding='utf-8')
    def entry(page, lang):
        alts = ''.join(f'<xhtml:link rel="alternate" hreflang="{h}" href="{D}{PATHS[page][l]}"/>' for h, l in (('en', 'en'), ('el', 'el'), ('x-default', 'en')))
        return f'  <url><loc>{D}{PATHS[page][lang]}</loc><lastmod>{TODAY}</lastmod>{alts}</url>'
    (ROOT / 'sitemap.xml').write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + '\n'.join(entry(p, l) for p in pages for l in ('en', 'el')) + '\n</urlset>\n', encoding='utf-8')
    (ROOT / 'llms.txt').write_text(llms(menus['en'], menus['el']), encoding='utf-8')
    print(f'built {2 * len(pages)} pages, {len(BURGERS)} burgers of the month, {sum(len(s["items"]) for s in menus["en"])} menu items')

if __name__ == '__main__':
    main()
