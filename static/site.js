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

// 선유재 SPACE 단추(2026.12.21.): 고객에게는 숨기고, 세무사님 브라우저에서만 보인다.
// 그 브라우저에서 한 번 주소 끝에 ?syj=on 을 붙여 열면 켜지고(이 브라우저에 기억), ?syj=off 로 끈다.
(function () {
  var a = document.getElementById('spc'), k = 'syjSpace';
  try {
    var m = location.search.match(/[?&]syj=(on|off)\b/);
    if (m) { if (m[1] === 'on') localStorage.setItem(k, '1'); else localStorage.removeItem(k); history.replaceState(null, '', location.pathname + location.hash); }
    if (a && a.getAttribute('href') && localStorage.getItem(k) === '1') a.hidden = false;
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
