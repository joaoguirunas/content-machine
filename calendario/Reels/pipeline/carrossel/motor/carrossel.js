/* Motor de carrossel: monta os slides de window.PLANO (gerado pelo renderizar.py a partir do carrossel.json).
   Expõe: window.pronto (Promise), mostrar(i), auditar(i).
   Marcação de texto: *palavra* = a palavra em Azul Elétrico (classe .lime, nome mantido) (no máximo 1 por slide; o renderizar.py confere). */
(function () {
  const P = window.PLANO;
  const LIME = 'rgb(38, 181, 164)';   // Azul Elétrico #26B5A4 (a auditoria segue chamando de "lime")
  const Z0 = 192, Z1 = 1248;                       // zona de conteúdo
  const g8 = v => Math.round(v / 8) * 8;
  const RAIO = '<svg viewBox="3 2 17 20" aria-hidden="true"><path fill="currentColor" d="M12 3a9 9 0 1 0 .01 0M8 12.5l2.7 2.7L16 9.5"/></svg>';   // raio do design system (logo-symbol.svg)
  const TIQUES = '<svg viewBox="0 0 32 16"><path d="M2 8.5l4 4L14 4M12 12.5L20 4M18 8.5l4 4L30 4" fill="none" stroke="#A3AAB8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const SALVAR = '<svg viewBox="0 0 48 64" aria-hidden="true"><path d="M6 4h36v56L24 46 6 60z" fill="none" stroke="currentColor" stroke-width="4" stroke-linejoin="round"/></svg>';
  const DOC = '<svg viewBox="0 0 48 60"><path d="M4 4h26l14 14v38H4z" fill="none" stroke="#D9DCD5" stroke-width="2.5" stroke-linejoin="round"/><path d="M30 4v14h14" fill="none" stroke="#D9DCD5" stroke-width="2.5" stroke-linejoin="round"/><path d="M12 32h24M12 40h24M12 48h14" stroke="#A3AAB8" stroke-width="2.5" stroke-linecap="round"/></svg>';

  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const fmt = s => esc(s).replace(/\*([^*]+)\*/g, '<span class="lime">$1</span>');
  function el(tag, cls, pai, html) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (html != null) e.innerHTML = html;
    if (pai) pai.appendChild(e);
    return e;
  }
  function rnd(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }

  function fundo(slide, i, temFoto) {
    const f = el('div', 'fundo', slide);
    if (temFoto) return f;
    const R = rnd(11 + i * 97);
    [[120 + R() * 200, 220 + R() * 160, 1000, 'rgba(217,205,180,.075)'], [900 - R() * 160, 1150 - R() * 140, 1100, 'rgba(190,200,185,.05)']].forEach(([x, y, s, cor]) => {
      const d = el('div', 'amb', f);
      Object.assign(d.style, { left: (x - s / 2) + 'px', top: (y - s / 2) + 'px', width: s + 'px', height: s + 'px', background: `radial-gradient(circle,${cor},rgba(0,0,0,0) 70%)` });
    });
    for (let k = 0; k < 9; k++) {
      const s = 80 + R() * 200, d = el('div', 'bk', f);
      const quente = R() < 0.8, a = 0.015 + R() * 0.03;
      const cor = quente ? '240,205,150' : '200,215,210';
      // bokeh fica nas bordas e no alto: o miolo (onde está o texto) fica limpo
      let x = R() * 1080, y = R() * 1350;
      if (x > 240 && x < 840 && y > 360 && y < 1100) { x = x < 540 ? x - 260 : x + 260; }
      Object.assign(d.style, { width: s + 'px', height: s + 'px', left: (x - s / 2) + 'px', top: (y - s / 2) + 'px',
        background: `radial-gradient(circle,rgba(${cor},${a}) 0%,rgba(${cor},${a * 0.8}) 55%,rgba(${cor},0) 72%)`,
        filter: `blur(${(10 + R() * 22).toFixed(1)}px)` });
    }
    return f;
  }
  function foto(slide, c) {
    const w = el('div', 'foto ' + (c.gradacao || 'noite'));
    slide.insertBefore(w, slide.querySelector('.pilha'));
    const img = el('img', null, w);
    img.src = c._src; img.alt = '';
    img.style.objectPosition = c.foco || '50% 30%';
    if (c.escala && c.escala !== 1) { img.style.transform = `scale(${c.escala})`; img.style.transformOrigin = c.foco || '50% 30%'; }
    el('div', 'tom', w);
    el('div', 'degrade-topo', w);
    const d = el('div', 'degrade', w);
    d.style.height = (c.degrade || 760) + 'px';
    return w;
  }
  function cromo(slide, i, n, c) {
    el('div', 'vinheta', slide);
    el('div', 'grao', slide);
    if (c.raio !== false && c.tipo !== 'cta') el('div', 'raio-p', slide, RAIO);
    if (P.conta && c.tipo !== 'cta' && c.conta !== false) el('div', 'conta-p' + (c.raio === false ? ' sem-raio' : ''), slide, esc(P.conta));   // o @ do perfil (job-edicao.json entrada.conta)
    // na capa em vídeo a numeração sai por padrão: luz de bokeh no alto do clipe atrapalha a leitura, e a capa não precisa de "01/08"
    if (P.numeracao !== false && c.numeracao !== false && !(c.tipo === 'capa_video' && c.numeracao !== true)) el('div', 'num-p', slide, `<b>${String(i + 1).padStart(2, '0')}</b>/${String(n).padStart(2, '0')}`);
  }
  function kicker(pilha, c) {
    if (!c.kicker && !c.selo) return;
    const k = el('div', 'kicker', pilha);
    if (c.selo) el('span', 'selo', k, esc(c.selo === true ? 'Exemplo' : c.selo));
    if (c.kicker) { if (!c.selo && !pilha.classList.contains('centro')) el('i', null, k); el('span', null, k, esc(c.kicker)); }
  }
  function titulo(pilha, c, classe) { if (c.titulo) el('div', classe + ' tit', pilha, fmt(c.titulo)); }
  function apoio(pilha, c) { if (c.apoio) el('div', 'apoio', pilha, fmt(c.apoio)); }

  // ---------- tipos ----------
  const TIPOS = {
    capa(s, c, p) {
      if (c._src) { foto(s, c); p.dataset.ancora = 'baixo'; } else p.dataset.ancora = 'centro';
      kicker(p, c);
      titulo(p, c, (c._src ? 't-capa' : 't-xl') + ' sombra-t');
      apoio(p, c);
    },
    capa_video(s, c, p) {          // capa com clipe: o vídeo vem por baixo (ffmpeg); aqui só a camada de cima, transparente
      s.classList.add('transparente');
      const w = el('div', 'foto video');
      s.insertBefore(w, p);
      el('div', 'degrade-topo', w);
      const d = el('div', 'degrade', w); d.style.height = (c.degrade || 760) + 'px';
      p.dataset.ancora = 'baixo';
      kicker(p, c);
      const t = el('div', 't-xl sombra-t tit palavras', p);
      t.innerHTML = palavras(c.titulo);
      apoio(p, c);
    },
    gancho(s, c, p) {               // segunda capa: frase forte + apoio, ou + conversa
      kicker(p, c);
      titulo(p, c, 't-l');
      if (c.mensagens) conversa(p, c); else apoio(p, c);
      if (c.mensagens && c.apoio) apoio(p, c);
    },
    conversa(s, c, p) { TIPOS.gancho(s, c, p); },
    ponto(s, c, p) { kicker(p, c); titulo(p, c, 't-xl'); apoio(p, c); },
    lista(s, c, p) {
      kicker(p, c); titulo(p, c, 't-m');
      const l = el('div', 'lista ' + (c.caixa === false ? 'sem-caixa' : 'vidro'), p);
      (c.itens || []).forEach((x, k) => el('div', 'li', l, `<span class="n">${String(k + 1).padStart(2, '0')}</span><span class="x">${fmt(x)}</span>`));
      apoio(p, c);
    },
    recap(s, c, p) {
      const itens = c.itens || [];
      kicker(p, c); titulo(p, c, itens.length > 5 ? 't-l' : 't-m');
      const l = el('div', 'lista recap vidro' + (itens.length > 5 ? ' grade' : ''), p);
      itens.forEach((x, k) => el('div', 'li', l, `<span class="n">${String(k + 1).padStart(2, '0')}</span><span class="x">${fmt(x)}</span>`));
    },
    antes_depois(s, c, p) {
      kicker(p, c); titulo(p, c, 't-m');
      const ad = el('div', 'ad', p);
      const a = c.antes || {}, d = c.depois || {};
      el('div', 'card antes', ad, `<div class="r"><i></i>${esc(a.rotulo || 'Antes')}</div><div class="x">${fmt(a.texto)}</div>`);
      el('div', 'card depois vidro', ad, `<div class="r"><i></i>${esc(d.rotulo || 'Depois')}</div><div class="x">${fmt(d.texto)}</div>`);
    },
    numero(s, c, p) {
      kicker(p, c);
      el('div', 'numero', p, fmt(c.numero).replace(/:/g, '<span class="dp">:</span>'));
      titulo(p, c, 't-m');
      apoio(p, c);
      if (c.fonte) el('div', 'fonte', p, esc(c.fonte));
    },
    cena(s, c, p) {                 // citação / slide de "sonho", com imagem
      if (c._src) { foto(s, c); p.dataset.ancora = 'baixo'; } else p.dataset.ancora = 'centro';
      kicker(p, c);
      if (c.aspas) el('div', 'aspas', p, '“');
      el('div', 't-l sombra-t tit', p, fmt(c.citacao || c.titulo));
      apoio(p, c);
    },
    cta(s, c, p) {
      p.classList.add('centro');
      const palavra = (c.palavra || (c.variante === 'palavra' ? P.palavra_cta : '') || '').toUpperCase();
      if (palavra) {                  // uso futuro: pílula lime "Comenta PALAVRA"
        if (c.titulo) el('div', 't-m cta-t tit', p, fmt(c.titulo));
        el('div', 'cta-bt', p, `<span class="c1">${esc(c.verbo || 'Comenta')}</span><span class="c2">${esc(palavra)}</span>`);
      } else {                        // padrão do carrossel: "salva", sem palavra de DM
        const temMarca = /\*[^*]+\*/.test(c.texto || c.titulo || '');
        el('div', 'salvar' + (temMarca ? '' : ' lime-ic'), p, SALVAR);
        el('div', 't-l tit', p, fmt(c.texto || c.titulo || 'Salva pra fazer esta semana'));
      }
      apoio(p, c);
      if (c.raio_grande !== false) el('div', 'raio-g', s, RAIO);
      const arroba = c.arroba && c.arroba !== true ? c.arroba : (c.arroba !== false ? P.conta : '');
      if (arroba) el('div', 'arroba', s, esc(arroba));   // sem arroba inventada: vem do roteiro ou do job (entrada.conta)
    },
  };

  // título palavra por palavra (máscara de baixo para cima, como o gancho dos Reels); *lime* vale para o trecho marcado
  function palavras(txt) {
    const out = [];       // pontuação colada na palavra marcada (ex.: *IA*!) não vira palavra solta
    let fimEspaco = true;
    String(txt || '').split(/(\*[^*]+\*)/).forEach(seg => {
      if (!seg) return;
      const lime = /^\*.*\*$/.test(seg);
      const limpo = seg.replace(/\*/g, '');
      const ws = limpo.split(/\s+/).filter(Boolean);
      const colaIni = out.length > 0 && !fimEspaco && !/^\s/.test(limpo);
      ws.forEach((w, i) => out.push({ g: i === 0 && colaIni, h: `<span class="w"><span class="wi${lime ? ' lime' : ''}">${esc(w)}</span></span>` }));
      if (limpo.length) fimEspaco = /\s$/.test(limpo);
    });
    return out.map((o, i) => (i && !o.g ? ' ' : '') + o.h).join('');
  }

  function conversa(p, c) {
    const j = el('div', 'janela vidro', p);
    el('div', 'jn-top', j, `<div class="avatar">${esc(c.contato_sigla || 'CE')}</div><div><div class="nome">${esc(c.contato || 'Cliente exemplo')}</div>` +
      `<div class="status">${esc(c.contato_status || 'online')}</div></div><div class="jn-sp"></div>`);
    const m = el('div', 'msgs', j);
    (c.mensagens || []).forEach(x => {
      const w = el('div', 'mw ' + (x.de === 'cliente' ? 'cli' : 'emp'), m);
      if (x.rotulo) el('div', 'rot', w, esc(x.rotulo));
      const corpo = x.anexo ? `<div class="anexo">${DOC}<div class="an-n">${esc(x.anexo)}</div></div>` : fmt(x.texto);
      el('div', 'b', w, corpo + `<div class="meta">${esc(x.hora || '')}${x.de === 'cliente' ? '' : TIQUES}</div>`);
    });
  }

  // ---------- montagem ----------
  const slides = P.slides.map((c, i) => {
    const s = el('section', 'slide', document.body);
    s.dataset.tipo = c.tipo;
    const temFoto = (!!c._src && (c.tipo === 'capa' || c.tipo === 'cena')) || c.tipo === 'capa_video';
    fundo(s, i, temFoto);
    const p = el('div', 'pilha', s);
    const fn = TIPOS[c.tipo];
    if (!fn) throw new Error('tipo de slide desconhecido: ' + c.tipo);
    fn(s, c, p);
    if (c.alinhar === 'centro') p.classList.add('centro');
    cromo(s, i, P.slides.length, c);
    return { s, p, c };
  });

  function posicionar(o) {
    // caixas com altura livre (janela, lista, cartões) ganham altura em múltiplo de 8: o que vem abaixo cai na grade
    o.p.querySelectorAll(':scope > .janela, :scope > .lista, :scope > .ad').forEach(e => { e.style.height = ''; e.style.height = Math.ceil(e.getBoundingClientRect().height / 8) * 8 + 'px'; });
    // mede, posiciona e mede de novo: o balanceamento do título pode mudar o número de linhas depois de mover o bloco
    for (let k = 0; k < 4; k++) {
      const h = o.p.getBoundingClientRect().height;
      const anc = o.p.dataset.ancora || o.c.ancora || 'centro';
      let top;
      if (anc === 'baixo') top = Z1 - h;
      else if (anc === 'topo') top = Z0;
      else top = Z0 + (Z1 - Z0 - h) / 2 - (o.c.subir || 0);
      top = Math.max(Z0, g8(top));
      if (top + h > Z1 + 0.5) top = Math.floor((Z1 - h) / 8) * 8;   // nunca invade o fim da zona por arredondamento
      o.p.style.top = top + 'px';
      if (Math.abs(o.p.getBoundingClientRect().height - h) < 0.5) break;
    }
  }

  // ---------- capa em vídeo: estado da camada de cima no instante t (s) ----------
  const ease = x => 1 - Math.pow(1 - x, 3), easeIn = x => x * x * x;
  const cl = x => Math.max(0, Math.min(1, x));
  // Ciclo: o vídeo ABRE com o título inteiro (o 1º quadro é o que o grid e quem chega veem), o título sai, as palavras entram
  // de novo uma a uma e ficam resolvidas antes de o clipe acabar; o último quadro fica preso com o título inteiro.
  window.tempos = c => {
    const L = c.duracao || 3.6, n = String(c.titulo || '').replace(/\*/g, '').split(/\s+/).filter(Boolean).length;
    const sai = c.saida_em != null ? c.saida_em : (c._sai != null ? c._sai : 1.2);   // começa a sair (o renderizar.py calcula para o título resolver antes do fim do clipe)
    const entra = sai + 0.75;                                   // 0,5 s saindo + 0,25 s vazio
    const pronto = entra + (n - 1) * 0.11 + 0.5;                // última palavra assentada
    return { L, sai, entra, pronto };
  };
  window.renderAt = (i, t) => {
    const o = slides[i], c = o.c, T = tempos(c), stg = 0.11, dur = 0.5;
    const ws = [...o.s.querySelectorAll('.wi')];
    ws.forEach((w, k) => {
      const q = easeIn(cl((t - T.sai - k * 0.04) / 0.5));                  // saída
      const e = t < T.entra - 0.01 ? 1 : ease(cl((t - T.entra - k * stg) / dur));   // reentrada
      const vis = t < T.entra - 0.01 ? (1 - q) : e;
      const dy = t < T.entra - 0.01 ? -q * 24 : (1 - e) * 100;
      const bl = t < T.entra - 0.01 ? q * 10 : (1 - e) * 10;
      let tr = `translateY(${dy.toFixed(2)}%)`;
      if (w.classList.contains('lime') && t >= T.entra - 0.01) tr += ` scale(${(1.08 - 0.08 * ease(cl((t - T.entra - k * stg) / 0.27))).toFixed(4)})`;
      w.style.transform = tr;
      w.style.filter = `blur(${bl.toFixed(2)}px)`;
      w.style.opacity = vis.toFixed(3);
    });
    const kv = t < T.entra - 0.01 ? 1 - easeIn(cl((t - T.sai) / 0.5)) : ease(cl((t - T.entra) / 0.4));
    o.s.querySelectorAll('.kicker,.apoio').forEach(k => { k.style.opacity = kv.toFixed(3); });
    const g = o.s.querySelector('.grao');            // grão anda a cada quadro (grão parado sobre vídeo parece sujeira na tela)
    if (g) { const f = Math.round(t * 30); g.style.backgroundPosition = `${(f * 97) % 256}px ${(f * 53) % 256}px`; }
    return true;
  };

  window.mostrar = i => {
    slides.forEach((o, k) => o.s.classList.toggle('on', k === i));
    posicionar(slides[i]);
    return true;
  };

  window.pronto = (async () => {
    // os slides nascem escondidos, então o navegador não pede as fontes sozinho: carregar antes de medir
    // (sem isso o 1º slide mede com a fonte reserva e o título muda de linhas depois de posicionado)
    await Promise.all(['500 104px Montserrat', '400 40px Montserrat', '400 20px Plex', '500 24px Plex', '600 60px Plex']
      .map(f => document.fonts.load(f, 'ÁáãçÉê0123456789')));
    await document.fonts.ready;
    const faltam = ['500 16px Montserrat', '500 16px Plex'].filter(f => !document.fonts.check(f));
    if (faltam.length) throw new Error('fonte não carregou: ' + faltam.join(', '));
    await Promise.all([...document.images].map(im => im.complete ? 0 : new Promise(ok => { im.onload = ok; im.onerror = ok; })));
    const falhas = [...document.images].filter(im => !im.naturalWidth).map(im => im.src);
    if (falhas.length) throw new Error('imagem não carregou: ' + falhas.join(', '));
    return slides.length;
  })();

  // ---------- auditoria (medida no DOM) ----------
  window.auditar = i => {
    const o = slides[i];
    const sR = o.s.getBoundingClientRect();
    const res = { slide: i + 1, tipo: o.c.tipo, problemas: [], avisos: [], lime: [], textos: [], blocos: [] };
    const textos = [];
    const walker = document.createTreeWalker(o.s, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const t = walker.currentNode;
      if (!t.textContent.trim()) continue;
      const r = document.createRange(); r.selectNodeContents(t);
      const rects = [...r.getClientRects()];
      if (!rects.length) continue;
      const pe = t.parentElement, cs = getComputedStyle(pe);
      const box = rects.reduce((a, b) => ({ l: Math.min(a.l, b.left), t: Math.min(a.t, b.top), r: Math.max(a.r, b.right), b: Math.max(a.b, b.bottom) }), { l: 1e9, t: 1e9, r: -1e9, b: -1e9 });
      const ls = parseFloat(cs.letterSpacing) || 0, lh = parseFloat(cs.lineHeight) || (box.b - box.t);
      if (ls > 0) box.r -= ls;                       // o espaçamento depois da última letra não é tinta
      const meio = (box.t + box.b) / 2, nL = Math.max(1, rects.length > 1 ? Math.round((box.b - box.t) / lh) : 1);
      box.t = Math.max(box.t, meio - nL * lh / 2); box.b = Math.min(box.b, meio + nL * lh / 2);   // caixa de linha, não a área do glifo
      textos.push({ txt: t.textContent.trim().slice(0, 60), ...box, px: parseFloat(cs.fontSize), peso: parseInt(cs.fontWeight), fam: cs.fontFamily, cor: cs.color, pe });
    }
    const ehCromo = pe => pe.closest('.num-p,.raio-p,.conta-p,.arroba');
    // rótulos em caixa alta (antes em Plex Mono, hoje Montserrat): pequenos de propósito, não contam no aviso de miniatura
    const ROTULOS = '.num-p,.conta-p,.kicker,.selo,.fonte,.rot,.status,.meta,.li .n,.ad .r,.avatar,.arroba';
    textos.forEach(x => {
      res.textos.push({ txt: x.txt, l: Math.round(x.l), t: Math.round(x.t), r: Math.round(x.r), b: Math.round(x.b), px: x.px });
      const margem = x.pe.closest('.numero') ? 88 : 96;
      if (x.l < margem - 0.5 || x.r > 1080 - margem + 0.5) res.problemas.push(`texto fora da margem lateral (${Math.round(x.l)}–${Math.round(x.r)}): "${x.txt}"`);
      if (!ehCromo(x.pe) && (x.t < Z0 - 1 || x.b > Z1 + 1)) res.problemas.push(`texto fora da zona y ${Z0}–${Z1} (${Math.round(x.t)}–${Math.round(x.b)}): "${x.txt}"`);
      if (x.fam.includes('Montserrat') && x.peso > 500) res.problemas.push(`Montserrat com peso ${x.peso} (máx. 500): "${x.txt}"`);
      if (x.fam.includes('Montserrat') && x.px < 32 && !x.pe.closest(ROTULOS)) res.avisos.push(`texto Montserrat pequeno (${x.px}px) para miniatura: "${x.txt}"`);
    });
    // cortes: algum elemento de texto com conteúdo maior que a caixa
    o.s.querySelectorAll('.pilha *').forEach(e => {
      if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflow !== 'visible') res.problemas.push('conteúdo cortado em .' + e.className);
    });
    const pr = o.p.getBoundingClientRect();
    if (pr.right > 984.5 || pr.left < 95.5 || pr.top < Z0 - 0.5 || pr.bottom > Z1 + 0.5) res.problemas.push(`bloco de conteúdo fora da zona: ${Math.round(pr.left)},${Math.round(pr.top)}–${Math.round(pr.right)},${Math.round(pr.bottom)}`);
    // lime: cor de texto, fundo, borda ou preenchimento
    o.s.querySelectorAll('*').forEach(e => {
      const cs = getComputedStyle(e);
      const temTexto = [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
      // um trecho lime de várias palavras (capa em vídeo) conta uma vez só
      if (cs.color === LIME && temTexto && !(e.classList.contains('wi') && e.parentElement.previousElementSibling && e.parentElement.previousElementSibling.querySelector('.wi.lime'))) res.lime.push('texto: ' + e.textContent.trim().slice(0, 30));
      if (cs.backgroundColor === LIME) res.lime.push('fundo: .' + e.className);
      if (['Top', 'Right', 'Bottom', 'Left'].some(l => cs['border' + l + 'Color'] === LIME && parseFloat(cs['border' + l + 'Width']) > 0)) res.lime.push('borda: .' + e.className);
      if (e instanceof SVGElement && e.tagName !== 'svg' && (cs.fill === LIME || cs.stroke === LIME)) res.lime.push('svg: ' + (e.closest('div') || {}).className);
    });
    if (res.lime.length > 1) res.problemas.push('mais de um lime na tela: ' + res.lime.join(' | '));
    if (res.lime.length === 0) res.avisos.push('nenhum lime neste slide');
    // grade: topo, esquerda e line-height dos blocos em múltiplo de 8
    o.p.querySelectorAll(':scope > *').forEach(e => {
      const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
      const b = { cls: e.className, l: +(r.left - sR.left).toFixed(1), t: +(r.top - sR.top).toFixed(1), w: +r.width.toFixed(1), h: +r.height.toFixed(1), lh: cs.lineHeight };
      res.blocos.push(b);
      if (b.t % 8 !== 0) res.avisos.push(`topo fora da grade de 8 (${b.t}) em .${b.cls}`);
      const esperado = e.classList.contains('numero') ? 88 : 96;   // .numero: compensação óptica da lateral do glifo
      if (!o.p.classList.contains('centro') && b.l !== esperado) res.problemas.push(`margem esquerda ${b.l} (esperado ${esperado}) em .${b.cls}`);
      if (o.p.classList.contains('centro') && Math.abs(b.l + b.w / 2 - 540) > 1) res.problemas.push(`fora do eixo central (centro ${b.l + b.w / 2}) em .${b.cls}`);
      const lh = parseFloat(cs.lineHeight);
      if (lh && lh % 8 !== 0) res.avisos.push(`line-height ${lh} fora da grade em .${b.cls}`);
    });
    // título: balanceamento — uma linha com uma só palavra (viúva) vira aviso
    o.s.querySelectorAll('.tit').forEach(t => {
      const lh = parseFloat(getComputedStyle(t).lineHeight), linhas = Math.round(t.getBoundingClientRect().height / lh);
      res.blocos.push({ cls: 'linhas-titulo', n: linhas });
    });
    // rosto: nenhum texto pode cobrir o retângulo do rosto (em px do slide)
    if (o.c.rosto) {
      const [rx, ry, rw, rh] = o.c.rosto;
      textos.forEach(x => {
        if (ehCromo(x.pe)) return;
        if (x.l < rx + rw && x.r > rx && x.t < ry + rh && x.b > ry) res.problemas.push(`texto sobre o rosto: "${x.txt}"`);
      });
    }
    return res;
  };
})();
