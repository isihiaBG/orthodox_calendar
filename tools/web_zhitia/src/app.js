// „Жития и слова — за слушане“ (02.01.2027). Без рамки и без сглобяване: spisak.json + data/<книга>/<част>.json
// (копирани от build.py) и звукът — отключеното копие в изданието на GitHub.
// Адресите: #/                 — началото (cover-flow + всички записи)
//           #/m/06             — само месец юни
//           #/m/13             — томът „Слова и поучения“; #/slova/vosk-005 — слово от него
//           #/zhitia06/index_split_536         — четивото
//           #/zhitia06/index_split_536/42      — …от изречение 42 (за споделяне на място)
'use strict';
const $ = (id) => document.getElementById(id);
const MES = ['Януари', 'Февруари', 'Март', 'Април', 'Май', 'Юни', 'Юли', 'Август', 'Септември', 'Октомври', 'Ноември', 'Декември', 'Слова и поучения'];
// Томовете в cover-flow: 13 („Слова и поучения“) стои между август и септември, както в приложението — началото
// на църковната година. Картата i е том TOM[i]; обратно — TOM.indexOf(m).
const SLOVA = 13, TOM = [1, 2, 3, 4, 5, 6, 7, 8, SLOVA, 9, 10, 11, 12];
const tomOt = (id) => id.startsWith('slova/') ? SLOVA : +id.slice(6, 8);
const broiChetiva = (m, n) => n ? `${n} ${n === 1 ? 'четиво' : 'четива'} за слушане` : m === SLOVA ? 'свт. Димитрий Ростовски' : 'още няма записи';
const IK_PUSNI = '<path d="M8 5v14l11-7z"/>', IK_PAUZA = '<path d="M7 5h4v14H7zM13 5h4v14h-4z"/>';
const zvuk = $('zvuk');
// Версията на сглобката (build.py) — в адресите на данните, за да не се чете стар кеш.
const VER = (document.querySelector('script[src*="app.js"]')?.src.match(/v=(\w+)/) || [])[1] || '';
let SPISAK = [], tek = null, sents = [], spanove = [], aktivno = -1, sledi = true, avtoSkrol = 0;

const vreme = (s) => { s = Math.max(0, Math.floor(s || 0)); const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, c = String(s % 60).padStart(2, '0');
  return h ? `${h}:${String(m).padStart(2, '0')}:${c}` : `${m}:${c}`; };
const dalgo = (s) => { const m = Math.round(s / 60); return m < 60 ? `${m} мин.` : `${Math.floor(m / 60)} ч. ${m % 60} мин.`; };
const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
function toast(t) { const x = $('toast'); x.textContent = t; x.classList.add('vid'); clearTimeout(toast.t); toast.t = setTimeout(() => x.classList.remove('vid'), 2200); }
const SEKCII = ['nachalo', 'mesec', 'chetivo'];
function pokazhi(id) { for (const s of SEKCII) $(s).hidden = s !== id; $('greshka').hidden = true; plOpresni(); }
function greshka(t) { for (const s of SEKCII) $(s).hidden = true; const g = $('greshka'); g.hidden = false; g.textContent = t; plOpresni(); }
// Плейърът и кръглото копче „Слушай“ — едно от двете, изведено от (има ли запис, затворен ли е). Затвореното важи
// и за следващите четива, докато човек не го отвори или не презареди страницата.
let zatvoren = false, plMqsto = 0;                                   // plMqsto — докъде е бил записът при затварянето
function plOpresni() { const ima = !!(tek && tek.audio); $('pleyar').hidden = !ima || zatvoren; $('pleyar').classList.remove('otiva'); $('tekst').classList.toggle('chetene', zatvoren);
  $('slushai').hidden = !(ima && zatvoren && !$('chetivo').hidden); if (!ima || zatvoren) $('kamChet').hidden = true; }

// ── тема и шрифт (помнят се) ──────────────────────────────────────────
const koren = document.documentElement;
function tekushtaTema() { return koren.dataset.tema === 'tamna' ? 'tamna' : 'svetla'; }
function slojiTema(t) { koren.dataset.tema = t; try { localStorage.setItem('zh_tema', t); } catch (e) {}
  document.querySelector('meta[name=theme-color]').content = t === 'svetla' ? '#F2E7CF' : '#17120D'; }
$('tema').onclick = () => slojiTema(tekushtaTema() === 'svetla' ? 'tamna' : 'svetla');
function shrift(d) {
  const sega = parseFloat(getComputedStyle(koren).getPropertyValue('--fs')) || 19;
  const n = Math.min(30, Math.max(14, sega + d));
  // Мястото на четене остава на място при смяна на размера.
  const kotva = spanove[aktivno] || nayBlizko();
  const predi = kotva ? kotva.getBoundingClientRect().top : 0;
  koren.style.setProperty('--fs', n + 'px'); try { localStorage.setItem('zh_shrift', n + 'px'); } catch (e) {}
  if (kotva) scrollBy(0, kotva.getBoundingClientRect().top - predi);
  toast(`Шрифт ${n}`);
}
// Цял екран — където браузърът го позволява (iPhone — не).
const ekr = $('cyalEkran'), IK_EKR = $('ikEkran').innerHTML,
  IK_EKR_IZH = '<path d="M9 4v5H4V7h3V4zm6 0h2v3h3v2h-5zM4 15h5v5H7v-3H4zm11 0h5v2h-3v3h-2z"/>';
if (document.fullscreenEnabled || document.webkitFullscreenEnabled) ekr.hidden = false;
ekr.onclick = () => {
  const d = document, v = d.fullscreenElement || d.webkitFullscreenElement;
  if (v) (d.exitFullscreen || d.webkitExitFullscreen).call(d);
  else { const r = d.documentElement; (r.requestFullscreen || r.webkitRequestFullscreen).call(r).catch?.(() => toast('Цял екран не се разреши')); }
};
const naEkran = () => { const v = document.fullscreenElement || document.webkitFullscreenElement;
  ekr.classList.toggle('vkl', !!v);           // стои натиснат, докато е в цял екран — от истинското състояние, не от докосването
  $('ikEkran').innerHTML = v ? IK_EKR_IZH : IK_EKR; ekr.setAttribute('aria-label', v ? 'Изход от цял екран' : 'Цял екран');
  if (cfKarti.length) cfRisuvai(); };
// Угасване след натискане — фонът светва и плавно изчезва, за да се види, че докосването е прието (автора, 02.01.2027).
document.addEventListener('click', (e) => { const b = e.target.closest?.('.shr button, .ikb, .chip, .pl-b, .pl-sk');
  if (!b || !b.animate) return;
  b.animate([{ opacity: 1 }, {}], { duration: 1100, easing: 'cubic-bezier(.4, 0, .3, 1)', pseudoElement: '::after' }); });
document.addEventListener('fullscreenchange', naEkran); document.addEventListener('webkitfullscreenchange', naEkran);
$('fMinus').onclick = () => shrift(-1); $('fPlus').onclick = () => shrift(1);
function nayBlizko() { for (const s of spanove) if (s.getBoundingClientRect().bottom > 90) return s; return null; }

// ── cover-flow (огледално на lib/cover_flow.dart) ─────────────────────
let cfPoz = 0, cfCel = 0, cfKarti = [], cfRaf = 0, cfIzbran = null;
function cfStroi() {
  const cf = $('cf'); cf.textContent = '';
  const broi = (m) => SPISAK.filter((z) => z.m === m).length;
  cfKarti = TOM.map((m, i) => { const ime = MES[m - 1];
    const k = el('div', 'cf-k'); const n = broi(m);
    k.style.backgroundImage = `url(covers/${String(m).padStart(2, '0')}.webp?v=${VER})`; // с вграденото отражение
    k.setAttribute('role', 'option'); k.setAttribute('aria-label', `${ime}: ${broiChetiva(m, n)}`);
    if (!n) k.classList.add('prazen');
    const bel = el('span', 'bel'); if (n) bel.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a9 9 0 0 0-9 9v6a3 3 0 0 0 3 3h2v-8H5v-1a7 7 0 0 1 14 0v1h-3v8h2a3 3 0 0 0 3-3v-6a9 9 0 0 0-9-9z"/></svg>';
    // Без записи — без значка (автора: „скоро“ обърква).
    if (n) { bel.append(String(n)); k.append(bel); }
    k.append(el('span', 'fd'), el('span', 'sn'));
    k.onclick = () => { if (Math.round(cfPoz) === i) izberiMesec(m); else cfKam(i); };
    cf.append(k); return k;
  });
  cf.append(el('div', 'cf-s l'), el('div', 'cf-s r'));
  // ⚠ Подрежда се, докато началото е СКРИТО (ширина 0 → резервните 160 px) — и пролуката между
  // кориците беше грешна до първото докосване (автора). Пренарежда се щом сцената получи размер.
  if ('ResizeObserver' in window) new ResizeObserver(() => { if (cf.offsetWidth) cfRisuvai(); }).observe(cf);
  // Начало: текущият месец ПО СТАР СТИЛ (автора) — юлианската дата е с 13 дни назад (1900–2099).
  const start = new Date(Date.now() - 13 * 864e5).getMonth();
  cfPoz = cfCel = TOM.indexOf(start + 1); cfRisuvai();
  // Плъзгане — пръст и мишка; най-много една корица на жест (както в приложението).
  let x0 = null, p0 = 0, t0 = 0, mrdnal = false;
  cf.addEventListener('pointerdown', (e) => { x0 = e.clientX; p0 = cfPoz; t0 = performance.now(); mrdnal = false; });
  addEventListener('pointermove', (e) => { if (x0 == null) return; const dx = e.clientX - x0; if (Math.abs(dx) > 6) mrdnal = true;
    cfPoz = cfCel = Math.max(-0.4, Math.min(TOM.length - 0.6, p0 - dx / (cfKarti[0].offsetWidth * 0.55))); cfRisuvai(); });
  addEventListener('pointerup', (e) => { if (x0 == null) return; const dx = e.clientX - x0, bar = Math.abs(dx) / (performance.now() - t0) > 0.4;
    x0 = null; let c = Math.round(cfPoz); if (bar && Math.round(cfPoz) === Math.round(p0)) c += dx < 0 ? 1 : -1; cfKam(c); });
  cf.addEventListener('click', (e) => { if (mrdnal) { e.stopPropagation(); e.preventDefault(); } }, true);
  cf.addEventListener('keydown', (e) => { if (e.key === 'ArrowRight') cfKam(Math.round(cfCel) + 1); else if (e.key === 'ArrowLeft') cfKam(Math.round(cfCel) - 1);
    else if (e.key === 'Enter') izberiMesec(TOM[Math.round(cfCel)]); else return; e.preventDefault(); });
  let koleloT = 0;
  cf.addEventListener('wheel', (e) => { const d = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : 0; if (!d) return; e.preventDefault();
    const s = performance.now(); if (s - koleloT < 260) return; koleloT = s; cfKam(Math.round(cfCel) + Math.sign(d)); }, { passive: false });
}
// Догонването — по ВРЕМЕ, като _follow в приложението (0.11 с): еднакво плавно и при бавен кадър.
function cfKam(i) { cfCel = Math.max(0, Math.min(TOM.length - 1, i)); cancelAnimationFrame(cfRaf); let t0 = performance.now();
  const krok = (t) => { const dt = Math.min(0.05, ((t || performance.now()) - t0) / 1000); t0 = t || performance.now();
    cfPoz += (cfCel - cfPoz) * (1 - Math.exp(-dt / 0.11)); if (Math.abs(cfCel - cfPoz) < 0.0008) cfPoz = cfCel;
    cfRisuvai(); if (cfPoz !== cfCel) cfRaf = requestAnimationFrame(krok); };
  cfRaf = requestAnimationFrame(krok); }
function cfRisuvai() {
  const w = cfKarti[0].offsetWidth; if (!w) return;   // скрито — без мерки няма подреждане
  // Стъпката назад — по ширината на екрана, за да се съберат всичките (на телефон задните излизат извън него).
  // (автора: „прекалено нагъсто“) — не по-гъсто от 24 % от корицата; на тесен екран далечните излизат извън него.
  const shir = $('cf').offsetWidth || innerWidth;
  const stapka = Math.max(w * 0.24, Math.min(w * 0.32, (shir * 0.5 - w * 0.62 - w * 0.3) / (TOM.length - 2)));
  // Геометрията — от lib/cover_flow.dart (автора: „вземи разстоянията от приложението“):
  // кубичен път през средата (_offsetFor), бързо отвръщане (_ease, _turnSpan), дълбочина e·w·0.30.
  // БЕЗ смаляване в далечината — нарочно (автора: така е по-добре от приложението), затова
  // стъпката в тестето е по-широка от неговите 0.17.
  // FIRST и TURN — малко по-широко/по-рано от приложението: по средата на прехода между двете корици
  // трябва да остава пролука (автора: „поне милиметър“), а не да се допират.
  const FIRST = 0.675, CENTER = 0.57, TURN = 0.77, ANGLE = 58, side = stapka / w;
  const k1 = CENTER, k3 = side + CENTER - 2 * FIRST, k2 = 3 * FIRST - 2 * CENTER - side;
  const gladko = (u) => u * u * (3 - 2 * u);
  // Колко корици се виждат до ръба — при много (хоризонтален изглед, компютър) далечните
  // избледняват към фона (автора); при малко — почти нищо.
  const doRaba = Math.max(1, (shir * 0.5 - FIRST * w) / stapka + 1);
  cfKarti.forEach((k, i) => {
    const d = i - cfPoz, a = Math.abs(d), zn = Math.sign(d);
    const dal = doRaba > 4 ? Math.max(0, Math.min(1, (a - 1) / (doRaba - 1)) - 0.3) / 0.7 : 0;
    k.children[k.children.length - 2].style.opacity = String((dal * dal * 0.85).toFixed(3));
    const e = gladko(Math.min(1, a / TURN));                  // отвръщането — ъгъл, дълбочина, сянка
    const off = a <= 1 ? k3 * a * a * a + k2 * a * a + k1 * a : FIRST + (a - 1) * side;
    const x = zn * off * w, ugal = -zn * ANGLE * e, z = -e * w * 0.30 - Math.max(0, a - 1) * 4;
    k.style.transform = `translateX(${x.toFixed(1)}px) translateZ(${z.toFixed(1)}px) rotateY(${ugal.toFixed(2)}deg)`;
    k.style.zIndex = String(100 - Math.round(a * 10));
    const izb = String(Math.round(cfPoz) === i); if (k.getAttribute('aria-selected') !== izb) k.setAttribute('aria-selected', izb);
    // Задните — в лека постепенна сянка (автора): до 40 % за най-далечната.
    k.lastChild.style.opacity = String(Math.min(0.4, 0.1 * e + Math.max(0, a - 1) * 0.03));
  });
  const i = Math.max(0, Math.min(TOM.length - 1, Math.round(cfPoz))), m = TOM[i], n = SPISAK.filter((z) => z.m === m).length;
  // Надписът — само при смяна на месеца (пренаписване на всеки кадър преподрежда страницата → насичане).
  if (i === cfRisuvai.posleden) return; cfRisuvai.posleden = i;
  const ime = $('cfIme'); ime.textContent = ''; ime.append(el('b', '', MES[m - 1]), el('small', '', broiChetiva(m, n)));
}
function izberiMesec(m) { location.hash = `#/m/${String(m).padStart(2, '0')}`; }

// ── списъкът ──────────────────────────────────────────────────────────
const data = (z) => `${z.den % 100} ${MES[Math.floor(z.den / 100) - 1].toLowerCase()}`;
function red(z, malak) {
  const li = el('li', 'z'), a = el('a'); a.href = `#/${z.id}`;
  if (!malak) { const ik = el('span', 'ik'); ik.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>'; a.append(ik); }
  const sr = el('span'); sr.append(el('span', 'zg', z.title));
  const md = el('span', 'md'); md.append(el('em', '', z.vid === 'slovo' ? 'слово' : 'житие'), data(z)); sr.append(md); a.append(sr);
  a.append(el('span', 'dl', dalgo(z.dur)));
  if (tek && tek.id === z.id) a.setAttribute('aria-current', 'page');
  li.append(a); return li;
}
// Редовете — с месечни заглавия между тях.
function napalni(ol, izb, malak) {
  ol.textContent = ''; let m = 0;
  if (!izb.length) ol.append(el('li', 'prazno', 'Тук още няма записи.'));
  for (const z of izb) { if (z.m !== m) { m = z.m; ol.append(el('li', 'mes', MES[m - 1])); } ol.append(red(z, malak)); }
}
function pokaziSpisak(m) {
  const izb = m ? SPISAK.filter((z) => z.m === m) : SPISAK;
  const h = $('spZagl'); h.textContent = m ? MES[m - 1] : 'Всички записи';
  h.append(el('small', '', `${izb.length} ${izb.length === 1 ? 'четиво' : 'четива'}`));
  $('vsichki').hidden = true;
  napalni($('spisak'), izb, false);
}
$('vsichki').onclick = () => { location.hash = '#/'; };

// ── четивото ──────────────────────────────────────────────────────────
// Числата на бележките са залепени в текста („Нисийски760“) — тук бележките ги няма, махат се.

// Бележките на текущото четиво (номер → текст) — от тома; показват се при докосване на номера.
let BELEJKI = {};
const MES_RE = /(\d+)\s+(януари|февруари|март|април|май|юни|юли|август|септември|октомври|ноември|декември)/;

async function otvori(id, otIzr) {
  const z = SPISAK.find((x) => x.id === id);
  pokazhi('chetivo');
  if (!tek || tek.id !== id) {
    $('tekst').textContent = 'Зареждам…'; $('chZagl').textContent = z ? z.title : ''; $('chPamet').textContent = z ? z.pamet : '';
    // Текстът от тома — за всяко житие (и за бележките на записаните).
    const tx = fetch(`tekst/${id}.json?v=${VER}`).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); });
    let d, t = null;
    try {
      if (z) { const r = await fetch(`data/${id}.json?v=${VER}`); if (!r.ok) throw new Error(r.status); d = await r.json();
        t = await tx.catch((e) => { console.warn('бележките не се заредиха', id, e); return null; }); }
      else t = await tx;
    } catch (e) { greshka(z || /^(zhitia\d\d|slova)\//.test(id) ? 'Текстът не се зареди. Провери връзката и опитай пак.'
      : 'Такова четиво няма. Виж съдържанието на месеците в началото.'); return; }
    BELEJKI = (t && t.n) || {};
    const title = z ? z.title : t.t, pamet = z ? z.pamet : t.p, m = tomOt(id);
    $('chZagl').textContent = title;
    if (t && t.tn) for (const n of t.tn) $('chZagl').append(belejka(n));
    $('chPamet').textContent = pamet;
    $('chVid').textContent = m === SLOVA || /^(Слово|Сказание|Поучение|Беседа)/.test(title) ? 'Слово' : 'Житие';
    document.title = `${title} — Жития и слова`;
    const dm = pamet.match(MES_RE);
    tek = z || { id, title, pamet, m, den: dm ? m * 100 + +dm[1] : m * 100 };
    aktivno = -1; spanove = []; sents = [];
    if (z) {
      sents = d.sents; risuvaiTekst(d.paras);
      if (zatvoren) plMqsto = 0; else zvuk.src = z.audio;      // затворен плейър — записът не се закача
      $('pZagl').textContent = z.title; plOpresni(); $('vObshto').textContent = vreme(z.dur);
    } else {
      // Без запис — само текстът; плейърът не се вижда (автора). Щом се качи запис — излиза сам.
      zvuk.pause(); zvuk.removeAttribute('src'); zvuk.load(); plOpresni();
      risuvaiSamoTekst(t.b);
    }
    napalni($('strSpisak'), SPISAK, true);
    const nz = $('chetivo').querySelector('.nazad');
    if (z) { nz.href = '#/zapisi'; nz.textContent = '← Всички записи'; }
    else { nz.href = `#/m/${String(m).padStart(2, '0')}`; nz.textContent = `← ${MES[m - 1]}`; }
    const kn = $('krajNav'); kn.textContent = '';
    const vrazka = (href, nadpis, ime, cls) => { const a = el('a', cls); a.href = href; a.append(el('small', '', nadpis), ime); kn.append(a); };
    if (z) { const i = SPISAK.indexOf(z);
      if (i > 0) vrazka(`#/${SPISAK[i - 1].id}`, '← Предишен запис', SPISAK[i - 1].title, '');
      if (i < SPISAK.length - 1) vrazka(`#/${SPISAK[i + 1].id}`, 'Следващ запис →', SPISAK[i + 1].title, 'sl'); }
    else if (m === SLOVA) slovaSadarjanie().then((s) => {          // съседите — по църковната година, както в приложението
      if (tek.id !== id) return; const i = s.red.findIndex((x) => 'slova/' + x[1] === id), p = s.red[i - 1], n = s.red[i + 1];
      if (i > 0) vrazka(`#/slova/${p[1]}`, '← Предишно', s.z[p[1]].t, '');
      if (i >= 0 && n) vrazka(`#/slova/${n[1]}`, 'Следващо →', s.z[n[1]].t, 'sl'); })
      .catch((e) => { console.warn('съседните слова не се заредиха', e); vrazka('#/m/13', '← Съдържанието', MES[m - 1], ''); });
    else vrazka(`#/m/${String(m).padStart(2, '0')}`, '← Съдържанието', MES[m - 1], '');
    scrollTo(0, 0);
  }
  if (otIzr != null && zatvoren) otvoriPl();      // линк към място в записа — за слушане е
  if (otIzr != null && spanove[otIzr]) { zvuk.currentTime = sents[otIzr].t; osvetli(otIzr, true); }
}
function belejka(n) { const s = el('sup', 'bel', n); s.dataset.n = n; return s; }

// Буквицата — ПЪРВАТА БУКВА на абзаца; отваряща кавичка пред нея виси вляво, в обикновен шрифт
// (както leadingQuote в lib/drop_cap.dart). ::first-letter взимаше и кавичката („«К“).
function bukvicaDOM(p) {
  const w = document.createTreeWalker(p, NodeFilter.SHOW_TEXT); let n;
  while ((n = w.nextNode())) {
    const m = n.data.match(/^([^\p{L}\d]*)([\p{L}\d])/u); if (!m) continue;
    const kav = m[1].trim(), sled = n.splitText(m[0].length); n.data = '';
    const f = document.createDocumentFragment();
    if (kav) f.append(el('span', 'kav', kav));
    f.append(el('span', 'bukva', m[2])); sled.parentNode.insertBefore(f, sled); return;
  }
}
function risuvaiSamoTekst(bl) {
  const t = $('tekst'); t.textContent = ''; let bukvica = true;
  for (const [k, h] of bl) {
    const e = el(k === 'h' ? 'h2' : 'p', k === 'z' ? 'zab' : ''); e.innerHTML = h;          // HTML-ът е наш (tekst.py): i, b, sup.bel, span.tl
    if (k === 'p' && bukvica) { e.className = 'bukvica'; bukvicaDOM(e); bukvica = false; }
    t.append(e);
  }
}

function risuvaiTekst(paras) {
  const t = $('tekst'); t.textContent = ''; spanove = [];
  const poP = new Map(); sents.forEach((s, i) => { if (!poP.has(s.p)) poP.set(s.p, []); poP.get(s.p).push(i); });
  let bukvica = true, zaglaviq = 0; // zaglaviq — скритите горни заглавия
  [...poP.keys()].sort((a, b) => a - b).forEach((p) => {
    const glava = paras[p] === 'head';
    // Първите заглавия (името и паметта) вече са горе — тук не се повтарят, но изреченията им пак свирят.
    const tx = poP.get(p).map((i) => sents[i].s).join(' ').trim();
    const skrito = glava && bukvica && (tx === tek.title || tx === tek.pamet || zaglaviq === 0) && ++zaglaviq;
    const e = el(glava ? 'h2' : 'p'); if (skrito) e.hidden = true;
    const buk = !glava && bukvica; if (buk) { e.className = 'bukvica'; bukvica = false; }
    poP.get(p).forEach((i, k) => {
      const s = el('span', 's'); izrechenie(s, sents[i]);
      s.dataset.i = i; spanove[i] = s; if (k) e.append(' '); e.append(s);
    });
    if (buk) bukvicaDOM(e);
    t.append(e);
  });
}
// Изречението от записа: числата на бележките (залепени, „Нисийски760“) стават номера за докосване,
// ако бележката е в тома; иначе — махат се.
function izrechenie(span, s) {
  let t = s.s; const sl = [];
  for (const n of s.n || []) { const i = t.lastIndexOf(String(n)); if (i < 0) continue;
    sl.push([i, String(n)]); t = t.slice(0, i) + '\u0000'.repeat(String(n).length) + t.slice(i + String(n).length); }
  sl.sort((a, b) => a[0] - b[0]); let p = 0;
  for (const [i, n] of sl) { span.append(s.s.slice(p, i)); if (BELEJKI[n]) span.append(belejka(n)); p = i + n.length; }
  span.append(s.s.slice(p));
}

// Бележка под линия — при докосване на номера.
const kutia = el('div', 'bel-kutia'); kutia.setAttribute('role', 'dialog'); kutia.hidden = true; document.body.append(kutia);
document.addEventListener('click', (e) => {
  const b = e.target.closest('sup.bel');
  if (!b) { if (!e.target.closest('.bel-kutia')) kutia.hidden = true; return; }
  e.stopPropagation(); e.preventDefault();
  const tx = BELEJKI[b.dataset.n]; if (!tx) return;
  kutia.textContent = ''; kutia.append(el('b', '', b.dataset.n), ' ', tx);
  const x = el('button', 'x', '×'); x.type = 'button'; x.setAttribute('aria-label', 'Затвори'); x.onclick = () => { kutia.hidden = true; }; kutia.append(x);
  kutia.hidden = false;
  const r = b.getBoundingClientRect(), w = Math.min(420, innerWidth - 24);
  kutia.style.width = w + 'px';
  kutia.style.left = Math.max(12, Math.min(innerWidth - w - 12, r.left + r.width / 2 - w / 2)) + 'px';
  const h = kutia.offsetHeight, nad = r.top - h - 10;
  kutia.style.top = (nad > 70 ? nad : r.bottom + 10) + 'px';
}, true);
addEventListener('scroll', () => { kutia.hidden = true; }, { passive: true });

$('tekst').addEventListener('click', (e) => { const s = e.target.closest('.s'); if (!s || !sents.length || zatvoren) return; const i = +s.dataset.i;
  zvuk.currentTime = sents[i].t; osvetli(i); sledi = true; $('kamChet').hidden = true; zvuk.play().catch(() => {}); });

// Кое изречение се чете — от времето на звука (двоично търсене, като AudioChapter.sentenceAt).
function izrechenieV(t) { let lo = 0, hi = sents.length - 1, r = -1;
  while (lo <= hi) { const m = (lo + hi) >> 1; if (sents[m].t <= t + 0.05) { r = m; lo = m + 1; } else hi = m - 1; } return r; }
function osvetli(i, vednaga) {
  if (i === aktivno || zatvoren) return;
  if (spanove[aktivno]) spanove[aktivno].classList.remove('sega');
  aktivno = i; const s = spanove[i]; if (!s) return; s.classList.add('sega');
  if (!sledi || s.closest('[hidden]')) return;
  const r = s.getBoundingClientRect(), gore = 90, dolu = innerHeight - ($('pleyar').offsetHeight + 30);
  if (r.top < gore || r.bottom > dolu) { avtoSkrol = performance.now();
    scrollBy({ top: r.top - innerHeight * 0.32, behavior: vednaga ? 'auto' : 'smooth' }); }
}
// Човекът превърти сам — спираме да го следим и предлагаме връщане.
function ruchno() { if (performance.now() - avtoSkrol < 900 || zvuk.paused || !tek) return; if (sledi) { sledi = false; $('kamChet').hidden = false; } }
addEventListener('wheel', ruchno, { passive: true }); addEventListener('touchmove', ruchno, { passive: true }); addEventListener('palec', ruchno);
addEventListener('keydown', (e) => { if (['ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Home', 'End'].includes(e.key) && e.target === document.body) ruchno(); });
$('kamChet').onclick = () => { sledi = true; $('kamChet').hidden = true; const i = aktivno; aktivno = -1; osvetli(i); };

// ── плейърът ──────────────────────────────────────────────────────────
const lenta = $('lenta'); let vlachi = false;
zvuk.addEventListener('timeupdate', () => { if (!vlachi && zvuk.duration) { lenta.value = String(Math.round(zvuk.currentTime / zvuk.duration * 1000)); lenta.style.setProperty('--p', lenta.value / 10 + '%'); }
  $('vTek').textContent = vreme(zvuk.currentTime); const i = izrechenieV(zvuk.currentTime); if (i >= 0) osvetli(i); pametMqsto(); });
zvuk.addEventListener('loadedmetadata', () => { $('vObshto').textContent = vreme(zvuk.duration); });
zvuk.addEventListener('play', () => { $('ikPusni').innerHTML = IK_PAUZA; $('pusni').setAttribute('aria-label', 'Пауза'); medija(); });
zvuk.addEventListener('pause', () => { $('ikPusni').innerHTML = IK_PUSNI; $('pusni').setAttribute('aria-label', 'Пусни'); });
zvuk.addEventListener('error', () => { if (zvuk.getAttribute('src')) toast('Записът не се зареди — провери връзката'); });
zvuk.addEventListener('ended', () => { if (!tek) return; const i = SPISAK.indexOf(tek); try { localStorage.removeItem('zh_poz_' + tek.id); } catch (e) {}
  if (i >= 0 && i < SPISAK.length - 1) toast(`Край. Следва: ${SPISAK[i + 1].title}`); });
$('pusni').onclick = () => { if (zvuk.paused) { sledi = true; $('kamChet').hidden = true; zvuk.play().catch(() => toast('Записът не тръгна')); } else zvuk.pause(); };
$('nazad15').onclick = () => { zvuk.currentTime = Math.max(0, zvuk.currentTime - 15); };
$('napred15').onclick = () => { zvuk.currentTime = Math.min(zvuk.duration || 1e9, zvuk.currentTime + 15); };
lenta.addEventListener('input', () => { vlachi = true; lenta.style.setProperty('--p', lenta.value / 10 + '%'); const t = lenta.value / 1000 * (zvuk.duration || tek?.dur || 0); $('vTek').textContent = vreme(t); });
lenta.addEventListener('change', () => { vlachi = false; zvuk.currentTime = lenta.value / 1000 * (zvuk.duration || tek?.dur || 0); sledi = true; $('kamChet').hidden = true; });
// × — спира и прибира плейъра (остава само текстът); кръглото копче го връща на същото място в записа.
// ⚠ Записът се РАЗКАЧА, не само спира (автора): на пауза телефонът пак го държи в „острова“ и известията.
$('plZatvori').onclick = () => { pametT = -1e9; pametMqsto(); plMqsto = zvuk.currentTime || 0;
  if (spanove[aktivno]) spanove[aktivno].classList.remove('sega'); aktivno = -1; zatvoren = true; razkachi();
  $('kamChet').hidden = true; $('slushai').hidden = false; $('pleyar').classList.add('otiva'); setTimeout(() => { if (zatvoren) plOpresni(); }, 340);
  $('slushai').focus({ preventScroll: true }); };
function razkachi() { zvuk.pause(); zvuk.removeAttribute('src'); zvuk.load();
  if (!('mediaSession' in navigator)) return; const ms = navigator.mediaSession; ms.metadata = null;
  try { ms.playbackState = 'none'; for (const d of ['seekbackward', 'seekforward']) ms.setActionHandler(d, null); } catch (e) {} }
function otvoriPl() { zatvoren = false; plOpresni(); sledi = false;       // без превъртане — човекът е там, където чете
  if (!tek || !tek.audio || zvuk.getAttribute('src')) return;
  const p = plMqsto, kude = tek.audio; zvuk.src = kude; plMqsto = 0; $('vTek').textContent = vreme(p); $('vObshto').textContent = vreme(tek.dur);
  const d = p / (tek.dur || 1) * 100; lenta.value = String(Math.round(d * 10)); lenta.style.setProperty('--p', d + '%');
  if (p > 1) { const i = izrechenieV(p); if (i >= 0) osvetli(i); zvuk.currentTime = p;
    zvuk.addEventListener('loadedmetadata', () => { if (zvuk.getAttribute('src') === kude && zvuk.currentTime < 1) zvuk.currentTime = p; }, { once: true }); } }
$('slushai').onclick = () => { otvoriPl(); $('pusni').focus({ preventScroll: true }); toast('Докосни изречение, за да слушаш оттам'); };
const SKOROSTI = [0.8, 0.9, 1, 1.1, 1.25, 1.5];
$('skorost').onclick = () => { const i = (SKOROSTI.indexOf(zvuk.playbackRate) + 1) % SKOROSTI.length; zvuk.playbackRate = zvuk.defaultPlaybackRate = SKOROSTI[i];
  $('skorost').textContent = `${SKOROSTI[i]}×`.replace('.', ','); try { localStorage.setItem('zh_skorost', String(SKOROSTI[i])); } catch (e) {} };
try { const s = parseFloat(localStorage.getItem('zh_skorost')); if (SKOROSTI.includes(s)) { zvuk.playbackRate = s; zvuk.defaultPlaybackRate = s; $('skorost').textContent = `${s}×`.replace('.', ','); } } catch (e) {}
// Интервал (пауза) — без да пречи на писане в полета.
addEventListener('keydown', (e) => { if (e.code === 'Space' && tek && sents.length && !zatvoren && !$('chetivo').hidden && !/INPUT|BUTTON|A/.test(e.target.tagName)) { e.preventDefault(); $('pusni').click(); } });
// Докъде е слушано — помни се за всяко четиво.
let pametT = 0;
function pametMqsto() { const s = performance.now(); if (s - pametT < 4000 || !tek || zvuk.currentTime < 5) return; pametT = s;
  try { localStorage.setItem('zh_poz_' + tek.id, String(Math.floor(zvuk.currentTime))); } catch (e) {} }
function medija() { if (!('mediaSession' in navigator) || !tek) return;
  navigator.mediaSession.metadata = new MediaMetadata({ title: tek.title, artist: 'Жития на светиите', album: MES[tek.m - 1],
    artwork: [{ src: `covers/${String(tek.m).padStart(2, '0')}.jpg`, sizes: '320x495', type: 'image/jpeg' }] });
  navigator.mediaSession.setActionHandler('seekbackward', () => $('nazad15').click());
  navigator.mediaSession.setActionHandler('seekforward', () => $('napred15').click()); }

// ── споделяне ─────────────────────────────────────────────────────────
$('spodeli').onclick = async () => {
  if (!tek) return;
  const otTuk = !zvuk.paused || zvuk.currentTime > 5;
  // Собствената страничка на четивото (c/…html) — с неговия преглед във Viber/Facebook; тя препраща насам.
  const baza = location.origin + location.pathname.replace(/index\.html$/, '');
  const url = `${baza}c/${tek.id}.html${otTuk && aktivno > 0 ? '?i=' + aktivno : ''}`;
  try { if (navigator.share) { await navigator.share({ title: tek.title, text: tek.audio ? `${tek.title} — за слушане` : tek.title, url }); return; } } catch (e) { if (e.name === 'AbortError') return; }
  try { await navigator.clipboard.writeText(url); toast(otTuk && aktivno > 0 ? 'Линкът (от това място) е копиран' : 'Линкът е копиран'); }
  catch (e) { prompt('Копирай линка:', url); }
};

// ── пътищата ──────────────────────────────────────────────────────────
// ── съдържанието на месеца (toc.ncx на тома, по дни) ───────────────────
const IK_SLUSH = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a9 9 0 0 0-9 9v6a3 3 0 0 0 3 3h2v-8H5v-1a7 7 0 0 1 14 0v1h-3v8h2a3 3 0 0 0 3-3v-6a9 9 0 0 0-9-9z"/></svg>';
const RIM = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII'];
// Томът „Слова и поучения“: редът за текущата църковна година (от 1 септември, стар стил); словата, които
// тази година не се падат на никой ден, идват накрая (den = 0), за да не липсват.
let slovaD = null;
async function slovaSadarjanie() {
  if (!slovaD) { const r = await fetch(`sadarjanie/13.json?v=${VER}`); if (!r.ok) throw new Error(r.status); slovaD = await r.json(); }
  const jul = new Date(Date.now() - 13 * 864e5), g = jul.getFullYear() - (jul.getMonth() < 8 ? 1 : 0);
  const god = slovaD.r[g] || slovaD.r[Object.keys(slovaD.r).pop()], ima = new Set(god.map((x) => x[1]));
  return { z: slovaD.z, g, red: [...god, ...Object.keys(slovaD.z).filter((i) => !ima.has(i)).map((i) => [0, i])] };
}
function risuvaiSlova(box, s) {
  const jul = new Date(Date.now() - 13 * 864e5), dnes = (jul.getMonth() + 1) * 100 + jul.getDate();
  box.textContent = ''; let mes = -1, den = null, ul = null, dnesEl = null;
  for (const [d, id] of s.red) {
    const m = Math.floor(d / 100);
    if (m !== mes) { mes = m; den = null; box.append(el('h2', 'sl-mes', m ? MES[m - 1] : 'Не се падат тази църковна година'));
      if (!m) box.append(el('p', 'sl-bel', `Църковната година е от 1 септември ${s.g} до 31 август ${s.g + 1} (стар стил). Неделите на тези слова са подвижни и този път остават извън нея.`)); }
    if (den !== d) { den = d; const r = el('div', 'den'), dt = el('div', 'dt', d ? String(d % 100) : '');
      if (d) dt.append(el('small', '', MES[m - 1].slice(0, 3).toLowerCase())); ul = el('ul'); r.append(dt, ul); box.append(r);
      if (d === dnes) { r.classList.add('dnes'); dnesEl = r; } }
    const li = el('li'), a = el('a'); a.href = `#/slova/${id}`; a.append(el('span', '', s.z[id].t)); li.append(a); ul.append(li);
  }
  return dnesEl;
}

async function pokaziMesec(m) {
  pokazhi('mesec'); cfKam(TOM.indexOf(m));
  const nn = String(m).padStart(2, '0'), n = SPISAK.filter((z) => z.m === m).length;
  $('msIme').textContent = MES[m - 1]; $('msKor').src = `covers/${nn}.jpg`;
  $('mesec').querySelector('.ch-vid').textContent = m === SLOVA ? 'Свт. Димитрий Ростовски' : 'Жития на светиите';
  $('msPod').textContent = m === SLOVA ? 'Подредени по църковната година' : `Том ${RIM[m - 1]} · ${n ? `${n} ${n === 1 ? 'четиво' : 'четива'} за слушане` : 'още без записи'}`;
  document.title = `${MES[m - 1]} — Жития и слова`;
  const box = $('sadarjanie'); box.textContent = 'Зареждам…'; scrollTo(0, 0);
  if (m === SLOVA) {
    try { const s = await slovaSadarjanie(); if (location.hash !== '#/m/13') return;
      const d = risuvaiSlova(box, s); if (d) setTimeout(() => d.scrollIntoView({ block: 'center', behavior: 'smooth' }), 250); }
    catch (e) { console.warn(e); box.textContent = 'Съдържанието не се зареди. Провери връзката и опитай пак.'; }
    return;
  }
  let dni;
  try { const r = await fetch(`sadarjanie/${nn}.json?v=${VER}`); if (!r.ok) throw new Error(r.status); dni = await r.json(); }
  catch (e) { box.textContent = 'Съдържанието не се зареди. Провери връзката и опитай пак.'; return; }
  // Днешният ден по стар стил — отбелязан.
  const jul = new Date(Date.now() - 13 * 864e5), dnesDen = jul.getMonth() + 1 === m ? jul.getDate() : 0;
  box.textContent = ''; let dnesEl = null;
  for (const d of dni) {
    const dm = d.d.match(/(\d+)\s+(\S+)/), den = el('div', 'den');
    const dt = el('div', 'dt', dm ? dm[1] : ''); dt.append(el('small', '', dm ? dm[2].slice(0, 3) : ''));
    const ul = el('ul');
    for (const x of d.z) {
      const li = el('li');
      const a = el('a', x.a ? 'zv' : ''); a.href = `#/${x.id}`; if (x.a) a.innerHTML = IK_SLUSH; a.append(el('span', '', x.t)); li.append(a);
      ul.append(li);
    }
    den.append(dt, ul); box.append(den);
    if (dm && +dm[1] === dnesDen) { den.classList.add('dnes'); dnesEl = den; }
  }
  if (dnesEl) setTimeout(() => dnesEl.scrollIntoView({ block: 'center', behavior: 'smooth' }), 250);
}

// ── пътищата ──────────────────────────────────────────────────────────
function marshrut() {
  const h = location.hash.replace(/^#\/?/, '');
  const m = h.match(/^m\/(\d\d)$/), c = h.match(/^((?:zhitia\d\d|slova)\/[\w-]+)(?:\/(\d+))?$/);
  if (c) { otvori(c[1], c[2] != null ? +c[2] : null).then(() => {
    // Без място в линка — продължава оттам, докъдето е слушано.
    if (c[2] == null && zvuk.currentTime < 1) { const p = +(localStorage.getItem('zh_poz_' + c[1]) || 0);
      if (p > 5 && zatvoren) plMqsto = p;
      else if (p > 5) { zvuk.currentTime = p; const i = izrechenieV(p); if (i >= 0) osvetli(i, true); toast('Продължаваш оттам, докъдето беше'); } } });
    return; }
  if (m && +m[1] >= 1 && +m[1] <= SLOVA) { pokaziMesec(+m[1]); return; }
  pokazhi('nachalo'); cfRisuvai();
  document.title = 'Жития и слова за слушане — Православен календар';
  pokaziSpisak(null);
  if (h === 'zapisi') setTimeout(() => $('spZagl').scrollIntoView({ behavior: 'smooth', block: 'start' }), 60);
}
addEventListener('hashchange', marshrut);
addEventListener('resize', () => { if (cfKarti.length) cfRisuvai(); });

fetch('spisak.json?v=' + VER).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
  .then((s) => { SPISAK = s; cfStroi(); marshrut(); })
  .catch(() => greshka('Списъкът не се зареди. Провери връзката и опитай пак.'));
