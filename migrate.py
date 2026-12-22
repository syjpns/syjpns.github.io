# 1회용: 잔다 홈페이지 백업(홈페이지_백업_20261220) → content/posts/*.md + static/img/
# 다시 돌리면 content/posts 를 덮어쓴다. 새 글을 쓴 뒤에는 돌리지 않는다.
import json, glob, os, re, shutil, hashlib, base64, html as H, urllib.request, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
BK = os.path.join(os.path.dirname(HERE), '홈페이지_백업_20261220')
POSTS = os.path.join(HERE, 'content', 'posts')
IMG = os.path.join(HERE, 'static', 'img')
os.makedirs(POSTS, exist_ok=True); os.makedirs(IMG, exist_ok=True)

W = 'https://script.google.com/macros/s/AKfycbz6oflmYsAyN92uSkz11KYC5MgCVgHRpP9XI6Eh040kZRIYDyOW1wNxXCES0qRm1Mou/exec'
BOARD = {'전문지식 노트': '전문지식 노트', '부동산 세금의 생각지도': '전문지식 노트',
         '배경지식 노트': '배경지식 노트', '부자의 생각지도': '배경지식 노트',
         '자유노트': '자유노트', '강의 및 세미나': '강의 및 세미나'}

imap = json.load(open(os.path.join(BK, '그림_원래주소.json'), encoding='utf-8'))
used = set()

def fix_links(c):
    def rep(m):
        u = H.unescape(m.group(2))
        if 'bookingg.link' in u:
            if 'book_purchase' in u: u = W + '?type=order'
            elif 'syj.bookingg' in u or 'suj.bookingg' in u: u = W + '?type=lecture'
            else: u = W
        u = re.sub(r'^https?://(syjpns\.com|syjdemo\.jungleweb\.link)(/en)?', '', u) or '/'
        u = re.sub(r'\?list=[^"#]*', '', u)
        return m.group(1) + H.escape(u, quote=True) + m.group(3)
    c = re.sub(r'(href=")([^"]+)(")', rep, c)
    # 화면에 글자로 보이는 정글부킹 주소 → 「신청 화면 바로가기」
    def kind(u):
        if 'book_purchase' in u: return W + '?type=order'
        if 'ctapns.' in u: return W
        return W + '?type=lecture'
    URL = r'https?://\w+\.bookingg\.link[^\s<"\']*'
    c = re.sub(URL + r'(?=(?:(?!<a\b).)*?</a>)', '신청 화면 바로가기', c, flags=re.S)  # 링크 안 글자
    c = re.sub(URL, lambda m: f'<a href="{kind(m.group(0))}">신청 화면 바로가기</a>', c)  # 링크 없는 글자
    return c

def fix_imgs(c):
    for u, fn in imap.items():
        if fn != '(실패)' and u in c:
            c = c.replace(u, '/img/' + fn); used.add(fn)
    def b64(m):
        ext = m.group(1).split('+')[0].replace('jpeg', 'jpg')
        data = base64.b64decode(m.group(2))
        fn = 'b64_' + hashlib.sha1(data).hexdigest()[:16] + '.' + ext
        open(os.path.join(IMG, fn), 'wb').write(data); used.add(fn)
        return 'src="/img/' + fn + '"'
    c = re.sub(r'src="data:image/([a-z+]+);base64,([A-Za-z0-9+/=\s]+)"', b64, c)
    # 백업 때 못 받은 잔다 그림(avif 등)은 지금 받아 둔다
    def dl(m):
        u = H.unescape(m.group(1))
        ext = os.path.splitext(urllib.parse.urlparse(u).path)[1].lower() or '.img'
        fn = hashlib.sha1(u.encode()).hexdigest()[:16] + ext
        p = os.path.join(IMG, fn)
        if not os.path.exists(p):
            try:
                req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
                open(p, 'wb').write(urllib.request.urlopen(req, timeout=60).read())
            except Exception as e:
                print('그림 실패', u[:90], e); return m.group(0)
        used.add(fn)
        return 'src="/img/' + fn + '"'
    return re.sub(r'src="(https://d2v5p8jgjm0j1e\.cloudfront\.net/[^"]+)"', dl, c)

def text_of(h):
    return re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()

n = 0
for f in sorted(glob.glob(os.path.join(BK, '글', '*.json'))):
    d = json.load(open(f, encoding='utf-8'))
    slug = os.path.basename(f)[:-5].split('_')[-1]
    # 파일 이름이 날짜_제목_주소 인데 주소에도 _ 가 있을 수 있어 원래 주소를 jsonLD/slug에서 다시 찾는다
    slug = d.get('slug') or slug
    body = fix_imgs(fix_links(d.get('contents') or ''))
    first = re.search(r'<img[^>]+src="([^"]+)"', body)
    summ = re.sub(r'https?://\S+', '', text_of(d.get('Summary') or body))[:140]
    fm = {
        'title': (d.get('title') or slug).strip(),
        'date': (d.get('createdAt') or '')[:10],
        'board': BOARD.get(d.get('boardName'), d.get('boardName') or '게시판'),
        'category': d.get('catLabel') or '',
        'summary': summ,
        'thumb': first.group(1) if first else '',
        'draft': False,
    }
    lines = ['---'] + [f'{k}: {json.dumps(v, ensure_ascii=False)}' for k, v in fm.items()] + ['---', body]
    open(os.path.join(POSTS, slug + '.md'), 'w', encoding='utf-8').write('\n'.join(lines))
    n += 1

for fn in used:
    src = os.path.join(BK, '그림', fn)
    if os.path.exists(src): shutil.copy2(src, os.path.join(IMG, fn))
print('글', n, '그림', len(used))
