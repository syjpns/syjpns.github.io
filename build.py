# 선유재 홈페이지 만들기: content/ + static/ → public/
# 사용: python build.py   (외부 부품 없이 파이썬만으로 돈다 — GitHub Actions에서도 그대로 실행)
import json, os, re, shutil, html as H, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(HERE, 'content')
OUT = os.path.join(HERE, 'public')
S = json.loads(open(os.path.join(C, 'site.json'), encoding='utf-8').read().replace('전문지식 노트', '세금지식 노트'))  # 2026.12.23. 이름 바꿈(옛 이름이 남아 있어도 새 이름으로)
W = S['intake']
esc = lambda s: H.escape(str(s or ''), quote=True)
# 화면 모양·동작 파일 판 번호: 파일이 바뀌면 번호가 바뀌어 방문자 브라우저가 새 파일을 받는다
import hashlib
VER = hashlib.md5(b''.join(open(os.path.join(HERE, 'static', f), 'rb').read() for f in ('site.css', 'site.js'))).hexdigest()[:8]


# ---------- 글 읽기 ----------
def parse_post(path):
    raw = open(path, encoding='utf-8').read()
    meta, body = {}, raw
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n?(.*)$', raw, re.S)
    if m:
        body = m.group(2)
        for line in m.group(1).splitlines():
            if ':' not in line or line.strip().startswith('#'): continue
            k, v = line.split(':', 1); v = v.strip()
            if v.startswith('"'):
                try: v = json.loads(v)
                except Exception: v = v.strip('"')
            elif v.startswith("'"): v = v.strip("'")
            elif v in ('true', 'false'): v = (v == 'true')
            meta[k.strip()] = v
    meta['slug'] = os.path.basename(path)[:-3]
    meta['body'] = body if re.search(r'<(p|div|table|h\d|img|ul|ol|br)\b', body) else md(body)
    meta.setdefault('category', ''); meta.setdefault('board', '세금지식 노트')
    if meta['board'] == '전문지식 노트': meta['board'] = '세금지식 노트'  # 옛 이름으로 쓴 글도 받는다
    meta['date'] = str(meta.get('date') or '')[:10]
    if not meta.get('summary'):
        meta['summary'] = re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', meta['body']))).strip()[:140]
    if not meta.get('thumb'):
        f = re.search(r'<img[^>]+src="([^"]+)"', meta['body']); meta['thumb'] = f.group(1) if f else ''
    return meta


def md(t):  # 아주 작은 마크다운 변환(글쓰기 화면이 마크다운으로 저장할 때 대비)
    out, para, lst = [], [], None
    def inline(s):
        s = esc(s)
        s = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)', r'<img alt="\1" src="\2">', s)
        s = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', s)
        s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
        return s
    def flush():
        nonlocal para, lst
        if para: out.append('<p>' + '<br>'.join(inline(x) for x in para) + '</p>'); para = []
        if lst: out.append('<ul>' + ''.join('<li>' + inline(x) + '</li>' for x in lst) + '</ul>'); lst = None
    for line in t.splitlines():
        if not line.strip(): flush(); continue
        h = re.match(r'^(#{1,4})\s+(.*)', line)
        if h: flush(); n = len(h.group(1)) + 1; out.append(f'<h{n}>{inline(h.group(2))}</h{n}>'); continue
        li = re.match(r'^\s*[-*]\s+(.*)', line)
        if li:
            if para: flush()
            lst = (lst or []) + [li.group(1)]; continue
        para.append(line)
    flush()
    return '\n'.join(out)


posts, hidden = [], []  # hidden: 숨긴 글(draft: true)
for fn in sorted(os.listdir(os.path.join(C, 'posts'))):
    if fn.endswith('.md'):
        p = parse_post(os.path.join(C, 'posts', fn))
        (hidden if p.get('draft') else posts).append(p)
posts.sort(key=lambda p: p['date'], reverse=True)


# ---------- 주소 도우미(어느 서버·내 컴퓨터에서도 열리게 상대 주소로) ----------
def rel(href, depth):
    if not href or not href.startswith('/') or href.startswith('//'): return href
    path, _, frag = href.partition('#')
    path, _, qs = path.partition('?')
    up = '../' * depth
    if path == '/': p = up + 'index.html'
    elif os.path.splitext(path)[1]: p = up + path[1:]
    else: p = up + path.strip('/') + '/index.html'
    return p + ('?' + qs if qs else '') + ('#' + frag if frag else '')


def fix_body(b, depth):
    b = re.sub(r'(src|href)="(/[^"]*)"', lambda m: f'{m.group(1)}="{rel(H.unescape(m.group(2)), depth)}"', b)
    b = re.sub(r'<table', '<div class="tbl"><table', b); b = re.sub(r'</table>', '</table></div>', b)
    b = re.sub(r'<a (?![^>]*target=)([^>]*href="https?://)', r'<a target="_blank" rel="noopener" \1', b)
    return b


def board_path(board): return S['boards'].get(board, {}).get('path', '/knowledge_notes')


# ---------- 틀 ----------
HOME_NAV = ('/seonyujae', '/knowledge_notes', '/tax_information_assistant', '/background_notes')  # 메뉴는 모든 화면에서 이 넷만(부동산 세금 도우미는 2026.12.23. 더함)(나머지는 첫 화면 세 칸에 있다, 첫 화면 2026.12.22., 안쪽 화면 12.23. 세무사님 지시)

def nav_html(cur, d):
    # 2026.12.21. 세무사님 지시: 하위 메뉴를 단추(▾)로 숨기지 않고 모두 펼쳐 보인다. 묶음 사이는 세로줄(li.g)로 나눈다.
    # 「세금 상담 접수」(cta)는 머리에 두지 않는다(2026.12.23. 세무사님 지시, 첫 화면 박남석세무사 칸과 글 아래 띠에 있다).
    items, after = [], False
    for n in S['nav']:
        if n.get('cta'):
            continue
        if 'sub' in n: n = dict(n, sub=[s for s in n['sub'] if s['href'] in HOME_NAV])
        if not (n.get('sub') or n.get('href') in HOME_NAV): continue
        if 'sub' in n:
            for i, s in enumerate(n['sub']):
                cls = 'm' + (' on' if s['href'] == cur else '')
                g = ' class="g"' if i == 0 else ''
                items.append(f'<li{g}><a class="{cls}" href="{esc(rel(s["href"], d))}"{ext(s["href"])}>{esc(s["label"])}</a></li>')
            after = True
        else:
            cls = 'm' + (' on' if n['href'] == cur else '')
            g = ' class="g"' if after else ''
            items.append(f'<li{g}><a class="{cls}" href="{esc(rel(n["href"], d))}">{esc(n["label"])}</a></li>')
            after = False
    return '<ul class="nav">' + ''.join(items) + '</ul>'


def space_html(cur):
    # 「선유재 SPACE」 단추: SPC_AT 화면에만(2026.12.23. 세무사님 지시). 숨겨 두고 세무사님 브라우저에서만 보인다(site.js)
    if cur not in SPC_AT: return ''
    return f'<a class="spc" id="spc" hidden href="{esc(S.get("space", ""))}" target="_blank" rel="noopener" aria-label="선유재 SPACE"><span class="spl">선유재 </span>SPACE ↗</a>'


SPC_AT = ('/', '/knowledge_notes', '/background_notes')  # 세무사님 전용 단추 두 개를 두는 곳: 첫 화면 + 지식 노트(목록·글, 2026.12.23. 세무사님 지시)

def office_html(cur):
    # 「상담·신고 관리」 단추(2026.12.22., 예전 이름 「사무소 업무판」): SPC_AT 화면에만. SPACE 단추처럼 숨겨 두고 세무사님 브라우저에서만 보인다(site.js)
    if cur not in SPC_AT or not S.get('office'): return ''
    return f'\n <a class="spc" hidden href="{esc(S["office"])}" target="_blank" rel="noopener" aria-label="상담·신고 관리"><span class="spl">상담·신고 </span>관리 ↗</a>'


def own_study(cur):
    # 첫 화면 메뉴 줄 오른쪽의 공부하기 단추(2026.12.23. 세무사님 지시): SPACE 단추처럼 세무사님 브라우저에서만 보인다. 주소는 site.json의 study
    if cur != '/': return ''
    return '<div class="stb">' + ''.join(f'<a class="spc" hidden href="{esc(x["href"])}" target="_blank" rel="noopener">{esc(x["label"])} ↗</a>' for x in S.get('study', [])) + '</div>'


def ext(h): return ' target="_blank" rel="noopener"' if h.startswith('http') else ''


# 카톡·SNS 미리보기 그림(선유재 로고, 2026.12.21.) — 카톡은 전체 주소가 필요하다. 가비아 연결 뒤 syjpns.com으로 바꿔도 된다
OG_IMG = 'https://syjpns.github.io/img/og_syj.png'

def page(title, body, cur='', d=0, desc='', path='/'):
    t = f'{title} | 선유재' if title else '선유재 | 仙由材'
    desc = desc or S['tagline'] + ' — ' + S['tagline2']
    foot = '<br>'.join(esc(x) for x in S['footer_company'])
    return f'''<!DOCTYPE html>
<html lang="ko"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(t)}</title>
<meta name="description" content="{esc(desc[:150])}">
<meta property="og:title" content="{esc(t)}"><meta property="og:description" content="{esc(desc[:150])}">
<meta property="og:type" content="website"><meta property="og:url" content="{esc(S['base_url'] + path)}">
<meta property="og:image" content="{OG_IMG}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<link rel="icon" type="image/png" href="{rel('/favicon.png', d)}"><link rel="apple-touch-icon" href="{rel('/apple-touch-icon.png', d)}">
<link rel="canonical" href="{esc(S['base_url'] + path)}">
<link rel="stylesheet" href="{rel('/site.css', d)}?v={VER}">
</head><body{' class="home"' if cur == '/' else ''}>
<header class="hd" id="hd"><div class="in r1">
 <a class="logo" href="{rel('/', d)}"><img class="mark" src="{rel('/img/logo_syj.png', d)}" alt="선유재 仙由材 로고" width="34" height="46"><span class="ti">선유재 <b>부자의 생각지도</b></span></a>
 <a class="jn" href="{esc(W)}?type=join">회원가입</a>
 {space_html(cur)}{office_html(cur)}
</div>
<nav class="bar" aria-label="주 메뉴"><div class="in">{nav_html(cur, d)}{own_study(cur)}</div></nav>
</header>
<main>{body}</main>
<footer class="ft"><div class="in">
 <div class="fbrand"><b>{esc(S['name'])}</b><span>{esc(S['tagline'])}<br>{esc(S['tagline2'])}</span></div>
 <div class="fhelp"><b>SERVICE &amp; HELP</b><a href="tel:{esc(S['phone'])}">{esc(S['phone'])}</a><span>({esc(S['hours'])})</span></div>
 <div class="fco">{foot}<br><a class="fpv" href="{rel('/privacy', d)}">개인정보처리방침</a></div>
</div></footer>
<script src="{rel('/site.js', d)}?v={VER}"></script>
</body></html>'''


def cover(p):
    # 사진 없는 글의 제목 표지(2026.12.22.). 글 머리말 cover(줄바꿈 /, 강조 *말*)·cover_label·cover_sub, 없으면 short나 제목으로 저절로
    what = p['category'] + ' ' + p['title']
    kind = 'c' if '계산기' in what else 'v' if '영상' in what else 'h' if p['board'].startswith('배경') else 'n'
    big = p.get('cover') or p.get('short') or p['title']
    if p.get('cover'): t = re.sub(r'\*(.+?)\*', r'<em>\1</em>', esc(big)).replace(' / ', '<br>')
    else: t = esc(big)
    size = ' s' if len(re.sub(r'[*/]', '', big)) > 22 else ''
    sub = f'<i>{esc(p["cover_sub"])}</i>' if p.get('cover_sub') else ''
    return f'<span class="cv {kind}{size}" aria-hidden="true"><small>{esc(p.get("cover_label") or p["category"] or p["board"])}</small><b>{t}</b>{sub}</span>'


def card(p, d):
    th = f'<img loading="lazy" src="{esc(rel(p["thumb"], d))}" alt="">' if p['thumb'] else cover(p)
    return (f'<a class="card" href="{rel("/article/" + p["slug"], d)}" data-cat="{esc(p["category"])}" data-q="{esc((p["title"] + " " + p["summary"]).lower())}">'
            f'<div class="th">{th}</div><div class="cb"><em>{esc(p["category"] or p["board"])}</em><b>{esc(p["title"])}</b>'
            f'<p>{esc(p["summary"])}</p><time>{esc(p["date"].replace("-", "."))}</time></div></a>')


def pagehead(title, eng, intro):
    return f'<section class="phead"><div class="in"><small>{esc(eng)}</small><h1>{esc(title)}</h1><p>{esc(intro)}</p></div></section>'


def study_html():
    # 법령 공부하기 단추(2026.12.23. 세무사님 지시): 지금은 세무사님 브라우저에서만 보인다(.adm). 공개할 때 site.json의 study_public을 true로 바꾼다
    pub = S.get('study_public')
    return ''.join(f'<a class="stu{"" if pub else " adm"}"{"" if pub else " hidden"} href="{esc(x["href"])}" target="_blank" rel="noopener">{esc(x["label"])} ↗</a>' for x in S.get('study', []))


def listing(items, d, filt=True, chip=True):  # chip=False: 분류 단추 없이 찾기 칸만
    if not items: return '<div class="soon"><b>첫 자료를 준비하고 있습니다.</b><span>차례로 채워 가겠습니다.</span></div>'  # 글이 없는 게시판
    cats = []
    for p in items:
        if p['category'] and p['category'] not in cats: cats.append(p['category'])
    chips = ''
    if filt:
        btns = ('<div class="chips"><button class="chip on" data-cat="">전체 <span>' + str(len(items)) + '</span></button>'
                + ''.join(f'<button class="chip" data-cat="{esc(c)}">{esc(c)} <span>{sum(1 for p in items if p["category"] == c)}</span></button>' for c in cats) + '</div>') if chip else '<div class="stus">' + study_html() + '</div>'
        chips = ('<div class="tools">' + btns
                 + '<input class="q" type="search" placeholder="제목·내용 찾기" aria-label="글 찾기"></div>')
    return chips + '<div class="cards">' + ''.join(card(p, d) for p in items) + '</div><p class="none" hidden>찾는 글이 없습니다.</p>'


def cta_band(d):
    return f'''<section class="band"><div class="in">
 <div><b>세금, 혼자 고민하지 마세요.</b><span>양도세·상속세·증여세·조세불복 — 상황에 맞는 현명한 선택을 도와드립니다.</span></div>
 <div class="btns"><a class="btn gold" href="{esc(W)}">세금 상담 예약</a><a class="btn line" href="{esc(W)}?type=filing">세금 신고 의뢰</a></div>
</div></section>'''


# ---------- 페이지 만들기 ----------
def write(path, htmltext):
    f = os.path.join(OUT, path.strip('/'), 'index.html') if path != '/' else os.path.join(OUT, 'index.html')
    # 접수 주소(구글)는 짧은 주소 /go로 바꾼다 — 구글 안내 띠가 나오지 않게(2026.12.24. 세무사님 지시). 관리자 주소(?view=office)는 그대로
    up = '../' * len([x for x in path.split('/') if x])
    htmltext = re.sub(re.escape(W) + r'(?:\?type=(\w+))?(?=")', lambda m: up + 'go/' + (m.group(1) or 'index') + '.html', htmltext)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    open(f, 'w', encoding='utf-8').write(htmltext)


import time
def clean(path):  # Dropbox가 폴더를 잡고 있어도 멈추지 않게 파일만 지우고 빈 폴더는 되는 만큼 지운다
    for root, dirs, files in os.walk(path, topdown=False):
        for f in files:
            for _ in range(5):
                try: os.remove(os.path.join(root, f)); break
                except PermissionError: time.sleep(0.5)
        for dd in dirs:
            try: os.rmdir(os.path.join(root, dd))
            except OSError: pass
if os.path.exists(OUT): clean(OUT)
os.makedirs(OUT, exist_ok=True)
for item in os.listdir(os.path.join(HERE, 'static')):
    s = os.path.join(HERE, 'static', item)
    if os.path.isdir(s): shutil.copytree(s, os.path.join(OUT, item), dirs_exist_ok=True)
    else: shutil.copy2(s, os.path.join(OUT, item))

by_board = {}
for p in posts: by_board.setdefault(p['board'], []).append(p)
yt = S.get('youtube_id', '')
YT_CH = S.get('youtube_channel', 'https://www.youtube.com/results?search_query=%EC%84%A0%EC%9C%A0%EC%9E%AC')
# 첫 화면 오른쪽 칸: site.json의 hero_video(홈페이지에 직접 올린 영상)가 있으면 그것을, 없으면 유튜브(youtube_id)를 띄운다
if S.get('hero_video'):
    poster = f' poster="{rel(S["hero_poster"], 0)}"' if S.get('hero_poster') else ''
    hero_media = f''' <div class="yt wide"><div class="ytf wide"><video src="{rel(S['hero_video'], 0)}"{poster} autoplay muted loop playsinline controls preload="metadata" aria-label="{esc(S.get('hero_video_title', '선유재 영상'))}"></video></div></div>'''
else:
    hero_media = f''' <div class="yt"><div class="ytf" id="ytf" data-id="{esc(yt)}" data-channel="{esc(YT_CH)}"><div id="ytp"></div>
  <a class="ytfb" href="{esc(YT_CH)}" target="_blank" rel="noopener"><span>▶</span><b>선유재 유튜브</b><small>영상 보러 가기</small></a></div>
  <a class="ytl" href="https://youtube.com/shorts/{esc(yt)}" target="_blank" rel="noopener">유튜브에서 보기 ↗</a></div>'''

# 첫 화면
latest = by_board.get('세금지식 노트', [])[:6]
# AI지식 노트는 배경지식 노트 안의 노트다(2026.12.23. 세무사님 지시, 별도 페이지 없음 = 주소에 #ai): 배경지식 목록에 함께 나오고 「AI지식 노트」 단추로 거른다
bg_all = sorted(by_board.get('배경지식 노트', []) + [dict(p, category='AI지식 노트') for p in by_board.get('AI지식 노트', [])], key=lambda p: p['date'], reverse=True)
bg = bg_all[:6]
# 유튜브 TV 칸: site.json의 tv_videos — 첫 영상은 크게(누르면 그 자리에서 재생), 나머지는 작은 그림 줄
def tv_item(v, big):
    return (f'<a class="{"tv-b" if big else "tv-s"}" data-yt="{esc(v["id"])}" href="https://www.youtube.com/watch?v={esc(v["id"])}" target="_blank" rel="noopener" aria-label="영상 재생: {esc(v["title"])}">'
            f'<span class="tv-i"><img src="{rel(v["thumb"], 0)}" alt="" width="800" height="450" loading="lazy"><i aria-hidden="true"></i></span>'
            f'<span class="tv-t"><small>{esc(v["ep"])}</small>{esc(v["title"])}</span></a>')
tv = ''.join(tv_item(v, i == 0) for i, v in enumerate(S.get('tv_videos', [])))
# 공장 네 단계 = 안내판: 그림이나 글자를 누르면 그 화면으로 간다(단계, 낱말, 갈 곳 이름, 주소)
FX = [('배운다', '지식', '세금지식 노트', rel('/knowledge_notes', 0)), ('생각한다', '지도', '배경지식 노트', rel('/background_notes', 0)),
      ('실행한다', '변화', '세금 상담 접수', rel('/receiving_tax_advice', 0)), ('나눈다', '풍요', '유튜브 TV', YT_CH)]
fx_st = ''.join(f'<a href="{esc(h)}"{ext(h)} title="{c}" aria-label="{a} · {b} — {c}"><b>{a}</b><small>{b}</small></a>' for a, b, c, h in FX)
# 「Archive 자료」 화면은 숨김(2026.12.23. 세무사님 지시). 다시 보이려면 site.json의 archive_public을 true로
ARC = S.get('archive_public')
ARC_LINK = f'<a href="{rel("/archive", 0)}">Archive 자료</a>' if ARC else ''
home = f'''
<section class="hero"><div class="day" aria-hidden="true"></div><div class="stars"></div><div class="in">
 <div class="txt"><h1>{esc(S['name'])}</h1><p>{esc(S['tagline'])}<br>{esc(S['tagline2'])}</p>
  <a class="arw2" href="{rel('/seonyujae', 0)}"><span class="arw" aria-hidden="true">→</span>선유재 소개</a></div>
{hero_media}
</div></section>
<section class="fx" id="fx" aria-label="부자의 생각지도">
<div class="fx-w">
 <div class="fx-top"><div class="fx-t"><h2>부자의 생각지도</h2><p class="fx-sub">배우고, 생각하고, 실행하여 풍요로운 삶으로</p></div>
  <div class="fx-m"><div class="fx-big"></div><nav class="fx-st" aria-label="단계별 바로가기">{fx_st}</nav></div></div>
 <div class="fx-fam">
  <div class="fx-c"><a class="h" href="{rel('/buy_a_book', 0)}"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M2 5c6-2 10-1 13 2v21c-3-3-7-4-13-2zM30 5c-6-2-10-1-13 2v21c3-3 7-4 13-2z" fill="currentColor"/></svg><span><small>도서출판</small>선유재</span></a>
   <a class="fx-bk" href="{rel('/buy_a_book', 0)}"><img src="{rel('/img/book_2026.jpg', 0)}" alt="『2026 부동산 세금의 생각지도』 표지" width="458" height="675"><span><b>2026 부동산 세금의 생각지도</b><small>박남석 지음</small><em>도서구매 →</em></span></a><div class="fx-mn x1"><a href="{rel('/lectures_and_seminars', 0)}">강의 및 세미나</a></div></div>
  <div class="fx-c"><a class="h" href="{rel('/receiving_tax_advice', 0)}"><svg viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="10" r="7" fill="currentColor"/><path d="M3 30c0-15 26-15 26 0z" fill="currentColor"/></svg><span><small>선유재 메신저</small>박남석세무사</span></a>
   <div class="fx-go"><b>세금 상담 접수</b><a class="btn gold" href="{esc(W)}">상담 예약</a><a class="btn line2" href="{esc(W)}?type=filing">신고 의뢰</a><a class="lk" href="{rel('/receiving_tax_advice', 0)}">접수 흐름 · 접수 조회 →</a></div><div class="fx-mn">{ARC_LINK}<a href="{esc(S['rulings_dashboard'])}" target="_blank" rel="noopener">예규·판례 대시보드</a><a href="{rel('/tax_information_assistant', 0)}">부동산 세금 도우미</a><a href="{rel('/tax_calculator', 0)}">선유재 세금계산기</a></div></div>
  <div class="fx-c"><a class="h" href="{esc(YT_CH)}" target="_blank" rel="noopener"><svg viewBox="0 0 32 32" aria-hidden="true"><rect y="5" width="32" height="22" rx="7" fill="#e62117"/><path d="M13 10l9 6-9 6z" fill="#fff"/></svg><span><small>선유재</small>유튜브 TV</span></a>
   <div class="tv">{tv}</div><div class="fx-mn x1"><a href="{esc(YT_CH)}" target="_blank" rel="noopener">유튜브 채널 보기</a></div></div>
 </div>
</div>
</section>
<section class="in"><div class="nws"><div><h2>새 글 소식 받기</h2><p>세금지식 노트에 새 글이 올라오면 메일로 알려 드립니다.</p></div><a class="btn" href="{esc(W)}?type=join">회원가입</a></div></section>
<section class="sec in"><div class="sh"><h2>세금지식 노트</h2><a href="{rel('/knowledge_notes', 0)}">전체 보기 →</a></div>
 <div class="cards">{''.join(card(p, 0) for p in latest)}</div></section>
<section class="sec in hflow"><div class="sh"><h2>접수부터 상담 · 신고까지</h2><a class="adm" hidden href="{rel('/screens', 0)}">홈페이지 · 접수 화면 한눈에 →</a></div>
 <div class="doors">
  <a href="{esc(W)}"><b>세무상담예약</b><span>양도·재개발재건축·가족간거래·상속·기장·기타</span></a>
  <a href="{esc(W)}?type=filing"><b>세무신고의뢰</b><span>양도·증여·상속·종합소득·부가가치세 등</span></a>
  <a href="{esc(W)}?type=lecture"><b>강의&amp;세미나</b><span>모집 중인 강의 신청</span></a>
  <a href="{esc(W)}?type=order"><b>도서주문</b><span>「2026 부동산 세금의 생각지도」</span></a>
 </div>
 <ol class="flow">
  <li><b>온라인 접수</b><span>종류와 희망일을 고르고 내용을 적어 주시면 바로 접수됩니다. 휴무일에도 접수할 수 있습니다.</span></li>
  <li><b>일정 확정 안내</b><span>사무실에서 희망일을 확인해 일시를 확정하고 연락드립니다.</span></li>
  <li><b>자료 검토</b><span>상담 전에 접수 내용과 등기부 등 필요한 자료를 미리 살펴봅니다.</span></li>
  <li><b>방문 상담</b><span>확정된 일시에 사무실에서 상담합니다. 양도세 신고 준비서류는 접수 화면에서 볼 수 있습니다.</span></li>
  <li><b>신고 의뢰</b><span>상담 뒤 신고를 맡기시면 상담 내용과 자료를 그대로 이어받아 신고를 준비합니다.</span></li>
 </ol>
 <a class="look" href="{esc(W)}"><b>접수 조회</b><span>접수 화면 위쪽 「접수 조회」에서 성함과 휴대전화 번호로 접수 내용을 확인하실 수 있습니다.</span><em>접수 조회하기 →</em></a>
</section>
<section class="sec in"><div class="sh"><h2>배경지식 노트</h2><a href="{rel('/background_notes', 0)}">전체 보기 →</a></div>
 <div class="cards">{''.join(card(p, 0) for p in bg)}</div></section>
{cta_band(0)}
<section class="sec in book"><img class="bkc" src="{rel('/img/book_2026.jpg', 0)}" alt="『2026 부동산 세금의 생각지도』 표지" width="458" height="675">
 <div><h2>도서출판 선유재</h2><p>문제에 대한 답이나 방법에 대한 해결책은 대부분 책에 있다고 생각합니다. 선유재는 책으로 부동산 세금, 사업의 성공, 인생의 성장에 대한 생각지도 못한 생각지도를 드립니다.</p>
 <div class="btns"><a class="btn" href="{rel('/buy_a_book', 0)}">책 소개 보기</a><a class="btn line2" href="{esc(W)}?type=order">도서 주문</a></div></div></section>
'''
write('/', page('', home, '/', 0, path='/'))

# 게시판 목록
for name, b in S['boards'].items():
    if '#' in b['path']: continue  # 다른 게시판 안에 있는 노트(AI지식 노트)는 페이지를 만들지 않는다
    d = 1
    items = by_board.get(name, [])
    extra = ''
    if name == '배경지식 노트':
        items = bg_all
        ai = S['boards']['AI지식 노트']
        extra = f'''<div class="ain" id="ai"><h2>AI지식 노트</h2><p>{esc(ai['intro'])}</p>
 <figure class="quo"><blockquote>“{esc(ai['quote'])}”</blockquote><figcaption>{esc(ai['quote_by'])} · <a href="{esc(ai['quote_url'])}" target="_blank" rel="noopener">{esc(ai['quote_src'])} ↗</a></figcaption></figure></div>'''
    if name == '강의 및 세미나':
        extra = f'''<div class="notice"><div><b>강의 신청</b><span>모집 중인 강의는 신청 화면에서 고르실 수 있습니다. 소모임 강의 요청도 받습니다.</span></div>
 <div class="btns"><a class="btn gold" href="{esc(W)}?type=lecture">강의 신청하기</a><a class="btn line2" href="{esc(W)}?type=order">교재 구입하기</a></div></div>
 <ul class="perk"><li>♠ 선유재 홈페이지에서 교재 구입 시 20% 할인</li><li>☘ 교재 구입 시 저자의 강의 수강료 40,000원 할인</li></ul>'''
    body = pagehead(name, b['eng'], b['intro']) + f'<section class="sec in">{extra}{listing(items, d, chip=name != '세금지식 노트')}</section>' + cta_band(d)
    write(b['path'], page(name, body, b['path'], d, b['intro'], b['path']))

# Archive · 세금계산기
arch = [p for p in posts if p['category'] == '선유재 Archive']
body = pagehead('선유재 Archive', 'Seonyujae Archive', '예규·판례와 세법 자료를 모아 두는 곳입니다.') + f'''<section class="sec in">
<a class="feature" href="{esc(S['rulings_dashboard'])}" target="_blank" rel="noopener"><b>예규·판례 대시보드 ↗</b><span>쟁점별 예규·판례를 한눈에 찾아보는 대시보드입니다.</span></a>
<a class="feature" href="{rel('/tax_information_assistant', 1)}"><b>부동산 세금 도우미 →</b><span>민원서류 발급, 기준시가 조회, 정부 사이트 바로가기 모음</span></a>
{listing(arch, 1, False) if arch else ''}</section>'''
if ARC: write('/archive', page('선유재 Archive', body, '/archive', 1, path='/archive'))

calc = [p for p in posts if p['category'] == '선유재 세금계산기']
calcs = ''.join(f'<a class="feature" href="{esc(u)}" target="_blank" rel="noopener"><b>{esc(t)} ↗</b><span>{esc(o)}</span></a>' for t, o, u in S['calculators'])
body = pagehead('선유재 세금계산기', 'Tax Calculator', '세금 계산 자료와 공공기관 계산기를 모았습니다. 정확한 세액은 상담으로 확인하시기 바랍니다.') + f'<section class="sec in">{calcs}{listing(calc, 1, False)}</section>' + cta_band(1)
write('/tax_calculator', page('선유재 세금계산기', body, '/tax_calculator', 1, path='/tax_calculator'))

# 부동산 세금 도우미
# 신고 준비서류(2026.12.23. 세무사님 지시): 체크 화면·그림은 static/docs, 만드는 프로그램은 초안/준비서류
DOCS = [('양도세 (일반)', 'yangdo.html#general'), ('양도세 (재개발·재건축)', 'yangdo.html#redevelop'), ('증여세 (부담부증여 포함)', 'gift.html'), ('상속세', 'inherit.html')]
groups = '<h2 class="gh">신고 준비서류</h2><div class="links">' + ''.join(f'<a href="../docs/{u}"><b>{esc(t)}</b><span>체크하기 · 그림 저장 →</span></a>' for t, u in DOCS) + '</div>'
for g in S['assist']:  # 넷째 값은 사이트 로고 파일(static/img/site, 2026.12.23. 세무사님 지시). 정보몽땅 로고는 흰 글자라 남색 바탕(dk)
    groups += f'<h2 class="gh">{esc(g["group"])}</h2><div class="links">' + ''.join(
        f'<a href="{esc(u)}" target="_blank" rel="noopener"><i class="lg{" dk" if lg == "cleanup.svg" else ""}"><img src="../img/site/{lg}" alt="" loading="lazy"></i><b>{esc(t)}</b><span>{esc(o)} ↗</span></a>' for t, o, u, lg in g['items']) + '</div>'
body = pagehead('부동산 세금 도우미', 'Tax Information Assistant', '상담과 신고에 필요한 서류를 발급하고 기준시가를 확인할 수 있는 곳을 모았습니다.') + f'<section class="sec in">{groups}<p class="lgn">각 로고는 해당 기관의 것이며, 바로가기 안내를 위해 표시했습니다.</p></section>'
write('/tax_information_assistant', page('부동산 세금 도우미', body, '/tax_information_assistant', 1, path='/tax_information_assistant'))

# 선유재 소개
# 조직도(참나무, 2026.12.23. 세무사님 선택): 이름·역할을 고치면 aria-label(화면 읽어 주기용)도 함께 고친다
ORG = '<svg class="org" viewBox="0 0 420 290" role="img" aria-label="선유재 조직도. 대표 총괄 임선아. 자료 수집 검토 박남석 세무사. 기획 AI 유튜브 TV 박윤재. 문화 음악 인문 박현유. 문학 미술 유통 임선아." text-anchor="middle"><rect width="420" height="290" fill="#fbf6e8"/><ellipse cx="210" cy="280" rx="190" ry="16" fill="#dcd0ad"/><path d="M182 284C196 236 192 200 176 168L68 128L74 116L178 146L158 74L170 70L204 142L216 142L250 70L262 74L242 146L346 116L352 128L244 168C228 200 224 236 238 284Z" fill="#7a5532"/><g fill="#8fb07a"><circle cx="112" cy="82" r="40"/><circle cx="210" cy="42" r="38"/><circle cx="308" cy="82" r="40"/></g><circle cx="62" cy="136" r="58" fill="#3f6b3a"/><text x="62" y="110" font-size="14" fill="#f6e7b4" font-weight="700">자료 수집</text><text x="62" y="127" font-size="14" fill="#f6e7b4" font-weight="700">검토</text><text x="62" y="151" font-size="21" fill="#fff" font-weight="800">박남석</text><text x="62" y="170" font-size="13" fill="#fff" font-weight="500">세무사 · 메신저</text><circle cx="154" cy="66" r="58" fill="#4c7a43"/><text x="154" y="40" font-size="14" fill="#f6e7b4" font-weight="700">기획 · AI</text><text x="154" y="57" font-size="14" fill="#f6e7b4" font-weight="700">유튜브 TV</text><text x="154" y="81" font-size="21" fill="#fff" font-weight="800">박윤재</text><text x="154" y="100" font-size="13" fill="#fff" font-weight="500">메신저</text><circle cx="266" cy="66" r="58" fill="#4c7a43"/><text x="266" y="40" font-size="14" fill="#f6e7b4" font-weight="700">문화 · 음악</text><text x="266" y="57" font-size="14" fill="#f6e7b4" font-weight="700">인문</text><text x="266" y="81" font-size="21" fill="#fff" font-weight="800">박현유</text><text x="266" y="100" font-size="13" fill="#fff" font-weight="500">메신저</text><circle cx="358" cy="136" r="58" fill="#3f6b3a"/><text x="358" y="110" font-size="14" fill="#f6e7b4" font-weight="700">문학 · 미술</text><text x="358" y="127" font-size="14" fill="#f6e7b4" font-weight="700">유통</text><text x="358" y="151" font-size="21" fill="#fff" font-weight="800">임선아</text><text x="358" y="170" font-size="13" fill="#fff" font-weight="500">메신저</text><rect x="142" y="204" width="136" height="60" rx="12" fill="#4a3018"/><text x="210" y="228" font-size="14" fill="#e2b84f" font-weight="700">대표 · 총괄</text><text x="210" y="254" font-size="22" fill="#fff" font-weight="800">임선아</text></svg>'
body = pagehead('선유재에 오신 것을 환영합니다.', 'ABOUT', '이곳은 선유재 구성원의 가치있는 지식·지혜·경험·정보·의견·insights로 말미암아 세상을 변화시키고 사람들이 성공하도록 돕기 위한 지식 플랫폼입니다. 지식·지혜·경험·정보·의견·insights를 연결하고 융합하는 곳입니다.') + f'''
<section class="sec in prose">
<h2>선유재는 생각하는 것을 업(業)으로 하는 사람들의 모임입니다.</h2>
<p>생각한다는 것은 질문하고 숙고하여 답을 찾아 독행篤行하는 것이라 생각합니다. 독행에서 한자어 독篤은 도탑다는 뜻입니다. 도탑다는 말은 서로 간의 관계에서 사랑이나 인정이 많고 깊으며 진심이 깃들어 있다는 뜻입니다. 따뜻한 감정을 의미합니다. 선유재는 고객의 문제와 두려움이 무엇인지 질문하고 숙고하여 답을 찾아 해결하고, 고객이 성공과 성장, 꿈과 희망을 이룰 수 있는 해법을 따뜻한 감정을 담아 제시합니다.</p>
<h2>SYJ PARTNERSHIP — 선유재는 메신저 사업가로서 선한 영향력을 추구합니다.</h2>
<p>사람과 자연 즉, 세상과 조화를 이루며 살아갑니다. 모든 관계에서 partnership을 추구합니다. 도토리 씨앗 한 알이 거대한 참나무가 되듯이 선유재가 제공하는 지식·지혜·경험·insights 등을 한 알의 씨앗으로 삼아 거대한 지적 풍요로움과 경제적 자유를 성취하여, 가치있고 충분히 만족스러운 삶을 이루시길 기원합니다.</p>
<h2>선유재 조직도</h2>
{ORG}
<p class="quote">선유재는 지식을 소비하는 곳이 아니라 지식을 생산하는 곳입니다.</p>
<div class="btns"><a class="btn" href="{rel('/knowledge_notes', 1)}">선유재 지식노트</a><a class="btn line2" href="{rel('/lectures_and_seminars', 1)}">강의 및 세미나</a><a class="btn gold" href="{rel('/receiving_tax_advice', 1)}">세금 상담</a></div>
</section>'''
write('/seonyujae', page('선유재 소개', body, '/seonyujae', 1, path='/seonyujae'))

# 도서구매
body = pagehead('도서구매', 'Books & Purchase', '「2026 부동산 세금의 생각지도」') + f'''
<section class="sec in book big"><img class="bkc" src="{rel('/img/book_2026.jpg', 1)}" alt="『2026 부동산 세금의 생각지도』 표지" width="458" height="675">
<div class="prose">
<p>이 책에는 부동산 세금에 대한 생각지도 못한 생각지도가 있습니다. 그 생각지도에는 부동산 세금에 대한 실수와 위험을 줄이고 절세라는 목적지에 올바르고 안전하게 도착할 수 있는 이정표가 제시되어 있습니다. 부동산 세금에 대한 생각지도는 부동산에 대한 양도세, 취득세, 상속세, 증여세, 재산세, 종부세에 대한 내용을 담고 있습니다. 그리고 주택, 조합원입주권, 분양권, 업무용 부동산, 토지 등 부동산의 종류별로 구분하여 관련된 세금을 살펴보고 있습니다.</p>
<table class="info"><tr><th>발행일</th><td>2026.02.27.</td></tr><tr><th>쪽수</th><td>616쪽</td></tr><tr><th>크기</th><td>189 × 258 × 41 mm / 1,548 g</td></tr></table>
<div class="btns"><a class="btn gold" href="{esc(W)}?type=order">도서 주문하기</a></div>
<ul class="perk"><li>♠ 선유재 홈페이지에서 구입 시 20% 할인</li><li>☘ 교재 구입 시 저자의 강의 수강료 40,000원 할인</li></ul>
</div></section>
<section class="sec in prose">
<h2>목차</h2><ol class="toc"><li><b>PART 01</b> 부동산 양도와 양도소득세</li><li><b>PART 02</b> 부동산의 취득과 취득세</li><li><b>PART 03</b> 부동산의 무상 이전과 상속세 및 증여세</li><li><b>PART 04</b> 부동산의 보유와 보유세</li></ol>
<h2>작가 소개</h2>
<p>성균관대학교 대학원에서 세무회계 석사학위를 수료하였습니다. 박남석세무회계사무소 대표세무사로서 실무 및 강의뿐만 아니라 재능기부 활동도 하고 있습니다. 열린사이버대학교, 종로고시학원 천호, 종로고시학원 청량리, 광진구청 등에서 부동산 관련 세법을 강의하였으며, 성동세무서 민원실 상담위원 및 나눔세무사로 활동하였습니다. 현재는 강동세무서 민원실 상담위원 및 영세납세자지원단 상담위원, 서울시 마을세무사, 광진노인종합복지관 상담위원으로 재능기부 활동을 하고 있습니다.</p>
<ul><li>(전) 열린사이버대학교 부동산세법 교수</li><li>(전) 성동세무서 민원실 상담위원</li><li>(현) 서울시 마을세무사 상담위원</li><li>(현) 강동세무서 민원실 상담위원, 영세납세자지원단 상담위원</li><li>(현) 광진노인종합복지관 상담위원</li></ul>
<h2>출판사 서평</h2>
<p><b>부동산 세금의 A부터 Z까지, 실무 중심 해설서 — 복잡한 세법을 쉽게 풀어낸 실전 가이드</b></p>
<p>부동산 세금은 부동산 투자와 보유 과정에서 가장 복잡하고 어려운 영역 중 하나다. ‘2026 부동산 세금의 생각지도’는 이러한 복잡한 세금 체계를 한눈에 이해할 수 있도록 체계적으로 정리한 실무 중심의 안내서다. 양도소득세, 취득세, 상속세와 증여세, 종합부동산세 등 부동산과 관련된 주요 세목을 하나의 흐름 속에서 설명하며, 독자가 실제 상황에서 맞닥뜨릴 수 있는 세금 문제를 정확하게 이해하고 대응할 수 있도록 돕는다.</p>
<p>이 책의 가장 큰 특징은 부동산의 ‘종류’와 ‘상황’에 따라 달라지는 세금 구조를 입체적으로 정리했다는 점이다. 주택, 조합원입주권, 분양권, 업무용 부동산, 토지 등 다양한 부동산 유형을 기준으로 세금 규정을 살펴보며, 재개발·재건축과 같은 정비사업, 다주택자 중과세, 가족 간 거래 등 실제로 자주 발생하는 사례를 중심으로 설명한다.</p>
</section>'''
write('/buy_a_book', page('도서구매', body, '/buy_a_book', 1, path='/buy_a_book'))

# 세금 상담 접수
cards = ''.join(f'<a class="ccard" href="{esc(W)}{("?type=" + c["type"]) if c["type"] else ""}"><b>{esc(c["title"])}</b><span>{esc(c["text"])}</span><em>상담 예약 →</em></a>' for c in S['consult_cards'])
body = pagehead('세금 상담 접수', 'Book a Tax Consultation', '지식·지혜·경험·정보·의견·전략 및 insights를 담아 부동산 세금에 대한 상담, 코칭, 컨설팅을 제공합니다.') + f'''
<section class="sec in">
<div class="two"><a class="big gold" href="{esc(W)}"><small>방문 상담</small><b>세금 상담 예약</b><span>상담 종류와 희망일을 고르고 정보를 입력하시면 접수됩니다.</span></a>
<a class="big dark" href="{esc(W)}?type=filing"><small>신고 대행</small><b>세금 신고 의뢰</b><span>양도·증여·상속·종합소득·부가가치세 신고를 맡기실 수 있습니다.</span></a></div>
<h2 class="gh">접수부터 상담 · 신고까지</h2>
<ol class="flow">
 <li><b>온라인 접수</b><span>상담 종류와 희망일을 고르고 내용을 적어 주시면 바로 접수됩니다. 휴무일에도 접수할 수 있습니다.</span></li>
 <li><b>일정 확정 안내</b><span>사무실에서 희망일을 확인해 상담 일시를 확정하고 연락드립니다.</span></li>
 <li><b>자료 검토</b><span>상담 전에 접수 내용과 등기부 등 필요한 자료를 미리 살펴봅니다.</span></li>
 <li><b>방문 상담</b><span>확정된 일시에 사무실에서 상담합니다. 준비서류는 접수 화면에서 볼 수 있습니다.</span></li>
 <li><b>신고 의뢰</b><span>상담 뒤 신고를 맡기시면 상담 내용과 자료를 그대로 이어받아 신고를 준비합니다.</span></li>
</ol>
<a class="look" href="{esc(W)}"><b>접수 조회</b><span>접수 화면 위쪽 「접수 조회」에서 성함과 휴대전화 번호로 상담·신고 의뢰·강의·도서 접수 내용을 확인하실 수 있습니다.</span><em>접수 조회하기 →</em></a>
<h2 class="gh">상담 분야</h2><div class="ccards">{cards}</div>
<h2 class="gh">오시는 길</h2><p class="addr">{esc(S['office_address'])}</p><p>전화 <a href="tel:{esc(S['phone'])}">{esc(S['phone'])}</a> ({esc(S['hours'])})</p>
</section>'''
write('/receiving_tax_advice', page('세금 상담 접수', body, '/receiving_tax_advice', 1, path='/receiving_tax_advice'))

# 옛 글 안내(2026.12.22.). 글 머리말 notice: law(법률)·decree(시행령)·video(영상)·both(둘 다). 문구는 여기서만 고친다
LAW_MORE = '2026.12.2. 국회를 통과하면서 달라진 내용이 있을 수 있으니 함께 확인해 주세요.'
LAW_LINK, DEC_LINK = ('/article/F3XJTUS1', '국회 통과 내용 보기 →'), ('/article/556CS3F3', '확정된 시행령 보기 →')
NOTICE = {
    'law': ('국회 통과 전 개편안을 설명한 글입니다.', LAW_MORE, [LAW_LINK]),
    'decree': ('확정되기 전 개정안을 설명한 글입니다.', '이 내용은 시행령으로 확정되어 2026.10.1.부터 시행되고 있습니다.', [DEC_LINK]),
    'video': ('법률 개정 부분은 국회 통과 전 개편안 기준입니다.', LAW_MORE, [LAW_LINK]),
    'both': ('확정되기 전 개편안을 설명한 글입니다.', '시행령은 2026.10.1.부터 시행되고 있고, 법률은 2026.12.2. 국회를 통과했습니다. 달라진 내용이 있을 수 있으니 함께 확인해 주세요.', [LAW_LINK, DEC_LINK]),
}


def notice(p, d):
    if not p.get('notice'): return ''
    t, m, links = NOTICE[p['notice']]
    return f'<div class="oldnote"><b>{t}</b>{m} ' + ' '.join(f'<a href="{rel(u, d)}">{x}</a>' for u, x in links) + '</div>'


# 글 한 편
for i, p in enumerate(posts):
    d = 2
    same = by_board.get(p['board'], [])
    k = same.index(p)
    prv = same[k + 1] if k + 1 < len(same) else None
    nxt = same[k - 1] if k > 0 else None
    bp = board_path(p['board'])
    nav = '<div class="pn">' + (f'<a href="{rel("/article/" + prv["slug"], d)}"><small>이전 글</small>{esc(prv["title"])}</a>' if prv else '<span></span>') + \
          (f'<a class="r" href="{rel("/article/" + nxt["slug"], d)}"><small>다음 글</small>{esc(nxt["title"])}</a>' if nxt else '<span></span>') + '</div>'
    body = f'''<article class="post in">
<p class="crumb"><a href="{rel(bp, d)}">{esc(p['board'])}</a>{(' · ' + esc(p['category'])) if p['category'] else ''}</p>
<h1>{esc(p['title'])}</h1><p class="meta"><time>{esc(p['date'].replace('-', '.'))}</time></p>
{notice(p, d)}<div class="body">{fix_body(p['body'], d)}</div>{nav}
<p class="back"><a href="{rel(bp, d)}">← {esc(p['board'])} 목록</a></p></article>{cta_band(d)}'''
    write('/article/' + p['slug'], page(p['title'], body, bp.split('#')[0], d, p['summary'], '/article/' + p['slug']))

# 새 글 목록(관리자 화면 「회원에게 알리기」가 읽는다)
json.dump([{'title': p['title'], 'date': p['date'], 'board': p['board'], 'path': '/article/' + p['slug']} for p in sorted(posts, key=lambda p: p['date'], reverse=True)[:30]], open(os.path.join(OUT, 'news.json'), 'w', encoding='utf-8'), ensure_ascii=False)

# 개인정보처리방침
write('/privacy', page('개인정보처리방침', pagehead('개인정보처리방침', 'Privacy', '') + '<section class="sec in"><div class="pv">' + re.sub(r'(?m)^(\d\. .+)$', r'<b>\1</b>', esc(open(os.path.join(C, 'privacy.txt'), encoding='utf-8').read())) + '</div></section>', '', 1, '', '/privacy'))

# 404, 검색엔진용
open(os.path.join(OUT, '404.html'), 'w', encoding='utf-8').write(page('페이지를 찾을 수 없습니다', '<section class="phead"><div class="in"><h1>페이지를 찾을 수 없습니다</h1><p>주소가 바뀌었거나 지워진 글입니다. <a href="/">첫 화면으로</a></p></div></section>', '', 0))
urls = ['/'] + [b['path'] for n, b in S['boards'].items() if by_board.get(n) and '#' not in b['path']] + (['/archive'] if ARC else []) + ['/tax_calculator', '/tax_information_assistant', '/seonyujae', '/buy_a_book', '/receiving_tax_advice'] + ['/article/' + p['slug'] for p in posts]
open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{S["base_url"]}{u}</loc></url>' for u in urls) + '</urlset>')
open(os.path.join(OUT, 'robots.txt'), 'w', encoding='utf-8').write(f'User-agent: *\nAllow: /\nSitemap: {S["base_url"]}/sitemap.xml\n')
open(os.path.join(OUT, 'CNAME'), 'w').write('syjpns.com\n')
open(os.path.join(OUT, '.nojekyll'), 'w').write('')

# 숨긴 글 모음(2026.12.23.): 내 컴퓨터에서만 만든다. 홈페이지에는 올리지 않는다
if not os.environ.get('GITHUB_ACTIONS'):
    hidden.sort(key=lambda p: p['date'], reverse=True)
    hs = {p['slug'] for p in hidden}
    def hb(b):
        b = re.sub(r'src="/', 'src="static/', b)
        return re.sub(r'href="/([^"]*)"', lambda m: f'href="#{m.group(1)[8:]}"' if m.group(1)[8:].strip('/') in hs else f'href="https://syjpns.github.io/{m.group(1)}" target="_blank"', b)
    kinds = list(dict.fromkeys(p['category'] or p['board'] for p in hidden))
    toc = ''.join(f'<h2>{esc(k)}</h2><ul>' + ''.join(f'<li><time>{esc(p["date"].replace("-", "."))}</time><a href="#{esc(p["slug"])}">{esc(p["title"])}</a></li>' for p in hidden if (p['category'] or p['board']) == k) + '</ul>' for k in kinds)
    arts = ''.join(f'<article id="{esc(p["slug"])}"><h2>{esc(p["title"])}</h2><p class="m">{esc(p["date"].replace("-", "."))} · {esc(p["category"] or p["board"])} · 파일 content\\posts\\{esc(p["slug"])}.md · <a href="#top">목록으로 ↑</a></p>{hb(p["body"])}</article>' for p in hidden)
    open(os.path.join(HERE, '숨긴글_모음.html'), 'w', encoding='utf-8').write(f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>숨긴 글 모음</title>
<style>body{{font:16px/1.75 "Noto Sans KR","Malgun Gothic",sans-serif;color:#141d38;max-width:900px;margin:0 auto;padding:32px 20px;overflow-wrap:anywhere}}h1{{margin:0}}h2{{font-size:20px;margin:28px 0 8px}}ul{{margin:0;padding-left:20px}}#toc ul{{list-style:none;padding:0}}#toc li{{display:flex;gap:14px;padding:5px 0;border-bottom:1px solid #e6e8ee}}time,.m{{color:#667085;font-size:14px;white-space:nowrap}}.m{{white-space:normal}}a{{color:#1d4f91}}article{{border-top:3px solid #c8a14a;margin-top:48px}}img{{max-width:100%;height:auto}}table{{border-collapse:collapse;max-width:100%}}td,th{{border:1px solid #ccc;padding:4px 8px}}</style></head>
<body id="top"><h1>숨긴 글 모음</h1><p>홈페이지에서 숨긴 글 {len(hidden)}편입니다. 제목을 누르면 내용으로 갑니다. 낱말로 찾으려면 Ctrl+F를 누르세요.</p><div id="toc">{toc}</div>{arts}</body></html>''')

# 점검
left = 0; jungle = 0
for root, _, fs in os.walk(OUT):
    for f in fs:
        if f.endswith('.html'):
            t = open(os.path.join(root, f), encoding='utf-8').read()
            left += t.count('bookingg.link'); jungle += t.count('cloudfront.net')
print(f'만듦: 글 {len(posts)}편, 페이지 {len(urls)}개 → public\\')
print(f'점검: 정글부킹 주소 {left}곳, 잔다 그림 서버(cloudfront) {jungle}곳')

# 화면 한눈에(홈페이지 첫 화면 · 고객 접수 화면. 관리자 화면 칸은 .adm — 세무사님 브라우저에서만 보인다)
def scr(img, who, wcls, title, text, href, label, url, adm=False):
    return (f'<div class="scr{" adm" if adm else ""}"{" hidden" if adm else ""}><div class="sbar"><i></i><i></i><i></i><span>{esc(url)}</span></div>'
            f'<a href="{esc(href)}"{ext(href)}><img loading="lazy" src="{rel("/img/" + img, 1)}" alt="{esc(title)}"></a>'
            f'<div class="scap"><span class="who {wcls}">{esc(who)}</span><h3>{esc(title)}</h3><p>{text}</p>'
            f'<a href="{esc(href)}"{ext(href)}>{esc(label)}</a></div></div>')
body = pagehead('홈페이지 · 접수 화면 한눈에', 'Screens at a Glance', '고객은 홈페이지 첫 화면의 접수 단추로 접수 화면에 들어와 접수하고, 접수 내용은 사무실로 바로 전달됩니다.') + f'''
<section class="sec in"><div class="scrs">
{scr('screens_home.jpg', '누구나', 'g', '① 홈페이지 첫 화면', '「부자의 생각지도」와 박남석세무사·유튜브 TV·도서출판 선유재 세 칸, 그 아래 「접수부터 상담 · 신고까지」(상담·신고·강의·도서 단추와 5단계 흐름).', rel('/', 1), '첫 화면 보기 →', 'syjpns.com')}
<div class="sarw"><b>→</b>상담 예약 · 신고 의뢰 단추</div>
{scr('screens_cust.jpg', '고객', '', '② 고객 접수 화면', '세무상담예약·세무신고의뢰·강의&amp;세미나·도서주문. 종류 → 희망일 → 정보 입력 → 접수 완료, 「접수 조회」로 확인합니다.', W, '접수 화면 열기 ↗', '세금 상담 신고의뢰 접수')}
<div class="sarw adm" hidden><b>→</b>구글 시트 저장 · 사무실 알림</div>
{scr('screens_admin.jpg', '세무사님 전용', 'a', '③ 관리자 화면', '확정 대기·다가오는 상담, 접수 목록 상태 바꾸기, 판매 현황. 사무소 구글 계정으로만 열리며, 그림은 예시 자료입니다.', S['office'], '관리자 화면 열기 ↗', '상담·신고 관리', True)}
</div>
<p class="small adm" hidden>관리자 화면은 사무소 구글 계정으로 로그인한 경우에만 열립니다. 다른 분이 누르면 열리지 않습니다.</p></section>'''
write('/screens', page('화면 한눈에', body, '/screens', 1, path='/screens'))
