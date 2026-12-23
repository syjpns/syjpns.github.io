// 첫 화면 유튜브: 소리 없이 자동 재생·반복. 영상을 볼 수 없으면(삭제·비공개·퍼가기 막힘) 「선유재 유튜브」 카드가 대신 보인다.
(function () {
  var box = document.getElementById('ytf');
  if (!box || !box.dataset.id) return;
  var id = box.dataset.id;
  window.onYouTubeIframeAPIReady = function () {
    new YT.Player('ytp', {
      videoId: id, width: '100%', height: '100%',
      playerVars: { autoplay: 1, mute: 1, loop: 1, playlist: id, playsinline: 1, rel: 0, origin: location.origin },
      events: {
        onReady: function (e) { e.target.mute(); e.target.playVideo(); },
        onError: function () { box.classList.add('bad'); }
      }
    });
  };
  var s = document.createElement('script'); s.src = 'https://www.youtube.com/iframe_api';
  s.onerror = function () { box.classList.add('bad'); };
  document.head.appendChild(s);
})();

// 선유재 SPACE·사무소 업무판 단추(2026.12.21., 업무판 12.22.): 고객에게는 숨기고, 세무사님 브라우저에서만 보인다.
// 그 브라우저에서 한 번 주소 끝에 ?syj=on 을 붙여 열면 켜지고(이 브라우저에 기억), ?syj=off 로 끈다.
(function () {
  var k = 'syjSpace';
  try {
    var m = location.search.match(/[?&]syj=(on|off)\b/);
    if (m) { if (m[1] === 'on') localStorage.setItem(k, '1'); else localStorage.removeItem(k); history.replaceState(null, '', location.pathname + location.hash); }
    if (localStorage.getItem(k) === '1') {
      document.querySelectorAll('.spc').forEach(function (a) { if (a.getAttribute('href')) a.hidden = false; });
      document.querySelectorAll('.adm').forEach(function (a) { a.hidden = false; });   // 세무사님 브라우저에서만 보이는 칸
    }
  } catch (e) {}
})();

// 메뉴 열기·닫기
(function () {
  var hd = document.getElementById('hd'), bg = document.getElementById('burger');
  if (bg) bg.addEventListener('click', function () {
    var o = hd.classList.toggle('open'); bg.setAttribute('aria-expanded', o); bg.textContent = o ? '✕' : '☰';
  });
  document.querySelectorAll('.dd > button').forEach(function (b) {
    b.addEventListener('click', function (e) {
      var li = b.parentNode, o = li.classList.toggle('open'); b.setAttribute('aria-expanded', o);
      document.querySelectorAll('.dd.open').forEach(function (x) { if (x !== li) x.classList.remove('open'); });
      e.stopPropagation();
    });
  });
  document.addEventListener('click', function () { document.querySelectorAll('.dd.open').forEach(function (x) { x.classList.remove('open'); }); });

  // 목록 거르기(분류 단추 + 찾기)
  var cards = document.querySelectorAll('.cards .card'), q = document.querySelector('.q'), none = document.querySelector('.none');
  if (!document.querySelector('.chips') && !q) return;
  var cat = '';
  function apply() {
    var t = (q && q.value || '').trim().toLowerCase(), n = 0;
    cards.forEach(function (c) {
      var ok = (!cat || c.dataset.cat === cat) && (!t || c.dataset.q.indexOf(t) > -1);
      c.hidden = !ok; if (ok) n++;
    });
    if (none) none.hidden = n > 0;
  }
  document.querySelectorAll('.chip').forEach(function (ch) {
    ch.addEventListener('click', function () {
      document.querySelectorAll('.chip').forEach(function (x) { x.classList.remove('on'); });
      ch.classList.add('on'); cat = ch.dataset.cat; apply();
    });
  });
  if (q) q.addEventListener('input', apply);
})();

// 첫 화면 「부자의 생각지도」 공장: 배운다 → 생각한다 → 실행한다 → 나눈다(2026.12.22.)
(function () {
const R=document.getElementById('fx');if(!R)return;const q=s=>R.querySelector(s);
const book=`<path d="M-34-46c14-6 26-4 34 3v44c-8-7-20-9-34-3zM34-46c-14-6-26-4-34 3v44c8-7 20-9 34-3z" fill="var(--ob)"/><path d="M0-43V1M-26-34l18 3M-26-22l18 3M26-34l-18 3M26-22l-18 3" stroke="var(--ob2)" stroke-width="3" fill="none"/>`;
const map=`<path d="M-36-50l24 8 24-8 24 8v46l-24-8-24 8-24-8z" fill="var(--ob)"/><path d="M-12-42V4M12-50V-4" stroke="var(--gr)" stroke-width="2"/><path d="M-28-12c10-22 20 8 30-10s10-14 20-14" fill="none" stroke="var(--ob2)" stroke-width="4" stroke-dasharray="6 5"/><circle cx="24" cy="-34" r="6" fill="var(--ac)"/>`;
const done=`<path d="M-26-58h46a6 6 0 0 1 6 6V0h-46a6 6 0 0 1-6-6z" fill="var(--ob2)"/><path d="M-20-12h46V0h-46a6 6 0 0 1 0-12z" fill="var(--ob)"/><path d="M2-50l4 9 10 1-7 7 2 10-9-5-9 5 2-10-7-7 10-1z" fill="var(--ac)"/>`;
const play=`<rect x="-40" y="-56" width="80" height="50" rx="9" fill="var(--ob)"/><path d="M-9-44l22 13-22 13z" fill="#e0402f"/><path d="M-20 0h40" stroke="var(--ob)" stroke-width="6" stroke-linecap="round"/>`;
const wide=matchMedia("(min-width:761px)"),calm=matchMedia("(prefers-reduced-motion:reduce)").matches;
let X,gs,ws,tk,step=0,rest=true,mv=0;
const draw=()=>{const W=wide.matches?1280:800,s=wide.matches?1.6:1.4,k=W/1280;X=[0,1,2,3].map(i=>W*(i+.5)/4);
 const wh=wide.matches?12:7;
 /* 물결 지붕: 단계마다 지붕 하나, 공이 온 단계의 창문에 불이 켜진다 */
 const c=a=>"c"+a.map((v,i)=>i%2?v:v*k).join(" "),roof=(c([90,0,150,-56,230,-56])+c([50,0,90,22,90,56])).repeat(4);
 const ww=wide.matches?44:30,win=X.map((x,i)=>[0,1,2,3].map(j=>`<rect class="w" data-s="${i}" x="${x-(4*ww+24)/2+j*(ww+8)}" y="88" width="${ww}" height="9" rx="4.5"/>`).join("")).join("");
 q(".fx-big").innerHTML=`<svg viewBox="0 10 ${W} 274" aria-hidden="true"><path d="M0 220V74${roof}V220z" fill="var(--gr)"/><path d="M0 220V88${roof}V220z" fill="var(--far)"/><path d="M0 88${roof}" fill="none" stroke="var(--ob2)" stroke-width="3" opacity=".6"/>${win}<rect y="220" width="${W}" height="34" rx="17" fill="var(--gr)"/><path class="belt" d="M18 237H${W-18}" stroke="var(--b)" stroke-width="4"/>${[...Array(wh)].map((_,i)=>`<circle cx="${40+(W-80)*i/(wh-1)}" cy="270" r="12" fill="var(--gr)"/>`).join("")}${[book,map,done,play].map((o,i)=>`<g transform="translate(${X[i]} 214)"><g class="g"><g transform="scale(${s})">${o}</g></g></g>`).join("")}<circle class="tk" cx="${X[step]}" cy="237" r="13" fill="var(--ac)" stroke="var(--b)" stroke-width="4"/></svg>`;
 gs=[...R.querySelectorAll(".g")];ws=[...R.querySelectorAll(".w")];tk=q(".tk")};
const st=[...q(".fx-st").children];
const move=to=>{const id=++mv,from=to===X[0]?to:+tk.getAttribute("cx");if(calm||from===to)return tk.setAttribute("cx",to);const t0=performance.now();
 const f=t=>{if(id!==mv)return;const k=Math.min(1,(t-t0)/800),e=k<.5?2*k*k:1-((2-2*k)**2)/2;tk.setAttribute("cx",from+(to-from)*e);if(k<1)requestAnimationFrame(f)};requestAnimationFrame(f)};
/* 쉬는 동안(rest)에는 네 그림이 모두 또렷하게 멈춰 있다 */
const show=()=>{[st,gs].forEach((a,k)=>a.forEach((e,i)=>{e.classList.toggle("on",calm||rest||i<=step);e.classList.toggle("now",calm||(rest?!k:i===step))}));ws.forEach(e=>e.classList.toggle("on",calm||!rest&&+e.dataset.s===step));move(X[step])};
draw();show();wide.addEventListener("change",()=>{mv++;draw();show()});
/* 첫 화면을 여는 순간부터 3초마다 한 단계씩 배운다 → 생각한다 → 실행한다 → 나눈다를 되풀이한다(2026.12.23. 세무사님 지시로 「50초부터만」을 바꿈).
   영상이 재생 중이면 영상 시간에 맞추고(57~60초 해가 높을 때 「나눈다」), 영상이 멈췄거나 자동재생이 막히면 스스로 돈다. 움직임 줄이기 설정(calm)이면 멈춰 있다 */
const v=document.querySelector('.hero video[src*="today_seed"]'),t0=performance.now();let cur=-1,hov=false;
const sync=()=>{const t=v&&!v.paused?v.currentTime:(performance.now()-t0)/1000,n=calm?-1:Math.floor(t/3)%4;R.classList.toggle("still",hov||n<0);if(hov||n===cur)return;cur=n;rest=n<0;step=Math.max(0,n);show()};
if(calm)R.classList.add("still");else{sync();setInterval(sync,250)}
/* 단계를 가리키면 그 단계를 보여 주고, 떠나면 영상에 맞춘 자리로 돌아간다(누르면 그 화면으로 간다 — 주소는 build.py FX) */
st.forEach((a,i)=>{["mouseenter","focus"].forEach(e=>a.addEventListener(e,()=>{hov=true;rest=false;step=i;show();R.classList.add("still")}));["mouseleave","blur"].forEach(e=>a.addEventListener(e,()=>{hov=false;cur=-2;sync()}))});
})();

// 유튜브 TV 칸: 누르면 새 창 대신 그 자리에서 재생한다(누르기 전에는 유튜브를 부르지 않는다, 2026.12.22.)
(function () {
  var box = document.querySelector('.tv');
  if (!box) return;
  box.addEventListener('click', function (e) {
    var a = e.target.closest('a[data-yt]');
    if (!a || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    var p = box.querySelector('.tv-p');
    if (!p) { p = document.createElement('div'); p.className = 'tv-p'; box.insertBefore(p, box.firstChild); }
    var f = document.createElement('iframe');
    f.src = 'https://www.youtube-nocookie.com/embed/' + a.dataset.yt + '?autoplay=1&playsinline=1&rel=0';
    f.title = a.querySelector('.tv-t').textContent; f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
    f.allowFullscreen = true; f.referrerPolicy = 'strict-origin-when-cross-origin';
    p.replaceChildren(f);
    box.querySelectorAll('a[data-yt]').forEach(function (x) { x.className = 'tv-s'; x.hidden = x === a; });
  });
})();

// 첫 화면 해돋이(2026.12.23. 세무사님 지시): 영상 끝(50~59초)에서 참나무 뒤로 해가 뜨는 만큼 바탕도 밝아지고, 61~63초에 영상과 함께 어두워진다.
// 시간은 today_seed.mp4 기준 — 영상을 바꾸면 숫자도 고친다(다른 영상이면 밝아지지 않는다).
(function () {
  var v = document.querySelector('.hero video[src*="today_seed"]'), d = document.querySelector('.hero .day'), s = document.querySelector('.hero .stars');
  if (!v || !d || !s) return;
  v.addEventListener('timeupdate', function () {
    var t = v.currentTime, x = Math.max(0, Math.min(1, (t - 50) / 9, (63 - t) / 2)), o = x * x * (3 - 2 * x);
    d.style.opacity = o; s.style.opacity = 1 - o;
  });
})();
