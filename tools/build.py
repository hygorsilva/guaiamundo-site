#!/usr/bin/env python3
"""Guaiamundo — regenera as partes do site que dependem das publicações.

Fonte única: data/posts.json (lista da mais nova para a mais antiga) + img/ig/<id>.jpg.
Atualiza, entre marcadores <!--gm:...:start--> / <!--gm:...:end-->:
  - index.html: destaques do topo (5 mais recentes) e "Publicações recentes" (6 mais recentes)
  - publicacoes.html: lista completa
E recria p-<id>.html a partir de tools/post_template.html.
Uso: python3 tools/build.py   (rodar na raiz do repositório; só usa a biblioteca padrão)
"""
import html, json, os, re, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = html.escape
IG = 'https://www.instagram.com/guaiamundo.ia/p/{}/'
MESES = ['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro']
FEATURED = 5      # destaques no topo (além do cartão da marca)
RECENT = 6        # cards em "Publicações recentes"

def P(*a): return os.path.join(ROOT, *a)
def dt(d): y, m, dd = map(int, d.split('-')); return f'{dd} de {MESES[m-1]} de {y}'
def ital(t):
    t = t.rstrip(); end = '.' if t.endswith('.') else ''
    core = t[:-1] if end else t
    a, _, b = core.rpartition(' ')
    return f'{E(a)} <span class="serif">{E(b)}</span>{end}' if a else E(t)
def titled(t):
    w = t.rstrip('.').split(' ')
    return E(' '.join(w[:-1])) + ' <span class="serif">' + E(w[-1]) + '</span>.'

def jpeg_size(path):
    with open(path, 'rb') as f:
        data = f.read()
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return struct.unpack('>II', data[16:24])
    i = 2
    while i < len(data):
        if data[i] != 0xFF: i += 1; continue
        marker = data[i+1]
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            h, w = struct.unpack('>HH', data[i+5:i+9]); return w, h
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7: i += 2; continue
        seg = struct.unpack('>H', data[i+2:i+4])[0]; i += 2 + seg
    raise ValueError('tamanho da imagem não encontrado: ' + path)

def swap(text, name, new):
    a, b = f'<!--gm:{name}:start-->', f'<!--gm:{name}:end-->'
    i, j = text.find(a), text.find(b)
    if i < 0 or j < 0: sys.exit(f'marcador {name} não encontrado')
    return text[:i + len(a)] + new + text[j:]

# ---------- cards ----------
def tagkey(t):
    t = t.lower()
    return 'guia' if 'guia' in t else ('agorai' if 'agorai' in t else re.sub(r'[^a-z0-9]+', '-', t))

def card_home(p, n):
    d = f' d{n % 3}' if n % 3 else ''
    out = ' is-out' if n >= RECENT else ''
    return (f'<div class="tilt reveal{d}{out}" data-tag="{tagkey(p["tag"])}"><a href="p-{p["id"]}.html" class="post"><div class="post-img">'
            f'<img src="img/ig/{p["id"]}.jpg" alt="Capa do post: {E(p["title"])}" loading="lazy"></div>'
            f'<div class="post-meta"><span>{E(p["tag"])}</span>•<span>{dt(p["date"])}</span></div>'
            f'<h4 class="h4">{E(p["title"])}</h4><p>{E(p["sub"])}</p>'
            f'<span class="ig"><span data-t="x4">Ler a publicação</span><svg class="arrow"><use href="#arr"/></svg></span><span class="post-glare" aria-hidden="true"></span></a></div>')
def card_sub(p):
    return (f'<div class="tilt" data-tag="{tagkey(p["tag"])}"><a href="p-{p["id"]}.html" class="post"><div class="post-img">'
            f'<img src="img/ig/{p["id"]}.jpg" alt="Capa do post: {E(p["title"])}" loading="lazy"></div>'
            f'<div class="post-meta"><span>{E(p["tag"])}</span>•<span>{dt(p["date"])}</span></div>'
            f'<h4 class="h4">{E(p["title"])}</h4><p>{E(p["sub"])}</p>'
            f'<span class="ig">Ler a publicação<svg class="arrow"><use href="#arr"/></svg></span><span class="post-glare" aria-hidden="true"></span></a></div>')

# ---------- destaques do topo ----------
def hero(posts):
    feat = posts[:FEATURED]; N = len(feat) + 1
    slides = ''
    for k, p in enumerate(feat, 1):
        slides += f'''
  <div class="hslide hpost" data-i="{k}" aria-hidden="true" inert>
    <div class="hpost-txt">
      <div class="hpost-meta"><span class="hpost-tag">{E(p['tag'])}</span><span>{dt(p['date'])}</span></div>
      <h2 class="hpost-title">{titled(p['title'])}</h2>
      <p>{E(p['sub'])}</p>
      <div class="hero-ctas"><a href="p-{p['id']}.html" class="btn"><span data-t="x4">Ler a publicação</span><span class="ic"><svg class="arrow"><use href="#arr"/></svg></span></a></div>
    </div>
  </div>'''
    cards = ''
    thumbs = ''
    for k, p in enumerate(feat, 1):
        w, h = jpeg_size(P('img', 'ig', p['id'] + '.jpg'))
        cards += (f'<a class="gcard" href="p-{p["id"]}.html" data-go="{k}" style="--ar:{w/h:.4f}" aria-label="Ler: {E(p["title"])}">'
                  f'<img src="img/ig/{p["id"]}.jpg" alt="" width="{w}" height="{h}" decoding="async"></a>')
        thumbs += (f'<button type="button" class="hthumb" data-go="{k}" aria-label="Destaque {k+1} de {N}: {E(p["title"])}">'
                   f'<img src="img/ig/{p["id"]}.jpg" alt="" loading="lazy"><i class="hbar"></i></button>')
    gal = f'<div class="hgal" aria-label="Capas das publicações em destaque">{cards}<div class="gcount"><b>01</b> / {len(feat):02d}</div></div>'
    rail = f'<nav class="hero-rail" aria-label="Destaques">{thumbs}</nav>'
    return slides + '\n  ' + gal + '\n  ' + rail + '\n'

# ---------- página de cada publicação ----------
ICON_RULES = [  # (ícone pixelado do sprite #tp-<nome>, palavras no título ou na linha de apoio)
    ('rack',   r'\bSSD\b|\bGPU\b|data ?center|\bWh\b|energia'),
    ('gov',    r'INSS|governo|Instituto Nacional|minist|gov\.br'),
    ('case',   r'ocupaç|emprego|demiss'),
    ('chart',  r'\d+ ?%|pesquisa|estudo'),
    ('cursor', r'agente|tarefas|\bDuet\b|\bMuse\b'),
    ('flask',  r'laborat'),
    ('cap',    r'educa|escola|universid'),
    ('rocket', r'startup'),
    ('check',  r'ferramenta|selo'),
]
ICON_NAMES = {'spark': 'IA generativa', 'cursor': 'Agentes', 'rocket': 'Startups', 'check': 'Ferramentas', 'chart': 'Dados',
              'rack': 'Data centers', 'cap': 'Educação', 'gov': 'Governo digital', 'flask': 'Laboratórios', 'case': 'Trabalho e IA'}
def icon_for(p):
    if p.get('icon') in ICON_NAMES: return p['icon']
    txt = p['title'] + ' ' + p['sub']
    for name, rx in ICON_RULES:
        if re.search(rx, txt, re.I): return name
    return 'spark'

URL = re.compile(r'(https?://[^\s)]+)')
DROP = re.compile(r'^(Salva |Salve |Comente |Quer o passo a passo|Manda para )')
def para(t):
    t = E(t)
    t = URL.sub(lambda m: f'<a href="{m.group(1)}" target="_blank" rel="noopener">{m.group(1).replace("https://", "")}</a>', t)
    return t.replace('\n', '<br>')
def post_main(p, k, posts):
    blocks = [x.strip() for x in p['cap'].split('\n\n') if x.strip()]
    if blocks and blocks[0].rstrip('.') == p['title'].rstrip('.'):
        blocks = blocks[1:]
    body, srcl, ask = [], [], None
    for x in blocks:
        if DROP.match(x):
            m = re.search(r'Comente ([A-ZÃÇ]+)', x)
            if m: ask = m.group(1)
            continue
        if re.match(r'^(Fonte|Fontes|Vídeo|Vídeos|Imagens|Foto|Por Guaiamundo|Conteúdo feito)', x):
            srcl += x.split('\n'); continue
        lines = x.split('\n')
        if len(lines) > 2 and all(re.match(r'^\d+\. ', l) for l in lines):
            body.append('<ol>' + ''.join(f'<li><span>{para(re.sub(r"^\d+\. ", "", l))}</span></li>' for l in lines) + '</ol>')
        else:
            body.append(f'<p>{para(x)}</p>')
    if body and body[0].startswith('<p>'):
        body[0] = body[0].replace('<p>', '<p class="lead1">', 1)
    srcs = ''.join(f'<p>{para(l)}</p>' for l in srcl if l.strip())
    others = [q for q in posts if q['id'] != p['id']]
    others = others[:3] if k > 2 else others[3:6]
    igtxt = f'No Instagram, comente <b>{ask}</b> e receba o material extra no seu direct.' if ask else 'Comente, salve e mande para quem precisa ler isso.'
    ic = icon_for(p)
    return f'''  <div class="wrap">
    <div class="phead has-ic">
      <div class="phead-txt">
      <div class="ptop"><a class="back" href="publicacoes.html" data-back><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M10 3 5 8l5 5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg><span>Voltar</span></a>
      <nav class="bc" aria-label="Você está em"><a href="index.html">Início</a><span>/</span><a href="publicacoes.html">Publicações</a><span>/</span><b>{E(p['tag'])}</b></nav></div>
      <h1>{ital(p['title'])}</h1>
      <p class="lead">{E(p['sub'])}</p>
      <div class="pmeta"><span class="tagpill"><i></i>{E(p['tag'])}</span><span>{dt(p['date'])}</span><span>Por Guaiamundo</span></div>
      </div>
      <div class="ptopic" title="{ICON_NAMES[ic]}"><svg viewBox="0 0 9 9" aria-hidden="true"><use href="#tp-{ic}"/></svg><span>{ICON_NAMES[ic]}</span></div>
    </div>
    <article class="article">
      <figure class="cover"><img src="img/ig/{p['id']}.jpg" alt="Capa do post no Instagram: {E(p['title'])}"></figure>
      <div class="abody">
        {''.join(body)}
        {f'<div class="src">{srcs}</div>' if srcs else ''}
        <div class="igbox"><p>{igtxt}</p><a class="btn" href="{IG.format(p['id'])}" target="_blank" rel="noopener"><span>Ver no Instagram</span><span class="ic"><svg class="arrow"><use href="#arr"/></svg></span></a></div>
      </div>
    </article>
  </div>
  <section class="also">
    <div class="wrap">
      <div class="sec-head"><h2 class="h2">Leia <span class="serif">também</span>.</h2><a href="publicacoes.html" class="btn"><span>Todas as publicações</span><span class="ic"><svg class="arrow"><use href="#arr"/></svg></span></a></div>
      <div class="posts">{"".join(card_sub(q) for q in others)}</div>
    </div>
  </section>'''

PAGES = [('guaiaguia', 'GuaiaGUIA', 'Guias práticos de IA para o seu negócio.'),
         ('editorial', 'Editorial', 'Como a Guaiamundo escolhe, apura e publica.')]
def soon_main(name, desc, body_d, claw_d):
    return f'''  <div class="wrap">
    <div class="phead">
      <div class="ptop"><a class="back" href="index.html" data-back><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M10 3 5 8l5 5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg><span>Voltar</span></a>
      <nav class="bc" aria-label="Você está em"><a href="index.html">Início</a><span>/</span><b>{E(name)}</b></nav></div>
    </div>
    <section class="soon" aria-labelledby="soonTitle">
      <div class="soon-art" aria-hidden="true">
        <svg class="soon-crab" viewBox="-14 -14 115 128">
          <g class="soon-body"><path fill="currentColor" d="{body_d}"/></g>
          <path class="soon-claw" fill="currentColor" d="{claw_d}"/>
          <g class="soon-snip"><path d="M44 2 36 -8"/><path d="M50 0 50 -11"/><path d="M56 2 64 -8"/></g>
        </svg>
        <span class="soon-shadow"></span>
      </div>
      <p class="soon-kicker">{E(name)}</p>
      <h1 id="soonTitle">Em <span class="serif">construção</span>.</h1>
      <p class="lead">{E(desc)} Esta página está sendo montada. Enquanto isso, leia as publicações mais recentes.</p>
      <a class="btn" href="publicacoes.html"><span>Ver as publicações</span><span class="ic"><svg class="arrow"><use href="#arr"/></svg></span></a>
    </section>
  </div>'''

def stamp_links():
    """Põe ?v=<data e hora> nos links internos entre páginas. Cada publicação gera endereços novos,
    então o navegador busca a versão atual em vez de mostrar a página guardada no cache (o GitHub Pages guarda por 10 min)."""
    import datetime, glob
    v = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d%H%M')
    rx = re.compile(r'href="((?:index|publicacoes|guaiaguia|editorial|p-[\w-]+)\.html)(?:\?v=\w+)?(#[^"]*)?"')
    for f in glob.glob(P('*.html')):
        t = open(f, encoding='utf-8').read()
        n = rx.sub(lambda m: f'href="{m.group(1)}?v={v}{m.group(2) or ""}"', t)
        if n != t: open(f, 'w', encoding='utf-8').write(n)

def main():
    posts = json.load(open(P('data', 'posts.json'), encoding='utf-8'))
    ids = [p['id'] for p in posts]
    if len(ids) != len(set(ids)): sys.exit('ids repetidos em data/posts.json')
    for p in posts:
        for key in ('id', 'date', 'tag', 'title', 'sub', 'cap'):
            if not p.get(key): sys.exit(f'publicação {p.get("id")} sem o campo {key}')
        if not os.path.exists(P('img', 'ig', p['id'] + '.jpg')): sys.exit(f'falta a capa img/ig/{p["id"]}.jpg')
    idx = open(P('index.html'), encoding='utf-8').read()
    idx = swap(idx, 'hero', hero(posts))
    idx = swap(idx, 'recent', '\n      ' + ''.join(card_home(p, n) for n, p in enumerate(posts)) + '\n      ')
    open(P('index.html'), 'w', encoding='utf-8').write(idx)
    pub = open(P('publicacoes.html'), encoding='utf-8').read()
    pub = swap(pub, 'list', '\n      ' + ''.join(card_sub(p) for p in posts) + '\n      ')
    open(P('publicacoes.html'), 'w', encoding='utf-8').write(pub)
    tpl = open(P('tools', 'post_template.html'), encoding='utf-8').read()
    for k, p in enumerate(posts):
        page = (tpl.replace('{{TITLE}}', E(p['title'].rstrip('.') + ' — Guaiamundo'))
                   .replace('{{DESC}}', E(p['sub'])).replace('{{MAIN}}', post_main(p, k, posts)))
        page = page.replace('data-nav="publicacoes"', 'data-nav="publicacoes" aria-current="page"', 1)
        open(P(f'p-{p["id"]}.html'), 'w', encoding='utf-8').write(page)
    m = re.search(r'<svg class="brand-sym"[^>]*><path fill="currentColor" d="([^"]+)"/><path class="claw" fill="currentColor" d="([^"]+)"/></svg>', tpl)
    if not m: sys.exit('símbolo do logo não encontrado no modelo')
    for slug, name, desc in PAGES:
        page = (tpl.replace('{{TITLE}}', E(name + ' — Guaiamundo')).replace('{{DESC}}', E(desc))
                   .replace('{{MAIN}}', soon_main(name, desc, m.group(1), m.group(2))))
        page = page.replace(f'data-nav="{slug}"', f'data-nav="{slug}" aria-current="page"', 1)
        open(P(slug + '.html'), 'w', encoding='utf-8').write(page)
    stamp_links()
    print(f'ok: {len(posts)} publicações, {min(FEATURED, len(posts))} destaques, {min(RECENT, len(posts))} recentes')

if __name__ == '__main__':
    main()
