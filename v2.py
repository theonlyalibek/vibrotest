"""v2 additions to the build: the service landing pages and the «Где стучит?» car map.

build.py imports this only with --v2; the current site at the root stays as it is.
"""
import html, json, re
from pathlib import Path
from bs4 import BeautifulSoup
from v2_svc import SVC
from v2_art import ART, DO_H
from v2_art_more import MORE
from v2_privacy import PRIVACY
import v2_viton
v2_viton.add_faq(SVC)

ROOT = Path(__file__).resolve().parent
# the shop's legal name, as viton.kz shows its own (same owner)
LEGAL = ('ИП Новиков «VibroTest.kz»', 'ЖК Новиков «VibroTest.kz»')
IIN = ('ИИН 020317501018', 'ЖСН 020317501018')
# WhatsApp: the chat opens with a ready first line, the way viton.kz does it
WA_MSG = ('Здравствуйте! Пишу с сайта VIBROTEST.KZ. Хочу записаться.',
          'Сәлеметсіз бе! VIBROTEST.KZ сайтынан жазып отырмын. Жазылғым келеді.')
WA_STAND = ('Здравствуйте! Пишу с сайта VIBROTEST.KZ. Хочу записаться на диагностику на вибростенде.',
            'Сәлеметсіз бе! VIBROTEST.KZ сайтынан жазып отырмын. Вибростендте диагностикаға жазылғым келеді.')
LANDINGS = json.loads((ROOT / 'i18n' / 'v2-pages.json').read_text(encoding='utf-8'))
KK_EXTRA = json.loads((ROOT / 'i18n' / 'kk-v2.json').read_text(encoding='utf-8'))
# SEO articles written by tools/v2_articles.py
ARTICLES = json.loads((ROOT / 'i18n' / 'v2-articles.json').read_text(encoding='utf-8'))
KK_EXTRA.update(json.loads((ROOT / 'i18n' / 'kk-v2-art.json').read_text(encoding='utf-8')))
KK_EXTRA.update(json.loads((ROOT / 'i18n' / 'kk-v2-extra.json').read_text(encoding='utf-8')))
PREFIX = '/v2'

# price-row name -> landing board, so rows on the services and category pages link to the landing
ROW_LINK = {}
for p in LANDINGS:
    for r in p['rows']:
        ROW_LINK.setdefault(r, p['board'])
ROW_LINK['Стенд и двигатель перед покупкой'] = 'l-pered-pokupkoy.dc.html'
ROW_LINK['Диагностика ходовой на вибростенде'] = 'svc-vibrostand.dc.html'
ROW_LINK['Компьютерная диагностика двигателя'] = 'svc-engine.dc.html'

_KK = json.loads((ROOT / 'i18n' / 'kk.json').read_text(encoding='utf-8'))
STORY_END = {h for r in ('Вы видите все неисправности и решаете сами, что менять', 'Как проходит диагностика') for h in (r, _KK.get(r, r))}
SERVICES_H2 = {h for r in ('С чем приезжают', 'С чем приезжают к нам') for h in (r, _KK.get(r, r))}
DIAG_H2 = {h for r in ('Как проходит диагностика',) for h in (r, _KK.get(r, r))}
# home copy: plainer headings and one name for the booking button (ru, kk)
RETITLE = {
    'Запишитесь за минуту': ('Запись на диагностику', 'Диагностикаға жазылу'),
    'Ремонтируем ходовую машин от 2010 года, включая новые китайские': ('Машины от 2010 года, в том числе китайские', '2010 жылдан бергі көліктер, оның ішінде қытайлық'),
    'Мастера ищут стук руками и на слух, а не наугад': ('Мастера ищут стук руками и на слух', 'Шеберлер тықылды қолмен және құлақпен іздейді'),
    'Записаться в WhatsApp': ('Записаться на диагностику', 'Диагностикаға жазылу'),
}
PRICE_FAQ = (('Сколько стоит диагностика?', 'Цена зависит от кузова: седан, кроссовер, джип или пикап. Все цены на странице', 'Услуги и цены'),
             ('Диагностика қанша тұрады?', 'Баға шанаққа байланысты: седан, кроссовер, джип немесе пикап. Барлық бағалар мына бетте:', 'Қызметтер мен бағалар'))

# symptom picker on the home page: send people to the narrow page when there is one
SYM_HREF = {'Стук или люфт в руле': 'l-tyagi.dc.html', 'Хруст при повороте': 'l-shrus.dc.html',
            'Гул растёт со скоростью': 'l-stupica.dc.html', 'Машину раскачивает': 'l-amortizatory.dc.html',
            'Перед покупкой авто': 'l-pered-pokupkoy.dc.html'}


def pages():
    out = {p['board']: (f'services/{p["slug"]}/', 'service') for p in LANDINGS}
    out.update({a['board']: (f'blog/{a["slug"]}/', 'article') for a in ARTICLES})
    out.update({'contacts.dc.html': ('contacts/', 'page'), 'privacy.dc.html': ('privacy/', 'page')})
    return out


ICONS = (32, 96, 180, 192, 512)
ICON_LINKS = ('<link rel="icon" href="/img/favicon.ico" sizes="48x48">'
              '<link rel="icon" href="/img/icon-32.png" type="image/png" sizes="32x32">'
              '<link rel="icon" href="/img/icon-96.png" type="image/png" sizes="96x96">'
              '<link rel="apple-touch-icon" href="/img/icon-180.png">'
              '<link rel="manifest" href="/img/site.webmanifest"><meta name="theme-color" content="#0B1220">')


def copy_media(out):
    """Real photos and videos from the shop, served only by the v2 build."""
    import shutil
    shutil.copytree(ROOT / 'media', out / 'media', dirs_exist_ok=True)
    from PIL import Image
    # the full icon set: the mark (left square of the logo) on a dark tile, as the root build draws favicon.png
    logo = Image.open(ROOT / 'img' / 'logo-blue.png').convert('RGBA')
    mark = logo.crop((0, 0, logo.height, logo.height))
    (out / 'img').mkdir(parents=True, exist_ok=True)

    def tile(size):
        t = Image.new('RGBA', (size, size), (10, 13, 18, 255))
        m = mark.resize((round(size * .8), round(size * .8)), Image.LANCZOS)
        t.alpha_composite(m, ((size - m.width) // 2, (size - m.height) // 2))
        return t
    face = Image.open(ROOT / 'img' / 'author' / 'viktor-novikov.jpg').convert('RGB')
    face.save(out / 'img' / 'viktor-novikov.jpg', 'JPEG', quality=86)
    for w in (96, 192):
        face.resize((w, w), Image.LANCZOS).save(out / 'img' / f'viktor-novikov-{w}.webp', 'WEBP', quality=82)
    for size in ICONS:
        tile(size).save(out / 'img' / f'icon-{size}.png', optimize=True)
    tile(48).save(out / 'img' / 'favicon.ico', sizes=[(16, 16), (32, 32), (48, 48)])
    (out / 'img' / 'site.webmanifest').write_text(json.dumps({
        'name': 'VibroTest.kz', 'short_name': 'VibroTest', 'start_url': PREFIX + '/ru/', 'display': 'browser',
        'background_color': '#0B1220', 'theme_color': '#0B1220',
        'icons': [{'src': f'{PREFIX}/img/icon-{n}.png', 'sizes': f'{n}x{n}', 'type': 'image/png'} for n in (192, 512)]}), encoding='utf-8')
    for f in ('orda-mark.png', 'orda-word.png'):  # the studio credit in the footer
        shutil.copy(ROOT / 'img' / f, out / 'img' / f)
    for p in sorted((ROOT / 'img' / 'svc').glob('*.jpg')):
        im = Image.open(p).convert('RGB')
        for w in (800, 1600):
            r = im if im.width <= w else im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
            r.save(out / 'img' / f'ph-{p.stem}-{w}.webp', 'WEBP', quality=78, method=6)
        im.resize((1200, round(im.height * 1200 / im.width)), Image.LANCZOS).save(out / 'img' / f'ph-{p.stem}.jpg', 'JPEG', quality=82, optimize=True)


# hero illustrations for the service pages (generated, so the alt never calls them our work)
PH = {
    'svc-vibrostand': ('LiXiang L6 на подъёмнике над двумя мобильными блоками вибростенда', 'LiXiang L6 көтергіште, астында вибростендтің екі жылжымалы блогы'),
    'svc-engine': ('Сканер подключён к диагностическому разъёму под рулём', 'Сканер руль астындағы диагностикалық ұяшыққа қосылған'),
    'l-pered-pokupkoy': ('Мастер отдаёт покупателю лист с результатами проверки', 'Шебер сатып алушыға тексеру нәтижелері жазылған парақты береді'),
    'svc-steering-rack': ('Рулевая рейка разобрана на верстаке: вал, корпус, сальники и втулки', 'Рульдік рейка верстакта бөлшектелген: білік, корпус, тығыздағыштар мен втулкалар'),
    'l-tyagi': ('Мастер проверяет рулевой наконечник на машине на подъёмнике', 'Шебер көтергіштегі көліктің рульдік ұшын тексереді'),
    'svc-suspension': ('Мастер затягивает болт рычага передней подвески', 'Шебер алдыңғы аспа рычагының болтын тартады'),
    'l-amortizatory': ('Старая и новая стойка амортизатора, пружина в стяжке', 'Ескі және жаңа амортизатор тірегі, серіппе тартқышта'),
    'l-rychagi': ('Старый и новый рычаг подвески на верстаке', 'Верстактағы ескі және жаңа аспа рычагы'),
    'l-saylentbloki': ('Рычаг под прессом, рядом изношенный сайлентблок', 'Рычаг пресс астында, жанында тозған сайлентблок'),
    'l-stabilizator': ('Старая и новая стойка стабилизатора в руках мастера', 'Шебердің қолында ескі және жаңа тұрақтандырғыш тірегі'),
    'svc-drive': ('Мастер проверяет ступицу и привод при снятом колесе', 'Шебер дөңгелек алынған кезде ступица мен жетекті тексереді'),
    'l-stupica': ('Новая ступица с подшипником и старая, ржавая, на верстаке', 'Мойынтірегі бар жаңа ступица және верстактағы ескі, тот басқан ступица'),
    'l-shrus': ('Старый ШРУС в грязной смазке и новый в руках мастера', 'Ластанған майдағы ескі ШРУС және шебердің қолындағы жаңасы'),
    'svc-brakes': ('Мастер замеряет толщину тормозного диска микрометром', 'Шебер тежегіш дискінің қалыңдығын микрометрмен өлшейді'),
    'svc-cooling': ('Снятие радиатора охлаждения, капает антифриз', 'Салқындату радиаторын шешу, антифриз тамып тұр'),
}


def hero_photo(soup, name, lang):
    """Swap the service page's hero picture for its own illustration."""
    stem = 'svc-vibrostand' if name == 'Mobile-service.dc.html' else name.removesuffix('.dc.html')  # the stand page's phone layout
    img = soup.find('img', class_='cover')
    if stem in PH and img is not None:
        img['src'] = f'/img/ph-{stem}-800.webp'
        img['srcset'] = f'/img/ph-{stem}-800.webp 800w, /img/ph-{stem}-1600.webp 1600w'
        img['alt'] = PH[stem][lang != 'ru']
    if img is None:
        return
    if name in PHONE_HERO:
        img.parent['class'] = img.parent.get('class', []) + ['mfade']
    elif stem in PH:
        # phones: the photo goes first, edge to edge, and melts into the page (as on viton.kz)
        box = img.parent
        box['class'] = box.get('class', []) + ['hph']
        pic = BeautifulSoup(f'<div class="mph mfade">{img}</div>', 'html.parser')
        box.find_parent('section').insert(0, pic)


PHONE_HERO = ('Mobile.dc.html', 'Mobile-service.dc.html')

# each article gets the illustration of the service it leads to, so no two cards share a picture
ART_PH = {'art-knock.dc.html': 'l-stabilizator', 'art-yama.dc.html': 'l-rychagi', 'art-gul.dc.html': 'l-stupica',
          'art-amortizatory.dc.html': 'l-amortizatory', 'art-uvodit.dc.html': 'svc-suspension', 'art-hrust.dc.html': 'l-shrus',
          'art-tormoza.dc.html': 'svc-brakes', 'art-skrip.dc.html': 'l-saylentbloki', 'art-stand-vs-lift.dc.html': 'svc-vibrostand',
          'art-steering-knock.dc.html': 'l-tyagi', 'art-rack.dc.html': 'svc-steering-rack', 'art-before-buying.dc.html': 'l-pered-pokupkoy',
          'art-check-engine.dc.html': 'svc-engine', 'art-antifriz.dc.html': 'svc-cooling', 'art-pechka-radiator.dc.html': 'svc-cooling',
          'art-stabilizator.dc.html': 'l-stabilizator'}


def set_ph(img, stem, lang):
    img['src'] = f'/img/ph-{stem}-800.webp'
    img['srcset'] = f'/img/ph-{stem}-800.webp 800w, /img/ph-{stem}-1600.webp 1600w'
    img['alt'] = PH[stem][lang != 'ru']


VIDEOS = {'art-lixiang-l7.dc.html': (
    ('lixiang-l7-do', ('LiXiang L7 до ремонта: подвеска снизу', 'LiXiang L7 жөндеуге дейін: аспа астынан')),
    ('lixiang-l7-osmotr', ('LiXiang L7 до ремонта: рычаги и стойки', 'LiXiang L7 жөндеуге дейін: рычагтар мен тіректер')),
    ('lixiang-l7-reyka', ('LiXiang L7: реставрация рулевой рейки', 'LiXiang L7: рульдік рейканы қалпына келтіру')),
    ('lixiang-l7-rychagi', ('LiXiang L7: старые и новые рычаги, установка', 'LiXiang L7: ескі және жаңа рычагтар, орнату')))}


def videos(board, base, lang):
    """VideoObject entries for an article's own workshop videos."""
    day = art_date(board)
    return [{'@type': 'VideoObject', 'name': t[lang == 'kk'], 'description': t[lang == 'kk'],
             'thumbnailUrl': f'{base}/media/{v}.jpg', 'contentUrl': f'{base}/media/{v}.mp4',
             'uploadDate': day, 'publisher': {'@id': f'{base}/#vibrotest'}} for v, t in VIDEOS.get(board, ())]


def art_date(board):
    return next((a['date'] for a in ARTICLES if a['board'] == board), None)


def blog_cards(soup, lang, url_for):
    """Blog: the new articles go first in the card grid, in the same card markup."""
    grid = soup.select_one('.g3')
    first = grid.find('a', class_='card') if grid else None
    if first is None:
        return
    i = 0 if lang == 'ru' else 1
    old = re.search(r'/img/(vt-\d+)-800', first.img['src']).group(1)
    for a in ARTICLES:
        c = BeautifulSoup(str(first), 'html.parser').a
        c['href'] = url_for(lang, a['board'])
        img = c.img
        img['src'] = img['src'].replace(old, a['img'])
        img['srcset'] = img['srcset'].replace(old, a['img'])
        img['alt'] = a['alt'] if lang == 'ru' else _KK.get(a['alt'], a['alt'])
        if a.get('src'):
            img['src'] = a['src']
            img['alt'] = a['alt2'][i]
            for k in ('srcset', 'sizes'):
                img.attrs.pop(k, None)
        c.find(class_='meta').string = f"{a['cat'][i] or _KK.get(a['cat'][0], a['cat'][0])} · {a['min']} минут"
        c.h3.string = a['h1'][i]
        first.insert_before(c)


BLOG = {'eyebrow': ('Полезное, статьи мастера', 'Пайдалы, шебер мақалалары'),
        'h1': (('Полезное', 'о ходовой'), ('Жүріс бөлігі туралы', 'пайдалы')),
        'lead': ('Разбираем частые вопросы клиентов: откуда стук, когда менять детали и как не переплатить. Пишет Виктор Новиков, основатель VibroTest.',
                 'Клиенттердің жиі сұрақтарын талдаймыз: тықыл қайдан шығады, бөлшектерді қашан ауыстыру керек және артық төлемеудің жолы. VibroTest негізін қалаушы Виктор Новиков жазады.'),
        'all': ('Все', 'Барлығы')}


def _art_lead(board, lang):
    """The article's first paragraph, the same line its page and meta description open with."""
    src = ROOT / 'src' / board
    if not src.exists():
        return ''
    h1 = BeautifulSoup(src.read_text(encoding='utf-8'), 'html.parser').find('h1')
    p = h1.find_next('p') if h1 else None
    t = re.sub(r'\s+', ' ', p.get_text(' ', strip=True)) if p else ''
    return t if lang == 'ru' else (_KK.get(t) or KK_EXTRA.get(t) or '')


def blog_page(soup, lang):
    """«Полезное» as on viton.kz: a navy title, then every article as a card on white, with topic filters."""
    i = 0 if lang == 'ru' else 1
    e = html.escape
    secs = [x for x in soup.find_all('section') if x.find_parent('section') is None]
    cards = [a for a in soup.select('a.card') if '/blog/' in a.get('href', '')]
    if len(secs) < 2 or not cards:
        return
    by_slug = {x[1]: x[0] for x in ALL_ARTS}
    items = []
    for a in cards:
        img = a.find('img')
        meta = a.find(class_='meta')
        h = a.find(['h2', 'h3'])
        slug = a['href'].rstrip('/').rsplit('/', 1)[-1]
        p = a.find('p')
        lead = p.get_text(' ', strip=True) if p else _art_lead(by_slug.get(slug, ''), lang)
        m = re.sub(r'\s*·\s*', ', ', meta.get_text(' ', strip=True)) if meta else ''
        m = re.sub(r'\b([234]) минут\b', r'\1 минуты', m) if lang == 'ru' else m
        items.append((a['href'], img, m, m.split(',')[0].strip(), h.get_text(' ', strip=True) if h else '', lead))
    cats = []
    for it in items:
        if it[3] and it[3] not in cats:
            cats.append(it[3])
    chips = f'<a href="#" role="button" data-cat="" aria-pressed="true">{BLOG["all"][i]}</a>' + ''.join(
        f'<a href="#" role="button" data-cat="{e(c)}" aria-pressed="false">{e(c)}</a>' for c in cats)

    def card(href, img, meta, cat, title, lead):
        im = ''
        if img is not None:
            img = BeautifulSoup(str(img), 'html.parser').img
            for k in ('fetchpriority',):
                img.attrs.pop(k, None)
            img['loading'] = 'lazy'
            if by_slug.get(href.rstrip('/').rsplit('/', 1)[-1]) in ART_PH:
                set_ph(img, ART_PH[by_slug[href.rstrip('/').rsplit('/', 1)[-1]]], lang)
            if img.get('srcset'):
                img['sizes'] = '(max-width: 899px) 240px, 640px'
            im = f'<div class="bc-ph">{img}</div>'
        return (f'<a class="bc" href="{href}" data-cat="{e(cat)}">{im}<div class="bc-tx"><span class="bc-m">{e(meta)}</span>'
                f'<h3>{e(title)}</h3>' + (f'<p>{e(lead)}</p>' if lead else '') + '</div></a>')
    h1a, h1b = BLOG['h1'][i]
    hero = (f'<section class="bh"><div class="w"><div class="bh-l"><div class="bh-e"><span></span>{BLOG["eyebrow"][i]}</div>'
            f'<h1 class="hd">{h1a}<br><span>{h1b}</span></h1></div><p>{BLOG["lead"][i]}</p></div></section>')
    body = (f'<section class="lt lt-white bw"><div class="w"><div class="bf">{chips}</div>'
            f'<div class="bg">' + ''.join(card(*it) for it in items) + '</div></div></section>')
    secs[0].replace_with(BeautifulSoup(hero, 'html.parser'))
    for x in secs[1:]:
        x.decompose()
    main_div = soup.find(class_='dv') or soup
    main_div.append(BeautifulSoup(body + BLOG_JS, 'html.parser'))


BLOG_JS = """<script>(function(){var b=document.querySelectorAll('.bf>a');b.forEach(function(x){x.addEventListener('click',function(e){e.preventDefault();var k=x.dataset.cat;
b.forEach(function(y){y.setAttribute('aria-pressed',y===x?'true':'false')});document.querySelectorAll('.bg>.bc').forEach(function(a){a.classList.toggle('bf-off',!!k&&a.dataset.cat!==k)})})})})();</script>"""


def link_rows(soup, current):
    """Wrap the name in each price row with a link to its landing page."""
    for row in soup.select('.prow'):
        first = row.find('span')
        if first is None or first.find('a'):
            continue
        name = first.get_text(' ', strip=True)
        target = ROW_LINK.get(name)
        if not target or target == current:
            continue
        a = soup.new_tag('a', href=target)
        a['class'] = 'plink'
        for c in list(first.contents):
            a.append(c.extract())
        first.append(a)


def services_list(soup, lang):
    """«Услуги»: each row leads to its service page; the prices live there, next to the full description."""
    more = ('Подробнее', 'Толығырақ')[lang != 'ru']
    for row in soup.select('.prow'):
        card = row.find_parent(class_='card')
        link = row.find('a', class_='plink')
        lnk = card.find('a', class_='lnk') if card else None
        href = link['href'] if link else (lnk['href'] if lnk else None)
        for x in row.select('.num, .pbook'):
            x.decompose()
        if not href:
            continue
        if link:
            link.unwrap()
        row.append(BeautifulSoup(f'<a class="pgo" href="{href}">{more}<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></a>', 'html.parser'))
        row['class'] = row.get('class', []) + ['prow-go']
    h1 = soup.find('h1')
    lead = h1.find_next('p') if h1 else None
    if lead:
        lead.string = SVC_LEAD[lang != 'ru']
    # the «start here» card: name and what you get, the price is on its page
    for num in soup.find_all('span', class_='num'):
        if num.find_parent('section') is (h1.find_parent('section') if h1 else None):
            num.decompose()


SVC_LEAD = ('Выберите услугу: на её странице цена работы, как мы её делаем и ответы на частые вопросы. Запчасти считаем отдельно, точную сумму мастер называет после диагностики.',
            'Қызметті таңдаңыз: оның бетінде жұмыс бағасы, қалай істейтініміз және жиі сұрақтарға жауап бар. Қосалқы бөлшектер бөлек, нақты соманы шебер диагностикадан кейін айтады.')


# ---------- «Где стучит?» ----------

T2 = {
    'h': ('Что не так с машиной?', 'Көлікте не ақау?'),
    'sub': ('Выберите узел: покажем частые симптомы и цену работы. Точно скажет только диагностика.',
            'Түйінді таңдаңыз: жиі белгілер мен жұмыс бағасын көрсетеміз. Нақтысын тек диагностика айтады.'),
    'book': ('Записаться', 'Жазылу'),
    'swipe': ('Листайте вправо', 'Оңға қарай сырғытыңыз'),
    'sub_home': ('Выберите узел: покажем частые симптомы и чем мы поможем. Точно скажет только диагностика.',
                 'Түйінді таңдаңыз: жиі белгілер мен қалай көмектесетінімізді көрсетеміз. Нақтысын тек диагностика айтады.'),
    'all': ('Все услуги', 'Барлық қызметтер'),
    'from': ('от {p}', '{p} бастап'),
    'unsure': ('Не знаете, где проблема? Начните с диагностики на вибростенде', 'Ақау қайда екенін білмейсіз бе? Вибростендтегі диагностикадан бастаңыз'),
    'wa': ('Здравствуйте! Хочу записаться в VibroTest: {x}.', 'Сәлеметсіз бе! VibroTest-ке жазылғым келеді: {x}.'),
    'aria': ('Схема автомобиля с узлами ходовой', 'Жүріс бөлігі түйіндері бар көлік сызбасы'),
}

# x, y in the 1000x340 drawing; links: (board, ru, kk)
NODES = [
    ('stab', 380, 220, ('Стабилизатор', 'Стабилизатор'),
     ('Мелкий стук на неровностях и брусчатке.', 'Кедір-бұдыр мен тас төсемде ұсақ тықыл.'), 3000,
     [('l-stabilizator.dc.html', 'Стойки и втулки стабилизатора', 'Стабилизатор тіректері мен втулкалары')]),
    ('arms', 320, 280, ('Рычаги и сайлентблоки', 'Рычагтар мен сайлентблоктар'),
     ('Глухой удар на ямах, машину уводит при торможении.', 'Шұңқырда күңгірт соққы, тежегенде көлікті бір жаққа тартады.'), 3000,
     [('l-saylentbloki.dc.html', 'Замена сайлентблоков', 'Сайлентблоктарды ауыстыру'), ('l-rychagi.dc.html', 'Замена рычагов', 'Рычагтарды ауыстыру')]),
    ('strut', 285, 165, ('Амортизаторы и опоры', 'Амортизаторлар мен тіректер'),
     ('Машину раскачивает после кочки, скрип при повороте руля на месте.', 'Кедір-бұдырдан кейін көлік тербеледі, орнында руль бұрғанда шиқылдайды.'), 10000,
     [('l-amortizatory.dc.html', 'Замена амортизаторов', 'Амортизаторларды ауыстыру')]),
    ('hub', 215, 262, ('Ступица и ШРУС', 'Күпшек және ШРУС'),
     ('Гул растёт со скоростью или хруст при повороте.', 'Гуіл жылдамдықпен күшейеді немесе бұрылғанда сықырлайды.'), 5000,
     [('l-stupica.dc.html', 'Подшипник ступицы', 'Күпшек подшипнигі'), ('l-shrus.dc.html', 'Замена ШРУСа', 'ШРУС-ты ауыстыру')]),
    ('steer', 128, 250, ('Рулевое управление', 'Рульдік басқару'),
     ('Стук отдаёт в руль, люфт, руль тяжёлый.', 'Тықыл рульге беріледі, люфт бар, руль ауыр.'), 3000,
     [('l-tyagi.dc.html', 'Рулевые тяги и наконечники', 'Рульдік тартқыштар мен ұштықтар'), ('svc-steering-rack.dc.html', 'Рулевые рейки', 'Рульдік рейкалар')]),
    ('cool', 70, 195, ('Радиатор и патрубки', 'Радиатор және патрубкалар'),
     ('Лужа под машиной, запах антифриза, мотор греется.', 'Көлік астында шалшық, антифриз иісі, қозғалтқыш қызады.'), 3000,
     [('svc-cooling.dc.html', 'Радиаторы и патрубки', 'Радиаторлар мен патрубкалар')]),
    ('engine', 200, 170, ('Двигатель', 'Қозғалтқыш'),
     ('Горит Check Engine, мотор троит или тянет хуже.', 'Check Engine жанады, қозғалтқыш дірілдейді немесе нашар тартады.'), 5000,
     [('svc-engine.dc.html', 'Диагностика двигателя', 'Қозғалтқыш диагностикасы')]),
    ('rear', 690, 226, ('Задняя подвеска', 'Артқы аспа'),
     ('Задняя часть «гуляет» на скорости, стук сзади на кочках.', 'Жылдамдықта артқы жағы «ойнайды», кедір-бұдырда артта тықыл.'), 3000,
     [('l-saylentbloki.dc.html', 'Плавающие сайлентблоки', 'Қалқымалы сайлентблоктар'), ('svc-suspension.dc.html', 'Ремонт подвески', 'Аспаны жөндеу')]),
    ('brakes', 790, 262, ('Тормоза', 'Тежегіштер'),
     ('Скрип, биение в руль или педаль при торможении.', 'Тежегенде шиқыл, рульге немесе педальға соғу.'), 5000,
     [('svc-brakes.dc.html', 'Колодки и диски', 'Төлкелер мен дискілер')]),
    # not a part of the car: chip only, no dot on the drawing
    ('buy', None, None, ('Проверка перед покупкой', 'Сатып алар алдында тексеру'),
     ('Ходовая на вибростенде и двигатель сканером за один приезд, заключение на руки.', 'Бір келгенде жүріс бөлігі вибростендте, қозғалтқыш сканермен, қорытынды қолға.'), 12000,
     [('l-pered-pokupkoy.dc.html', 'Проверка авто перед покупкой', 'Көлікті сатып алар алдында тексеру')]),
]

CAR = '''<svg class="km-car" viewBox="0 0 1000 340" aria-hidden="true" focusable="false">
<path class="km-body" d="M60,250 L60,200 Q64,182 96,176 L330,148 Q352,146 372,134 L470,84 Q484,76 504,76 L748,76 Q770,76 786,90 L866,150 Q880,160 905,164 L935,170 Q950,174 950,190 L950,250 L870,250 A80,80 0 0 0 710,250 L295,250 A80,80 0 0 0 135,250 Z"/>
<path class="km-glass" d="M392,140 L478,92 Q488,86 500,86 L600,86 L600,140 Z M616,86 L744,86 Q760,86 772,98 L832,140 L616,140 Z"/>
<g class="km-xray">
<rect x="74" y="184" width="22" height="50" rx="4"/>
<rect x="128" y="160" width="150" height="58" rx="10" stroke-dasharray="5 6"/>
<path d="M215,262 L262,160 M790,262 L768,174 M110,244 L250,244 M215,262 L372,214 M215,262 L340,268 M690,226 L790,262 M640,236 L760,236"/>
</g>
<g class="km-wheel"><circle cx="215" cy="262" r="58"/><circle cx="215" cy="262" r="28"/><circle cx="790" cy="262" r="58"/><circle cx="790" cy="262" r="28"/></g>
<path class="km-trim" d="M600,86 L600,232 M392,140 L380,232 M832,140 L840,232"/><path class="km-light" d="M62,196 L92,190 L96,204 L64,208 Z M936,178 L948,182 L948,200 L934,198 Z"/>
<path class="km-road" d="M20,322 L980,322"/>
</svg>'''

CSS = '''
.km{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:40px;align-items:start}
.km-hd{display:flex;flex-direction:column;gap:14px;margin-bottom:32px}
.km-hd h2{font:800 clamp(30px,3.4vw,46px)/1.06 'Geologica',system-ui,sans-serif;letter-spacing:-.02em;margin:0}
.km-hd p{color:#A9B4C2;font-size:17px;line-height:1.6;margin:0;max-width:640px}
.km-fig{position:relative;border-radius:16px;background:#0E131A;border:1px solid rgba(255,255,255,.08);padding:28px 20px 18px}
.km-car{display:block;width:100%;height:auto}
.km-body{fill:#141B25;stroke:#3A4757;stroke-width:2.5}
.km-glass{fill:#0E1520;stroke:#2B3644;stroke-width:2}
.km-xray *{fill:none;stroke:#2F6EA3;stroke-width:2;opacity:.55}
.km-wheel circle{fill:#0B1018;stroke:#56647A;stroke-width:3}
.km-wheel circle:nth-child(2n){fill:none;stroke:#2B3644}
.km-trim{fill:none;stroke:#252F3C;stroke-width:2}.km-light{fill:#5AAEF2;opacity:.5}
.km-fig{overflow:hidden}
.km-road{stroke:#2B3644;stroke-width:2;stroke-dasharray:2 10}
.km-dots{position:absolute;inset:28px 20px 18px}
.km-dot{position:absolute;width:34px;height:34px;margin:-17px 0 0 -17px;border-radius:50%;border:0;padding:0;background:transparent;cursor:pointer;display:flex;align-items:center;justify-content:center;font:600 12px 'JetBrains Mono',monospace;color:#FFFFFF}
.km-dot::before{content:'';position:absolute;inset:7px;border-radius:50%;background:#0071BC;box-shadow:0 0 0 2px #0A0D12}
.km-dot::after{content:'';position:absolute;inset:7px;border-radius:50%;border:2px solid #5AAEF2;opacity:0;animation:kmPulse 2.6s ease-out infinite}
.km-dot span{position:relative}
.km-dot[aria-pressed=true]::before{background:#FFFFFF}.km-dot[aria-pressed=true] span{color:#0071BC}
.km-dot[aria-pressed=true]::after{animation-duration:1.4s}
.km-dot:focus-visible{outline:2px solid #5AAEF2;outline-offset:2px}
@keyframes kmPulse{0%{transform:scale(1);opacity:.8}100%{transform:scale(2.3);opacity:0}}
.km-list{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}
.km-chip{min-height:40px;padding:0 14px;border-radius:999px;border:1px solid rgba(255,255,255,.16);background:transparent;color:#D5DCE5;font:500 14px 'Inter',system-ui,sans-serif;cursor:pointer;display:inline-flex;align-items:center;gap:8px}
.km-chip b{font:600 12px 'JetBrains Mono',monospace;color:#5AAEF2}
.km-chip[aria-pressed=true]{background:#0071BC;border-color:#0071BC;color:#FFFFFF}.km-chip[aria-pressed=true] b{color:#FFFFFF}
.km-panel{display:flex;flex-direction:column;gap:16px;padding:32px;border-radius:18px;background:#11161E;border:1px solid rgba(255,255,255,.08);min-height:100%}
.km-panel[hidden]{display:none}
.km-panel .k{font:600 13px 'JetBrains Mono',monospace;color:#5AAEF2}
.km-panel h3{font:700 28px/1.12 'Geologica',system-ui,sans-serif;margin:0}
.km-panel p{color:#A9B4C2;font-size:16px;line-height:1.65;margin:0}
.km-price{font:600 30px 'JetBrains Mono',monospace;letter-spacing:-.02em}
.km-links{display:flex;flex-direction:column;border-top:1px solid rgba(255,255,255,.1)}
.km-links a{display:flex;justify-content:space-between;gap:12px;padding:14px 0;border-bottom:1px solid rgba(255,255,255,.1);color:#EEF2F7;font-weight:600}
.km-links a:hover{color:#5AAEF2}
.km-panel .btn{align-self:flex-start;margin-top:auto}
.km-unsure{display:inline-block;margin-top:22px;color:#8A96A6;font-size:15px}
.km-unsure a{color:#5AAEF2}
.km-all{display:inline-flex;align-items:center;gap:8px;margin-top:32px;min-height:52px;padding:0 24px;border-radius:12px;background:#1B2638;color:#EEF2F7!important;font-weight:600;font-size:15px}
.km-all:hover{background:#243248;color:#FFFFFF}
.plink{color:inherit;border-bottom:1px solid currentColor;border-bottom-color:rgba(127,140,160,.45)}
.plink:hover{color:#0071BC}
.prow .plink:hover{color:#5AAEF2}
.km-swipe{display:none}
@media (max-width:899px){.km{display:block}
.km-fig{padding:14px 6px 8px}.km-dots{inset:14px 6px 8px;pointer-events:none}
.km-dot{width:14px;height:14px;margin:-7px 0 0 -7px;font-size:0}.km-dot::before{inset:2px;box-shadow:none;opacity:.55}.km-dot::after{display:none}
.km-dot[aria-pressed=true]{width:30px;height:30px;margin:-15px 0 0 -15px;font-size:11px}.km-dot[aria-pressed=true]::before{inset:5px;opacity:1;background:#FFFFFF;box-shadow:0 0 0 6px rgba(0,113,188,.35)}
.km-dot[aria-pressed=true]::after{display:block;inset:5px}
.km-list{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:16px}
.km-chip{min-height:46px;padding:8px 12px;font-size:14px;line-height:1.25;justify-content:center;text-align:center;border-radius:12px}.km-chip b{font-size:13px}
.km-swipe{display:flex;align-items:center;gap:6px;margin-top:8px;font-size:13px;color:#6F7B8B}
.km-side{margin-top:16px}
.km-panel{padding:22px 20px;gap:12px}.km-panel h3{font-size:22px}.km-price{font-size:24px}.km-panel .btn{width:100%}
.km-unsure{margin-top:16px;font-size:14px}.km-all{margin-top:20px}.km-hd{margin-bottom:18px}.km-hd p{font-size:15px}}

.ft-card{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);gap:64px;align-items:start}
.ft-main{display:flex;flex-direction:column;gap:22px}
.ft-main h2{font:800 clamp(30px,3.6vw,50px)/1.04 'Geologica',system-ui,sans-serif;letter-spacing:-.02em;margin:0}
.ft-main>p{color:#A9B4C2;font-size:17px;line-height:1.65;margin:0}
.ft-steps{list-style:none;margin:4px 0 0;padding:0;counter-reset:st;border-top:1px solid rgba(255,255,255,.1)}
.ft-steps li{counter-increment:st;display:grid;grid-template-columns:28px 1fr;column-gap:12px;row-gap:6px;padding:18px 0;border-bottom:1px solid rgba(255,255,255,.1)}
.ft-steps li::before{content:counter(st);grid-row:span 2;color:#5AAEF2;font-weight:600;font-size:16px;line-height:1.4}
.ft-steps b{font-size:16px;color:#EEF2F7}.ft-steps span{font-size:15px;line-height:1.55;color:#A9B4C2}
.ft-cta{display:flex;align-items:center;gap:26px;flex-wrap:wrap;margin-top:auto}
.ft-cta .lnk{color:#EEF2F7;font-weight:600;font-size:15px;border-bottom:1px solid rgba(255,255,255,.28);padding-bottom:3px}
.ft-side{display:flex;flex-direction:column;gap:16px}
.ft-pic{position:relative;border-radius:14px;overflow:hidden;background:#11161E;aspect-ratio:4/5}
.ft-pic img{width:100%;height:100%;object-fit:cover;display:block}
.ft-get{padding:22px;border-radius:16px;background:#FFFFFF;color:#0B1220;box-shadow:0 10px 30px rgba(0,0,0,.25)}
.ft-get h3{font:700 19px 'Geologica',system-ui,sans-serif;margin:0 0 8px}
.ft-get ul{list-style:none;margin:0;padding:0}
.ft-row{display:flex;align-items:center;gap:14px;padding:14px 0;border-bottom:1px solid #E6EAF0;font-size:15px;line-height:1.45}
.ft-st{flex:none;min-width:104px;padding:4px 10px;border-radius:999px;font-size:13px;font-weight:600;text-align:center}
.ft-st.urgent{background:#FDE8E8;color:#B42318}.ft-st.later{background:#FEF3D7;color:#8A5A00}.ft-st.ok{background:#DDF4E6;color:#17663A}
.ft-get .ft-st{width:142px;min-width:0;padding:5px 8px}.ft-get .ft-row:last-child{border-bottom:0;padding-bottom:6px}.ft-get h3{padding-bottom:12px;border-bottom:1px solid #E6EAF0}
.ft-get p{margin:8px 0 0;padding-top:12px;border-top:1px solid #E6EAF0;font-size:13px;color:#5B6576}
.dots{display:flex;gap:6px;margin-top:14px}.dots span{width:6px;height:6px;border-radius:3px;background:#3A4556;transition:width .2s,background .2s}.dots span.on{width:18px;background:#5AAEF2}
.chips{list-style:none;margin:14px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.chips li{padding:8px 12px;border-radius:10px;background:#11161E;border:1px solid rgba(255,255,255,.08);font-size:14px;color:#D5DCE5}
.chips.cn li{border-color:rgba(90,174,242,.35);color:#EEF2F7}
.chips-h{margin:18px 0 0;font-size:13px;color:#8A96A6}
@media (max-width:899px){.ft-card{grid-template-columns:minmax(0,1fr);gap:20px}
.ft-main{gap:16px}.ft-main>p{font-size:15px}.ft-pic{aspect-ratio:16/10}
.ft-cta{gap:18px}.ft-cta .btn{width:100%}.ft-get{padding:20px 18px;margin-top:12px}.ft-st{min-width:112px}
.ft-card{display:flex;flex-direction:column;gap:16px}.ft-main,.ft-side{display:contents}
.ft-main h2{order:1}.ft-main>p{order:2}.ft-pic{order:3}.ft-steps{order:4}.ft-cta{order:5;margin-top:4px}.ft-get{order:6}
.stack{display:flex!important;flex-direction:column!important;gap:12px!important;overflow:visible!important;margin:16px 0 0!important;padding:0!important}.stack>*{width:auto!important;flex:none!important}
.brands{margin-top:18px;font-size:17px;line-height:1.75;color:#EEF2F7;font-weight:600}.brands i{font-style:normal;color:#4A5568}.brands span{white-space:nowrap}.brands-h{margin-top:22px;margin-bottom:-10px;font-size:14px;color:#8A96A6}
.tap{display:inline-block;padding:12px 0;margin:-12px 0}}
.bb{transition:transform .25s ease,opacity .25s ease}
.bb.bb-off{transform:translateY(110%);opacity:0;pointer-events:none}
@media (prefers-reduced-motion:reduce){.km-dot::after,.km-fig::after{animation:none}.km-fig::after{display:none}}
'''

JS = r'''
// car map: a dot or a chip picks the node and its card shows.
[].forEach.call(document.querySelectorAll('[data-km]'),function(km){
 var btns=km.querySelectorAll('[data-node]'),panels=km.querySelectorAll('.km-panel');
 [].forEach.call(btns,function(b){b.addEventListener('click',function(){var id=b.getAttribute('data-node');
  [].forEach.call(btns,function(x){x.setAttribute('aria-pressed',x.getAttribute('data-node')===id?'true':'false')});
  [].forEach.call(panels,function(p){p.hidden=p.getAttribute('data-panel')!==id})})});
});
[].forEach.call(document.querySelectorAll('[data-km-m]'),function(km){
 var cds=km.querySelectorAll('.km-cd'),pns=km.querySelectorAll('.km-pn'),dots=km.querySelectorAll('.km-dot'),cur='';
 function show(id){cur=id;
  [].forEach.call(cds,function(c){c.setAttribute('aria-expanded',c.getAttribute('data-node')===id?'true':'false')});
  [].forEach.call(pns,function(p){p.hidden=p.getAttribute('data-panel')!==id});
  [].forEach.call(dots,function(d){d.setAttribute('aria-pressed',d.getAttribute('data-node')===id?'true':'false')})}
 [].forEach.call(cds,function(c){c.addEventListener('click',function(){var id=c.getAttribute('data-node');show(cur===id?'':id)})});
 [].forEach.call(km.querySelectorAll('.km-x'),function(x){x.addEventListener('click',function(){show('')})});
});
// carousels with dots: the active dot follows the swipe
[].forEach.call(document.querySelectorAll('[data-dots]'),function(r){var d=r.parentNode.querySelector('.dots');if(!d)return;var dots=d.children;
 r.addEventListener('scroll',function(){var w=r.children[0].getBoundingClientRect().width+(parseFloat(getComputedStyle(r).columnGap)||12),k=r.scrollLeft>=r.scrollWidth-r.clientWidth-4?dots.length-1:Math.min(dots.length-1,Math.round(r.scrollLeft/w));
  [].forEach.call(dots,function(s,j){s.classList.toggle('on',j===k)});r.parentNode.classList.toggle('at-end',k===dots.length-1)},{passive:true})});
// phones: the bottom «Записаться / звонок» bar steps aside while another booking button is on screen
(function(){var bb=document.querySelector('.bb');if(!bb||!('IntersectionObserver' in window))return;
 var seen=new Set(),io=new IntersectionObserver(function(es){es.forEach(function(e){e.intersectionRatio>=.5?seen.add(e.target):seen.delete(e.target)});
  bb.classList.toggle('bb-off',seen.size>0)},{threshold:[0,.5,1]});
 [].forEach.call(document.querySelectorAll('main a[href*="wa.me"].btn, main .btn-p, main form[data-book] [type=submit], main .mbtn'),function(b){
  if(b.offsetParent!==null||getComputedStyle(b).display!=='none')io.observe(b)});
})();
'''


def km_phone(lang, url_for, wa, sid, prices, dots, head, tail):
    """Phones: the drawing on top, a swipeable row of part cards; a tapped card opens its panel below the row."""
    i = 0 if lang == 'ru' else 1
    from urllib.parse import quote
    cards, panels = [], []
    for key, x, y, title, text, price, links in NODES:
        t = html.escape(title[i])
        cards.append(f'<button type="button" class="km-cd" data-node="{key}" aria-expanded="false"><b>{t}</b><span>{html.escape(text[i])}</span></button>')
        rows = ''.join(f'<a href="{url_for(lang, b)}">{html.escape(l[i])}</a>' for b, *l in links)
        msg = quote(T2['wa'][i].replace('{x}', title[i].lower() if lang == 'ru' else title[i]), safe='')
        extra = ''
        if prices:
            p = f'{price:,}'.replace(',', ' ') + ' ₸'
            extra = f'<div class="km-pb"><span class="km-price">{T2["from"][i].format(p=p)}</span><a class="btn btn-p" href="{wa}?text={msg}">{T2["book"][i]}</a></div>'
        panels.append(f'<div class="km-pn" data-panel="{key}" hidden><div class="km-pn-h"><b>{t}</b>'
                      f'<button type="button" class="km-x" aria-label="{("Закрыть", "Жабу")[i]}"></button></div>{rows}{extra}</div>')
    dots_off = ''.join(dots).replace('aria-pressed="true"', 'aria-pressed="false"')
    return (f'<section{f' id="{sid}"' if sid else ''} class="km-sec km-m" data-km-m style="padding: 48px 0 24px"><div>'
            f'<div class="km-hd" style="padding: 0 16px"><h2>{T2["h"][i]}</h2></div>'
            f'<div style="padding: 0 16px"><div class="km-fig" role="group" aria-label="{T2["aria"][i]}">{CAR}<div class="km-dots">{dots_off}</div></div></div>'
            f'<div class="km-rw"><div class="km-rail" data-dots>{"".join(cards)}</div>'
            f'<div class="dots km-rd" aria-hidden="true">{"".join("<span class=on></span>" if n == 0 else "<span></span>" for n in range(len(cards)))}</div></div>'
            f'<div style="padding: 0 16px">{"".join(panels)}'
            f'<span class="km-unsure">{head}? <a href="{url_for(lang, "svc-vibrostand.dc.html")}">{tail.strip()}</a></span>'
            + ('' if prices else f'<a class="km-all" href="{url_for(lang, "Services.dc.html")}">{T2["all"][i]}</a>')
            + '</div></div></section>')


def knock_map(lang, url_for, wa, phone=False, sid='', prices=True):
    i = 0 if lang == 'ru' else 1
    from urllib.parse import quote
    dots, chips, panels = [], [], []
    for n, (key, x, y, title, text, price, links) in enumerate(NODES, 1):
        on = n == 1
        t = html.escape(title[i])
        if x is not None:
            dots.append(f'<button type="button" class="km-dot" data-node="{key}" aria-pressed="{"true" if on else "false"}" '
                        f'aria-label="{t}" style="left:{x / 10:.1f}%;top:{y / 3.4:.1f}%"></button>')
        chips.append(f'<button type="button" class="km-chip" data-node="{key}" aria-pressed="{"true" if on else "false"}">{t}</button>')
        p = f'{price:,}'.replace(',', ' ') + ' ₸'
        rows = ''.join(f'<a href="{url_for(lang, b)}"><span>{html.escape(l[i])}</span></a>' for b, *l in links)
        msg = quote(T2['wa'][i].replace('{x}', title[i].lower() if lang == 'ru' else title[i]), safe='')
        panels.append(f'<div class="km-panel" data-panel="{key}"{"" if on else " hidden"}><h3>{t}</h3>'
                      f'<p>{html.escape(text[i])}</p>' + (f'<div class="km-price">{T2["from"][i].format(p=p)}</div>' if prices else '') +
                      f'<div class="km-links">{rows}</div>' + (f'<a class="btn btn-p" href="{wa}?text={msg}">{T2["book"][i]}</a>' if prices else '') + '</div>')
    unsure = T2['unsure'][i]
    head, tail = unsure.rsplit('?', 1) if '?' in unsure else ('', unsure)
    if phone:
        return km_phone(lang, url_for, wa, sid, prices, dots, head, tail)
    return (f'<section{f' id="{sid}"' if sid else ''} class="km-sec" data-km style="padding: {"56px 16px 16px" if phone else "120px 0 0"}"><div class="{"" if phone else "w"}">'
            f'<div class="km-hd"><h2>{T2["h"][i]}</h2><p>{T2["sub" if prices else "sub_home"][i]}</p></div>'
            f'<div class="km"><div><div class="km-fig" role="group" aria-label="{T2["aria"][i]}">{CAR}<div class="km-dots">{"".join(dots)}</div></div>'
            f'<div class="km-list">{"".join(chips)}</div>'
            f'<span class="km-unsure">{head}? <a href="{url_for(lang, "svc-vibrostand.dc.html")}">{tail.strip()}</a></span></div>'
            f'<div class="km-side">{"".join(panels)}</div></div>'
            + ('' if prices else f'<a class="km-all" href="{url_for(lang, "Services.dc.html")}">{T2["all"][i]}</a>')
            + '</div></section>')



# ---------- home: the stand comes first, like the injector card on viton.kz ----------

F = {
    'h': ('Диагностика ходовой на вибростенде', 'Вибростендте жүріс бөлігінің диагностикасы'),
    'p': ('Машина стоит на платформах своим весом, стенд раскачивает подвеску, как на кочках. Датчики шума на рычагах, стойках и тягах показывают, какой узел стучит.',
          'Көлік платформаларда өз салмағымен тұрады, стенд аспаны кедір-бұдырдағыдай тербетеді. Рычагтардағы, тіректер мен тартқыштардағы шу датчиктері қай түйін тықылдайтынын көрсетеді.'),
    'steps': (
        ('Ставим машину на стенд', 'Көлікті стендке қоямыз',
         'Колёса встают на платформы. Подходит седан, кроссовер, джип и пикап.', 'Дөңгелектер платформаларға тұрады. Седан, кроссовер, джип және пикап сияды.'),
        ('Стенд трясёт подвеску', 'Стенд аспаны тербетеді',
         'Как на плохой дороге, только на месте. Датчики слушают каждый узел.', 'Нашар жолдағыдай, бірақ бір орында. Датчиктер әр түйінді тыңдайды.'),
        ('Мастер показывает, что стучит', 'Шебер не тықылдайтынын көрсетеді',
         'Люфт видно своими глазами, без «вроде бы рычаг».', 'Саңылауды өз көзіңізбен көресіз, «рычаг сияқты» деген болжамсыз.'),
        ('Вы получаете акт', 'Сіз акт аласыз',
         'Что срочно, что можно позже, что в норме. Ремонт у нас не обязателен.', 'Не шұғыл, не кейінірек, не қалыпты. Жөндеуді бізде жасау міндетті емес.')),
    'get': ('Что вы получите на руки', 'Қолыңызға не беріледі'),
    'rows': ((('urgent', 'Срочно', 'Стойка стабилизатора, передняя левая'), ('urgent', 'Шұғыл', 'Стабилизатор тірегі, алдыңғы сол жақ')),
             (('later', 'Можно позже', 'Сайлентблок заднего рычага'), ('later', 'Кейінірек болады', 'Артқы рычагтың сайлентблогы')),
             (('ok', 'В норме', 'Рулевая рейка, амортизаторы'), ('ok', 'Қалыпты', 'Рульдік рейка, амортизаторлар'))),
    'cap': ('Так выглядит заключение.', 'Қорытынды осылай көрінеді.'),
    'book': ('Записаться на диагностику', 'Диагностикаға жазылу'),
    'more': ('Как работает стенд', 'Стенд қалай жұмыс істейді'),
    'msg': WA_STAND,
    'alt': ('Колесо автомобиля на платформе вибростенда VibroTest', 'VibroTest вибростенд платформасындағы көлік дөңгелегі'),
}

def stand_feature(lang, url_for, wa, phone=False):
    """The stand and how a visit goes, in one block. The desktop page has the large paper sample right after it,
    so the short «на руки» list stays only on phones."""
    from urllib.parse import quote
    i = 0 if lang == 'ru' else 1
    steps = ''.join(f'<li><b>{st[i]}</b><span>{st[2 + i]}</span></li>' for st in F['steps'])
    rows = ''.join(f'<li class="ft-row"><span class="ft-st {r[i][0]}">{r[i][1]}</span><span>{r[i][2]}</span></li>' for r in F['rows'])
    return (f'<section class="ft-sec" style="padding: {"40px 16px 8px" if phone else "110px 0 0"}"><div class="{"" if phone else "w"}">'
            f'<div class="ft-card"><div class="ft-main"><h2>{F["h"][i]}</h2><p>{F["p"][i]}</p>'
            f'<ol class="ft-steps">{steps}</ol>'
            f'<div class="ft-cta"><a class="btn btn-p" href="{wa}?text={quote(F["msg"][i], safe="")}">{F["book"][i]}</a>'
            f'<a class="lnk" href="{url_for(lang, "svc-vibrostand.dc.html")}">{F["more"][i]}</a></div></div>'
            f'<div class="ft-side"><div class="ft-pic"><img src="/img/vt-01-800.webp" srcset="/img/vt-01-800.webp 800w, /img/vt-01-1600.webp 1600w" '
            f'sizes="(max-width: 900px) 100vw, 40vw" alt="{F["alt"][i]}" loading="lazy" decoding="async">'
            '</div>'
            + (f'<div class="ft-get"><h3>{F["get"][i]}</h3><ul>{rows}</ul><p>{F["cap"][i]}</p></div>' if phone else '')
            + '</div></div></div></section>')


def to_dots(soup):
    """Carousels: dots instead of a «1 / 3» counter."""
    for rail in soup.select('[data-rail]'):
        cnt = soup.find(id=rail['data-rail'])
        n = len([c for c in rail.children if getattr(c, 'name', None)])
        if cnt is None or n < 2:
            continue
        dots = BeautifulSoup('<div class="dots" aria-hidden="true">' + ''.join(
            f'<span{" class=on" if k == 0 else ""}></span>' for k in range(n)) + '</div>', 'html.parser')
        cnt.replace_with(dots)
        rail['data-dots'] = '1'
        del rail['data-rail']


BRANDS = {
    'h': ('Работаем с японскими, корейскими, европейскими и китайскими машинами',
          'Жапон, корей, еуропа және қытай көліктерімен жұмыс істейміз'),
    'cn': ('Li Auto', 'Zeekr', 'Geely', 'Chery', 'Changan', 'Omoda', 'MG', 'Deepal'),
    'rest': ('Toyota', 'Lexus', 'Subaru', 'Honda', 'Hyundai', 'Kia', 'BMW', 'Mercedes-Benz', 'Audi', 'Volkswagen', 'Škoda', 'Volvo'),
    'more': ('и другие', 'және басқалар'),
    'no': ('Грузовые и спецтехнику не обслуживаем.', 'Жүк көліктері мен арнайы техниканы қабылдамаймыз.'),
    'faq': ('Легковые, кроссоверы, джипы и пикапы, в том числе китайские. Грузовые и спецтехнику не берём.',
            'Жеңіл көліктер, кроссоверлер, джиптер мен пикаптар, оның ішінде қытайлық. Жүк көліктері мен арнайы техниканы қабылдамаймыз.'),
}


# every article: (board, slug, ru title, related service boards); the five older ones come from the root build
_OLD_ARTS = (('art-knock.dc.html', 'stuk-v-podveske-na-kochkah', 'Стук в подвеске на кочках: 7 частых причин', ('svc-suspension.dc.html', 'l-stabilizator.dc.html', 'svc-vibrostand.dc.html')),
             ('art-steering-knock.dc.html', 'stuk-v-rule', 'Стучит в руле: рейка, тяги или наконечники', ('svc-steering-rack.dc.html', 'l-tyagi.dc.html')),
             ('art-rack.dc.html', 'restavraciya-rulevoy-reyki', 'Реставрация рулевой рейки или замена: что выбрать', ('svc-steering-rack.dc.html',)),
             ('art-stand-vs-lift.dc.html', 'vibrostend-ili-podemnik', 'Вибростенд или подъёмник: что точнее находит стук', ('svc-vibrostand.dc.html',)),
             ('art-before-buying.dc.html', 'hodovaya-pered-pokupkoy', 'Как проверить ходовую перед покупкой машины', ('l-pered-pokupkoy.dc.html',)))
ALL_ARTS = [(x['board'], x['slug'], tuple(x['h1']), tuple(x.get('svc', ()))) for x in ARTICLES] + \
           [(b, sl, (t, _KK.get(t, t)), svc) for b, sl, t, svc in _OLD_ARTS]
EXTRA_T = {
    'toc': ('Содержание', 'Мазмұны'),
    'read': ('Что ещё почитать', 'Тағы не оқуға болады'),
    'wa': ('Здравствуйте! Пишу с сайта по теме «{t}».', 'Сәлеметсіз бе! Сайттан «{t}» тақырыбы бойынша жазып отырмын.'),
    'arts': ('Статьи по теме', 'Тақырып бойынша мақалалар'),
    'scope_h': ('Что входит в диагностику ходовой на вибростенде', 'Вибростендте жүріс бөлігін диагностикалауға не кіреді'),
    'scope_stand': (
        'На стенде колёса стоят на платформах, а подвеска остаётся под весом автомобиля. Мастер пытается воспроизвести стук, с помощью датчиков шума уточняет, откуда он идёт, и проверяет люфты.',
        'Стендте дөңгелектер платформаларда тұрады, ал аспаға көліктің өз салмағы түседі. Шебер тықылды қайталап көреді, шу датчиктері арқылы оның қайдан шығатынын анықтап, саңылауларды тексереді.'),
    'scope_lift': (
        'Подъёмник дополняет проверку на стенде, когда нужно осмотреть деталь снизу: например, проверить пыльник, следы течи или состояние резины сайлентблока. На подъёмнике подвеска разгружена, поэтому стук, который слышен только под нагрузкой, может не повториться.',
        'Бөлшекті астынан қарау қажет болса, көтергіш стендтегі тексеруді толықтырады: мысалы, шаңқапты, сұйықтық аққан іздерді немесе сайлентблок резеңкесінің күйін тексеруге болады. Көтергіште аспаға салмақ түспейді, сондықтан тек жүктеме кезінде естілетін тықыл қайталанбауы мүмкін.'),
    'scope_link': ('Подробнее: чем вибростенд отличается от подъёмника', 'Толығырақ: вибростенд пен көтергіштің айырмасы'),
    'nohelp_h': ('Когда стенд не поможет', 'Стенд қашан көмектеспейді'),
    'nohelp': (('Вибрация на скорости 80–120 км/ч. Чаще всего это балансировка колёс или развал-схождение: их проверяют на балансировочном станке и стенде сход-развала.',
                '80–120 км/сағ жылдамдықтағы діріл. Көбіне бұл дөңгелек теңгерімі немесе развал-схождение: оларды теңгерім станогында және сход-развал стендінде тексереді.'),
               ('Шум двигателя, коробки или выхлопа. Стенд проверяет ходовую и рулевое, для мотора нужна отдельная диагностика.',
                'Қозғалтқыштың, қораптың немесе шығару жүйесінің шуы. Стенд жүріс бөлігі мен рульді тексереді, моторға бөлек диагностика керек.'),
               ('Звук появляется только на холодную или на одной скорости. Тогда мастер едет с вами на короткий тест-драйв.',
                'Дыбыс тек суық күйде немесе бір жылдамдықта шығады. Онда шебер сізбен бірге қысқа тест-драйвқа шығады.')),
}


def art_more(soup, art, c, i):
    """A short «what to do now» plan right before the FAQ, and more questions in it."""
    e = html.escape
    faq_h = {'Частые вопросы', _KK.get('Частые вопросы', 'Жиі қойылатын сұрақтар')}
    fh = next((h for h in art.find_all('h2', recursive=False) if h.get_text(' ', strip=True) in faq_h), None)
    plan = BeautifulSoup(f'<h2>{DO_H[i]}</h2><ol class="doit">' + ''.join(f'<li>{e(x[i])}</li>' for x in c['do']) + '</ol>', 'html.parser')
    if fh is not None:
        for h, paras in c.get('sec', ()):
            fh.insert_before(BeautifulSoup(f'<h2>{e(h[i])}</h2>' + ''.join(f'<p>{e(p[i])}</p>' for p in paras), 'html.parser'))
        fh.insert_before(plan)
    box = next((d.parent for d in art.find_all('details')), None)
    if box is None:
        return
    pm = box.find('svg')
    for q in c['faq']:
        box.append(BeautifulSoup(f'<details><summary>{e(q[0][i])}{pm or ""}</summary><p class="ans">{e(q[1][i])}</p></details>', 'html.parser'))


def article_extras(soup, name, lang, url_for, wa):
    """Articles: a contents list, «Что ещё почитать» after the answer box, and a WhatsApp link that names the topic."""
    i = 0 if lang == 'ru' else 1
    art = soup.find('article', class_='art')
    me = next((x for x in ALL_ARTS if x[0] == name), None)
    if art is None or me is None:
        return
    if name in ART:
        c = dict(ART[name])
        if name in MORE:
            c['faq'] = c['faq'] + MORE[name]['faq']
            c['sec'] = MORE[name]['sec']
        art_more(soup, art, c, i)
    hs = [h for h in art.find_all('h2', recursive=False)]
    if len(hs) >= 3:
        for n, h in enumerate(hs, 1):
            h['id'] = f's{n}'
        toc = BeautifulSoup(f'<nav class="toc" aria-label="{EXTRA_T["toc"][i]}"><b>{EXTRA_T["toc"][i]}</b><ol>'
                            + ''.join(f'<li><a href="#s{n}">{html.escape(h.get_text(" ", strip=True))}</a></li>' for n, h in enumerate(hs, 1))
                            + '</ol></nav>', 'html.parser')
        hs[0].insert_before(toc)
    from urllib.parse import quote
    for a in art.find_all('a', href=re.compile(r'wa\.me')):
        a['href'] = re.sub(r'\?.*$', '', a['href']) + '?text=' + quote(EXTRA_T['wa'][i].format(t=me[2][i]), safe='')
    same = [x for x in ALL_ARTS if x[0] != name and set(x[3]) & set(me[3])]
    rest = [x for x in ALL_ARTS if x[0] != name and x not in same]
    pick = (same + rest)[:3]
    art.append(BeautifulSoup(f'<div class="readmore"><h2>{EXTRA_T["read"][i]}</h2><ul>'
                             + ''.join(f'<li><a href="{url_for(lang, x[0])}">{html.escape(x[2][i])}</a></li>' for x in pick)
                             + '</ul></div>', 'html.parser'))


def service_extras(soup, name, lang, url_for):
    """Service pages: articles that answer the same question; the stand page also says honestly what it will not find."""
    i = 0 if lang == 'ru' else 1
    faq = next((d.find_parent('section') for d in soup.find_all('details') if 'km-it' not in (d.get('class') or [])), None)
    if faq is None:
        return
    arts = [x for x in ALL_ARTS if name in x[3]][:4]
    if name in SVC:
        long_text(soup, faq, SVC[name], i)
    if name == 'svc-vibrostand.dc.html':
        faq.insert_before(BeautifulSoup(
            f'<section class="vt-x svx" style="padding: 0 0 72px"><div class="w"><h2>{html.escape(EXTRA_T["scope_h"][i])}</h2>'
            f'<p>{html.escape(EXTRA_T["scope_stand"][i])}</p><p>{html.escape(EXTRA_T["scope_lift"][i])}</p>'
            f'<p><a href="{url_for(lang, "art-stand-vs-lift.dc.html")}">{html.escape(EXTRA_T["scope_link"][i])}</a></p>'
            '</div></section>', 'html.parser'))
        faq.insert_before(BeautifulSoup(
            f'<section class="vt-x" style="padding: 0 0 72px"><div class="w"><h2>{EXTRA_T["nohelp_h"][i]}</h2><ul class="nohelp">'
            + ''.join(f'<li>{html.escape(t[i])}</li>' for t in EXTRA_T['nohelp'])
            + f'</ul><p><a href="{url_for(lang, "svc-engine.dc.html")}">{("Диагностика двигателя", "Қозғалтқыш диагностикасы")[i]}</a></p></div></section>', 'html.parser'))
    if arts:
        faq.insert_before(BeautifulSoup(
            f'<section class="vt-x" style="padding: 0 0 72px"><div class="w"><h2>{EXTRA_T["arts"][i]}</h2><ul class="artlist">'
            + ''.join(f'<li><a href="{url_for(lang, x[0])}">{html.escape(x[2][i])}</a></li>' for x in arts)
            + '</ul></div></section>', 'html.parser'))


def long_text(soup, faq, c, i):
    """Full description before the prices: what the part is, why it wears, a self-check, what moves the price."""
    e = html.escape
    sec = lambda body, last=False: (f'<section class="vt-x svx{" svx-end" if last else ""}" style="padding: clamp(36px, 4.5vw, 64px) 0 {"clamp(45px, 6.94vw, 100px)" if last else "0"}">'
                                    f'<div class="w">{body}</div></section>')
    (h, paras), (th, rows) = c['d'], c['t']
    out = sec(f'<h2>{e(h[i])}</h2>' + ''.join(f'<p>{e(p[i])}</p>' for p in paras))
    if 'w' in c:
        wh, wp = c['w']
        out += sec(f'<h2>{e(wh[i])}</h2>' + ''.join(f'<p>{e(p[i])}</p>' for p in wp))
    if 'c' in c:
        ch, ci, items = c['c']
        out += sec(f'<h2>{e(ch[i])}</h2><p>{e(ci[i])}</p><ul class="nohelp">' + ''.join(f'<li>{e(x[i])}</li>' for x in items) + '</ul>')
    if 'p' in c:
        ph, pi = c['p']
        out += sec(f'<h2>{e(ph[i])}</h2><ul class="nohelp">' + ''.join(f'<li>{e(x[i])}</li>' for x in pi) + '</ul>')
    head = (('Что влияет', 'Не әсер етеді'), ('Как именно', 'Қалай'))
    out += sec(f'<h2>{e(th[i])}</h2><table class="svx-t"><thead><tr><th>{head[0][i]}</th><th>{head[1][i]}</th></tr></thead><tbody>'
               + ''.join(f'<tr><td>{e(r[i])}</td><td>{e(r[2 + i])}</td></tr>' for r in rows) + '</tbody></table>', last=True)
    price = soup.find('section', class_='prdk')
    (price or faq).insert_before(BeautifulSoup(out, 'html.parser'))
    box = next((d.parent for d in faq.find_all('details')), None)
    if box is None:
        return
    pm = box.find('svg', class_='pm')
    for q in c['f']:
        d = BeautifulSoup(f'<details><summary>{e(q[i])}{pm or ""}</summary><p class="ans">{e(q[2 + i])}</p></details>', 'html.parser')
        box.append(d)


def patch_graph(graph, base, lang):
    """One Person for Viktor on every page, tied to both of his services; the shop gets its 2GIS map."""
    pid = f'{base}/#viktor'
    used = False
    addr = None
    for n in graph:
        if n.get('@type') == 'Article' and n.get('author', {}).get('@type') == 'Person':
            n['author'] = {'@id': pid}
            n['dateModified'] = max(n.get('dateModified', ''), '2026-10-28')
            used = True
        if n.get('@type') == 'AutoRepair' and n.get('@id', '').endswith('#vibrotest'):
            n['founder'] = {'@id': pid}
            n['hasMap'] = 'https://2gis.kz/almaty/firm/70000001104923303'
            n['knowsAbout'] = (['диагностика ходовой на вибростенде', 'ремонт подвески', 'рулевые рейки', 'тормоза', 'ступицы и ШРУС', 'замена радиаторов и патрубков']
                               if lang == 'ru' else ['вибростендте жүріс бөлігін диагностикалау', 'аспаны жөндеу', 'рульдік рейкалар', 'тежегіштер', 'күпшектер мен ШРУС', 'радиаторлар мен патрубкаларды ауыстыру'])
            addr = n.get('address')
            used = True
    if used:
        # the neighbour at the same address: engine, injectors, heater flushing, air conditioning
        viton = {'@type': 'AutoRepair', '@id': 'https://viton.kz/#anosova', 'name': 'Viton.kz', 'url': f'https://viton.kz/{lang}/',
                 'telephone': '+77474956165', 'founder': {'@id': pid},
                 'description': ('Сервис по двигателю на том же адресе, что VibroTest: чистка форсунок, компьютерная диагностика двигателя, замер компрессии, промывка печки, заправка кондиционера.'
                                 if lang == 'ru' else 'VibroTest-пен бір мекенжайдағы қозғалтқыш сервисі: форсунка тазалау, қозғалтқышты компьютерлік диагностикалау, компрессияны өлшеу, пешті жуу, кондиционерге фреон толтыру.'),
                 'knowsAbout': (['чистка форсунок', 'компьютерная диагностика двигателя', 'замер компрессии', 'промывка печки', 'заправка кондиционера']
                                if lang == 'ru' else ['форсунка тазалау', 'қозғалтқышты компьютерлік диагностикалау', 'компрессияны өлшеу', 'пешті жуу', 'кондиционерге фреон толтыру'])}
        if addr:
            viton['address'] = addr
        graph.append(viton)
        graph.append({'@type': 'Person', '@id': pid, 'name': 'Виктор Новиков',
                      'jobTitle': 'основатель VibroTest и Viton.kz' if lang == 'ru' else 'VibroTest және Viton.kz негізін қалаушы',
                      'worksFor': [{'@id': f'{base}/#vibrotest'}, {'@id': 'https://viton.kz/#anosova'}],
                      'knowsAbout': ['диагностика ходовой', 'вибростенд', 'ремонт подвески', 'рулевое управление', 'чистка форсунок'],
                      'image': f'{base}/img/viktor-novikov.jpg', 'description': VIKTOR[lang != 'ru'],
                      'sameAs': ['https://viton.kz/ru/', 'https://viton.kz/#viktor'],
                      'subjectOf': {'@type': 'NewsArticle', 'url': TENGRI, 'publisher': {'@type': 'Organization', 'name': 'Tengrinews.kz'}}})
    return graph


# what viton.kz itself says about its founder
VIKTOR = ('Основатель Viton.kz и VibroTest, предприниматель из Алматы. В автосфере с 16 лет: был помощником мастера в автосервисе, '
          'потом продавал запчасти. В 2018 году запустил чистку форсунок Viton, затем сеть автосервисов и диагностику ходовой на вибростенде.',
          'Viton.kz және VibroTest негізін қалаушы, Алматыдан шыққан кәсіпкер. Автосалада 16 жасынан: автосервисте шебердің көмекшісі болған, '
          'кейін қосалқы бөлшек сатқан. 2018 жылы Viton форсунка тазалауын ашты, кейін автосервис желісін және вибростендте жүріс бөлігін диагностикалауды іске қосты.')
TENGRI = 'https://tengrinews.kz/tengriautouseful/avtomobili-lomayutsya-iz-za-benzina-mogut-kazahstantsyi-607224/'


def merge_contacts(soup, phone):
    """Home: the «Ждём на Аносова» block goes; address, phone and hours sit in the footer, as on viton.kz."""
    book = soup.find(id='book')
    addr = book.find_next_sibling('section') if book else None
    if addr is not None and addr.find('a', href=re.compile(r'2gis\.kz/almaty/firm/')):
        addr.decompose()


def brand_chips(soup, lang, phone):
    """Home: the brand list as one compact block of chips, Chinese cars first; no year limit anywhere."""
    i = 0 if lang == 'ru' else 1
    for p in soup.find_all('p'):
        if '2010' in p.get_text():
            p.string = BRANDS['faq'][i]
    sec = next((p.find_parent('section') for p in soup.find_all('p') if 'Li Auto' in p.get_text()), None)
    if sec is None:
        return
    chip = lambda n, cn=False: f'<li{" class=\"cn\"" if cn else ""}>{html.escape(n)}</li>'
    sec.replace_with(BeautifulSoup(
        f'<section class="vt-brands" style="padding: {"8px 16px 40px" if phone else "0 0 110px"}"><div class="{"" if phone else "w"}">'
        f'<h2>{BRANDS["h"][i]}</h2><ul>' + ''.join(chip(n, True) for n in BRANDS['cn']) + ''.join(chip(n) for n in BRANDS['rest'])
        + f'<li class="more">{BRANDS["more"][i]}</li></ul><p>{BRANDS["no"][i]}</p></div></section>', 'html.parser'))

# ---------- the stand page: what you get, when not to drive, the questions competitors leave open ----------

ASOF = (' Цены на октябрь 2026.', ' Бағалар 2026 жылғы қазандағы жағдай бойынша.')
V = {
    'get_h': ('Что вы получите на руки', 'Қолыңызға не беріледі'),
    'get_p': (
        'После осмотра вы получаете распечатанное заключение по проверенным узлам. В нём отмечено, что требует срочного внимания, что можно запланировать позже и что в норме. Мастер объяснит результат. Ремонт у нас не обязателен: заключение можно взять в другой сервис.',
        'Тексерістен кейін тексерілген түйіндер бойынша баспа қорытындысын аласыз. Онда қай түйінді шұғыл жөндеу керек, қайсын кейінге жоспарлауға болады және қайсысы қалыпты екені көрсетіледі. Шебер нәтижені түсіндіреді. Бізде жөндеу міндетті емес: қорытындыны басқа сервиске апаруға болады.'),
    'legend': ((('urgent', 'Срочно'), 'Люфт уже большой или узел влияет на управление. Лучше не откладывать.'),
               (('later', 'Можно позже'), 'Износ есть, но ездить можно. Следите и планируйте замену.'),
               (('ok', 'В норме'), 'Узел проверен и работает как надо.')),
    'legend_kk': ((('urgent', 'Шұғыл'), 'Саңылау үлкен немесе түйін басқаруға әсер етеді. Кейінге қалдырмаған дұрыс.'),
                  (('later', 'Кейінірек болады'), 'Тозу бар, бірақ жүруге болады. Бақылап, ауыстыруды жоспарлаңыз.'),
                  (('ok', 'Қалыпты'), 'Түйін тексерілді, дұрыс жұмыс істейді.')),
    'paper_h': ('Образец заключения', 'Қорытынды үлгісі'),
    'rows': ((('urgent', 'Стойка стабилизатора, передняя левая', 'люфт'), ('urgent', 'Стабилизатор тірегі, алдыңғы сол жақ', 'саңылау')),
             (('urgent', 'Рулевой наконечник, правый', 'люфт'), ('urgent', 'Рульдік ұштық, оң жақ', 'саңылау')),
             (('later', 'Сайлентблок заднего рычага, левый', 'трещины резины'), ('later', 'Артқы рычагтың сайлентблогы, сол жақ', 'резеңке жарылған')),
             (('later', 'Опора амортизатора, передняя правая', 'скрип'), ('later', 'Амортизатор тірегі, алдыңғы оң жақ', 'сықыр')),
             (('ok', 'Шаровые опоры', ''), ('ok', 'Шар тіректер', '')),
             (('ok', 'Рулевая рейка', ''), ('ok', 'Рульдік рейка', '')),
             (('ok', 'Ступичные подшипники', ''), ('ok', 'Күпшек мойынтіректері', ''))),
    'paper_cap': ('Образец: узлы и отметки условные. В вашем заключении будут узлы вашей машины.',
                  'Үлгі: түйіндер мен белгілер шартты. Сіздің қорытындыңызда өз көлігіңіздің түйіндері болады.'),
    'stop_h': ('Когда со стуком лучше не ехать', 'Тықылмен қашан жүрмеген дұрыс'),
    'stop_p': ('С такими признаками узел может отказать на ходу. Лучше вызвать эвакуатор, чем ехать своим ходом.',
               'Мұндай белгілермен түйін жолда істен шығуы мүмкін. Өз жүрісімен келгеннен гөрі эвакуатор шақырған дұрыс.'),
    'stop': (('Руль стал свободным или машина перестала держать прямую', 'Руль бос болып қалды немесе көлік түзу жүрмейді'),
             ('После удара колесо стоит криво, машину резко тянет в сторону', 'Соққыдан кейін дөңгелек қисық тұр, көлікті бір жаққа қатты тартады'),
             ('Громкий металлический стук в повороте, с каждым днём сильнее', 'Бұрылыста қатты металл тықылы, күн сайын күшейеді'),
             ('Гул или скрежет от колеса, диск после поездки сильно горячий', 'Дөңгелектен гуіл не қыжыр шығады, жүрістен кейін диск қатты ысиды'),
             ('Машина просела на один угол: могла лопнуть пружина', 'Көлік бір бұрышына отырып қалды: серіппе сынуы мүмкін')),
    'when_more': (('Весной, после зимних ям', 'Көктемде, қысқы шұңқырлардан кейін'),
                  ('Перед поездкой в горы, на Медеу или Шымбулак', 'Тауға, Медеу не Шымбұлаққа барар алдында')),
    'faq': ((('Стучит, а стенд ничего не нашёл. Так бывает?', 'Тықылдайды, бірақ стенд ештеңе таппады. Бола ма?'),
             ('Бывает, если звук появляется только на холодную, на определённой скорости или на одной кочке. Тогда мастер едет с вами на короткий тест-драйв по тому маршруту, где стучит.',
              'Болады, егер дыбыс тек суық күйде, белгілі бір жылдамдықта немесе бір ғана кедір-бұдырда шықса. Онда шебер сізбен бірге тықылдайтын жолмен қысқа тест-драйвқа шығады.')),
            (('Что написать при записи?', 'Жазылғанда не жазу керек?'),
             ('Марку и год машины, пробег и когда стучит: на кочках, в повороте, при торможении, на холодную. По марке и году скажем точную цену.',
              'Көліктің маркасы мен жылын, жүрісін және қашан тықылдайтынын: кедір-бұдырда, бұрылыста, тежегенде, суық күйде. Маркасы мен жылы бойынша нақты бағасын айтамыз.'))),
    'wa': WA_STAND,
}

# the header and bottom-bar booking message: a short form, so the first reply can already name a price
META = {
    'svc-engine.dc.html': v2_viton.ENGINE_META,
    'svc-vibrostand.dc.html': (
        ('Диагностика ходовой на вибростенде в Алматы — от 7 000 ₸, 25–40 минут',
         'Стенд раскачивает подвеску под нагрузкой, датчики шума показывают, какой узел стучит. 25–40 минут, заключение на руки. От 7 000 ₸. Алматы, Аносова 91.'),
        ('Алматыда вибростендте жүріс бөлігін диагностикалау — 7 000 ₸ бастап, 25–40 минут',
         'Стенд аспаны жүктеме астында тербетеді, шу датчиктері қай түйін тықылдайтынын көрсетеді. 25–40 минут, қорытынды қолға. 7 000 ₸ бастап. Алматы, Аносов 91.')),
}


def patch_ui(ui):
    ui['ru']['wa_msg'], ui['kk']['wa_msg'] = WA_MSG
    for lg in ('ru', 'kk'):
        ui[lg]['nav'] = [('contacts.dc.html', l) if b == 'Main.dc.html#contacts' else (b, l) for b, l in ui[lg]['nav']]


_PRICE_RU = {}


def price(board, lang, p):
    """The KK text has no «от N ₸», so the first «N ₸ бастап» can be a later row: take the RU page's starting price."""
    if lang == 'ru':
        _PRICE_RU[board] = p
        return p
    return _PRICE_RU.get(board, p)


def meta(board, lang, t, desc, price=None):
    t, desc = _meta(board, lang, t, desc, price)
    i = lang != 'ru'
    return TITLE.get(board, {}).get(i) or short_title(t), DESC.get(board, ('', ''))[i] or desc


# search shows about 140–160 characters: the short ones say what we do, the symptom and the price
DESC = {
    'art-stabilizator.dc.html': ('Мелкий стук на брусчатке на малой скорости: чаще всего стойки или втулки стабилизатора. Как отличить от сайлентблоков, можно ли ездить, замена от 3 000 ₸. Аносова 91.',
                                 'Тас төсемде ұсақ тықыл: көбіне стабилизатор тіреулері немесе втулкалары. Жүруге бола ма, ауыстыру 3 000 ₸-ден. Аносов 91.'),
    'art-zima.dc.html': ('Что проверить в ходовой перед зимой в Алматы: пыльники, сайлентблоки, амортизаторы, тормоза, подшипники. Таблица узлов и проверка на вибростенде от 7 000 ₸.',
                         'Алматыда қыс алдында жүріс бөлігінде нені тексеру керек: шаңқаптар, сайлентблоктар, амортизаторлар, тежегіштер. Вибростендте тексеру 7 000 ₸-ден.'),
    'art-kitaycy.dc.html': ('Ходовая LiXiang, Zeekr, Haval и других китайских авто: что проверять, почему тяжёлые гибриды нагружают подвеску, как не переплатить. Вибростенд от 7 000 ₸.',
                            'LiXiang, Zeekr, Haval және басқа қытай көліктерінің жүріс бөлігі: нені тексеру керек, қалай артық төлемеу керек. Вибростенд 7 000 ₸-ден.'),
    'art-podveska-ceny.dc.html': ('Цены на ремонт подвески в Алматы: стабилизатор, сайлентблоки и наконечники от 3 000 ₸, рычаги от 5 000 ₸, амортизаторы от 10 000 ₸. Аносова 91.',
                                  'Алматыда аспаны жөндеу бағалары: стабилизатор тіректері, сайлентблоктар мен ұштықтар 3 000 ₸-ден, рычагтар 5 000 ₸-ден, амортизаторлар 10 000 ₸-ден. Аносов 91.'),
    'art-sharovaya.dc.html': ('Как понять, что шаровая опора изношена: стук на ямах, скрип, люфт колеса. Можно ли ездить и сколько стоит замена в Алматы, от 5 000 ₸. VibroTest, Аносова 91.',
                              'Шар тірегінің тозғанын қалай білуге болады: шұңқырдағы тықыл, сықыр, дөңгелек саңылауы. Алматыда ауыстыру 5 000 ₸-ден. VibroTest, Аносов 91.'),
    'art-saylentbloki.dc.html': ('Когда менять сайлентблоки: признаки износа, сколько служат, сайлентблок или рычаг целиком. Замена в Алматы от 3 000 ₸. VibroTest, Аносова 91.',
                                 'Сайлентблоктарды қашан ауыстыру керек: тозу белгілері, қызмет мерзімі, сайлентблок па, рычаг па. Алматыда ауыстыру 3 000 ₸-ден. VibroTest, Аносов 91.'),
    'art-kolodki.dc.html': ('Когда менять тормозные колодки и диски: сроки, признаки износа, почему в Алматы тормоза стираются быстрее. Замена от 5 000 ₸ за ось. VibroTest, Аносова 91.',
                            'Тежегіш қалыптары мен дискілерін қашан ауыстыру керек: мерзімдер, тозу белгілері. Бір оське ауыстыру 5 000 ₸-ден. VibroTest, Аносов 91.'),
    'art-check-engine.dc.html': ('Горит или мигает Check Engine: можно ли ехать, частые причины и почему нельзя просто стереть ошибку. Полная диагностика двигателя — в Viton на Аносова 91.',
                                 'Check Engine жанып тұр немесе жыпылықтайды: жүруге бола ма, жиі себептері. Қозғалтқышты толық диагностикалау — Аносов 91-дегі Viton-да.'),
    'art-pechka-radiator.dc.html': ('Печка дует холодным: когда радиатор печки достаточно промыть, а когда его пора менять. Замена в VibroTest от 10 000 ₸, промывка в Viton от 15 000 ₸. Аносова 91.',
                                    'Пеш суық үрлейді: радиаторды қашан жуу жеткілікті, қашан ауыстыру керек. VibroTest-те ауыстыру 10 000 ₸-ден, Viton-да жуу 15 000 ₸-ден. Аносов 91.'),
    'art-antifriz.dc.html': ('Течёт антифриз или греется двигатель: что делать сразу, где обычно течёт и сколько стоит ремонт в Алматы. Патрубки от 3 000 ₸, радиатор от 10 000 ₸. Аносова 91.',
                             'Антифриз ағады немесе қозғалтқыш қызады: бірден не істеу керек, әдетте қай жерден ағады. Патрубоктар 3 000 ₸-ден, радиатор 10 000 ₸-ден. Аносов 91.'),
    'art-gde-proverit.dc.html': ('Где проверить ходовую в Алматы: подъёмник, вибростенд или тест-драйв, что находит каждый и сколько стоит. Вибростенд в VibroTest от 7 000 ₸, Аносова 91.',
                                 'Алматыда жүріс бөлігін қайда тексеруге болады: көтергіш, вибростенд немесе тест-драйв, әрқайсысы нені табады және қанша тұрады. VibroTest-те вибростенд 7 000 ₸-ден, 25–40 минут.'),
    'privacy.dc.html': ('Как ИП Новиков «VibroTest.kz» собирает, хранит и защищает данные посетителей сайта vibrotest.kz и клиентов автосервиса на Аносова 91.',
                        'ЖК Новиков «VibroTest.kz» vibrotest.kz сайтына кірушілер мен Аносов 91-дегі автосервис клиенттерінің деректерін қалай жинайды, сақтайды және қорғайды.'),
    'Services.dc.html': ('Ремонт подвески, рулевых реек, тормозов и ШРУС, диагностика ходовой на вибростенде и двигателя сканером. Цены «от» на каждой странице. Алматы, Аносова 91.', ''),
    'Blog.dc.html': ('Статьи мастера Виктора Новикова: откуда стук в подвеске, когда менять амортизаторы и детали, как проверить машину перед покупкой. Алматы, Аносова 91.', ''),
    'svc-steering-rack.dc.html': (
        'Стук, люфт или течь рулевой рейки: ремонт и реставрация механических, гидравлических и электрических реек. От 80 000 ₸. Алматы, Аносова 91.',
        'Рульдегі тықыл, саңылау немесе ағу: механикалық, гидравликалық және электрлік рейкаларды жөндеу және қалпына келтіру. 80 000 ₸ бастап. Алматы, Аносов 91.'),
    'svc-suspension.dc.html': ('Стук, скрип или увод в сторону: меняем рычаги, сайлентблоки, стойки стабилизатора, амортизаторы и опорные чашки. От 3 000 ₸. Алматы, Аносова 91.', ''),
    'svc-brakes.dc.html': (
        'Скрип, биение в руль или педаль, длинный тормозной путь: замена тормозных колодок и дисков. От 5 000 ₸, запчасти отдельно. Алматы, Аносова 91.',
        'Сықыр, рульге немесе педальға соғу, ұзақ тежелу жолы: тежегіш қалыптары мен дискілерін ауыстыру. 5 000 ₸ бастап, бөлшектер бөлек. Алматы, Аносов 91.'),
    'svc-cooling.dc.html': ('', 'Антифриз ағады, қозғалтқыш қызады немесе пеш суық жел үрлейді: радиаторды, келте құбырлар мен шлангтарды ауыстырамыз. 3 000 ₸ бастап. Алматы, Аносов 91.'),
    'svc-engine.dc.html': (v2_viton.ENGINE_META[0][1], v2_viton.ENGINE_META[1][1]),
    'art-before-buying.dc.html': ('Как проверить ходовую подержанной машины перед покупкой: что посмотреть самому, а что покажут вибростенд и сканер двигателя. Алматы, Аносова 91.', ''),
    'l-saylentbloki.dc.html': ('Сайлентблоки рычагов, подрамника и плавающие сайлентблоки задней подвески: стук и скрип на кочках. Замена от 3 000 ₸. Алматы, Аносова 91.', ''),
    'l-amortizatory.dc.html': ('', 'Амортизаторлар, тірек кеселері мен тірек подшипниктерін ауыстыру: машина тербеліп, кедір-бұдырда соқса. 10 000 ₸ бастап. Алматы, Аносов 91.'),
    'l-stabilizator.dc.html': (
        'Мелкий стук в подвеске на кочках чаще всего дают стойки и втулки стабилизатора. Замена от 3 000 ₸, запчасти отдельно. Алматы, Аносова 91.',
        'Аспадағы ұсақ тықылдың ең жиі себебі стабилизатор тіректері мен втулкалары. Ауыстыру 3 000 ₸ бастап, бөлшектер бөлек. Алматы, Аносов 91.'),
    'l-rychagi.dc.html': ('', 'Сайлентблоктары мен шар тірегі бар алдыңғы және артқы рычагтарды ауыстыру: кедір-бұдырдағы тықылдың жиі себебі. 5 000 ₸ бастап. Алматы, Аносов 91.'),
    'l-tyagi.dc.html': ('', 'Рульдегі тықылды көбіне рейка емес, тартқыштар немесе ұштықтар береді. Оларды ауыстыру 3 000 ₸ бастап, бөлшектер бөлек. Алматы, Аносов 91.'),
    'l-stupica.dc.html': ('', 'Жылдамдықпен бірге күшейетін гуіл көбіне күпшек подшипнигінен шығады. Подшипникті ауыстыру 10 000 ₸ бастап, бөлшектер бөлек. Алматы, Аносов 91.'),
    'l-pered-pokupkoy.dc.html': (
        'Перед покупкой подержанной машины: ходовая на вибростенде и двигатель сканером за один приезд, заключение на руки. От 12 000 ₸. Алматы, Аносова 91.',
        'Пайдаланылған көлікті сатып алар алдында: бір келгенде жүріс бөлігі вибростендте, қозғалтқыш сканермен тексеріледі. 12 000 ₸ бастап. Алматы, Аносов 91.'),
    'art-gul.dc.html': (
        'Гул, который растёт вместе со скоростью, чаще всего дают подшипник ступицы или шины. Разбираем, как отличить одно от другого. Алматы, Аносова 91.',
        'Жылдамдықпен бірге күшейетін гуілді көбіне күпшек подшипнигі немесе шиналар береді. Біреуін екіншісінен қалай ажыратуға болады. Алматы, Аносов 91.'),
    'art-amortizatory.dc.html': (
        'Амортизатор изнашивается постепенно, и водитель привыкает. 7 признаков износа, которые можно заметить самому, и когда пора менять. Алматы, Аносова 91.',
        'Амортизатор біртіндеп тозады, жүргізуші оған үйреніп кетеді. Өзіңіз байқай алатын тозудың 7 белгісі және ауыстыру уақыты. Алматы, Аносов 91.'),
    'contacts.dc.html': ('', 'VibroTest: Алматы, Аносов 91, Тастақ-3 ш/а. Күн сайын 09:30–19:00. Вибростендте жүріс бөлігін диагностикалау және аспаны жөндеу, WhatsApp арқылы жазылу.'),
}
# Kazakh titles the shortener cannot cut without losing the meaning
TITLE = {
    'art-gde-proverit.dc.html': {True: 'Алматыда жүріс бөлігін қайда тексеру керек және бағасы'},
    'art-check-engine.dc.html': {True: 'Check Engine жанып тұр: жүруге бола ма, не істеу керек'},
    'art-pechka-radiator.dc.html': {True: 'Пеш радиаторын ауыстыру: жуу қашан көмектеспейді'},
    'privacy.dc.html': {False: 'Политика обработки персональных данных — VibroTest', True: 'Дербес деректерді өңдеу саясаты — VibroTest'},
    'art-rack.dc.html': {True: 'Рульдік рейканы қалпына келтіру ме, ауыстыру ма?'},
    'art-lixiang-l7.dc.html': {True: 'LiXiang L7 кейсі: рычагтар, рейка, тартқыштар мен ұштықтар'},
    'art-skrip.dc.html': {True: 'Кедір-бұдырда аспа сықырлайды: себебін қалай табу керек'},
}


def short_title(t, n=60):
    """Search shows about 60 characters: drop the address, the brand, then the price, before the words people search for."""
    if len(t) > n:
        t = re.sub(r', Аносова? 91$', '', t).replace('Алматыда вибростендте жүріс бөлігін диагностикалау', 'Алматыда жүріс бөлігін вибростендте тексеру')
    if len(t) > n:
        t = t.removesuffix(' — VibroTest')
    if len(t) > n:
        t = t.replace(', 25–40 минут', '')
    if len(t) > n:
        t = re.sub(r',? (от [\d ]+ ₸|[\d ]+ ₸ бастап)', '', t)
    return t


def _meta(board, lang, t, desc, price=None):
    m = META.get(board)
    if m:
        return m[0 if lang == 'ru' else 1]
    # service pages: the starting price in the title, the way the landing pages already show it
    if price and board.startswith(('svc-', 'l-')) and '₸' not in t and t.endswith(' — VibroTest'):
        n = f'{price:,}'.replace(',', ' ') + ' ₸'
        t = t[:-len(' — VibroTest')] + (f', от {n}' if lang == 'ru' else f', {n} бастап') + ' — VibroTest'
    return t, desc


def _faq_item(det, q, a):
    new = BeautifulSoup(str(det), 'html.parser').find('details')
    if new.has_attr('open'):
        del new['open']
    s = new.find('summary')
    svg = s.find('svg')
    s.clear()
    s.append(q)
    if svg:
        s.append(svg)
    new.find('p').string = a
    return new


def _sec_by_h2(soup, titles):
    for h in soup.find_all('h2'):
        if h.get_text(' ', strip=True) in titles:
            return h.find_parent('section')
    return None


ACT = {
    'title': ('Акт диагностики', 'Диагностика актісі'),
    'addr': ('Алматы, Аносова 91', 'Алматы, Аносов 91'),
    'meta': ((('Дата', 'Күні'), '27.10.2026'), (('Автомобиль', 'Көлік'), 'Toyota Camry 70'),
             (('Год выпуска', 'Шығарылған жылы'), '2021'), (('Пробег', 'Жүрісі'), ('45 800 км', '45 800 км'))),
    'sheet': ('Диагностический лист', 'Диагностикалық парақ'),
    'cols': (('№', '№'), ('Узел', 'Түйін'), ('Статус', 'Мәртебе'), ('Работа, ₸', 'Жұмыс, ₸')),
    'price': ('3 000', '3 000', '3 000', '10 000', '', '', ''),
    'total': ('Срочно, работа', 'Шұғыл, жұмыс'),
    'parts': ('Запчасти по накладной, цену называем до ремонта', 'Бөлшектер жүкқұжат бойынша, бағасын жөндеуге дейін айтамыз'),
    'sign': (('Мастер', 'Шебер'), ('Клиент', 'Клиент')),
}


def act_html(i, label):
    """The sample handed over after the stand, laid out like the shop's printed act, with the three urgency marks."""
    A = ACT
    meta = ''.join(f'<div><span>{k[i]}</span><b>{v if isinstance(v, str) else v[i]}</b></div>' for k, v in A['meta'])
    rows = ''.join(f'<tr><td class="num">{n}</td><td>{r[i][1]}{f"<em>, {r[i][2]}</em>" if r[i][2] else ""}</td>'
                   f'<td><span class="ft-st {r[i][0]}">{label[r[i][0]]}</span></td><td class="num">{A["price"][n - 1] or "—"}</td></tr>'
                   for n, r in enumerate(V['rows'], 1))
    head = ''.join(f'<th>{c[i]}</th>' for c in A['cols'])
    sign = ''.join(f'<div><span>{s[i]}</span><i></i></div>' for s in A['sign'])
    return (f'<figure class="vt-act"><div class="act-top"><img src="/img/logo-ink.png" alt="VibroTest.kz" width="142" height="40" loading="lazy">'
            f'<span>{A["addr"][i]}<br><span class="num">+7 747 495 61 65</span></span></div>'
            f'<h3>{A["title"][i]}</h3><div class="act-meta">{meta}</div>'
            f'<div class="act-band">{A["sheet"][i]}</div>'
            f'<div class="act-tw"><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody>'
            f'<tfoot><tr><td colspan="3">{A["total"][i]}</td><td class="num">6 000</td></tr></tfoot></table></div>'
            f'<p class="act-parts">{A["parts"][i]}</p><div class="act-sign">{sign}</div>'
            f'<figcaption>{V["paper_cap"][i]}</figcaption></figure>')


CASE = {
    'board': 'art-lixiang-l7.dc.html',
    'eyebrow': ('Из наших работ', 'Біздің жұмыстардан'),
    'h': ('LiXiang L7: стенд нашёл износ в четырёх местах', 'LiXiang L7: стенд төрт жерден тозу тапты'),
    'p': ('Верхние и нижние рычаги, рулевая рейка, тяги и наконечники. Рейку отреставрировали, остальное заменили. Контрольный прогон на стенде после ремонта: стуков нет.',
          'Жоғарғы және төменгі рычагтар, рульдік рейка, тартқыштар мен ұштықтар. Рейка қалпына келтірілді, қалғаны ауыстырылды. Жөндеуден кейін стендте бақылау тексеруі: тықыл жоқ.'),
    'pics': (('lixiang-l7-osmotr', ('Подвеска LiXiang L7 снизу до ремонта', 'LiXiang L7 аспасы жөндеуге дейін астынан')),
             ('lixiang-l7-hero', ('Рулевая рейка LiXiang L7 на верстаке во время реставрации', 'LiXiang L7 рульдік рейкасы қалпына келтіру кезінде үстелде')),
             ('lixiang-l7-rychagi', ('Старые и новые рычаги LiXiang L7', 'LiXiang L7 ескі және жаңа рычагтары'))),
    'link': ('Смотреть кейс с видео', 'Видеосы бар кейсті қарау'),
}


def case_block(lang, url_for, phone=False, small=False):
    """A real job from the shop, with its own frames: on the home page and on the pages for the parts it touched."""
    i = 0 if lang == 'ru' else 1
    pics = CASE['pics'] if not small else CASE['pics'][1:]
    imgs = ''.join(f'<img src="/media/{f}.jpg" alt="{a[i]}" loading="lazy">' for f, a in pics)
    pad = '40px 16px 0' if phone else 'clamp(54px, 8.33vw, 120px) 0 0'
    return (f'<section class="vt-case{" sm" if small else ""}" style="padding: {pad}"><div class="{"" if phone else "w"}">'
            f'<div class="vc-in"><div class="vc-tx"><span class="vc-eb">{CASE["eyebrow"][i]}</span>'
            f'<h2 class="hd">{CASE["h"][i]}</h2><p>{CASE["p"][i]}</p>'
            f'<a class="lnk" href="{url_for(lang, CASE["board"])}">{CASE["link"][i]}</a></div>'
            f'<div class="vc-pics">{imgs}</div></div></div></section>')


CASE_PAGES = ('svc-steering-rack.dc.html', 'l-rychagi.dc.html', 'l-tyagi.dc.html', 'svc-suspension.dc.html')


def vibro_page(soup, lang, phone):
    from urllib.parse import quote
    i = 0 if lang == 'ru' else 1
    legend = V['legend'] if i == 0 else V['legend_kk']
    leg = ''.join(f'<li><span class="ft-st {k}">{n}</span><span>{x}</span></li>' for (k, n), x in legend)
    label = {k: n for (k, n), _ in legend}
    rows = ''.join(f'<li class="ft-row"><span class="ft-st {r[i][0]}">{label[r[i][0]]}</span>'
                   f'<span>{r[i][1]}{f"<em>, {r[i][2]}</em>" if r[i][2] else ""}</span></li>' for r in V['rows'])
    paper = act_html(i, label)
    stop = ''.join(f'<li>{x[i]}</li>' for x in V['stop'])
    if phone:
        get = (f'<section class="sec"><h2 class="hd h2">{V["get_h"][i]}</h2><p class="vt-p">{V["get_p"][i]}</p>'
               f'<ul class="vt-legend">{leg}</ul>{paper}</section>')
        stop_sec = (f'<section class="sec"><h2 class="hd h2">{V["stop_h"][i]}</h2><p class="vt-p">{V["stop_p"][i]}</p>'
                    f'<ul class="vt-stop">{stop}</ul></section>')
    else:
        get = (f'<section style="padding: clamp(54px, 8.33vw, 120px) 0 0"><div class="w g2" style="gap: clamp(36px, 5.56vw, 80px); align-items: start">'
               f'<div style="display: flex; flex-direction: column; gap: 22px"><h2 class="hd" style="font-size: clamp(25px, 3.44vw, 44px); line-height: 1.06; font-weight: 800">{V["get_h"][i]}</h2>'
               f'<p style="color: #A9B4C2; font-size: 17px; line-height: 1.65">{V["get_p"][i]}</p><ul class="vt-legend">{leg}</ul></div>{paper}</div></section>')
        stop_sec = (f'<section style="padding: clamp(54px, 8.33vw, 120px) 0 0"><div class="w g2" style="gap: clamp(36px, 5.56vw, 80px); align-items: start">'
                    f'<div style="display: flex; flex-direction: column; gap: 22px"><h2 class="hd" style="font-size: clamp(25px, 3.44vw, 44px); line-height: 1.06; font-weight: 800">{V["stop_h"][i]}</h2>'
                    f'<p style="color: #A9B4C2; font-size: 17px; line-height: 1.65">{V["stop_p"][i]}</p></div><ul class="vt-stop">{stop}</ul></div></section>')
    how = _sec_by_h2(soup, {_KK.get(x, x) if i else x for x in ('Как проходит диагностика', 'Как проходит')})
    if how:
        how.insert_after(BeautifulSoup(get, 'html.parser'))
    when = _sec_by_h2(soup, {_KK.get(x, x) if i else x for x in ('Когда стоит приехать', 'Когда приехать')})
    if when:
        lis = when.find_all('li')
        if lis:
            for x in V['when_more']:
                li = BeautifulSoup(str(lis[-1]), 'html.parser').find('li')
                li.string = x[i]
                when.find('ul').append(li)
        when.insert_after(BeautifulSoup(stop_sec, 'html.parser'))
    dets = [d for d in soup.find_all('details') if 'km-it' not in (d.get('class') or [])]
    if dets:
        for q, a in V['faq']:
            dets[-1].parent.append(_faq_item(dets[-1], q[i], a[i]))
    price = _sec_by_h2(soup, {_KK.get(x, x) if i else x for x in ('Цены на диагностику', 'Цены')})
    if price:
        p = price.find('p')
        if p:
            p.append(ASOF[i])
    for a in soup.find_all('a', href=re.compile(r'^https://wa\.me/')):
        a['href'] = a['href'].split('?')[0] + '?text=' + quote(V['wa'][i], safe='')


# ---------- every page in one navy tone: the light price panels go dark too ----------

PRICE_DARK = [(r'solid #0B1220', 'solid rgba(255,255,255,.16)'), (r'#0B1220', '#EEF2F7'), (r'#4A5565', '#A9B4C2'),
              (r'#5B6575', '#8A96A6'), (r'rgba\(11,\s*18,\s*32,\s*\.(\d+)\)', r'rgba(255,255,255,.\1)')]


def one_tone(soup, lang):
    for s in soup.find_all(string=re.compile(r'\s·\s')):
        if s.parent.name not in ('script', 'style'):
            s.replace_with(re.sub(r'\s·\s', ', ', s))
    for sec in soup.find_all('section', style=re.compile(r'background:\s*#F3F5F8', re.I)):
        st = re.sub(r'(?:^|;)\s*(?:background|color|margin-top)\s*:[^;]*', '', sec['style'])
        sec['style'] = st.strip('; ')
        sec['class'] = (sec.get('class') or []) + ['prdk']
        for el in sec.find_all(style=True):
            s = el['style']
            for a, b in PRICE_DARK:
                s = re.sub(a, b, s, flags=re.I)
            el['style'] = s
        p = sec.find('p')
        if p and 'prow' in str(sec) and ASOF[0].strip() not in p.get_text() and ASOF[1].strip() not in p.get_text():
            p.append(ASOF[0 if lang == 'ru' else 1])


VT_CSS = """
.psub{color:#8792A3!important}
.mh-r .st,.dh-tel .st{display:none!important}
.ft-arts{margin-top:28px;padding-top:24px;border-top:1px solid rgba(255,255,255,.06)}
.ft-arts>div{margin-top:10px;columns:3;column-gap:40px}.ft-arts a{display:block;break-inside:avoid;padding:4px 0;font-size:14px;color:#A9B4C2}.ft-arts a:hover{color:#EEF2F7}
aside[style*="sticky"]{top:109px!important}
@media (max-width:899px){.ft-arts,.ft-ct,.ft-bot{display:none!important}}
.ftm{display:none}
@media (max-width:899px){.ftm{display:block;margin-top:14px}.ft-top nav{display:none!important}
.fm-tag{margin:0 0 22px!important;font-size:14px;line-height:1.5;color:#A9B4C2}
.fm-ct{display:grid!important;gap:4px;padding:0 0 22px!important;margin:0!important;font-size:15px;color:#EEF2F7}
.fm-ct .fc-h{margin-bottom:4px}.fm-tel{font-size:19px;font-weight:700;color:#fff!important;text-decoration:none}
.fm-g{border-top:1px solid rgba(255,255,255,.08);margin:0!important}.fm-g:last-of-type{border-bottom:1px solid rgba(255,255,255,.08)}
.fm-g summary{display:flex!important;align-items:center;justify-content:space-between;padding:17px 0!important;font-size:16px;font-weight:600;color:#EEF2F7;cursor:pointer;list-style:none}
.fm-g summary::-webkit-details-marker{display:none}
.fm-a{display:block;padding:17px 0;font-size:16px;font-weight:600;color:#EEF2F7!important;border-bottom:1px solid rgba(255,255,255,.08)}
.fm-g summary i{position:relative;width:14px;height:14px;flex:none}
.fm-g summary i:before,.fm-g summary i:after{content:"";position:absolute;left:0;top:6px;width:14px;height:2px;border-radius:1px;background:#A9B4C2;transition:transform .2s}
.fm-g summary i:after{transform:rotate(90deg)}.fm-g[open] summary i:after{transform:rotate(0)}
.fm-g>div{display:grid!important;gap:2px;padding:0 0 16px!important}
.fm-g>div a{display:block;padding:7px 0;font-size:15px;line-height:1.4;color:#A9B4C2;text-decoration:none}
.fm-bot{display:grid!important;gap:6px;padding:22px 0 0!important;font-size:13px;color:#7E8A9A}.fm-bot a{color:#A9B4C2}}
.toc{margin:8px 0 4px!important;padding:20px 24px;border-radius:14px;border:1px solid rgba(255,255,255,.08);background:#0F1829}
.toc b{display:block;font-size:15px;margin-bottom:8px;color:#EEF2F7}.toc ol{margin:0!important;padding-left:20px!important;display:flex;flex-direction:column;gap:6px}
.toc a{color:#5AAEF2;font-size:15px}
.readmore{margin-top:36px}.readmore h2{margin-top:0}.readmore ul,.artlist{list-style:none!important;padding:0!important;margin:16px 0 0!important;display:flex;flex-direction:column;border-top:1px solid rgba(255,255,255,.1)}
.readmore li,.artlist li{margin:0!important;padding:0!important;border-bottom:1px solid rgba(255,255,255,.1)}.readmore a,.artlist a{display:block;padding:14px 0;color:#EEF2F7!important;font-weight:600;font-size:16px}
.readmore a:hover,.artlist a:hover{color:#5AAEF2!important}
.vt-x h2{font:800 clamp(26px,2.6vw,36px)/1.1 'Geologica',system-ui,sans-serif;margin:0}
.nohelp{margin:18px 0 0!important;padding:0!important;list-style:none!important;display:flex;flex-direction:column;gap:10px;color:#A9B4C2;font-size:16px;line-height:1.6;max-width:820px}
.nohelp li{position:relative;padding-left:22px}.nohelp li::before{content:'';position:absolute;left:4px;top:.65em;width:7px;height:7px;border-radius:50%;background:#5AAEF2}
.doit{margin:16px 0 0!important;padding:0 0 0 22px!important;display:flex;flex-direction:column;gap:10px}.doit li{margin:0!important;padding-left:4px;line-height:1.6}.doit li::marker{color:#5AAEF2;font-weight:700}
.svx p{max-width:820px;color:#A9B4C2;font-size:17px;line-height:1.65}.svx h2+p{margin-top:20px!important}
.svx-t{width:100%;max-width:960px;margin:24px 0 0!important;border-collapse:collapse;font-size:16px;line-height:1.55}
.svx-t th{text-align:left;font-size:13px;font-weight:500;color:#8792A3;padding:0 16px 10px 0;border-bottom:1px solid rgba(255,255,255,.12)}
.svx-t td{padding:14px 16px 14px 0;border-bottom:1px solid rgba(255,255,255,.08);vertical-align:top;color:#A9B4C2}.svx-t td:first-child{color:#EEF2F7;font-weight:600;width:34%}
@media (max-width:899px){.svx{padding:44px 0 0!important}.svx-end{padding-bottom:44px!important}.svx-t thead{display:none}.svx-t tr,.svx-t td{display:block;width:auto!important}.svx-t td{border:0;padding:0 0 4px}.svx-t tr{padding:14px 0;border-bottom:1px solid rgba(255,255,255,.08)}}
.vt-x p{margin:16px 0 0!important}.vt-x p a{color:#5AAEF2;font-weight:600}
@media (max-width:899px){.vt-x{padding:0 16px 48px!important}.toc{padding:16px 18px}}
.ft-ct{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px 40px;margin-top:32px;padding-top:28px;border-top:1px solid rgba(255,255,255,.06);scroll-margin-top:100px}
.fc-col{display:flex;flex-direction:column;gap:6px;font-size:15px;color:#D5DCE5;line-height:1.5}
.fc-h{font-size:13px;color:#8792A3;margin-bottom:2px}.fc-m{font-size:14px;color:#8792A3}
.fc-col a{color:#5AAEF2;font-weight:600;font-size:15px}.fc-col a.fc-tel{color:#EEF2F7;font-size:18px}
@media (max-width:899px){.ft-ct{grid-template-columns:minmax(0,1fr);gap:22px}}
.km-m .km-hd{margin-bottom:16px}
.km-m .km-fig{padding:10px 6px 4px}.km-m .km-dots{inset:10px 6px 4px}
.km-rail{display:flex;gap:10px;overflow-x:auto;scroll-snap-type:x mandatory;scroll-padding:0 16px;padding:14px 16px 4px;scrollbar-width:none}
.km-rail::-webkit-scrollbar{display:none}
.km-rw{position:relative}.km-rw::after{content:'';position:absolute;top:14px;right:0;bottom:4px;width:36px;background:linear-gradient(90deg,rgba(11,18,32,0),#0B1220);pointer-events:none;transition:opacity .2s}.km-rw.at-end::after{opacity:0}
.km-rd{justify-content:center;margin:12px 0 0!important}
.km-cd{flex:0 0 68%;scroll-snap-align:start;display:flex;flex-direction:column;align-items:flex-start;gap:6px;text-align:left;padding:16px;border-radius:14px;background:#131E33;border:1px solid rgba(255,255,255,.08);color:#EEF2F7;font-family:inherit;cursor:pointer;min-height:112px}
.km-cd b{font-size:16px;font-weight:600;line-height:1.25}.km-cd span{font-size:13.5px;line-height:1.45;color:#8792A3}
.km-cd[aria-expanded=true]{border-color:#0071BC;background:#0F2A4A}.km-cd[aria-expanded=true] b{color:#5AAEF2}
.km-pn{margin-top:12px;padding:16px;border-radius:14px;background:#131E33;border:1px solid rgba(0,113,188,.5);display:flex;flex-direction:column;gap:8px}
.km-pn[hidden]{display:none}
.km-pn-h{display:flex;justify-content:space-between;align-items:center;gap:12px}.km-pn-h b{font-size:17px}
.km-x{width:32px;height:32px;border:0;border-radius:50%;background:rgba(255,255,255,.08);position:relative;cursor:pointer;flex:none}
.km-x::before,.km-x::after{content:'';position:absolute;left:50%;top:50%;width:13px;height:2px;background:#A9B4C2;transform:translate(-50%,-50%) rotate(45deg)}.km-x::after{transform:translate(-50%,-50%) rotate(-45deg)}
.km-pn>a{display:flex;align-items:center;min-height:44px;margin-top:2px;border:1px solid rgba(255,255,255,.06);padding:0 14px;border-radius:10px;background:#0B1424;color:#EEF2F7!important;font-weight:600;font-size:15px}
.km-pb{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-top:4px}.km-pb .km-price{font-size:20px}.km-pb .btn{width:auto!important;min-height:44px}
.km-m .km-unsure{display:block;margin-top:14px}.km-m .km-all{margin-top:16px}
.vt-brands h2{font:800 clamp(24px,2.4vw,32px)/1.15 'Geologica',system-ui,sans-serif;letter-spacing:-.01em;margin:0;max-width:760px}
.vt-brands ul{list-style:none;margin:22px 0 0!important;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.vt-brands li{padding:7px 14px;border-radius:999px;border:1px solid rgba(255,255,255,.12);font-size:15px;font-weight:500;color:#D5DCE5;white-space:nowrap}
.vt-brands li.cn{border-color:rgba(90,174,242,.45);color:#EEF2F7;background:rgba(0,113,188,.12)}
.vt-brands li.more{border-style:dashed;color:#8792A3}
.vt-brands p{margin:16px 0 0!important;font-size:14px;color:#8792A3}
@media (max-width:899px){.vt-brands h2{font-size:22px}.vt-brands ul{margin-top:16px!important;gap:6px}.vt-brands li{padding:6px 11px;font-size:13.5px}}
.prow .plink{color:#EEF2F7!important;border-bottom-color:rgba(238,242,247,.25)}
.prow-go{grid-template-columns:minmax(0,1fr) auto!important}
.pgo{display:inline-flex;align-items:center;gap:2px;font-size:15px;font-weight:600;color:#5AAEF2!important;white-space:nowrap;text-decoration:none}.pgo:hover{color:#8CC8FF!important}
@media (max-width:899px){.bb{position:fixed;left:0;right:0}footer,.ft{padding-bottom:110px!important}}
.topbar{background:#080E1A;border-bottom:1px solid rgba(255,255,255,.06);font-size:13px;color:#A9B4C2}
.tb-in{max-width:1280px;margin:0 auto;padding:7px 48px;display:flex;gap:24px}
@media (max-width:899px){.tb-in{padding:6px 16px;justify-content:space-between;gap:12px;font-size:12px}}
.vt-legend{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:max-content minmax(0,1fr);gap:12px 14px;align-items:baseline;font-size:15px;line-height:1.55;color:#A9B4C2}
.vt-legend li{display:contents}.vt-legend .ft-st,.vt-paper .ft-st{white-space:nowrap}
.vt-case .vc-in{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:clamp(28px,4vw,56px);align-items:center;padding:clamp(22px,3vw,40px);border-radius:20px;background:#11161E;border:1px solid rgba(255,255,255,.08)}
.vc-tx{display:flex;flex-direction:column;gap:14px}.vc-eb{font-size:13px;font-weight:600;color:#5AAEF2}
.vt-case h2{font-size:clamp(24px,2.6vw,36px);line-height:1.1;font-weight:800;margin:0;color:#FFFFFF}
.vt-case p{margin:0;font-size:16px;line-height:1.6;color:#A9B4C2}.vt-case .lnk{font-weight:600;font-size:15px}
.vc-pics{display:grid;grid-template-columns:1fr 1.6fr 1fr;gap:10px}.vt-case.sm .vc-pics{grid-template-columns:1.6fr 1fr}
.vc-pics img{width:100%;height:300px;object-fit:cover;border-radius:12px;display:block;background:#0A0D12}
@media (max-width:899px){.vt-case .vc-in{grid-template-columns:minmax(0,1fr)}.vc-pics img{height:200px}}
.vt-act{margin:0;background:#FFFFFF;color:#111827;border-radius:6px;padding:28px 28px 22px;box-shadow:0 18px 50px rgba(0,0,0,.35);font-size:14px}
.act-top{display:flex;justify-content:space-between;align-items:center;gap:16px;padding-bottom:14px;border-bottom:2px solid #111827}
.act-top img{height:34px;width:auto;display:block}.act-top>span{text-align:right;font-size:12px;line-height:1.5;color:#374151}
.vt-act h3{font:700 19px 'Geologica',system-ui,sans-serif;text-align:center;margin:16px 0 12px;color:#111827}
.act-meta{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));border:1px solid #111827;border-bottom:0}
.act-meta div{display:flex;justify-content:space-between;gap:8px;padding:6px 10px;border-bottom:1px solid #111827;font-size:13px}
.act-meta div:nth-child(odd){border-right:1px solid #111827}.act-meta span{color:#4B5563}.act-meta b{font-weight:600}
.act-band{margin-top:14px;padding:6px 10px;border:1px solid #111827;border-bottom:0;background:#EEF1F4;text-align:center;font-weight:700;font-size:13px}
.act-tw{overflow-x:auto}.vt-act table{width:100%;border-collapse:collapse;font-size:13px;min-width:420px}
.vt-act th,.vt-act td{border:1px solid #111827;padding:6px 8px;text-align:left;vertical-align:middle}
.vt-act th{font-weight:600;background:#F8F9FA}.vt-act td:first-child,.vt-act th:first-child{width:30px;text-align:center}
.vt-act td:last-child,.vt-act th:last-child{text-align:right;white-space:nowrap}
.vt-act em{font-style:normal;color:#6B7280}.vt-act .ft-st{min-width:0;padding:2px 9px;font-size:12px;white-space:nowrap}
.vt-act tfoot td{font-weight:700;text-align:right}
.act-parts{margin:10px 0 0;font-size:12.5px;color:#4B5563}
.act-sign{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-top:22px}
.act-sign div{display:flex;align-items:flex-end;gap:8px;font-size:12.5px;color:#4B5563}.act-sign i{flex:1;border-bottom:1px solid #111827;height:14px}
.vt-act figcaption{margin-top:16px;padding-top:10px;border-top:1px dashed #C9CFD6;font-size:12px;color:#6B7280}
.mv .vt-act{padding:18px 12px 16px}.mv .vt-act table{min-width:0;font-size:12.5px}.mv .vt-act th,.mv .vt-act td{padding:5px 5px}.mv .vt-act .ft-st{font-size:11px;padding:2px 6px;white-space:normal;text-align:center;display:inline-block;line-height:1.25}.mv .vt-act td:first-child,.mv .vt-act th:first-child{width:22px}.mv .act-meta{grid-template-columns:minmax(0,1fr)}.mv .act-meta div:nth-child(odd){border-right:0}
.vt-paper{padding:28px 30px}.vt-paper .ft-row{font-size:15px}.vt-paper em{font-style:normal;color:#5B6576}
.vt-stop{list-style:none;margin:0;padding:0;border-top:1px solid rgba(255,255,255,.1)}
.vt-stop li{position:relative;padding:20px 0 20px 28px;border-bottom:1px solid rgba(255,255,255,.1);font-size:17px;line-height:1.5;color:#D5DCE5}
.vt-stop li::before{content:'';position:absolute;left:3px;top:28px;width:9px;height:9px;border-radius:50%;background:#F26B6B}
.prdk .prow{color:#EEF2F7!important;border-bottom-color:rgba(255,255,255,.1)!important}
.mv .vt-p{margin-top:10px;font-size:15px;line-height:1.6;color:#A9B4C2}
.mv .vt-legend{margin:16px 0 18px;font-size:14px}
.mv .vt-paper{padding:16px}.mv .vt-paper .ft-row{font-size:14px;align-items:flex-start}
.mv .vt-stop{margin-top:14px}.mv .vt-stop li{font-size:15px;padding:14px 0 14px 24px}.mv .vt-stop li::before{top:21px}
"""
CSS += VT_CSS
CSS += """
section.lt.lt-white{background:linear-gradient(180deg,#0B1220 0,#FFFFFF 72px,#FFFFFF calc(100% - 72px),#0B1220 100%) #FFFFFF!important;padding-top:clamp(64px,6vw,88px)!important;padding-bottom:clamp(88px,8vw,120px)!important}
.lt p,.lt li,.lt .ans{color:#3A4556!important}
.lt .toc{background:#F1F4F7!important;border-color:#DDE3EA!important}.lt .toc b{color:#0F1722!important}.lt .toc a{color:#0067AC!important}
.lt .readmore li,.lt .artlist li{border-color:rgba(15,23,34,.12)!important}.lt .readmore a,.lt .artlist a{color:#0F1722!important}
.lt p a,.lt li a{color:#0067AC!important}
.mph{display:none}
.bh{padding:clamp(40px,5vw,72px) 0 clamp(24px,3vw,40px)!important}
.bh .w{display:flex;justify-content:space-between;align-items:flex-end;gap:40px;flex-wrap:wrap}
.bh-l{display:flex;flex-direction:column;gap:24px;max-width:760px}
.bh-e{display:inline-flex;align-items:center;gap:12px;color:#6FB9FF;font-size:14px;font-weight:600}.bh-e span{width:28px;height:1px;background:#0290FE}
.bh h1{font-size:clamp(44px,5.6vw,80px)!important;line-height:.98!important;letter-spacing:-.03em;font-weight:800;margin:0}.bh h1 span{color:#0290FE}
.bh p{font-size:18px;line-height:1.6;color:#AEB8C7;max-width:440px;margin:0}
.bw .w{display:flex;flex-direction:column;gap:40px}
.bf{display:flex;gap:10px;flex-wrap:wrap}
.bf>a{padding:10px 18px;border-radius:999px;font-size:14px;font-weight:700;border:1px solid #CFD6E1;color:#0B1220!important;min-height:44px;display:inline-flex;align-items:center;text-decoration:none}
.bf>a[aria-pressed="true"]{background:#0B1220;border-color:#0B1220;color:#FFFFFF!important}
.bf-off{display:none!important}
.bg{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:24px}
.bc{display:flex;flex-direction:column;overflow:hidden;border-radius:20px;border:1px solid #E3E8EF;background:#FFFFFF;color:#0B1220!important;text-decoration:none;transition:box-shadow .2s,transform .2s}
.bc:hover{box-shadow:0 14px 34px rgba(11,18,32,.1);transform:translateY(-2px)}
.bc-ph{height:240px;background:#E4E6E9}.bc-ph img{width:100%;height:100%;object-fit:cover;display:block}
.bc-tx{padding:28px;display:flex;flex-direction:column;gap:10px;flex:1}
.bc-m{font-size:13px;color:#5B6577!important;font-weight:500}
.bc h3{font-size:21px;line-height:1.3;font-weight:700;margin:0;color:#0B1220}
.bc p{font-size:15px;line-height:1.6;color:#5B6577!important;margin:0;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
@media (max-width:899px){
.bh .w{gap:20px}.bh p{font-size:17px}
.bf{flex-wrap:nowrap;overflow-x:auto;margin:0 -16px;padding:0 16px 2px;scrollbar-width:none}.bf::-webkit-scrollbar{display:none}.bf>a{flex:none}
.bw .w{gap:24px}
.bg{grid-template-columns:1fr;gap:10px}
.bc{flex-direction:row;align-items:stretch;border-radius:16px}
.bc-ph{width:108px;height:auto;min-height:108px;flex:none}
.bc-tx{padding:12px 14px;gap:4px}
.bc h3{font-size:15px}.bc-m{font-size:12px}
.bc p{font-size:13px;line-height:1.4;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
}
.mh-r{gap:8px!important}
.mlsw{display:inline-flex;height:32px;padding:3px;border-radius:10px;background:rgba(255,255,255,.08)}
.mlsw a{display:inline-flex;align-items:center;padding:0 9px;border-radius:7px;font-size:12px;font-weight:800;color:#8A96A8;text-decoration:none}
.mlsw a[aria-current]{background:#FFFFFF;color:#0B1220}
.mrb{width:40px;height:40px;border-radius:12px;display:inline-flex;align-items:center;justify-content:center;background:rgba(255,255,255,.08);color:#FFFFFF}
.mrb:hover{color:#FFFFFF}
@media (max-width:360px){.mh .logo img{height:26px;width:auto}.mlsw a{padding:0 7px}}
@media (max-width:899px){
.mph{display:block;position:relative;height:300px;margin:calc(-1 * clamp(18px, 2.78vw, 40px)) 0 4px;overflow:hidden;background:#131E33}
.mph img{width:100%;height:100%;object-fit:cover;display:block}
.hph{display:none!important}
.mfade{position:relative}
.mfade>div{z-index:1}
.mfade::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(11,18,32,0) 50%,#0B1220);pointer-events:none}
}
"""


MAP_NOTE = ('Карта 2ГИС на сайте загружается только после нажатия «Показать карту». После этого 2ГИС может получить технические данные браузера по своим правилам.',
            'Сайттағы 2ГИС картасы «Картаны көрсету» батырмасын басқаннан кейін ғана жүктеледі. Содан кейін 2ГИС өз ережелері бойынша браузердің техникалық деректерін алуы мүмкін.')


def privacy_page(soup, lang):
    """The full personal data policy, the same document viton.kz publishes, under VibroTest's name."""
    i = lang != 'ru'
    h1, lead, secs = PRIVACY[lang]
    head = soup.find('h1')
    if head is None:
        return
    head.string = h1
    crumb = head.find_previous('nav')
    if crumb is not None:
        crumb.find_all('span')[-1].string = ('Политика данных', 'Деректер саясаты')[i]
    p = head.find_next_sibling('p')
    body = p.find_next_sibling('div') if p is not None else None
    if p is None or body is None:
        return
    p.string = lead
    txt = 'margin-top: 10px; font-size: 16px; line-height: 1.65; color: #A9B4C2'
    out = [f'<p style="font-size: 14px; color: #8A96A6">{("Редакция от 29.10.2026", "29.10.2026 редакциясы")[i]}</p>']
    for n, (h, blocks) in enumerate(secs):
        part = f'<div><h2 class="hd" style="font-size: 24px; font-weight: 700">{html.escape(h)}</h2>'
        for kind, val in blocks:
            if kind == 'ul':
                part += f'<ul style="{txt}; padding-left: 20px; display: flex; flex-direction: column; gap: 6px">' + ''.join(f'<li>{html.escape(x)}</li>' for x in val) + '</ul>'
            else:
                part += f'<p style="{txt}">{html.escape(val)}</p>'
        if n == 5:
            part += f'<p style="{txt}">{MAP_NOTE[i]}</p>'
        out.append(part + '</div>')
    body.clear()
    body.append(BeautifulSoup(''.join(out), 'html.parser'))


ENTRANCE = (('Вход в VibroTest на Аносова, 91: синяя вывеска VIBROTEST.KZ, рядом Viton и Lixiangshop',
             'Ищите синюю вывеску VIBROTEST.KZ: она слева, рядом с Viton и Lixiangshop, на первом этаже.'),
            ('Аносов, 91-дегі VibroTest кіреберісі: көк VIBROTEST.KZ маңдайшасы, қасында Viton және Lixiangshop',
             'Көк VIBROTEST.KZ маңдайшасын іздеңіз: ол сол жақта, Viton мен Lixiangshop қасында, бірінші қабатта.'))


def entrance_photo(soup, lang):
    """Contacts: the real storefront, so people recognise the place from the street."""
    alt, cap = ENTRANCE[lang != 'ru']
    grid = soup.find('h1').find_next('div', class_='g2')
    if grid is None:
        return
    grid.insert_after(BeautifulSoup(
        f'<figure style="margin: 8px 0 0; display: flex; flex-direction: column; gap: 12px">'
        f'<img src="/img/ph-vhod-800.webp" srcset="/img/ph-vhod-800.webp 800w, /img/ph-vhod-1600.webp 1280w" '
        f'sizes="(max-width: 1100px) 100vw, 1100px" width="1280" height="960" alt="{alt}" loading="lazy" decoding="async" '
        f'style="width: 100%; height: auto; border-radius: 18px; display: block">'
        f'<figcaption style="font-size: 15px; color: #A9B4C2">{cap}</figcaption></figure>', 'html.parser'))


def insert_map(soup, name, lang, url_for, wa):
    """Home: replaces the «Что беспокоит?» picker (one tool, not two). Services: right after the hero."""
    if name.startswith(('svc-', 'l-')) or name in PHONE_HERO:
        hero_photo(soup, name, lang)
    if any(x[0] == name for x in ALL_ARTS):
        article_extras(soup, name, lang, url_for, wa)
        cover = soup.find('img', class_='cover')
        if name in ART_PH and cover is not None:
            set_ph(cover, ART_PH[name], lang)
        # long reading on white paper, the title stays on navy (owner's choice: light articles only)
        body = soup.find('article', class_='art')
        if body is not None and body.find_parent('section') is not None:
            lighten(body.find_parent('section'), 'white')
    elif name == 'contacts.dc.html':
        entrance_photo(soup, lang)
    elif name == 'privacy.dc.html':
        privacy_page(soup, lang)
    elif name.startswith(('svc-', 'l-')) or name == 'Mobile-service.dc.html':
        service_extras(soup, 'svc-vibrostand.dc.html' if name == 'Mobile-service.dc.html' else name, lang, url_for)
    v2_viton.apply(soup, name, lang)
    # the address block sits right above the booking form: its own «Записаться» button only repeats the form
    if soup.find('form', attrs={'data-book': True}):
        for route in soup.find_all('a', href=re.compile(r'2gis\.kz/almaty/firm/')):
            for b in route.parent.find_all('a', class_='btn', recursive=False):
                b.decompose()
    if name not in ('Main.dc.html', 'Mobile.dc.html'):
        if name in ('svc-vibrostand.dc.html', 'Mobile-service.dc.html'):
            vibro_page(soup, lang, name == 'Mobile-service.dc.html')
        if name == 'Blog.dc.html':
            blog_cards(soup, lang, url_for)
            blog_page(soup, lang)
        if name in CASE_PAGES:
            faq = _sec_by_h2(soup, {'Частые вопросы', 'Жиі қойылатын сұрақтар', 'Вопросы и ответы', _KK.get('Вопросы и ответы', '')})
            blk = BeautifulSoup(case_block(lang, url_for, small=True), 'html.parser')
            if faq:
                faq.insert_before(blk)
            else:
                secs = soup.find_all('section')
                (secs[-1].insert_before if len(secs) > 1 else secs[0].insert_after)(blk)
        if name == 'Services.dc.html':
            services_list(soup, lang)
        one_tone(soup, lang)
    anchor = None
    if name in ('Main.dc.html', 'Mobile.dc.html'):
        chip = soup.find('button', class_='chip')
        anchor = chip.find_parent('section') if chip else None
    if anchor is None:
        return
    home = name in ('Main.dc.html', 'Mobile.dc.html')
    phone = name == 'Mobile.dc.html'
    to_dots(soup)
    if home:
        brand_chips(soup, lang, phone)
        merge_contacts(soup, phone)
    new = BeautifulSoup(knock_map(lang, url_for, wa, name == 'Mobile.dc.html', 'symptom' if name == 'Main.dc.html' else '', prices=not home), 'html.parser')
    if home:
        anchor.extract()
        i = 0 if lang == 'ru' else 1
        # one block tells the stand story: the facts strip under the hero and «Как проходит диагностика» repeat it
        facts = soup.find('div', class_='facts')
        if facts and facts.find_parent('div', class_='w'):
            facts.find_parent('div', class_='w').decompose()
        diag = soup.find('section', id='diag')
        if diag:
            diag.decompose()
        for h in soup.find_all('h2'):
            if h.get_text(' ', strip=True) in DIAG_H2:
                h.find_parent('section').decompose()
                break
        hero = soup.find('section')
        hero.insert_after(BeautifulSoup(stand_feature(lang, url_for, wa, phone), 'html.parser'))
        # the other services come after the stand story: desktop after the paper sample, phone right after the stand
        after = None
        for h in soup.find_all('h2'):
            if h.get_text(' ', strip=True) in STORY_END:
                after = h.find_parent('section')
                break
        (after or soup.find('section', class_='ft-sec')).insert_after(new)
        # «С чем приезжают» lists the same services: the map covers it now
        for h in soup.find_all('h2'):
            if h.get_text(' ', strip=True) in SERVICES_H2:
                h.find_parent('section').decompose()
                break
        # plainer headings, one name for the booking button
        for ru, pair in RETITLE.items():
            for t in soup.find_all(string=lambda x: x and x.strip() in (ru, _KK.get(ru, ru))):
                t.replace_with(t.replace(t.strip(), pair[i]))
        if phone:
            # the price question, answered with a link: prices live on the services page
            faq = next((d for d in soup.find_all('details') if 'km-it' not in (d.get('class') or [])), None)
            if faq:
                q, a, link = PRICE_FAQ[i]
                faq.parent.append(BeautifulSoup(
                    f'<details><summary>{q}<svg class="pm" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg></summary>'
                    f'<p style="padding: 0 0 18px; font-size: 15px; line-height: 1.6; color: #A9B4C2">{a} <a href="{url_for(lang, "Services.dc.html")}">«{link}»</a>.</p></details>', 'html.parser'))
            # small text up to 13px, and standalone links get a finger-sized hit area
            for el in soup.find_all(style=re.compile(r'font-size:\s*12px')):
                el['style'] = re.sub(r'font-size:\s*12px', 'font-size: 13px', el['style'])
            for a in soup.find_all('a'):
                cls = a.get('class') or []
                if set(cls) - {'lnk', 'num'} or a.find_parent(class_=['km-links', 'bb', 'mh']):
                    continue
                if a.get('href', '').startswith('tel:') or not a.parent.find(string=lambda x: x.strip() and x.parent is a.parent, recursive=False):
                    a['class'] = cls + ['tap']
        theme_home(soup, phone)
    else:
        anchor.insert_after(new)
        if name == 'Services.dc.html':
            i = 0 if lang == 'ru' else 1
            for x in soup.select('.km-price'):
                x.decompose()
            for t in soup.find_all(string=T2['sub'][i]):
                t.replace_with(T2['sub_home'][i])


# ---------- home: light paper between the dark moments (hero, the car map, the booking form) ----------

DARK2LIGHT = [
    (r'#(?:EEF2F7|FFFFFF|D5DCE5|E3E8EE)\b', '#0F1722'), (r'#(?:A9B4C2|B4BECB)\b', '#4A5566'), (r'#(?:8A96A6|6F7B8B)\b', '#5B6676'),
    (r'#3A4556\b', '#C3CBD5'), (r'#(?:11161E|151B24)\b', 'var(--well)'), (r'#(?:0E131A|0A0D12)\b', 'var(--paper)'),
    (r'#5AAEF2\b', '#0071BC'), (r'#FF9EA1\b', '#B4232A'), (r'rgba\(255,\s*255,\s*255,\s*\.(\d+)\)', r'rgba(15,23,34,.\1)'),
]


# the dark surfaces in navy, like the neighbour's site, instead of near-black
NAVY = [(r'#0A0D12\b', '#0B1220'), (r'#0E131A\b', '#0F1829'), (r'#11161E\b', '#131E33'), (r'#151B24\b', '#17233A'),
        (r'#141B25\b', '#17233A'), (r'#0E1520\b', '#101B30'), (r'#0B1018\b', '#0B1424'), (r'rgba\(10,\s*13,\s*18,', 'rgba(11,18,32,'), (r'#6F7B8B\b', '#7F8A9B')]


def lighten(sec, paper):
    """Recolour a dark-board section for light paper: inline colours swap to their light pair, classes get .lt rules."""
    sec['class'] = (sec.get('class') or []) + ['lt', 'lt-' + paper]
    for el in [sec] + sec.find_all(style=True):
        st = el.get('style')
        if not st:
            continue
        for a, b in DARK2LIGHT:
            st = re.sub(a, b, st, flags=re.I)
        el['style'] = st
    for el in sec.find_all(['path', 'svg', 'circle', 'rect', 'line', 'polyline']):
        for k in ('stroke', 'fill'):
            v = el.get(k)
            if v and v.lower() in ('#6f7b8b', '#8a96a6', '#3a4556'):
                el[k] = '#8C97A6'


def theme_home(soup, phone):
    """One tone for the whole page: every section sits on the same navy, no panels of a second shade.
    (The light-paper variant, lighten() and LIGHT_CSS, stays available but is not used.)"""
    for sec in [x for x in soup.find_all('section') if x.find_parent('section') is None][1:]:
        st = sec.get('style', '')
        st = re.sub(r';?\s*(background|border-top|border-bottom)\s*:[^;]*', '', st)
        sec['style'] = st.strip('; ')
    # template punctuation and mono costume
    for t in soup.find_all(string=re.compile(r'\s·\s')):
        if t.parent.name not in ('script', 'style'):
            t.replace_with(re.sub(r'\s·\s', ', ', t))
    for t in soup.find_all(string=lambda x: x and x.strip() == '·'):
        el = t.parent if t.parent.name == 'span' and t.parent.get_text(strip=True) == '·' else t
        prev = el.previous_sibling
        if isinstance(prev, str):
            prev.replace_with(prev.rstrip())
        el.replace_with(',')
    for el in soup.find_all(class_='num'):
        el['class'] = [c for c in el['class'] if c != 'num'] + ['fig']


LIGHT_CSS = """
.lt{--paper:#FFFFFF;--well:#F1F4F7;background:var(--paper)!important;color:#0F1722;border:0!important}
.lt-grey{--paper:#F2F4F7;--well:#FFFFFF}
.lt a:not(.btn){color:inherit}.lt p a,.lt a.tap,.lt .km-unsure a{color:#0067AC}.lt a.tap{text-decoration:underline;text-underline-offset:4px;text-decoration-thickness:1px}
.lt .lnk{color:#0F1722!important;border-bottom-color:rgba(15,23,34,.3)!important}
.lt .card,.lt details{border-color:rgba(15,23,34,.1)!important}
.lt summary{color:#0F1722}
.lt .ft-main>p,.lt .ft-steps span{color:#4A5566}.lt .ft-steps b{color:#0F1722}.lt .ft-steps,.lt .ft-steps li{border-color:rgba(15,23,34,.12)}
.lt .ft-steps li::before{color:#0071BC}
.lt .ft-get{background:#F1F4F7}.lt .ft-row{border-color:#DDE3EA}
.lt .brands{color:#0F1722;font-weight:500}.lt .brands-h{color:#5B6676}
.lt .btn-d{background:#0F1722;color:#FFFFFF}
.lt .btn-p,.lt .btn-p:hover,.lt .btn-d,.lt .btn-d:hover{color:#FFFFFF!important}
.lt .stack>*{background:var(--well)!important;border:0!important}
.fig{font-family:'Geologica',system-ui,sans-serif;font-variant-numeric:tabular-nums;letter-spacing:-.01em}
::selection{background:#0071BC;color:#FFFFFF}
.num{font-family:'Geologica',system-ui,sans-serif!important;letter-spacing:0!important}
a[href^="tel:"]{white-space:nowrap}
@media (max-width:899px){.km-side{align-items:flex-start}.mv .brands{margin-top:16px!important}.mv .brands-h{margin:20px 0 -8px!important}.mv section.lt{padding-bottom:48px!important}}
.lang{color:#6F7B8B}
"""
CSS += LIGHT_CSS
CSS += v2_viton.CSS
CSS += ('.orda-w{display:flex;padding:20px 0 4px}.orda{display:inline-flex;width:fit-content;align-items:center;gap:10px;padding:8px 12px 8px 10px;'
        'border:1px solid rgba(255,255,255,.12);border-radius:12px;color:#8A96A8;text-decoration:none}.orda:hover{border-color:rgba(255,255,255,.3)}'
        '.orda-t{display:flex;flex-direction:column;gap:3px}.orda-t>span{font-size:11px;line-height:1;white-space:nowrap}.orda img{display:block}')


def light_css(css):
    """The boards colour some text through class rules (FAQ, row lists, labels): give each such rule a light twin under .lt."""
    out = []
    for sel, body in re.findall(r'([^{}@]+)\{([^{}]*)\}', css):
        decls = []
        for d in body.split(';'):
            if ':' not in d:
                continue
            k, v = d.split(':', 1)
            if k.strip() not in ('color', 'background', 'background-color', 'border-color', 'border', 'border-top', 'border-bottom'):
                continue
            nv = v
            for a, b in DARK2LIGHT:
                nv = re.sub(a, b, nv, flags=re.I)
            if nv != v:
                decls.append(f'{k.strip()}:{nv.strip()}!important')
        if decls:
            sels = []
            for one in sel.split(','):
                one = one.strip()
                if not one or re.fullmatch(r'(\.(?:dv|mv)\s+)?a(:hover)?', one) or re.search(r'btn|chip|bwhen|mapf|pbook|hbtn|mbtn', one) or one.startswith(('.lt', ':root', 'html', 'body', '.bb', '.mh', '.dh', '.menu', '.ft ', '.ft{', '.ft-')):
                    continue
                m = re.match(r'(\.(?:dv|mv))\s+(.*)', one)
                sels.append(f'{m.group(1)} .lt {m.group(2)}' if m else f'.lt {one}')
            if sels:
                out.append(','.join(sels) + '{' + ';'.join(decls) + '}')
    return '\n'.join(out)


def footer_contacts(kk):
    """Footer: address, phone and hours in three columns, the way viton.kz ends its pages."""
    i = 1 if kk else 0
    t = lambda ru, k: (ru, k)[i]
    col = lambda h, body: f'<div class="fc-col"><span class="fc-h">{h}</span>{body}</div>'
    return ('<div class="ft-ct" id="contacts">'
            + col(t('Адрес', 'Мекенжай'), f'<span>{t("Алматы, ул. Аносова, 91, 1 этаж", "Алматы, Аносов к-сі, 91, 1 қабат")}</span>'
                  f'<span class="fc-m">{t("мкр Тастак-3, остановка «Розыбакиева»", "Тастақ-3 ш/а, «Розыбакиев» аялдамасы")}</span>'
                  f'<a href="https://2gis.kz/almaty/firm/70000001104923303">{t("Маршрут в 2ГИС", "2ГИС-те бағыт")}</a>')
            + col(t('Запись', 'Жазылу'), '<a class="num fc-tel" href="tel:+77474956165">+7 747 495 61 65</a>'
                  f'<a href="https://wa.me/77474956165">{t("Написать в WhatsApp", "WhatsApp-қа жазу")}</a>')
            + col(t('Часы', 'Жұмыс уақыты'), f'<span>{t("Ежедневно 09:30–19:00", "Күн сайын 09:30–19:00")}</span>'
                  f'<span class="fc-m">{t("Оплата картой и наличными", "Карта және қолма-қол төлем")}</span>')
            + '</div>')


def footer_mobile(doc, kk, lg, arts):
    """Phone footer in the viton.kz shape: contacts, then folded link groups, then the legal line."""
    t = lambda ru, k: k if kk else ru
    nav = re.search(r'<nav aria-label="Footer">(.*?)</nav>', doc, re.S)
    svc = ''.join(a for a in re.findall(r'<a [^>]*>.*?</a>', nav.group(1) if nav else '') if '/blog/' not in a)
    menu = re.search(r'<nav class="dnav"[^>]*>(.*?)</nav>', doc, re.S)
    grp = lambda h, links: f'<details class="fm-g"><summary>{h}<i aria-hidden="true"></i></summary><div>{links}</div></details>'
    return ('<div class="ftm">'
            f'<p class="fm-tag">{t("Диагностика подвески на вибростенде в Алматы", "Алматыдағы вибростендте аспа диагностикасы")}</p>'
            f'<div class="fm-ct"><span class="fc-h">{t("Автосервис", "Автосервис")}</span>'
            f'<span>{t("Алматы, Аносова 91", "Алматы, Аносов к-сі 91")}</span>'
            '<a class="num fm-tel" href="tel:+77474956165">+7 747 495 61 65</a>'
            f'<span class="fc-m">{t("Ежедневно 09:30–19:00", "Күн сайын 09:30–19:00")}</span></div>'
            + grp(t('Услуги', 'Қызметтер'), svc) + grp(t('Полезное', 'Пайдалы'), arts)
            + f'<a class="fm-a" href="/{lg}/contacts/">{t("Контакты", "Байланыс")}</a>'
            + f'<div class="fm-bot"><span>© 2026 VibroTest.kz</span><span>{LEGAL[kk]}</span><span>{IIN[kk]}</span>'
            f'<a href="/{lg}/privacy/">{t("Политика данных", "Деректер саясаты")}</a>'
            f'<a href="https://viton.kz/{lg}/">{t("Viton.kz: чистка форсунок, по соседству", "Viton.kz: форсунка тазалау, көршілес")}</a>'
            f'<a href="https://lixiangshop.kz/">{t("Lixiangshop.kz: запчасти Li Auto", "Lixiangshop.kz: Li Auto бөлшектері")}</a></div></div>')


SVC_NAMES = [('Услуги и цены на ремонт ходовой в Алматы', 'Услуги по ремонту ходовой в Алматы'),
             ('Услуги и цены на ремонт ходовой', 'Услуги по ремонту ходовой'),
             ('Цена работы «от», запчасти отдельно. Точную сумму мастер называет после диагностики, до начала ремонта. Цены на октябрь 2026. Алматы, Аносова 91.',
              'Диагностика на вибростенде, рулевые рейки, подвеска, ступицы и ШРУС, тормоза, радиаторы и двигатель. Цены и подробности на странице каждой услуги. Алматы, Аносова 91.'),
             ('Алматыда жүріс бөлігін жөндеу қызметтері мен бағалары', 'Алматыда жүріс бөлігін жөндеу қызметтері'),
             ('Жүріс бөлігін жөндеу қызметтері мен бағалары', 'Жүріс бөлігін жөндеу қызметтері'),
             ('Жұмыс бағасы «бастап», қосалқы бөлшектер бөлек. Нақты соманы шебер диагностикадан кейін, жөндеу басталғанға дейін айтады. Алматы, Аносов 91.',
              'Вибростендте диагностика, рульдік рейкалар, аспа, күпшек және ШРУС, тежегіштер, радиаторлар және қозғалтқыш. Бағалар мен толық сипаттама әр қызмет бетінде. Алматы, Аносов 91.'),
             ('>Услуги и цены<', '>Услуги<'), ('>Қызметтер мен бағалар<', '>Қызметтер<'),
             ('>Все услуги и цены<', '>Все услуги<'), ('>Барлық қызметтер мен бағалар<', '>Барлық қызметтер<'),
             # «where are the prices»: the stand page has them now, the services list only links
             ('на странице <a href="/ru/services/">«Услуги и цены»</a>', 'на странице <a href="/ru/services/diagnostika-na-vibrostende/">«Диагностика на вибростенде»</a>'),
             ('на странице «Услуги и цены»', 'на странице «Диагностика на вибростенде»'),
             ('Все цены собраны на странице', 'Все цены на странице'),
             ('мына бетте жиналған: <a href="/kk/services/">«Қызметтер мен бағалар»</a>', 'мына бетте: <a href="/kk/services/diagnostika-na-vibrostende/">«Вибростендте диагностика»</a>'),
             ('мына бетте: <a href="/kk/services/">«Қызметтер мен бағалар»</a>', 'мына бетте: <a href="/kk/services/diagnostika-na-vibrostende/">«Вибростендте диагностика»</a>'),
             ('мына бетте жиналған: «Қызметтер мен бағалар»', 'мына бетте: «Вибростендте диагностика»'),
             # the stand is two mobile units under a lifted car, not platforms in the floor
             ('Машина заезжает колёсами на платформы.', 'Машину поднимают на подъёмнике и ставят колёсами на платформы стенда.'),
             ('Көлік дөңгелектерімен платформаларға кіреді.', 'Көлікті көтергішпен көтеріп, дөңгелектерімен стенд платформаларына қояды.')]


_DIMS = {}


def _dims(src):
    """Intrinsic size of a built image, read from its source file (None when it is not ours)."""
    if src not in _DIMS:
        from PIL import Image
        m = re.match(r'/img/(?:(ph-)?([a-z0-9-]+?))(?:-(\d+))?\.(?:webp|jpg|png)$', src)
        f = None
        if src.startswith('/media/'):
            f = ROOT / src.lstrip('/')
        elif m:
            f = ROOT / 'img' / ('svc/' if m.group(1) else '') / (m.group(2) + '.jpg')
        try:
            w, h = Image.open(f).size
            n = int(m.group(3)) if m and m.group(3) else w
            _DIMS[src] = (min(n, w), round(h * min(n, w) / w))
        except Exception:
            _DIMS[src] = None
    return _DIMS[src]


def img_dims(doc):
    """width/height on the cropped photos (their CSS sets both sides), so the browser reserves the box before loading."""
    def one(m):
        tag = m.group(0)
        if ' width=' in tag or not ('class="cover"' in tag or '/media/' in tag):
            return tag
        d = _dims(re.search(r'src="([^"]+)"', tag).group(1))
        return tag if d is None else tag[:4] + f' width="{d[0]}" height="{d[1]}"' + tag[4:]
    return re.sub(r'<img [^>]*>', one, doc)


# Yandex.Metrika (counter 114067267), as given by the owner
YM_HEAD = ('<script>(function(m,e,t,r,i,k,a){m[i]=m[i]||function(){(m[i].a=m[i].a||[]).push(arguments)};m[i].l=1*new Date();'
           'for(var j=0;j<document.scripts.length;j++){if(document.scripts[j].src===r){return;}}'
           'k=e.createElement(t),a=e.getElementsByTagName(t)[0],k.async=1,k.src=r,a.parentNode.insertBefore(k,a)})'
           "(window,document,'script','https://mc.yandex.ru/metrika/tag.js?id=114067267','ym');"
           "ym(114067267,'init',{ssr:true,webvisor:true,clickmap:true,ecommerce:\"dataLayer\",referrer:document.referrer,url:location.href,accurateTrackBounce:true,trackLinks:true});</script>")
YM_BODY = '<noscript><div><img src="https://mc.yandex.ru/watch/114067267" style="position:absolute;left:-9999px" alt=""></div></noscript>'


def wa_text(doc, kk):
    """Every WhatsApp button opens the chat with a first line; on the stand page it already names the stand."""
    from urllib.parse import quote
    stand = 'diagnostika-na-vibrostende/">' in doc[:6000]
    msg = quote((WA_STAND if stand else WA_MSG)[kk], safe='')
    if stand:
        doc = doc.replace('?text=' + quote(WA_MSG[kk], safe=''), '?text=' + msg)
    doc = doc.replace('href="#book"', 'href="https://wa.me/77474956165"')
    return re.sub(r'href="(https://wa\.me/\d+)"', lambda m: f'href="{m.group(1)}?text={msg}"', doc)


def prefix(doc):
    """Serve the whole v2 build under /v2/: rewrite root-relative links and assets."""
    doc = re.sub(r'<div class="ft-bot">.*?</div>', lambda m: re.sub(r'\s·\s', ', ', m.group(0)), doc, flags=re.S)
    for a, b in NAVY:
        doc = re.sub(a, b, doc, flags=re.I)
    kk = '<html lang="kk"' in doc[:400]
    for a, b in SVC_NAMES:
        doc = doc.replace(a, b)
    # the old stand picture (a wheel on a floor platform) is not our stand: show the real one, two units under a lifted car
    alt = PH['svc-vibrostand'][kk]
    doc = re.sub(r'<img [^>]*/img/vt-01-[^>]*>', lambda m: re.sub(r'alt="[^"]*"', f'alt="{alt}"', m.group(0)).replace('/img/vt-01-', '/img/ph-svc-vibrostand-'), doc)
    doc = doc.replace('/img/vt-01.jpg', '/img/ph-svc-vibrostand.jpg')
    doc = img_dims(doc)
    # the frames are tall and crop the 3:2 photo, so half the screen is not enough pixels: take the large file on desktop
    # (the blog's small cards keep their own sizes)
    doc = re.sub(r'<img [^>]*/img/ph-[^>]*>', lambda m: m.group(0) if '240px' in m.group(0) or 'ph-vhod' in m.group(0) else re.sub(r'sizes="[^"]*"', 'sizes="(max-width: 900px) 150vw, 1600px"', m.group(0)), doc)
    bar = (f'<div class="topbar"><div class="tb-in"><span>{"Алматы, Аносов к-сі 91" if kk else "Алматы, Аносова 91"}</span>'
           f'<span>{"Күн сайын 09:30–19:00" if kk else "Ежедневно 09:30–19:00"}</span></div></div>')
    doc = doc.replace('<header class="dh d-only">', bar + '<header class="dh d-only">', 1)
    lg = 'kk' if kk else 'ru'
    doc = re.sub(r'(<div class="ft-bot">.*?)(</div>)', lambda m: m.group(1) + f'<span>{LEGAL[kk]}, {IIN[kk]}</span><a href="/{lg}/privacy/">{"Деректер саясаты" if kk else "Политика данных"}</a>' + m.group(2), doc, count=1, flags=re.S)
    arts = ''.join(f'<a href="/{lg}/blog/{x[1]}/">{html.escape(x[2][1 if kk else 0])}</a>' for x in ALL_ARTS)
    doc = doc.replace('<div class="ft-bot">', f'<div class="ft-arts"><span class="fc-h">{"Пайдалы" if kk else "Полезное"}</span><div>{arts}</div></div>'
                      + footer_contacts(kk) + '<div class="ft-bot">', 1)
    doc = doc.replace('<div class="ft-bot">', footer_mobile(doc, kk, lg, arts) + '<div class="ft-bot">', 1)
    # phone header as on viton.kz: language switch and a call button next to the menu
    sw = re.search(r'<span class="lang">(<a [^>]*>РУС</a>)<span aria-hidden="true">\|</span>(<a [^>]*>ҚАЗ</a>)</span>', doc)
    if sw:
        call = ('<a class="mrb" href="tel:+77474956165" aria-label="' + ('Қоңырау шалу' if kk else 'Позвонить') + '">'
                '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
                '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2"/></svg></a>')
        doc = doc.replace('<a href="#menu" data-menu="open" class="ib"', f'<span class="mlsw">{sw.group(1)}{sw.group(2)}</span>{call}<a href="#menu" data-menu="open" class="ib"', 1)
    doc = re.sub(r'<span style="width: (\d+)px; height: \1px; border-radius: 50%;[^"]*">ВН</span>',
                 lambda m: f'<img src="/img/viktor-novikov-96.webp" alt="Виктор Новиков" width="{m.group(1)}" height="{m.group(1)}" '
                           f'loading="lazy" decoding="async" style="width: {m.group(1)}px; height: {m.group(1)}px; border-radius: 50%; object-fit: cover; flex: none">', doc)
    doc = doc.replace('<link rel="icon" href="/favicon.png" type="image/png"><link rel="apple-touch-icon" href="/apple-touch-icon.png">', ICON_LINKS, 1)
    # the first screen's photo starts loading with the fonts, before the parser reaches it
    hero = re.search(r'<img [^>]*fetchpriority="high"[^>]*>', doc)
    if hero:
        a = lambda k: (re.search(rf' {k}="([^"]*)"', hero.group(0)) or [None, ''])[1]
        doc = doc.replace('</head>', f'<link rel="preload" as="image" href="{a("src")}" imagesrcset="{a("srcset")}" imagesizes="{a("sizes")}" fetchpriority="high"></head>', 1)
    # hreflang with the region, as the search engines read it best
    doc = re.sub(r'(<link rel="alternate" hreflang=")(ru|kk)(")', r'\1\2-KZ\3', doc)
    doc = wa_text(doc, kk)
    doc = doc.replace('<meta property="og:image"', '<meta name="twitter:card" content="summary_large_image"><meta property="og:image"', 1)
    if doc.rstrip().endswith('</html>') and '</div></footer>' in doc and 'orda.digital' not in doc:
        lbl = 'Әзірлеу және дизайн' if kk else 'Разработка и дизайн'
        orda = (f'<div class="orda-w"><a class="orda" href="https://www.instagram.com/orda.digital/" target="_blank" rel="noopener" aria-label="{lbl}: Orda.digital">'
                f'<img src="{PREFIX}/img/orda-mark.png" alt="" width="28" height="20" loading="lazy" decoding="async">'
                f'<span class="orda-t"><span>{lbl}</span><img src="{PREFIX}/img/orda-word.png" alt="Orda.digital" width="85" height="13" loading="lazy" decoding="async"></span>'
                '<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="margin-left:4px"><path d="M5 19L19 5M8 5h11v11"/></svg></a></div>')
        k = doc.rfind('</div></footer>')
        doc = doc[:k] + orda + doc[k:]
    for viton_txt in ('(чистка форсунок)</span>', '(форсунка тазалау)</span>'):
        if viton_txt in doc and '</a> (запчасти Li Auto)' not in doc and '</a> (Li Auto бөлшектері)' not in doc:
            doc = doc.replace(viton_txt, viton_txt[:-7] + (', <a href="https://lixiangshop.kz/">Lixiangshop</a> (запчасти Li Auto)' if not kk else ', <a href="https://lixiangshop.kz/">Lixiangshop</a> (Li Auto бөлшектері)') + '</span>', 1)
    if '<head>' in doc and 'yandex-verification' not in doc:
        doc = doc.replace('<head>', '<head>\n<meta name="yandex-verification" content="37023c00415f9f2b">', 1)
    if '</head>' in doc and 'mc.yandex.ru' not in doc:
        doc = doc.replace('</head>', YM_HEAD + '</head>', 1)
        doc = re.sub(r'(<body[^>]*>)', lambda m: m.group(1) + YM_BODY, doc, count=1)
    return re.sub(r'(?<=["\'(\s,=])/(ru|kk|img|media|fonts|map|favicon\.png|apple-touch-icon\.png)(?=[/"\'\s)?#,])', PREFIX + r'/\1', doc)
