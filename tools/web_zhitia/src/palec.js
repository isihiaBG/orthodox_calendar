// Палецът за превъртане (автора, 02.01.2027): появява се само при движение и плавно изчезва. Хваща се и се влачи.
// Излиза и когато текстът върви САМ след гласа — за да се вижда докъде е стигнало (изрично от автора).
(() => {
  const el = document.createElement('div'); el.className = 'palec'; el.setAttribute('aria-hidden', 'true');
  document.body.append(el);
  const koren = document.documentElement; koren.classList.add('s-palec');       // скрива вградената лента
  const SKRII = 900, MIN = 48;
  let vlachi = null, taimer = 0, kadar = 0, pista = null;
  const miarka = () => {                                                        // между горната лента и плейъра
    const g = document.querySelector('.gore'), p = document.getElementById('pleyar');
    const gore = (g ? Math.max(0, g.getBoundingClientRect().bottom) : 0) + 6;
    const dolu = (p && !p.hidden ? p.getBoundingClientRect().top : innerHeight) - 6;
    const vsichko = koren.scrollHeight, put = vsichko - innerHeight, pole = dolu - gore;
    const vis = Math.max(MIN, pole * innerHeight / vsichko);
    return { gore, put, vis, hod: pole - vis };
  };
  const risuvai = () => { kadar = 0; pista = miarka();
    if (pista.put < innerHeight * .5 || pista.hod < 20) { skrii(); return; }    // къса страница — няма нужда
    const d = Math.min(1, Math.max(0, scrollY / pista.put));
    el.style.height = pista.vis + 'px'; el.style.transform = `translateY(${pista.gore + d * pista.hod}px)`; };
  const skrii = () => { el.classList.remove('vid'); };
  const pokazhi = () => { if (!kadar) kadar = requestAnimationFrame(risuvai);
    el.classList.add('vid'); clearTimeout(taimer); if (!vlachi) taimer = setTimeout(skrii, SKRII); };
  addEventListener('scroll', pokazhi, { passive: true });
  // С мишка — и при доближаване до десния край (вградената лента я няма).
  addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse' && !e.buttons && innerWidth - e.clientX < 22) pokazhi(); }, { passive: true });
  el.addEventListener('pointerdown', (e) => { if (e.button) return; e.preventDefault(); pista = miarka();
    vlachi = { y: e.clientY, s: scrollY }; el.setPointerCapture(e.pointerId); el.classList.add('hvanat'); clearTimeout(taimer);
    dispatchEvent(new Event('palec')); });                                       // app.js спира следването на гласа
  el.addEventListener('pointermove', (e) => { if (!vlachi) return;
    scrollTo({ top: vlachi.s + (e.clientY - vlachi.y) / pista.hod * pista.put, behavior: 'instant' }); });
  const pusni = () => { if (!vlachi) return; vlachi = null; el.classList.remove('hvanat'); pokazhi(); };
  for (const s of ['pointerup', 'pointercancel', 'lostpointercapture']) el.addEventListener(s, pusni);
  addEventListener('resize', () => { if (el.classList.contains('vid')) risuvai(); });
})();
