"""Müzik, ses efektleri ve altın tozu.

Hazır ses dosyası yoktur; bütün sesler tarayıcıda Web Audio API ile üretilir.

MÜZİK STREAMLIT TIKLAMALARINDA NEDEN KESİLMİYOR?
Streamlit her tıklamada Python dosyasını baştan çalıştırır. Müzik Python'dan ya da st.audio ile
başlatılsaydı her tıklamada başa sarardı. Burada ise:
  1. Ses motoru tarayıcının `window` nesnesinde TEK bir kez kurulur (window.__kasabaSes).
     Bileşen yeniden çizilse, hatta sayfadan kaldırılıp geri konsa bile motor yaşamaya devam eder.
  2. Python motora yalnızca mekânın kimliğini söyler: {"sahne": "zar"}.
  3. Motor, gelen kimlik şu an çalanla aynıysa hiçbir şey yapmaz. Farklıysa eski müziği
     kısarken yenisini açar (yumuşak geçiş).
  4. Aç/kapat düğmesi ve ses ayarı tamamen tarayıcıdadır; Python'a hiç haber vermez.
Tarayıcılar kullanıcı dokunmadan ses çalınmasına izin vermediği için motor ilk tıklamayı bekler.
"""
import streamlit as st

_CSS = """
.ses { position:fixed; right:12px; bottom:12px; z-index:999; display:flex; align-items:center; gap:8px; background:#1E2C23; border:1px solid #516757; border-radius:5px; padding:4px 10px 4px 4px; box-shadow:0 2px 8px rgba(10,18,12,.4); }
button { width:34px; height:34px; border:0; border-radius:4px; background:none; color:#F3EEDF; cursor:pointer; display:grid; place-items:center; padding:0; }
button:hover { background:#33483A; }
button:focus-visible, input:focus-visible { outline:3px solid #7FB0C4; outline-offset:1px; }
input { width:84px; accent-color:#CF9A3A; cursor:pointer; margin:0; }
.kapali input { opacity:.45; }
.dalga { display:block; } .carpi, .kapali .dalga { display:none; } .kapali .carpi { display:block; }
@media (max-width:640px) { input { width:64px; } }
"""

_HTML = """<div class="ses" role="group" aria-label="Müzik ve ses"><button type="button" aria-label="Sesi kapat" title="Sesi aç ya da kapat">
<svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3 8h3l4-3.500v11L6 12H3Z" fill="currentColor"/><path class="dalga" d="M13 7.500q2 2.500 0 5M15.500 5.500q3.600 4.500 0 9"/><path class="carpi" d="M13.500 8l4 4m0-4l-4 4"/></svg>
</button><input type="range" min="0" max="100" step="1" aria-label="Ses seviyesi" title="Ses seviyesi"></div>"""

# Motorun kendisi. `kur(ctx)` bir ses bağlamına çalgıları ve parçaları kurar; testlerde
# aynı fonksiyon OfflineAudioContext ile çağrılıp ses düzeyi ölçülür.
_MOTOR = r"""
const HZ = (m) => 440 * 2 ** ((m - 69) / 12);

function kur(ctx) {
  const sr = ctx.sampleRate, tampon = {};
  const dugum = (tur, ayar = {}, hedef) => { const d = ctx['create' + tur](); for (const k in ayar) (d[k] instanceof AudioParam) ? d[k].value = ayar[k] : d[k] = ayar[k]; if (hedef) d.connect(hedef); return d; };
  const sinir = dugum('DynamicsCompressor', { threshold: -10, ratio: 6, attack: .01, release: .3 }, ctx.destination);
  const ana = dugum('Gain', { gain: 0 }, sinir), muzik = dugum('Gain', { gain: 1 }, ana), efekt = dugum('Gain', { gain: .9 }, ana);
  const gurultu = ctx.createBuffer(1, sr * 4, sr);
  { const v = gurultu.getChannelData(0); let b = 0; for (let i = 0; i < v.length; i++) { b = .985 * b + .15 * (Math.random() * 2 - 1); v[i] = b; } }
  const yanki = dugum('Convolver');
  { const n = sr * 2.4 | 0, b = ctx.createBuffer(2, n, sr); for (let k = 0; k < 2; k++) { const v = b.getChannelData(k); for (let i = 0; i < n; i++) v[i] = (Math.random() * 2 - 1) * (1 - i / n) ** 3.2; } yanki.buffer = b; }
  yanki.connect(dugum('Gain', { gain: .22 }, muzik));

  // --- Çalgılar: her nota bir kez hesaplanıp saklanır ---
  function telli(m) {                                   // Karplus-Strong: çekilen tel
    const N = Math.round(sr / HZ(m)), n = sr * 2.4 | 0, b = ctx.createBuffer(1, n, sr), v = b.getChannelData(0);
    let o = 0; for (let i = 0; i < N; i++) { o = .55 * o + .45 * (Math.random() * 2 - 1); v[i] = o; }
    for (let i = N; i < n; i++) v[i] = .4975 * (v[i - N] + v[Math.max(0, i - N - 1)]);
    for (let i = 0; i < 90; i++) v[i] *= i / 90;
    return b;
  }
  const TINI = {                                        // [oran, güç, sönme süresi]
    piyano: [[1, 1, 1.5], [2, .42, 1], [3, .2, .7], [4, .1, .45], [5.02, .05, .3]],
    kutu: [[1, .9, 1.1], [3, .22, .5], [6.1, .1, .18]],
    marimba: [[1, 1, .34], [3.93, .28, .09], [9.2, .07, .03]],
    can: [[.5, .35, 3.6], [1, .8, 2.8], [1.19, .3, 2.2], [1.56, .18, 1.6], [2, .3, 1.5], [2.74, .12, .8]],
  };
  function tinili(tur, m) {
    const p = TINI[tur], n = sr * Math.min(6, p[0][2] * 3.2) | 0, b = ctx.createBuffer(1, n, sr), v = b.getChannelData(0), son = sr * .05;
    for (const [o, g, s] of p) { const w = 2 * Math.PI * HZ(m) * o / sr; if (HZ(m) * o > sr * .45) continue; for (let i = 0; i < n; i++) v[i] += g * Math.sin(w * i) * Math.exp(-i / sr / s * 2); }
    const giris = sr * (tur === 'piyano' ? .006 : .003); for (let i = 0; i < giris; i++) v[i] *= i / giris;
    for (let i = 0; i < son; i++) v[n - 1 - i] *= i / son;
    return b;
  }
  const nota = (tur, m) => tampon[tur + m] ??= tur === 'gitar' ? telli(m) : tinili(tur, m);
  function vur(yer, tur, m, t, guc, pan = 0) {
    const k = dugum('BufferSource', { buffer: nota(tur, m) }), g = dugum('Gain', { gain: guc }), p = dugum('StereoPanner', { pan });
    k.connect(g).connect(p); p.connect(yer.kuru); p.connect(yer.islak); k.start(t);
  }
  function pad(yer, akor, t, sure, guc, kesim = 700) {  // yavaş açılan yumuşak zemin
    const g = dugum('Gain', { gain: 0 }), f = dugum('BiquadFilter', { type: 'lowpass', frequency: kesim, Q: .3 }); f.connect(g); g.connect(yer.kuru); g.connect(yer.islak);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(guc, t + sure * .4); g.gain.setValueAtTime(guc, t + sure * .7); g.gain.linearRampToValueAtTime(0, t + sure * 1.25);
    for (const m of akor) for (const d of [-5, 5]) { const o = dugum('Oscillator', { type: 'triangle', frequency: HZ(m), detune: d }, f); o.start(t); o.stop(t + sure * 1.3); }
  }
  function firca(yer, t, guc, frekans, sure) {          // hışırtı: fırça, çıtırtı
    const k = dugum('BufferSource', { buffer: gurultu }), f = dugum('BiquadFilter', { type: 'bandpass', frequency: frekans, Q: .8 }), g = dugum('Gain');
    k.connect(f).connect(g).connect(yer.kuru); g.gain.setValueAtTime(guc, t); g.gain.exponentialRampToValueAtTime(.0001, t + sure); k.start(t, Math.random() * 3); k.stop(t + sure);
  }
  function tok(yer, t, guc) {                           // yumuşak davul
    const o = dugum('Oscillator'), g = dugum('Gain'); o.connect(g).connect(yer.kuru);
    o.frequency.setValueAtTime(105, t); o.frequency.exponentialRampToValueAtTime(48, t + .12); g.gain.setValueAtTime(guc, t); g.gain.exponentialRampToValueAtTime(.0001, t + .26); o.start(t); o.stop(t + .3);
  }
  function hava(yer, frekans, guc, hiz) {               // sürekli rüzgâr ya da su
    const k = dugum('BufferSource', { buffer: gurultu, loop: true }), f = dugum('BiquadFilter', { type: 'bandpass', frequency: frekans, Q: .6 }), g = dugum('Gain', { gain: guc });
    const l = dugum('Oscillator', { frequency: hiz }), lg = dugum('Gain', { gain: guc * .55 }); l.connect(lg).connect(g.gain); k.connect(f).connect(g).connect(yer.kuru); k.start(); l.start();
    return () => { k.stop(); l.stop(); };
  }

  // --- Parçalar: guc, ölçülen ses düzeylerini birbirine eşitler. Her parça sekizlik adım numarası i ve zaman t ile çağrılır ---
  const R = (i, k = 0) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); };  // adıma bağlı "rastgele"
  const sec = (a, i, k) => a[Math.floor(R(i, k) * a.length)];
  const PARCALAR = {
    genel: { bpm: 70, guc: 1.48, cal(y, i, t, s) {
      const A = [[50, 57, 62, 66], [47, 54, 59, 62], [43, 50, 59, 62], [45, 52, 57, 61]], a = A[(i >> 3) % 4], k = i % 8;
      if (k === 0) pad(y, a.map((m) => m + 12), t, s * 8, .022);
      vur(y, 'gitar', [a[0], a[2], a[1] + 12, a[3], a[2], a[1] + 12, a[3], a[2]][k], t, k ? .2 : .3, -.15);
      if ((i >> 5) % 2 && k % 2 === 0 && R(i) < .55) vur(y, 'piyano', sec([74, 76, 78, 81, 83], i, 1), t, .055, .25);
    } },
    zar: { bpm: 76, guc: 1.13, cal(y, i, t, s) {                   // kafe: lo-fi
      const A = [[38, 60, 64, 65, 69], [43, 59, 64, 65, 69], [36, 59, 62, 64, 67], [45, 60, 62, 64, 67]], a = A[(i >> 3) % 4], k = i % 8, g = k % 2 ? s * .16 : 0;
      if (k === 0 || k === 3) a.slice(1).forEach((m, j) => vur(y, 'gitar', m, t + g + j * .018, k ? .12 : .17, .1));
      if (k === 0 || k === 5) vur(y, 'piyano', a[0] + (k ? 7 : 0), t + g, .2);
      if (k % 4 === 0) tok(y, t, .2); if (k % 4 === 2) firca(y, t, .1, 2400, .16); if (k % 2) firca(y, t + g, .035, 6000, .05);
      if (R(i, 4) < .3) vur(y, 'piyano', sec([72, 74, 76, 79, 81], i, 5), t + g, .06, -.3);
    } },
    para: { bpm: 66, guc: 1.8, hava: [900, .1, .13], cal(y, i, t, s) {  // şelale: müzik kutusu
      const A = [[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]], a = A[(i >> 3) % 4], k = i % 8;
      vur(y, 'kutu', [a[0], a[1], a[2], a[1] + 12, a[2], a[1], a[0] + 12, a[2]][k] + 12, t, k ? .07 : .11, k % 2 ? .25 : -.25);
      if (k % 4 === 0 && R(i) < .7) vur(y, 'kutu', sec([84, 86, 88, 91], i, 2), t, .05);
    } },
    nokta: { bpm: 58, guc: 0.68, hava: [420, .3, .07], cal(y, i, t, s) { // kumsal: rüzgâr ve gitar
      const A = [[43, 55, 59, 62], [40, 52, 59, 64], [48, 55, 60, 64], [50, 57, 62, 66]], a = A[(i >> 3) % 4], k = i % 8;
      if ([0, 2, 3, 5, 6].includes(k)) vur(y, 'gitar', a[[0, 0, 2, 3, 0, 1, 2][k]], t, k ? .2 : .28, -.1);
      if (k === 4 && R(i) < .6) vur(y, 'gitar', sec([67, 69, 71, 74], i, 3), t, .16, .3);
    } },
    can: { bpm: 48, guc: 0.95, cal(y, i, t, s) {                   // gözlemevi: çan ve pad
      const A = [[50, 57, 66], [52, 59, 68], [47, 54, 62], [49, 57, 64]], a = A[(i >> 3) % 4], k = i % 8;
      if (k === 0) { pad(y, a, t, s * 8, .05, 520); vur(y, 'can', a[0] + 12, t, .13); }
      if ((k === 3 || k === 6) && R(i) < .65) vur(y, 'can', sec([74, 76, 78, 81], i, 1), t, .05, k === 3 ? -.4 : .4);
    } },
    kutu: { bpm: 84, guc: 1.38, cal(y, i, t, s) {                  // atölye: marimba
      const A = [[57, 64, 69, 72], [53, 60, 69, 72], [60, 64, 67, 72], [55, 62, 67, 71]], a = A[(i >> 3) % 4], k = i % 8;
      if (k === 0) pad(y, a.slice(1), t, s * 8, .016);
      if ([0, 2, 3, 5, 6].includes(k)) vur(y, 'marimba', a[[0, 0, 2, 1, 0, 3, 2][k]], t, k ? .18 : .26, k % 2 ? .2 : -.2);
      if (R(i, 7) < .16) vur(y, 'marimba', sec([76, 79, 81], i, 8), t, .1, .3);
    } },
    monty: { bpm: 60, guc: 1.06, cal(y, i, t, s) {                 // kamp: piyano
      const A = [[41, 60, 65, 69], [38, 57, 65, 69], [46, 58, 62, 65], [48, 55, 60, 64]], a = A[(i >> 3) % 4], k = i % 8;
      if (k === 0) vur(y, 'piyano', a[0], t, .2, -.2);
      if (k % 2 === 0) vur(y, 'piyano', a[1 + (k / 2) % 3], t, .11, -.1);
      if ([0, 3, 4, 6].includes(k) && R(i) < .55) vur(y, 'piyano', sec([72, 74, 77, 79, 81], i, 2), t, .13, .2);
    } },
    sinav: { bpm: 44, guc: 0.86, cal(y, i, t, s) {                 // kütüphane: yalnız pad
      if (i % 8 === 0) pad(y, [[50, 57, 64], [48, 55, 64], [45, 57, 60], [47, 55, 62]][(i >> 3) % 4], t, s * 8, .06, 460);
    } },
    yaris: { bpm: 104, guc: 1.5, cal(y, i, t, s) {                // Yarış Kulübesi: hafif tempo
      const A = [[50, 62, 65, 69], [46, 58, 65, 70], [48, 60, 64, 67], [45, 57, 64, 69]], a = A[(i >> 3) % 4], k = i % 8;
      vur(y, 'marimba', a[[1, 2, 3, 2, 1, 3, 2, 3][k]], t, k % 4 ? .11 : .17, k % 2 ? .25 : -.25);
      if (k % 4 === 0) { tok(y, t, .16); vur(y, 'gitar', a[0], t, .2); } if (k % 2) firca(y, t, .03, 6000, .05);
    } },
  };

  let calan = null;
  function sahne(ad) {                                  // aynı parça zaten çalıyorsa dokunma
    if (!PARCALAR[ad]) ad = 'genel';
    if (calan?.ad === ad) return;
    const t = ctx.currentTime, eski = calan;
    if (eski) { eski.bitti = true; for (const g of [eski.kuru, eski.islak]) { g.gain.cancelScheduledValues(t); g.gain.setValueAtTime(g.gain.value, t); g.gain.linearRampToValueAtTime(0, t + 2); } setTimeout(() => { eski.dur?.(); eski.kuru.disconnect(); eski.islak.disconnect(); }, 2500); }
    const y = { ad, i: 0, t: t + .15, kuru: dugum('Gain', { gain: 0 }, muzik), islak: dugum('Gain', { gain: 0 }, yanki) };
    for (const g of [y.kuru, y.islak]) { g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(PARCALAR[ad].guc, t + 2); }
    const h = PARCALAR[ad].hava; if (h) y.dur = hava(y, ...h);
    calan = y;
  }
  function ilerlet(ufuk = 1.2) {                        // önümüzdeki saniyenin notalarını sıraya koy
    if (!calan) return;
    const p = PARCALAR[calan.ad], s = 30 / p.bpm;
    if (calan.t < ctx.currentTime - .1) calan.t = ctx.currentTime + .05;
    while (calan.t < ctx.currentTime + ufuk) { p.cal(calan, calan.i, calan.t, s); calan.i++; calan.t += s; }
  }
  const yer = { kuru: efekt, islak: yanki };
  function cal(tur) {
    const t = ctx.currentTime + .02;
    if (tur === 'zar') for (const [g, k] of [[0, 1], [.09, .7], [.2, .85], [.3, .5], [.42, .35], [.5, .22]]) { firca(yer, t + g, .5 * k, 1500 + 700 * k, .05); vur(yer, 'marimba', 58 + 5 * k | 0, t + g, .12 * k); }
    if (tur === 'dogru') [76, 81].forEach((m, i) => vur(yer, 'marimba', m, t + i * .1, .3));
    if (tur === 'yanlis') [57, 53].forEach((m, i) => vur(yer, 'marimba', m, t + i * .13, .28));
    if (tur === 'rozet' || tur === 'rekor') [69, 73, 76, 81].forEach((m, i) => vur(yer, 'can', m, t + i * .13, .16));
  }
  return { ana, muzik, sahne, ilerlet, cal, durum: () => calan && { ad: calan.ad, adim: calan.i } };
}

function motor() {
  if (window.__kasabaSes) return window.__kasabaSes;    // tek kurulum: rerun'lar buradan döner
  const m = window.__kasabaSes = { sahneAdi: 'genel', acik: true, seviye: 30, kurulum: 0, sonEfekt: 0, kur };
  try { const k = JSON.parse(localStorage.getItem('kasaba_ses')); if (k) { m.acik = !!k.acik; m.seviye = Math.min(100, Math.max(0, +k.seviye || 0)); } } catch {}
  m.uygula = () => {
    if (m.ctx) m.ses.ana.gain.setTargetAtTime(m.acik ? (m.seviye / 100) ** 1.3 * 1.6 : 0, m.ctx.currentTime, .08);
    try { localStorage.setItem('kasaba_ses', JSON.stringify({ acik: m.acik, seviye: m.seviye })); } catch {}
  };
  m.sahne = (ad) => { m.sahneAdi = ad; m.ses?.sahne(ad); };
  m.efekt = (tur) => { if (m.ses && m.acik) m.ses.cal(tur); };
  const baslat = () => {
    if (m.ctx) { if (m.ctx.state === 'suspended' && !document.hidden) m.ctx.resume(); return; }
    m.ctx = new (window.AudioContext || window.webkitAudioContext)(); m.kurulum++;
    m.ses = kur(m.ctx); m.ses.sahne(m.sahneAdi); m.uygula();
    setInterval(() => { if (m.ctx.state === 'running') m.ses.ilerlet(); }, 150);
  };
  for (const olay of ['pointerdown', 'keydown']) document.addEventListener(olay, baslat, { capture: true });
  document.addEventListener('visibilitychange', () => { if (m.ctx) document.hidden ? m.ctx.suspend() : m.ctx.resume(); });
  return m;
}

export default function ({ data, parentElement }) {
  const m = motor();
  m.sahne(data.sahne);
  const kok = parentElement.querySelector('.ses');
  if (!kok || kok.dataset.hazir) return;
  kok.dataset.hazir = '1';
  const dugme = kok.querySelector('button'), kaydir = kok.querySelector('input');
  const ciz = () => { kok.classList.toggle('kapali', !m.acik); dugme.setAttribute('aria-label', m.acik ? 'Sesi kapat' : 'Sesi aç'); kaydir.value = m.seviye; };
  dugme.addEventListener('click', () => { m.acik = !m.acik; m.uygula(); ciz(); });
  kaydir.addEventListener('input', () => { m.seviye = +kaydir.value; m.acik = m.seviye > 0; m.uygula(); ciz(); });
  ciz();
}
"""

# Efektler ayrı bir küçük bileşenle gider: numarası büyüyen her olay tarayıcıda yalnızca bir kez işlenir.
_EFEKT = r"""
function altinTozu() {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const c = document.createElement('canvas'), w = c.width = innerWidth, h = c.height = innerHeight, x = c.getContext('2d');
  c.className = 'altin-tozu'; c.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:9999'; document.body.append(c);
  const p = Array.from({ length: 80 }, () => { const a = Math.random() * 6.28, v = 60 + Math.random() * 230; return { x: w / 2, y: h * .4, a: Math.cos(a) * v, b: Math.sin(a) * v - 60, r: .8 + Math.random() * 2.4, f: Math.random() * 6, k: ['#E7C271', '#CF9A3A', '#F6E7BD', '#A97722'][Math.random() * 4 | 0] }; });
  let ilk = null, son = 0;
  requestAnimationFrame(function kare(t) {
    ilk ??= t; const g = (t - ilk) / 1900, d = Math.min(.04, (t - son) / 1000 || 0); son = t;
    if (g >= 1) { c.remove(); return; }
    x.clearRect(0, 0, w, h);
    for (const q of p) { q.a *= 1 - 1.6 * d; q.b = q.b * (1 - 1.6 * d) + 46 * d; q.x += q.a * d; q.y += q.b * d; x.globalAlpha = (1 - g) * (.55 + .45 * Math.sin(t / 110 + q.f)); x.fillStyle = q.k; x.beginPath(); x.arc(q.x, q.y, q.r, 0, 6.3); x.fill(); }
    requestAnimationFrame(kare);
  });
}
export default function ({ data }) {
  const m = window.__kasabaSes;
  const son = m ? m.sonEfekt : (window.__kasabaSonEfekt || 0);
  if (data.no <= son) return;
  if (m) m.sonEfekt = data.no; window.__kasabaSonEfekt = data.no;
  data.turler.forEach((t, i) => setTimeout(() => m?.efekt(t), i * 350));
  if (data.turler.some((t) => t === 'rozet' || t === 'rekor')) altinTozu();
}
"""


def _sahne():
    ss = st.session_state
    return ss.konum if ss.ekran == "mekan" else "genel"


def calar():
    """Ses düğmesini çizer ve motora yalnızca nerede olduğumuzu söyler. Her ekranda bir kez çağrılır."""
    bilesen = st.components.v2.component("kasaba_ses", html=_HTML, css=_CSS, js=_MOTOR)
    with st.container(key="ses_yeri"):
        bilesen(key="ses_motoru", data={"sahne": _sahne()})


def ekle(tur):
    """Bir efekti sıraya koyar: zar, dogru, yanlis, rozet, rekor."""
    st.session_state.efektler.append(tur)


def bosalt():
    """Sıradaki efektleri tarayıcıya gönderir."""
    ss = st.session_state
    if not ss.efektler:
        return
    ss.efekt_no += 1
    turler, ss.efektler = ss.efektler, []
    bilesen = st.components.v2.component("kasaba_efekt", html="<i></i>", js=_EFEKT)
    with st.container(key=f"efekt_yeri_{ss.efekt_no}"):
        bilesen(key=f"efekt_{ss.efekt_no}", data={"no": ss.efekt_no, "turler": turler})
