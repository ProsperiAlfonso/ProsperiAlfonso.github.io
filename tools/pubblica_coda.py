"""Pubblica gli articoli in coda (branch "coda") arrivati alla loro data.

Uso: python3 tools/pubblica_coda.py <cartella-coda> [--oggi AAAA-MM-GG] [--giorni 3]
La cartella coda contiene sottocartelle AAAA-MM-GG-slug/ con:
  blog/<slug>/index.html, assets/blog/<slug>/*, assets/blog/thumbs/<slug>.webp, meta.json
Pubblica ogni articolo con data <= oggi + giorni che non è ancora in blog/.
Aggiorna blog/index.html, la home (index.html), sitemap.xml e i correlati.
Regola della coda: per spostare un articolo basta rinominare la sua cartella con la nuova data.
"""
import json, os, re, shutil, subprocess, sys, html
from datetime import date, timedelta

args = sys.argv[1:]
coda = args[0]
oggi = date.today()
giorni = 3
if '--oggi' in args: oggi = date.fromisoformat(args[args.index('--oggi') + 1])
if '--giorni' in args: giorni = int(args[args.index('--giorni') + 1])
limite = oggi + timedelta(days=giorni)

pronti = []
for d in sorted(os.listdir(coda)):
    m = re.match(r'(\d{4}-\d{2}-\d{2})-(.+)$', d)
    if not m or not os.path.isfile(os.path.join(coda, d, 'meta.json')): continue
    dt, slug = date.fromisoformat(m.group(1)), m.group(2)
    if dt <= limite and not os.path.exists(f'blog/{slug}/index.html'):
        pronti.append((dt, slug, os.path.join(coda, d)))

if not pronti:
    print('Niente da pubblicare fino al', limite); sys.exit(0)

def esc(t): return html.escape(t, quote=False)

for dt, slug, src in pronti:
    meta = json.load(open(os.path.join(src, 'meta.json')))
    # file: pagina, immagini, miniatura (con la data della coda, non quella del meta)
    for root, _, files in os.walk(src):
        for f in files:
            if f == 'meta.json': continue
            a = os.path.join(root, f); rel = os.path.relpath(a, src)
            os.makedirs(os.path.dirname(rel) or '.', exist_ok=True)
            shutil.copy2(a, rel)
    v = dt.strftime('%Y%m%d')
    mesi = ['gennaio','febbraio','marzo','aprile','maggio','giugno','luglio','agosto','settembre','ottobre','novembre','dicembre']
    dlabel = f'{dt.day} {mesi[dt.month-1]} {dt.year}'
    if dt.isoformat() != meta['date']:
        # articolo spostato in coda: aggiorna la data mostrata nella pagina
        p = f'blog/{slug}/index.html'; s = open(p).read()
        s = s.replace(meta['date_label'], dlabel).replace(meta['date'], dt.isoformat())
        open(p, 'w').write(s)
    cat, lab, tit = meta['cat'], meta['cat_label'], esc(meta['title'])

    # blog/index.html: nuova card in cima
    s = open('blog/index.html').read()
    card = (f'\n      <a class="note-card" href="{slug}/" data-cat="{cat}" data-outdated="0">\n'
            f'        <div class="note-thumb"><img src="../assets/blog/thumbs/{slug}.webp?v={v}" alt="" width="800" height="420" loading="lazy"></div>\n'
            f'        <div class="note-body">\n'
            f'          <span class="tools">{lab} &middot; {dlabel}</span>\n'
            f'          <strong>{tit}</strong>\n'
            f'          <span>{esc(meta["card_blog"])}</span>\n'
            f'        </div>\n      </a>')
    mark = '<div class="note-grid" id="noteGrid">\n'
    assert mark in s, 'note-grid non trovato'
    s = s.replace(mark, mark + card, 1)
    # caricamento immagini: 1a fetchpriority high, 2a e 3a eager, le altre lazy
    i = [0]
    def fix(m):
        i[0] += 1
        att = 'fetchpriority="high"' if i[0] == 1 else 'loading="eager"' if i[0] <= 3 else 'loading="lazy"'
        return m.group(1) + att + '>'
    s = re.sub(r'(<div class="note-thumb"><img [^>]*?height="420" )(?:fetchpriority="high"|loading="\w+")>', fix, s)
    open('blog/index.html', 'w').write(s)

    # home: seconda grid3 (dopo "04 · Appunti"), la terza card scende in "Altri appunti"
    h = open('index.html').read()
    k = h.index('04 · Appunti')
    g0 = h.index('<div class="grid3">', k); g1 = h.index('</div>\n    <div class="more-notes">', g0)
    grid = h[g0:g1]
    notes = re.findall(r'\n      <a class="note" .*?</a>', grid, re.S)
    nuova = (f'\n      <a class="note" href="blog/{slug}/">\n'
             f'        <span class="note-img"><img src="assets/blog/thumbs/{slug}.webp?v={v}" alt="" width="800" height="420" loading="lazy" decoding="async"></span>\n'
             f'        <span class="note-txt">\n'
             f'        <span class="tools">{lab} · {dlabel}</span>\n'
             f'        <strong>{tit}</strong>\n'
             f'        <span>{esc(meta["card_home"])}</span></span>\n      </a>')
    tenute, uscente = notes[:2], notes[2] if len(notes) > 2 else None
    newgrid = '<div class="grid3">' + nuova + ''.join(tenute) + '\n    '
    h = h[:g0] + newgrid + h[g1:]
    if uscente:
        href = re.search(r'href="([^"]+)"', uscente).group(1)
        t = re.search(r'<strong>(.*?)</strong>', uscente, re.S).group(1)
        tl = re.search(r'<span class="tools">(.*?)</span>', uscente).group(1)
        riga = f'\n      <a href="{href}"><span>{t}</span><small>{tl}</small></a>'
        mh = '<p class="more-notes-h">Altri appunti</p>'
        a = h.index(mh) + len(mh); b = h.index('\n      <a class="btn-all"', a)
        vecchie = re.findall(r'\n      <a href=.*?</a>', h[a:b])
        h = h[:a] + riga + ''.join(vecchie[:2]) + h[b:]
    open('index.html', 'w').write(h)

    # sitemap
    sm = open('sitemap.xml').read()
    loc = f'https://prosperialfonso.com/blog/{slug}/'
    if loc not in sm:
        sm = sm.replace('</urlset>', f'  <url><loc>{loc}</loc><lastmod>{dt.isoformat()}</lastmod></url>\n</urlset>')
        open('sitemap.xml', 'w').write(sm)
    print('Pubblicato:', dt, slug)

subprocess.run([sys.executable, 'tools/correlati.py'], check=True)
