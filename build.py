#!/usr/bin/env python3
"""Build the whole site from _src/.

Sources
  _src/template.html  the page, English text with Greek in data-el attributes
  _src/botm.json      Burgers of the Month, newest first (first entry = this month)
  _src/reviews.json   the Google rating shown in the footer
  _src/schedule.json  days with other hours than usual: today's status, and the list shown ahead of time
  /menu-images/       the product photos shown in the menu (cut-outs with transparent background)

Output
  /index.html, /el/index.html                              home, English and Greek
  /burger-of-the-month/, /el/burger-of-the-month/          archive of every monthly burger
  /burger-of-the-month/<slug>/, same under /el/            one page per burger (a burger that came back keeps one page)
  /404.html, /el/404.html                                  page not found
  /review/                                                 short address that opens Google's review form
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
SCHEDULE_TITLE = SCHEDULE.pop('title', None) or {}
tpl = tpl.replace('/*SCHEDULE*/{}', json.dumps(SCHEDULE, ensure_ascii=False, separators=(',', ':')))
STORIES = {k: v for k, v in json.loads((ROOT / '_src' / 'stories.json').read_text(encoding='utf-8')).items() if not k.startswith('_')}
REVIEWS = {k: v for k, v in json.loads((ROOT / '_src' / 'reviews.json').read_text(encoding='utf-8')).items() if not k.startswith('_')}
D = 'https://www.soulbunsandballs.com'
TODAY = datetime.date.today().isoformat()
# The shop on Google Maps: its listing, where the reviews are read, and the form where one is written.
PLACE_ID = 'ChIJ0cKJU7CxYRMRltVe8woqf-w'
G_LISTING = 'https://www.google.com/maps/search/?api=1&query=Soul+Buns+%26+Balls%2C+Anagnostara+3%2C+Kalamata&query_place_id=' + PLACE_ID
G_REVIEW = 'https://search.google.com/local/writereview?placeid=' + PLACE_ID

MONTHS = {
    'en': ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
    'el': ['Ιανουάριος', 'Φεβρουάριος', 'Μάρτιος', 'Απρίλιος', 'Μάιος', 'Ιούνιος', 'Ιούλιος', 'Αύγουστος', 'Σεπτέμβριος', 'Οκτώβριος', 'Νοέμβριος', 'Δεκέμβριος'],
}
MONTHS_EL_ACC = ['Ιανουάριο', 'Φεβρουάριο', 'Μάρτιο', 'Απρίλιο', 'Μάιο', 'Ιούνιο', 'Ιούλιο', 'Αύγουστο', 'Σεπτέμβριο', 'Οκτώβριο', 'Νοέμβριο', 'Δεκέμβριο']
MONTHS_SHORT = {
    'en': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
    'el': ['Ιαν', 'Φεβ', 'Μαρ', 'Απρ', 'Μάι', 'Ιουν', 'Ιουλ', 'Αυγ', 'Σεπ', 'Οκτ', 'Νοε', 'Δεκ'],
}

WEEKDAYS_SHORT = {
    'en': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
    'el': ['Δευ', 'Τρί', 'Τετ', 'Πέμ', 'Παρ', 'Σάβ', 'Κυρ'],
}

FLAG_GR = '<svg class="flag" viewBox="0 0 27 18" aria-hidden="true"><rect width="27" height="18" fill="#0d5eaf"/><g fill="#fff"><rect x="10" y="2" width="17" height="2"/><rect x="10" y="6" width="17" height="2"/><rect y="10" width="27" height="2"/><rect y="14" width="27" height="2"/><rect x="4" width="2" height="10"/><rect y="4" width="10" height="2"/></g></svg>'
FLAG_UK = '<svg class="flag" viewBox="0 0 60 30" aria-hidden="true"><clipPath id="t"><path d="M30 15h30v15zv15H0zH0V0zV0h30z"/></clipPath><path d="M0 0v30h60V0z" fill="#012169"/><path d="M0 0l60 30m0-30L0 30" stroke="#fff" stroke-width="6"/><path d="M0 0l60 30m0-30L0 30" clip-path="url(#t)" stroke="#C8102E" stroke-width="4"/><path d="M30 0v30M0 15h60" stroke="#fff" stroke-width="10"/><path d="M30 0v30M0 15h60" stroke="#C8102E" stroke-width="6"/></svg>'

PATHS = {'home': {'en': '/', 'el': '/el/'},
         'archive': {'en': '/burger-of-the-month/', 'el': '/el/burger-of-the-month/'}}
# The lowest price among the burgers of the standing menu, as written in the template ("from 6,50€" in the Greek title).
LOW = min(float(x) for x in re.findall(r'<b>(\d+(?:\.\d+)?)€</b>', tpl[tpl.index('id="burgers"'):tpl.index('id="fries"')]))
_from_el = (f'{LOW:.0f}' if LOW == int(LOW) else f'{LOW:.2f}'.replace('.', ',')) + '€'       # 6,50€ · 7€
_top3 = ', '.join(b['name'] for b in BURGERS[:3])
META = {
 'home': {
  'en': dict(title='Soul Buns &amp; Balls | Smash Burgers in Kalamata',
    desc='Smash burgers done right. Smash burger bar in the centre of Kalamata, Tuesday–Sunday from 18:00 until sold out. Anagnostara 3 · delivery via Wolt.',
    ogdesc='Smash burgers done right. Smash burger bar in the centre of Kalamata, Tuesday–Sunday from 18:00 until sold out.'),
  'el': dict(title=f'Smash Burgers στην Καλαμάτα από {_from_el} | Soul Buns &amp; Balls',
    ogtitle='Soul Buns &amp; Balls | Smash Burgers στην Καλαμάτα',          # the card shown when the link is shared stays as it was
    desc=f'Μπέργκερ από {_from_el} στο κέντρο της Καλαμάτας, Αναγνωσταρά 3. Smash burgers done right, Τρίτη–Κυριακή από τις 18:00 έως sold out. Delivery μέσω Wolt.',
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

def botm_price(b):
    """The price of a burger in euro, as a number. None when botm.json gives none."""
    p = b.get('price')
    assert p is None or (isinstance(p, (int, float)) and not isinstance(p, bool) and p > 0), \
        f"botm.json: the price of {b['name']} must be a number, like 9 or 9.5"
    return p

def price_text(b):
    """'9€' or '9.5€', written as on the menu. None for a burger without a price."""
    p = botm_price(b)
    return None if p is None else f'{p:g}€'

def offer(b):
    """The price as schema.org data. Empty for a burger without a price."""
    p = botm_price(b)
    return {} if p is None else {'offers': {'@type': 'Offer', 'price': f'{p:.2f}', 'priceCurrency': 'EUR'}}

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

def card(b, lang, heading, current, tag='div', title=None, more=True, first=False, months=None, priced=None):
    """One burger: poster on the left, month, name and ingredient chips on the right.
    first=True for the poster at the top of a page: it is fetched straight away instead of on scroll.
    months (ready HTML) replaces the single month above the name: a burger that came back shows all its months on its own page.
    priced=True shows the price on a card that is not the current one: the page of the burger that is on the menu this month."""
    m = int(b['month'].split('-')[1])
    alt = html.escape(T[lang]['alt'].format(name=b['name'], when=when(b, lang)), quote=True)
    load = 'fetchpriority="high"' if first else 'loading="lazy"'
    img = (f'<picture><source type="image/webp" srcset="/{b["image"]}.webp">'
           f'<img src="/{b["image"]}.jpg" alt="{alt}" width="{b["w"]}" height="{b["h"]}" {load} decoding="async"></picture>')
    chips = ''.join(f'<li>{html.escape(i)}</li>' for i in b['ingredients'])
    extra = ''
    price = price_text(b) if (current if priced is None else priced) else None    # only while the burger is on the menu
    if current:
        note = b.get('note', {}).get(lang)
        if note:
            extra += f'\n          <p class="botm-note">{note}</p>'
        month = MONTHS['en'][m - 1] if lang == 'en' else MONTHS_EL_ACC[m - 1]
        avail = f'<span class="tag">{T[lang]["tag"].format(month=month)}</span>'
        extra += f'\n          <div class="buy"><b>{price}</b>{avail}</div>' if price else f'\n          {avail}'
    elif price:
        extra += f'\n          <div class="buy"><b>{price}</b></div>'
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
      {card(b, lang, 'h2', False, tag='article', title=t["ing"], more=False, first=True, months=months if several else None, priced=b is BURGERS[0])}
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

# ───────────────────────── Google rating and reviews ─────────────────────────
STAR = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01z"/></svg>'

# ───────────────────────── Days with other hours than usual ─────────────────────────
def _day(d, lang):
    return f"{WEEKDAYS_SHORT[lang][d.weekday()]} {d.day} {MONTHS_SHORT[lang][d.month - 1]}"

def _days(a, b, lang):
    if a == b:
        return _day(a, lang)
    if (a.year, a.month) == (b.year, b.month):
        return f"{a.day}–{b.day} {MONTHS_SHORT[lang][a.month - 1]}"
    return f"{a.day} {MONTHS_SHORT[lang][a.month - 1]} – {b.day} {MONTHS_SHORT[lang][b.month - 1]}"

def special_days(lang):
    """→ [(first day, last day, label, value, closed)] from _src/schedule.json, in date order, without what has passed."""
    day = datetime.date.fromisoformat
    rows, changed = [], set()
    for h in SCHEDULE.get('hours', []):
        a = day(h['date']); changed.add(a)
        rows.append((a, a, _day(a, lang), f"{h['from']} – {h.get('to') or 'sold out'}", False))
    for c in SCHEDULE.get('closed', []):
        a, b = day(c['from']), day(c.get('to', c['from']))
        assert a <= b, f"schedule.json: closed from {c['from']} to {c.get('to')}"
        rows.append((a, b, _days(a, b, lang), 'Closed' if lang == 'en' else 'Κλειστά', True))
    for o in SCHEDULE.get('open', []):
        a = day(o['date'] if isinstance(o, dict) else o)
        if a not in changed:
            rows.append((a, a, _day(a, lang), '18:00 – sold out', False))
    today = datetime.date.today()
    return sorted((r for r in rows if r[1] >= today), key=lambda r: r[0])

def special_days_html(lang, where):
    rows = special_days(lang)
    if not rows:
        return ''
    title = SCHEDULE_TITLE.get(lang) or ('Changes to our hours' if lang == 'en' else 'Αλλαγές στο ωράριο')
    lis = ''.join(f'<li{(" class=" + chr(34) + "closed" + chr(34)) if closed else ""} data-from="{a}" data-until="{b}"><span>{label}</span><span>{value}</span></li>'
                  for a, b, label, value, closed in rows)
    if where == 'top':
        return f'<div class="hols hols-top"><div class="hols-box"><div class="hols-h">{title}</div><ul>{lis}</ul></div></div>'
    return f'<div class="hols hols-list"><div class="hols-h">{title}</div><ul class="hours">{lis}</ul></div>'

def special_days_text(lang):
    """One line for llms.txt, with the years written out, or ''."""
    rows = special_days(lang)
    if not rows:
        return ''
    mon = MONTHS_SHORT[lang]
    def dates(a, b):
        if a == b:
            return f"{WEEKDAYS_SHORT[lang][a.weekday()]} {a.day} {mon[a.month - 1]} {a.year}"
        if (a.year, a.month) == (b.year, b.month):
            return f"{a.day}–{b.day} {mon[a.month - 1]} {a.year}"
        return f"{a.day} {mon[a.month - 1]} {a.year} – {b.day} {mon[b.month - 1]} {b.year}"
    def part(a, b, label, value, closed):
        if closed:
            return ('closed ' if lang == 'en' else 'κλειστά ') + dates(a, b)
        opens, _, closes = value.partition(' – ')
        until = '' if closes == 'sold out' else f" {'to' if lang == 'en' else 'έως'} {closes}"
        return f"{dates(a, b)} {'from' if lang == 'en' else 'από τις'} {opens}{until}"
    title = SCHEDULE_TITLE.get(lang) or ('Changes to the usual hours' if lang == 'en' else 'Αλλαγές στο ωράριο')
    return f"{title}: " + ('; ' if lang == 'en' else ', ').join(part(*r) for r in rows) + '.'       # in Greek a semicolon reads as a question mark

def rating_link(lang):
    """The Google rating in the footer, linked to the reviews. Empty when reviews.json gives none."""
    g = REVIEWS.get('google')
    if not g:
        return ''
    assert isinstance(g['rating'], (int, float)) and 1 <= g['rating'] <= 5, 'reviews.json: the rating is a number from 1 to 5'
    assert isinstance(g['count'], int) and g['count'] > 0, 'reviews.json: the count is a whole number'
    datetime.date.fromisoformat(g['checked'])       # the day the listing was last looked at
    score, count = f"{g['rating']:.1f}", f"{g['count']:,}"
    if lang == 'el':
        score, count = score.replace('.', ','), count.replace(',', '.')
        words = f"στο Google · {count} {'κριτική' if g['count'] == 1 else 'κριτικές'}"
    else:
        words = f"on Google · {count} {'review' if g['count'] == 1 else 'reviews'}"
    return f'<a class="rev" href="{html.escape(G_LISTING)}" target="_blank" rel="noopener">{STAR}<b>{score}</b> {words}</a>'

def review_page():
    """/review/: a short address for a QR code or a sticker in the shop. It opens Google's review form for the shop."""
    return f'''<!DOCTYPE html>
<html lang="el">
<head>
<meta charset="utf-8">
<title>Soul Buns &amp; Balls | Google</title>
<meta http-equiv="refresh" content="0; url={html.escape(G_REVIEW)}">
<meta name="robots" content="noindex">
<meta name="viewport" content="width=device-width, initial-scale=1">
</head>
<body>
<p><a href="{html.escape(G_REVIEW)}">Γράψε μια κριτική στο Google</a> · <a href="{html.escape(G_REVIEW)}" lang="en">Write a review on Google</a></p>
<script>location.replace("{G_REVIEW}");</script>
</body>
</html>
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

# ───────────────────────── Giveaway, 14 December 2026 – 14 January 2027 (temporary) ─────────────────────────
# Banner on the home page and on the archive, a phrase in the top strip, a small bar that appears after
# scrolling, and the page /win/. Everything marked c-live hides itself when the giveaway ends (Kalamata time).
# To take it all out: delete this block, the three lines in render() and main() that mention "win", and /win/.
WIN_END_UTC = 'Date.UTC(2027,0,14,21,59)'            # Thursday 14 January 2027, 23:59 in Kalamata
WIN_ON = datetime.date.today() <= datetime.date(2027, 1, 14)
WIN_POST = 'https://www.instagram.com/soulbunsandballs/p/Dg7J18hFq6j/'
WIN_ORDER = ['the-oklahoma-original', 'two-smoking-barrels', 'better-than-good', 'the-metsovo-melt', 'the-mediterranean-job',
             'the-blt-melt', 'the-truffle-drift', 'the-deli-smash', 'the-local-soul', 'kuchisabishii-smash']
PATHS['win'] = {'en': '/win/', 'el': '/el/win/'}
W = {
 'en': dict(eyebrow='One year with soul', title='Win a meal for two', sub='All you can eat',
    line='Tell us your favourite Burger of the Month on Instagram by January 14.', btn='How to enter',
    a_title='Which one was your favourite?', a_line='Name it on Instagram by January 14 and you can win a meal for two.',
    bar='Win a meal for two', bar_go='See how', close='Close',
    intro='Ten Burgers of the Month in 2026. Tell us on Instagram which one was your favourite, and you can win a meal for two.',
    eye='Until January 14, 2027', how='How to enter',
    steps=['Follow <b>@soulbunsandballs</b> on Instagram', 'Like the giveaway post', 'Tag who you’re bringing, in the comments',
           'In the same comment, name your favourite Burger of the Month'],
    tag='2 winners', cta='Enter on Instagram', which='Which one was your favourite?', tap='Tap a burger to read more about it.',
    ended='The giveaway has ended. Thank you to everyone who took part. We announce the winners in our Instagram stories.',
    rules='Rules',
    r=['The giveaway runs on our Instagram page and ends on Thursday, January 14, 2027 at 23:59.',
       '2 winners, drawn at random from the comments. Each winner brings one person.',
       'We announce the winners on Friday, January 15 in our Instagram stories.',
       'The prize is a meal for two at our store, all you can eat.',
       'We contact the winners only from @soulbunsandballs.',
       'This giveaway is not sponsored, endorsed or administered by, or associated with, Instagram.'],
    alt='Soul Buns &amp; Balls giveaway poster: win a meal for two', desc='Win a meal for two at Soul Buns &amp; Balls, Kalamata. Tell us your favourite Burger of the Month on Instagram by January 14, 2027.'),
 'el': dict(eyebrow='One year with soul', title='Κέρδισε ένα γεύμα για δύο', sub='All you can eat',
    line='Πες μας στο Instagram ποιο Burger του μήνα ήταν το αγαπημένο σου, έως τις 14 Ιανουαρίου.', btn='Πώς παίρνεις μέρος',
    a_title='Ποιο ήταν το αγαπημένο σου;', a_line='Γράψε το στο Instagram έως τις 14 Ιανουαρίου και μπορείς να κερδίσεις ένα γεύμα για δύο.',
    bar='Κέρδισε γεύμα για δύο', bar_go='Δες πώς', close='Κλείσιμο',
    intro='Δέκα burgers του μήνα μέσα στο 2026. Πες μας στο Instagram ποιο ήταν το αγαπημένο σου και μπορείς να κερδίσεις ένα γεύμα για δύο.',
    eye='Έως 14 Ιανουαρίου 2027', how='Πώς παίρνεις μέρος',
    steps=['Κάνε follow στο <b>@soulbunsandballs</b> στο Instagram', 'Κάνε like στο post του διαγωνισμού', 'Κάνε tag στα σχόλια αυτόν που θα φέρεις μαζί σου',
           'Στο ίδιο σχόλιο, γράψε το αγαπημένο σου Burger του μήνα'],
    tag='2 νικητές', cta='Συμμετοχή στο Instagram', which='Ποιο ήταν το αγαπημένο σου;', tap='Πάτησε σε ένα burger για να διαβάσεις περισσότερα.',
    ended='Ο διαγωνισμός έληξε. Ευχαριστούμε όσους πήραν μέρος. Ανακοινώνουμε τους νικητές στα stories μας στο Instagram.',
    rules='Όροι',
    r=['Ο διαγωνισμός γίνεται στη σελίδα μας στο Instagram και λήγει την Πέμπτη 14 Ιανουαρίου 2027 στις 23:59.',
       '2 νικητές, με κλήρωση ανάμεσα στα σχόλια. Κάθε νικητής φέρνει ένα άτομο μαζί του.',
       'Ανακοινώνουμε τους νικητές την Παρασκευή 15 Ιανουαρίου στα stories μας στο Instagram.',
       'Το δώρο είναι ένα γεύμα για δύο στο μαγαζί μας, all you can eat.',
       'Επικοινωνούμε με τους νικητές μόνο από το @soulbunsandballs.',
       'Ο διαγωνισμός δεν χορηγείται, δεν υποστηρίζεται και δεν διαχειρίζεται από το Instagram, ούτε συνδέεται με αυτό.'],
    alt='Αφίσα του διαγωνισμού του Soul Buns &amp; Balls: κέρδισε ένα γεύμα για δύο', desc='Κέρδισε ένα γεύμα για δύο στο Soul Buns &amp; Balls, Καλαμάτα. Πες μας στο Instagram το αγαπημένο σου Burger του μήνα έως τις 14 Ιανουαρίου 2027.'),
}
META['win'] = {l: dict(title=f"{W[l]['title']} | Soul Buns &amp; Balls", desc=W[l]['desc'], ogdesc=W[l]['desc']) for l in W}

WIN_CSS = '''
/* Giveaway (temporary) */
.c-over .c-live,.c-ended{display:none!important}
.c-over .c-ended{display:block!important}
.c-over .c-open{display:none!important}
.c-strip{display:inline-flex;align-items:center}
.announce .c-strip a{color:#fff;font-weight:600;white-space:nowrap;text-decoration:underline;text-decoration-color:var(--orange);text-decoration-thickness:2px;text-underline-offset:4px}
.contest-wrap{padding-bottom:6px}
.archive-head + .contest-wrap{padding-top:30px}
.contest{max-width:800px;margin:0 auto;display:grid;grid-template-columns:auto 1fr auto;align-items:center;gap:24px;background:var(--orange-tint);box-shadow:inset 0 0 0 1px var(--panel-line);border-radius:18px;padding:16px 26px 16px 22px;text-decoration:none;color:var(--ink)}
.contest-art{display:block;width:84px;height:auto;border-radius:6px;box-shadow:var(--art-lift);transform:rotate(-4deg)}
.contest-eyebrow{display:block;color:var(--teal);letter-spacing:.22em;text-transform:uppercase;font-size:.7rem;font-weight:600}
.contest-title{display:block;font-size:clamp(1.3rem,3.6vw,1.75rem);font-weight:500;letter-spacing:.06em;text-transform:uppercase;line-height:1.12;margin:5px 0 4px;text-wrap:balance}
.contest-sub,.nudge-title small{display:block;font-size:.66rem;font-weight:600;letter-spacing:.2em;text-transform:uppercase;color:var(--ink);opacity:.62}
.contest-sub{margin:0 0 5px}
.contest-line{display:block;color:var(--muted);font-size:.95rem;line-height:1.4}
.contest-btn{background:var(--orange);color:#111;border-radius:999px;padding:11px 20px;font-size:.78rem;letter-spacing:.12em;text-transform:uppercase;font-weight:600;white-space:nowrap}
.contest:hover .contest-btn,.contest:focus-visible .contest-btn{background:var(--teal);color:#fff}
@media (max-width:640px){.contest{grid-template-columns:auto 1fr;gap:16px;padding:16px}.contest-art{width:68px}.contest-btn{grid-column:1/-1;text-align:center}}
.steps{list-style:none;counter-reset:s;margin:0 0 18px;padding:0;display:grid;gap:12px}
.steps li{counter-increment:s;display:grid;grid-template-columns:34px 1fr;align-items:center;gap:12px;color:var(--ink);font-size:1.02rem;line-height:1.35;text-align:left}
.steps li::before{content:counter(s);display:grid;place-items:center;width:34px;height:34px;border-radius:50%;background:var(--pill);border:2px solid var(--orange);color:var(--ink);font-weight:600;font-size:.95rem}
.steps b{font-weight:600}
.botm .cta{margin:22px 0 0}
.botm .c-ended{margin:18px 0 0;text-transform:none;letter-spacing:0;color:var(--ink)}
.btn-solid{display:inline-block;background:var(--teal);color:#fff;text-decoration:none;letter-spacing:.14em;text-transform:uppercase;font-size:.82rem;font-weight:600;padding:13px 24px;border-radius:999px}
.btn-solid:hover{filter:brightness(1.08)}
.tiles{display:grid;grid-template-columns:repeat(5,1fr);gap:22px 14px;align-items:start}
.tiles a{display:block;text-decoration:none;color:var(--ink);text-align:center}
.tiles img{display:block;width:100%;height:auto;border-radius:12px;box-shadow:0 8px 20px rgba(17,17,17,.10);transition:transform .15s}
.tiles a:hover img{transform:translateY(-3px)}
.tiles span{display:block;margin-top:10px;font-size:.74rem;letter-spacing:.1em;text-transform:uppercase;line-height:1.3;font-weight:500;text-wrap:balance}
.tiles a:hover span{color:var(--teal)}
@media (max-width:820px){.tiles{grid-template-columns:repeat(3,1fr)}}
@media (max-width:560px){.tiles{grid-template-columns:repeat(2,1fr);gap:18px 12px}}
.win-rules .facts{max-width:720px;margin:0 auto}
.win-rules .facts li{font-size:.95rem}
.nudge{position:fixed;z-index:15;right:20px;bottom:20px;width:300px;background:var(--card);border:1px solid var(--rule);border-radius:16px;box-shadow:0 16px 40px rgba(0,0,0,.18);overflow:hidden;transform:translateY(140%);visibility:hidden;transition:transform .35s ease,visibility .35s}
.nudge.on{transform:none;visibility:visible}
.nudge a{display:block;text-decoration:none;color:var(--ink)}
.nudge img{display:block;width:100%;height:150px;object-fit:cover;object-position:50% 12%}
.nudge-text{display:block;padding:14px 16px 16px}
.nudge-title{display:block;font-size:1.2rem;font-weight:500;letter-spacing:.06em;text-transform:uppercase;line-height:1.15;margin-bottom:6px}
.nudge-title small{margin-top:4px}
.nudge-line{display:block;color:var(--muted);font-size:.92rem;line-height:1.4}
.nudge-go{display:inline-block;margin-top:12px;background:var(--orange);color:#111;border-radius:999px;padding:9px 16px;font-size:.76rem;letter-spacing:.12em;text-transform:uppercase;font-weight:600}
.nudge-x{position:absolute;top:8px;right:8px;width:30px;height:30px;border-radius:50%;border:0;background:rgba(255,255,255,.92);color:#111;font:inherit;font-size:1.1rem;line-height:1;cursor:pointer}
@media (max-width:640px){
.nudge{left:12px;right:12px;bottom:calc(12px + env(safe-area-inset-bottom,0px));width:auto;border:0;border-radius:999px;background:var(--orange);box-shadow:0 10px 26px rgba(0,0,0,.22)}
.nudge a{display:flex;align-items:center;padding:9px 62px 9px 20px;color:#111}
.nudge .nudge-title small{color:#111}
.nudge img,.nudge-line{display:none}
.nudge-text{padding:0;display:flex;align-items:center;justify-content:space-between;gap:10px;flex:1}
.nudge-title{font-size:.84rem;font-weight:600;letter-spacing:.12em;margin:0;white-space:nowrap}
.nudge-title small{font-size:.58rem;margin-top:2px;letter-spacing:.18em}
.nudge-go{margin:0;background:none;padding:0;font-size:.74rem;white-space:nowrap;text-decoration:underline;text-underline-offset:3px}
.nudge-x{top:50%;right:8px;transform:translateY(-50%);width:36px;height:36px;background:rgba(255,255,255,.35)}
}
@media (max-width:399px){
.nudge a{padding:9px 52px 9px 16px}
.nudge-text{min-width:0;gap:8px}
.nudge-title{font-size:.8rem;letter-spacing:.04em;white-space:normal}
.nudge-go{flex:none}
}
'''

def win_banner(lang, title, line, sub=True):
    w = W[lang]
    subline = f'<span class="contest-sub">{w["sub"]}</span>' if sub else ''
    return f'''<div class="wrap contest-wrap c-live">
    <a class="contest" href="{PATHS["win"][lang]}" data-c="banner">
      <img class="contest-art" src="/win/v4/poster-s.jpg" alt="" width="280" height="350">
      <span class="contest-text"><span class="contest-eyebrow">{w["eyebrow"]}</span><span class="contest-title">{title}</span>{subline}<span class="contest-line">{line}</span></span>
      <span class="contest-btn">{w["btn"]} <span aria-hidden="true">→</span></span>
    </a>
  </div>
'''

def win_main(lang):
    w = W[lang]; t = T[lang]
    by = {story_slug(b): b for b in STORY_BURGERS}
    tiles = ''.join(f'<a href="{PATHS[story_key(by[s])][lang]}"><img src="/win/v3/b/{s}.jpg" alt="" width="520" height="520" loading="lazy"><span>{html.escape(by[s]["name"])}</span></a>' for s in WIN_ORDER)
    steps = ''.join(f'<li><span>{x}</span></li>' for x in w['steps'])
    rules = ''.join(f'<li>{x}</li>' for x in w['r'])
    return f'''
  <div class="wrap archive-head">
    <h1 class="page-title">{w["title"]}</h1>
    <p>{w["intro"]}</p>
  </div>
  <div class="wrap archive-list" style="padding-bottom:8px">
    <article class="botm">
      <figure><img src="/win/v4/poster.jpg" alt="{w["alt"]}" width="900" height="1125" fetchpriority="high" decoding="async"></figure>
      <div class="text">
        <p class="eyebrow">{w["eye"]}</p>
        <h2 class="botm-name">{w["how"]}</h2>
        <ol class="steps c-open">{steps}</ol>
        <span class="tag">{w["tag"]}</span>
        <p class="cta c-open"><a class="btn-solid" href="{WIN_POST}" data-ig-target="giveaway_post" target="_blank" rel="noopener">{w["cta"]}</a></p>
        <p class="c-ended" data-t="{html.escape(w["ended"], quote=True)}"></p>
      </div>
    </article>
  </div>
  <section>
    <div class="wrap">
      <h2>{w["which"]}</h2>
      <div class="tiles">{tiles}</div>
      <p class="small" style="margin-top:18px">{w["tap"]}</p>
    </div>
  </section>
  <section class="win-rules" style="padding-top:8px">
    <div class="wrap">
      <h2>{w["rules"]}</h2>
      <ul class="facts">{rules}</ul>
    </div>
  </section>
  <div class="wrap archive-foot"><a class="btn-outline" href="{PATHS["archive"][lang]}">{t["all"]}</a></div>
'''

def win_apply(s, lang, page):
    """Adds the giveaway pieces to a finished page."""
    w = W[lang]; href = PATHS['win'][lang]
    s = s.replace('</style>', WIN_CSS + '</style>', 1)
    s = s.replace('</head>', f"<script>if(Date.now()>={WIN_END_UTC})document.documentElement.className+=' c-over';</script>\n</head>", 1)
    if not WIN_ON or page == '404':
        return s
    burger = re.search(r'<div class="grp">.*?(<svg.*?</svg>)', s, flags=re.S).group(1)
    s, n = re.subn(r'(<div class="grp">)', lambda m: m.group(1) + f'<span class="c-strip c-live"><a href="{href}" data-c="strip">{w["bar"]} →</a>{burger}</span>', s, count=1)
    assert n == 1
    if page == 'home':
        s, n = re.subn(r'(  <section id="menu">)', lambda m: '  ' + win_banner(lang, w['title'], w['line']) + '\n' + m.group(1), s, count=1); assert n == 1
    if page == 'archive':
        s, n = re.subn(r'(  <div class="wrap archive-list">)', lambda m: '  ' + win_banner(lang, w['a_title'], w['a_line'], sub=False) + m.group(1), s, count=1); assert n == 1
    track = "document.querySelectorAll('[data-c]').forEach(function(a){a.addEventListener('click',function(){if(window.gtag){gtag('event','giveaway_click',{from:a.getAttribute('data-c')});}});});"
    if page == 'win':
        fill = "var e=document.querySelector('.c-ended');if(e&&/c-over/.test(document.documentElement.className)){e.textContent=e.getAttribute('data-t');}"
        return s.replace('</body>', f'<script>{track}{fill}</script>\n</body>', 1)
    nudge = f'''<div class="nudge c-live" id="nudge"><button class="nudge-x" type="button" aria-label="{w["close"]}">×</button>
  <a href="{href}" data-c="bar"><img src="/win/v4/panel.jpg" alt="" width="640" height="802" loading="lazy"><span class="nudge-text"><span class="nudge-title">{w["bar"]}<small>{w["sub"]}</small></span><span class="nudge-line">{w["line"]}</span><span class="nudge-go">{w["bar_go"]} →</span></span></a>
</div>
<script>(function(){{{track}
var n=document.getElementById('nudge'),b=document.querySelector('.contest'),c=document.getElementById('consent');
try{{if(localStorage.getItem('sbb-nudge')==='x'){{n.remove();return;}}}}catch(e){{}}
function t(){{var past=b?b.getBoundingClientRect().bottom<0:window.scrollY>320;n.classList.toggle('on',past&&(!c||c.hidden));}}
addEventListener('scroll',t,{{passive:true}});addEventListener('click',function(){{setTimeout(t,50);}});t();
n.querySelector('.nudge-x').addEventListener('click',function(){{try{{localStorage.setItem('sbb-nudge','x');}}catch(e){{}}n.remove();}});}})();</script>
'''
    return s.replace('</body>', nudge + '</body>', 1)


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
                shot = child.select_one('.menu-shot')         # the photo above the name, if the item has one
                image = shot.img['src'] if shot else None
                if image:
                    assert (ROOT / image.lstrip('/')).is_file(), f'menu: the photo {image} is not in the site folder'
                if child.select_one('.inline-list'):          # e.g. Soul Sauces: its own section
                    sections.append(dict(name=name, items=[dict(i, desc=None) for i in _spans(child.select_one('.inline-list'))]))
                    continue
                if child.select_one('a[href="#botm"]'):       # the monthly special: priced only when this month's burger has a price
                    b = BURGERS[0]
                    shown_price = next((v['price'] for v in _spans(child.select_one('.price')) if v['price'] is not None), None)
                    cur['items'].append(dict(name=name, price=shown_price, desc=f"{desc}. {when(b, lang)}: {b['name']} ({', '.join(b['ingredients'])})"))
                    continue
                variants = _spans(child.select_one('.price'))
                if len(variants) == 1 and not variants[0]['name']:
                    cur['items'].append(dict(name=name, desc=desc, price=variants[0]['price'], image=image))
                else:                                          # sizes of one item: the photo goes to all, or only to the size it shows (data-for: that size's name, or "first")
                    only = (shot.get('data-for') or '').strip().lower() if shot else ''
                    assert only in ('', 'first') or any(v['name'].lower() == only for v in variants), f'menu: the photo of {name} is marked for a size that is not listed: {only}'
                    shows = lambda n, v: not only or (n == 0 if only == 'first' else v['name'].lower() == only)
                    cur['items'] += [dict(name=v['name'], desc=desc, price=v['price'], image=image if shows(n, v) else None) for n, v in enumerate(variants)]
    shown = len(re.findall(r'<b>\s*\d+(?:[.,]\d+)?\s*€\s*</b>', str(menu)))
    read = sum(1 for s in sections for i in s['items'] if i['price'] is not None)
    assert shown == read, f'menu: {shown} prices on the page but {read} read'
    return sections

def menu_schema(sections, lang, url):
    def item(i):
        o = {'@type': 'MenuItem', 'name': i['name']}
        if i['desc']: o['description'] = i['desc']
        if i.get('image'): o['image'] = D + i['image']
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
        price = price_text(BURGERS[0])
        s, n = re.subn(r'<!--BOTM-PRICE.*?-->', lambda _: f'<span><b>{price}</b></span>' if price else '', s, count=1, flags=re.S)
        assert n == 1, 'the menu has no place for the price of the Burger of the Month'
        for where in ('top', 'list'):
            s, n = re.subn(rf'<!--HOLS-{where.upper()}.*?-->', lambda _: special_days_html(lang, where), s, count=1, flags=re.S)
            assert n == 1, f'the page has no place for the days with other hours ({where})'
    else:
        s = s.replace('<!--ARCHIVE-->', notfound_main(lang) if page == '404' else win_main(lang) if page == 'win' else (story_main(story, lang) if story else archive_main(lang)))
        s = s.replace('href="#top"', f'href="{home}"')
        for a in ('#menu', '#botm', '#instagram', '#find-us'):
            s = s.replace(f'href="{a}"', f'href="{home}{a}"')

    # footer, on every page: the Google rating takes the place of the plain link to the listing
    rated = rating_link(lang)
    if rated:
        s, n = re.subn(r'<p class="revs"><!--RATING.*?-->.*?<!--/RATING--> · ', lambda _: '<p class="revs rated">' + rated, s, count=1, flags=re.S)
        assert n == 1, 'the footer has no place for the Google rating'

    # head
    s = re.sub(r'<title>.*?</title>', f'<title>{m["title"]}</title>', s)
    s = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{m["desc"]}">', s)
    s = re.sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{m.get("ogtitle", m["title"])}">', s)
    s = re.sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{m["ogdesc"]}">', s)
    s = re.sub(r'<meta name="twitter:title" content="[^"]*">', f'<meta name="twitter:title" content="{m.get("ogtitle", m["title"])}">', s)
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
    if page in ('404', 'win'):       # kept out of search results; no canonical or language alternates
        s, n = re.subn(r'<link rel="canonical" href="[^"]*">', '<meta name="robots" content="noindex">', s)
        assert n == 1
        s, n = re.subn(r'<meta name="robots" content="max-image-preview:large">\n', '', s)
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
    # replace the in-page toggle script with: remember the choice
    s, n = re.subn(r"  var html=document\.documentElement, btn=document\.getElementById\('lang-toggle'\);\n  var els=.*?btn\.addEventListener\('click',function\(\)\{setLang\(html\.lang==='el'\?'en':'el'\);\}\);\n",
        lambda _: "  var html=document.documentElement;\n"
        "  var lnk=document.getElementById('lang-toggle');\n"
        "  lnk.addEventListener('click',function(){try{localStorage.setItem('sbb-lang',html.lang==='el'?'en':'el');}catch(e){}});\n",
        s, flags=re.S)
    assert n == 1
    if lang == 'en':
        # First visit with a Greek browser: on to the Greek page, before anything else on this one loads.
        # The address keeps what came with it (?utm_…, ?gclid, #menu). The page the visitor came from is kept
        # for the Greek page to hand to Analytics, which would otherwise see this page as the source.
        go = ("<script>try{if(!localStorage.getItem('sbb-lang')&&/^el/i.test(navigator.language||'')&&!/bot|crawl|spider/i.test(navigator.userAgent)){"
              "try{sessionStorage.setItem('sbb-ref',document.referrer);}catch(e){}"
              "document.documentElement.style.display='none';"
              f"location.replace('{other}'+location.search+location.hash);}}}}catch(e){{}}</script>\n")
        s, n = re.subn(r'(<meta charset="utf-8">\n)', lambda mt: mt.group(1) + go, s, count=1)
        assert n == 1
    if lang == 'el':
        s = s.replace("b.textContent=(html.lang==='el'?'Έγινε':'Copied')", "b.textContent='Έγινε'")

    # structured data
    sections = None
    ld = json.loads(LD_RE.search(s).group(2))
    if page == 'home':
        sections = parse_menu(s, lang)
        s = re.sub(r' data-for="[^"]*"', '', s)
        assert LOW == min(i['price'] for i in sections[0]['items'] if i['price'] is not None and i['name'] != 'Burger of the Month'), 'the "from" price in the Greek title is not the lowest burger price on the menu'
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
    elif page in ('404', 'win'):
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
                             'description': f"{when_all(story, lang)}: {', '.join(story['ingredients'])}. " + _plain(STORIES[story_slug(story)]['lead'][lang]),
                             **(offer(story) if story is BURGERS[0] else {})}}
    else:
        ld = {'@context': 'https://schema.org', '@type': 'CollectionPage', '@id': url + '#page', 'url': url,
              'name': html.unescape(m['title']), 'description': html.unescape(m['desc']), 'inLanguage': lang,
              'about': {'@type': 'Restaurant', '@id': D + '/#restaurant', 'name': 'Soul Buns & Balls', 'url': D + '/'},
              'mainEntity': {'@type': 'ItemList', 'numberOfItems': len(BURGERS), 'itemListElement': [
                  {'@type': 'ListItem', 'position': i + 1, 'item': {
                      '@type': 'MenuItem', 'name': b['name'], 'description': f"{when(b, lang)}: {', '.join(b['ingredients'])}",
                      'image': f"{D}/{b['image']}.jpg", 'url': (D + PATHS[story_key(b)][lang]) if story_slug(b) in STORIES else f"{url}#{b['slug']}",
                      **(offer(b) if i == 0 else {})}}
                  for i, b in enumerate(BURGERS)]}}
    if ld is None:
        s = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', '', s, count=1, flags=re.S)
    else:
        s = LD_RE.sub(lambda mt: mt.group(1) + '\n' + json.dumps(ld, ensure_ascii=False, indent=2) + '\n' + mt.group(3), s, count=1)

    s = win_apply(s, lang, page)
    s = re.sub(r'[ \t]*<!--.*?-->\n?', '', s, flags=re.S)      # working notes stay in the template, not in the published page
    assert '<!--' not in s
    assert 'data-el' not in s and 'lang-toggle' in s and '<!--BOTM' not in s and '<!--ARCHIVE' not in s and '<!--FAQ' not in s
    return s, sections

def llms(menu_en, menu_el):
    cur = BURGERS[0]
    p = botm_price(cur)
    price_en = '' if p is None else f" Price: {p:g} EUR."
    price_el = '' if p is None else f", {p:g} €"
    story_pages = '\n'.join(f"- {b['name']} ({when_all(b, 'en')}): {D}{PATHS[story_key(b)]['en']}" for b in STORY_BURGERS)
    past = '\n'.join(f"- {when(b, 'en')}: {b['name']} ({', '.join(b['ingredients'])})" for b in BURGERS[1:])
    hols_en = special_days_text('en'); hols_en = hols_en and '\n- ' + hols_en
    hols_el = special_days_text('el'); hols_el = hols_el and hols_el + '\n'
    return f'''# Soul Buns & Balls

> Smash burgers done right. Smash burger bar in the centre of Kalamata, Tuesday–Sunday from 18:00 until sold out.

Independent smash burger bar in Kalamata, Greece. Short menu, fresh daily. No reservations: first come, first served.

- Address: Anagnostara 3, Kalamata 241 00, Greece
- Phone: +30 2721 303682
- Email: soulbunsandballs@gmail.com
- Hours: Tuesday–Sunday from 18:00 until sold out; closed Monday.{hols_en}
- Service: dine in (seats at the bar inside and at the outside bar), takeaway by phone, delivery via Wolt (https://wolt.com/el/grc/kalamata/restaurant/soul-buns-balls)
- Payment: cards and cash
- Open since: 14 January 2026
- Instagram: https://www.instagram.com/soulbunsandballs/
- Tripadvisor: https://www.tripadvisor.com/Restaurant_Review-g668020-d34117468-Reviews-Soul_Buns_Balls-Kalamata_Messenia_Region_Peloponnese.html
- Facebook: https://www.facebook.com/soulbunsandballs/

## Menu (prices in EUR)
{menu_text(menu_en)}

## Burger of the Month, {when(cur, 'en')}
{cur['name']}: {', '.join(cur['ingredients'])}.{price_en}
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
{hols_el}Burger του μήνα ({when(cur, 'el')}): {cur['name']}{price_el}.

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
        (ROOT / PATHS['win'][lang].strip('/')).mkdir(parents=True, exist_ok=True)
        (ROOT / PATHS['win'][lang].strip('/') / 'index.html').write_text(render(lang, 'win')[0], encoding='utf-8')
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
    (ROOT / 'review').mkdir(exist_ok=True)
    (ROOT / 'review' / 'index.html').write_text(review_page(), encoding='utf-8')
    g = REVIEWS.get('google')
    if g and (datetime.date.today() - datetime.date.fromisoformat(g['checked'])).days > 45:
        print(f"note: the Google rating in _src/reviews.json was last checked on {g['checked']}. Open the listing on Google Maps and update it.")
    print(f'built {2 * len(pages)} pages, {len(BURGERS)} burgers of the month, {sum(len(s["items"]) for s in menus["en"])} menu items')

if __name__ == '__main__':
    main()
