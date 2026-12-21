/* Content Machine · kit de abas (window.CMABAS) + aba "Processo".
   PADRÃO: ver PADRAO-ABAS.md (estrutura de página, componentes, estados, responsivo, acessibilidade). Processo e Planejamento usam este kit.
   POR QUE o kit mora aqui: o servidor só entrega os arquivos da lista ESTATICOS (servidor.py); um abas.css ou abas.js novo cairia no index.html.
   Este arquivo é carregado ANTES de estrategia.js (que traz a aba Planejamento e usa window.CMABAS).

   DADOS: todo texto específico (etapas, fichas, gates, pendências, histórico, config do Planejamento) vem de processo-dados.json
   (GET /processo-dados, relido a cada 30 s com a aba aberta). Nome e handle vêm de window.CM_CONFIG (cm-config.js).
   VIVO: contagem por etapa, cards por etapa e jobs em andamento saem de D (o /api que o painel já relê a cada 3 s).
   Rota: #processo, #processo/<formato> (reels, carrosseis, linkedin) e #processo/<formato>/<etapa>. */
(function () {
  "use strict";
  var K = window.CMABAS = window.CMABAS || {};

  /* ============================== KIT: utilidades ============================== */
  K.esc = function (s) { return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); };
  var esc = K.esc;
  K.cfg = function () {
    var c = window.CM_CONFIG || {}, p = c.perfil || {};
    return { nome: p.apresentador || p.nome || "o autor", handle: p.handle || "@perfil" };
  };
  /* {nome} e {handle} dos textos do JSON; no começo da frase a primeira letra fica maiúscula. */
  K.subst = function (t) {
    var c = K.cfg(), s = String(t == null ? "" : t), ini = s.indexOf("{nome}") === 0;
    s = s.replace(/\{nome\}/g, c.nome).replace(/\{handle\}/g, c.handle);
    return ini ? s.charAt(0).toUpperCase() + s.slice(1) : s;
  };
  K.dado = function () { return typeof D !== "undefined" ? D : null; };   // D = /api do painel (index.html)
  K.hora = function () { var t = new Date(); return ("0" + t.getHours()).slice(-2) + ":" + ("0" + t.getMinutes()).slice(-2); };
  K.rota = function () { var p = location.hash.replace(/^#/, "").split("/"); return { aba: p[0] || "", sub: p[1] || "", sub2: p[2] || "" }; };
  K.semNum = function (n) { return String(n || "").replace(/^[\d.]+\s*-\s*/, ""); };

  /* ============================== KIT: ícones de traço (grade 24, traço 1.75, pontas redondas) ============================== */
  var IC = {
    idea: "M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5c.8.8 1 1.5 1 2.5h6c0-1 .2-1.7 1-2.5A6 6 0 0 0 12 3z",
    doc: "M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8zM14 3v5h5M9 13h6M9 17h6",
    mic: "M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM5 11a7 7 0 0 0 14 0M12 18v3",
    film: "M3 6h13a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1zM17 10l5-3v10l-5-3",
    image: "M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zM8.5 10a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3zM21 15l-5-5L5 21",
    shield: "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6zM8.5 12l2.5 2.5 4.5-5",
    globe: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM3 12h18M12 3c2.5 2.7 3.8 5.7 3.8 9S14.5 18.3 12 21c-2.5-2.7-3.8-5.7-3.8-9S9.5 5.7 12 3z",
    chat: "M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12zM8.5 11h7M8.5 14h4",
    flask: "M9 3h6M10 3v6l-5.5 9.5A1.5 1.5 0 0 0 5.8 21h12.4a1.5 1.5 0 0 0 1.3-2.5L14 9V3M7.5 15h9",
    x: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM9 9l6 6M15 9l-6 6",
    trend: "M3 17l6-6 4 4 8-8M15 7h6v6",
    check: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM8 12.5l3 3 5-6",
    calendar: "M5 5h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2zM3 10h18M8 3v4M16 3v4",
    layers: "M12 3l9 5-9 5-9-5zM3 13l9 5 9-5",
    list: "M4 6h2M4 12h2M4 18h2M10 6h10M10 12h10M10 18h10",
    type: "M5 6V4h14v2M12 4v16M9 20h6",
    sparkle: "M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z",
    clock: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5l3 2",
    user: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21a8 8 0 0 1 16 0",
    bot: "M6 8h12a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2zM12 8V4M9 13v1M15 13v1",
    alert: "M12 3l10 18H2zM12 10v5M12 18h.01",
    arrow: "M5 12h14M13 6l6 6-6 6",
    chevron: "M9 6l6 6-6 6",
    refresh: "M21 12a9 9 0 1 1-3-6.7L21 8M21 3v5h-5",
    inbox: "M3 13l3-8h12l3 8M3 13v6h18v-6M3 13h5l1 3h6l1-3h5",
    left: "M15 6l-6 6 6 6",
    right: "M9 6l6 6-6 6",
    lightbulb: "M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5c.8.8 1 1.5 1 2.5h6c0-1 .2-1.7 1-2.5A6 6 0 0 0 12 3z"
  };
  K.IC = IC;
  K.icone = function (n, s, extra) {
    s = s || 16;
    return '<svg width="' + s + '" height="' + s + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"' + (extra || "") + '><path d="' + (IC[n] || IC.doc) + '"/></svg>';
  };

  /* ============================== KIT: CSS do padrão (injetado uma vez) ============================== */
  var CSS = [
    /* página: índice lateral só em tela larga; uma coluna abaixo de 1100 px */
    "body:not([data-aba=processo]) .so-processo{display:none!important}",
    ".proc,.estr{flex:1;min-height:0;overflow-y:auto;scroll-behavior:smooth}",
    ".proc::-webkit-scrollbar,.estr::-webkit-scrollbar{width:8px}.proc::-webkit-scrollbar-thumb,.estr::-webkit-scrollbar-thumb{background:var(--border-strong);border-radius:var(--r-full)}",
    ".ab-wrap{display:grid;grid-template-columns:208px minmax(0,1080px);gap:48px;justify-content:center;padding:40px 24px 96px}",
    ".ab-main{min-width:0;font:400 14px/22px var(--sans);color:var(--ink-2)}",
    ".ab-indice{position:sticky;top:40px;align-self:start;display:flex;flex-direction:column;gap:2px;max-height:calc(100vh - 136px);overflow-y:auto}",
    ".ab-indice .kicker{margin-bottom:8px}",
    ".ab-indice a{display:block;padding:6px 0 6px 12px;border-left:1px solid var(--border);font:400 13px/18px var(--sans);color:var(--ink-3);text-decoration:none}",
    ".ab-indice a:hover{color:var(--ink)}.ab-indice a.on{color:var(--ink);border-left-color:var(--ink)}",
    ".ab-chips{display:none}",
    /* cabeçalho */
    ".ab-cab{padding-bottom:24px;margin-bottom:24px;border-bottom:1px solid var(--border)}",
    ".ab-cab h1{margin:8px 0 12px;font:500 32px/40px var(--sans);letter-spacing:-.02em;color:var(--ink)}",
    ".ab-lead{margin:0;font:400 15px/24px var(--sans);color:var(--ink-2);max-width:720px}",
    ".ab-meta{display:flex;flex-wrap:wrap;align-items:center;gap:8px 24px;margin-top:16px}",
    ".ab-vivo{display:inline-flex;align-items:center;gap:8px;font:400 12px/16px var(--sans);color:var(--ink-3)}",
    ".ab-vivo i{width:6px;height:6px;border-radius:50%;background:var(--accent)}.ab-vivo.off i{background:var(--warning)}",
    /* seletor (formato, visão) */
    ".ab-seg{display:inline-flex;flex-wrap:wrap;gap:0;border:1px solid var(--border-strong);border-radius:var(--r-sm);overflow:hidden}",
    ".ab-seg a,.ab-seg button{display:inline-flex;align-items:center;gap:8px;padding:8px 16px;min-height:36px;background:none;border:0;border-left:1px solid var(--border-strong);border-radius:0;font:500 13px/18px var(--sans);color:var(--ink-3);text-decoration:none;cursor:pointer;white-space:nowrap}",
    ".ab-seg a:first-child,.ab-seg button:first-child{border-left:0}",
    ".ab-seg a:hover,.ab-seg button:hover{color:var(--ink)}",
    ".ab-seg [aria-current=page],.ab-seg [aria-pressed=true]{background:var(--surface-2);color:var(--ink)}",
    ".ab-seg a:focus-visible,.ab-seg button:focus-visible{outline:2px solid var(--focus);outline-offset:-2px}",
    /* seções */
    ".ab-sec{margin:0 0 56px}.ab-sec>h2{margin:0 0 8px;font:500 22px/28px var(--sans);letter-spacing:-.015em;color:var(--ink);scroll-margin-top:24px}",
    ".ab-sec>h2 .ab-tag{margin-left:12px}",
    ".ab-sub{margin:0 0 24px;font:400 14px/20px var(--sans);color:var(--ink-3);max-width:720px}",
    ".ab-sec h3{margin:24px 0 12px;font:500 15px/22px var(--sans);color:var(--ink)}",
    ".ab-tag{display:inline-block;font:500 10px/14px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--ink-3);border:1px solid var(--border-strong);border-radius:var(--r-xs);padding:1px 5px;vertical-align:middle}",
    /* faixa de números */
    ".ab-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));border:1px solid var(--border);border-radius:var(--r-md);margin:0 0 40px;overflow:hidden}",
    ".ab-kpi{padding:16px;border-left:1px solid var(--border);min-width:0}.ab-kpi:first-child{border-left:0}",
    ".ab-kpi b{display:block;font:500 28px/36px var(--mono);font-variant-numeric:tabular-nums;color:var(--ink)}.ab-kpi.zero b{color:var(--ink-3)}",
    ".ab-kpi span{display:block;font:500 10px/14px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--ink-3)}",
    /* cartão plano */
    ".ab-card{background:var(--surface-1);border:1px solid var(--border);border-radius:var(--r-md);padding:24px}",
    ".ab-nota{margin:0 0 16px;padding:4px 0 4px 16px;border-left:2px solid var(--border-strong);color:var(--ink-2)}",
    /* tabela */
    ".ab-tabela{overflow-x:auto;margin:0 0 16px;-webkit-overflow-scrolling:touch}.ab-tabela::-webkit-scrollbar{height:8px}.ab-tabela::-webkit-scrollbar-thumb{background:var(--border-strong);border-radius:var(--r-full)}",
    ".ab-tabela table{width:100%;border-collapse:collapse;font:400 13px/20px var(--sans);min-width:640px}",
    ".ab-tabela th{text-align:left;padding:8px 16px 8px 0;font:500 10px/16px var(--mono);letter-spacing:.10em;text-transform:uppercase;color:var(--ink-3);border-bottom:1px solid var(--border-strong);white-space:nowrap}",
    ".ab-tabela td{padding:10px 16px 10px 0;vertical-align:top;border-bottom:1px solid var(--border);color:var(--ink-2)}",
    ".ab-tabela th:last-child,.ab-tabela td:last-child{padding-right:0}",
    ".ab-tabela td.n{font:500 13px/20px var(--mono);color:var(--ink);white-space:nowrap}.ab-tabela td.q{color:var(--ink)}",
    ".ab-tabela tr.dia td{border-top:1px solid var(--border-strong)}",
    /* selo, chip, botão */
    ".ab-selo{display:inline-flex;align-items:center;gap:6px;font:500 10px/14px var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--ink-2);border:1px solid var(--border-strong);border-radius:var(--r-xs);padding:2px 6px;white-space:nowrap}",
    ".ab-selo.autor{color:var(--ink);border-color:var(--ink-2)}.ab-selo.na{border-style:dashed;color:var(--ink-3)}",
    ".ab-chip{display:inline-flex;align-items:center;gap:6px;padding:3px 8px;background:none;border:1px solid var(--border-strong);border-radius:var(--r-sm);font:500 12px/16px var(--mono);color:var(--ink-2);cursor:pointer}",
    ".ab-chip:hover{color:var(--ink);border-color:var(--border-control)}.ab-chip:focus-visible{outline:2px solid var(--focus);outline-offset:2px}",
    ".ab-chip.mais{border-style:dashed;cursor:default;color:var(--ink-3)}",
    ".ab-btn{display:inline-flex;align-items:center;gap:8px;padding:8px 16px;min-height:36px;background:none;border:1px solid var(--border-strong);border-radius:var(--r-sm);font:500 13px/18px var(--sans);color:var(--ink-2);cursor:pointer;text-decoration:none}",
    ".ab-btn:hover{color:var(--ink);border-color:var(--border-control)}.ab-btn:focus-visible{outline:2px solid var(--focus);outline-offset:2px}",
    /* listas */
    ".ab-lista{margin:0;padding:0;list-style:none}",
    ".ab-lista li{display:flex;gap:12px;padding:10px 0;border-top:1px solid var(--border)}.ab-lista li:first-child{border-top:0}",
    ".ab-lista svg{flex:none;margin-top:3px;color:var(--ink-3)}.ab-lista li>div{min-width:0}.ab-lista b{display:block;font-weight:500;color:var(--ink)}.ab-lista span{color:var(--ink-3)}",
    ".ab-dois{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:0 48px}.ab-dois h3:first-child{margin-top:0}",
    /* estados: vazio, erro, carregando */
    ".ab-estado{display:flex;flex-direction:column;align-items:flex-start;gap:8px;padding:32px 24px;border:1px dashed var(--border-strong);border-radius:var(--r-md);color:var(--ink-3)}",
    ".ab-estado svg{color:var(--ink-3)}.ab-estado b{font:500 15px/22px var(--sans);color:var(--ink)}.ab-estado p{margin:0;max-width:560px}",
    ".ab-estado.erro{border-style:solid;border-color:var(--warning)}.ab-estado.erro svg{color:var(--warning)}",
    ".ab-skel{height:12px;border-radius:var(--r-xs);background:var(--surface-2);margin:0 0 12px;animation:abp 1.2s var(--ease) infinite alternate}",
    "@keyframes abp{from{opacity:.4}to{opacity:1}}",
    /* detalhes recolhíveis */
    ".ab-det{border:1px solid var(--border);border-radius:var(--r-md);background:var(--surface-1)}",
    ".ab-det>summary{display:flex;align-items:center;gap:12px;padding:16px 24px;cursor:pointer;list-style:none;font:500 15px/22px var(--sans);color:var(--ink)}",
    ".ab-det>summary::-webkit-details-marker{display:none}.ab-det>summary:before{content:\"\";width:6px;height:6px;border-right:1.75px solid var(--ink-3);border-bottom:1.75px solid var(--ink-3);transform:rotate(-45deg);transition:transform var(--dur-2) var(--ease)}",
    ".ab-det[open]>summary:before{transform:rotate(45deg)}.ab-det>summary:focus-visible{outline:2px solid var(--focus);outline-offset:2px}",
    ".ab-det-c{padding:0 24px 24px}",
    "@media(prefers-reduced-motion:reduce){.proc,.estr{scroll-behavior:auto}.ab-skel{animation:none}.ab-det>summary:before{transition:none}}",

    /* ---- Processo: mapa do fluxo ---- */
    ".ab-legenda{display:flex;flex-wrap:wrap;gap:8px 24px;margin:0 0 16px;font:400 12px/16px var(--sans);color:var(--ink-3)}",
    ".ab-legenda span{display:inline-flex;align-items:center;gap:8px}.ab-legenda i{width:24px;height:12px;border-radius:var(--r-xs);border:1px solid var(--border-strong);display:inline-block}",
    ".ab-legenda i.autor{border:2px solid var(--ink-2)}.ab-legenda i.na{border-style:dashed}",
    ".ab-fluxo{display:flex;flex-direction:column}",
    ".ab-lane{position:relative;padding:0}.ab-lane+.ab-lane{margin-top:32px}",
    ".ab-lane+.ab-lane:before{content:\"\";position:absolute;left:24px;top:-24px;height:16px;border-left:1px solid var(--border-strong)}",
    ".ab-lane-t{margin:0 0 8px}",
    ".ab-fila{display:flex;flex-wrap:wrap;gap:8px 0;list-style:none;margin:0;padding:0}",
    ".ab-fila>li{display:flex;align-items:stretch;flex:1 1 150px;min-width:0;max-width:216px}",
    ".ab-seta{flex:none;display:grid;place-items:center;width:24px;color:var(--ink-3)}",
    ".ab-no{flex:1;display:grid;grid-template-columns:auto 1fr auto;grid-template-areas:\"n t c\" \"m m m\";gap:4px 8px;align-items:baseline;padding:12px;border:1px solid var(--border-strong);border-radius:var(--r-md);background:var(--surface-1);color:var(--ink);text-decoration:none;min-width:0}",
    ".ab-no:hover{background:var(--surface-2)}.ab-no:focus-visible{outline:2px solid var(--focus);outline-offset:2px}",
    ".ab-no.autor{border:2px solid var(--ink-2);padding:11px}.ab-no.na{border-style:dashed}",
    ".ab-no-n{grid-area:n;font:500 12px/18px var(--mono);color:var(--ink-3);font-variant-numeric:tabular-nums}",
    ".ab-no-t{grid-area:t;font:500 14px/18px var(--sans);min-width:0;overflow-wrap:anywhere}",
    ".ab-no-c{grid-area:c;font:500 16px/18px var(--mono);font-variant-numeric:tabular-nums}.ab-no-c.zero{color:var(--ink-3)}",
    ".ab-no-m{grid-area:m;font:500 10px/14px var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--ink-3)}",
    ".ab-fork{display:grid;grid-template-columns:auto minmax(0,1fr);gap:0;align-items:center}",
    ".ab-fork>.ab-fila{flex-wrap:nowrap}.ab-fork>.ab-fila>li{flex:0 0 190px;max-width:none}",
    ".ab-ramos{display:flex;flex-direction:column;gap:16px;border-left:1px solid var(--border-strong);padding-left:0;margin-left:0}",
    ".ab-ramo{position:relative;padding-left:32px}.ab-ramo:before{content:\"\";position:absolute;left:0;top:50%;width:24px;border-top:1px solid var(--border-strong)}",
    ".ab-ramo-r{display:block;margin:0 0 6px;font:500 10px/14px var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--ink-3)}",
    ".ab-regra3{margin:24px 0 0;padding:16px 24px;border:1px solid var(--border-strong);border-radius:var(--r-md);background:var(--surface-1)}.ab-regra3 p{margin:0 0 8px;color:var(--ink-2)}.ab-regra3 .kicker{color:var(--ink)}",
    ".ab-passos{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 0;padding:0;list-style:none;counter-reset:p}.ab-passos li{counter-increment:p;padding:4px 10px;border:1px solid var(--border-strong);border-radius:var(--r-full);font:500 12px/16px var(--sans);color:var(--ink-2)}.ab-passos li:before{content:counter(p) \". \";color:var(--ink-3)}",
    ".ab-aux{margin:24px 0 0;font:400 13px/20px var(--sans);color:var(--ink-3)}.ab-aux b{font-weight:500;color:var(--ink-2)}",
    /* ficha da etapa (padrão único) */
    ".ab-fichas{display:flex;flex-direction:column;gap:24px}",
    ".ab-ficha{padding:0;overflow:hidden;scroll-margin-top:24px}",
    ".ab-ficha-cab{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;padding:16px 24px;border-bottom:1px solid var(--border)}",
    ".ab-ficha-cab h3{margin:0;font:500 18px/26px var(--sans);color:var(--ink)}",
    ".ab-num{font:500 13px/20px var(--mono);font-variant-numeric:tabular-nums;color:var(--ink-3);min-width:24px}",
    ".ab-ficha-cab .ab-cont{margin-left:auto;font:500 12px/16px var(--mono);font-variant-numeric:tabular-nums;color:var(--ink-2)}",
    ".ab-ficha-corpo{display:grid;grid-template-columns:minmax(0,340px) minmax(0,1fr);gap:32px;padding:24px}",
    ".ab-ilu{margin:0;border:1px solid var(--border);border-radius:var(--r-md);background:var(--surface-0);overflow:hidden;align-self:start}.ab-ilu svg{display:block;width:100%;height:auto}",
    ".ab-svg text{font-family:var(--sans)}",
    ".ab-campos{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px 24px;margin:0}",
    ".ab-campos>div{min-width:0}.ab-campos .cheio{grid-column:1/-1}",
    ".ab-campos dt{font:500 10px/14px var(--mono);letter-spacing:.10em;text-transform:uppercase;color:var(--ink-3);margin:0 0 4px}",
    ".ab-campos dd{margin:0;font:400 14px/22px var(--sans);color:var(--ink-2)}.ab-campos .cheio dd{color:var(--ink)}",
    ".ab-ficha-pe{display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:12px 24px;border-top:1px solid var(--border);font:400 12px/16px var(--sans);color:var(--ink-3)}",
    ".ab-andamento td.s{font:500 11px/16px var(--mono);letter-spacing:.06em;text-transform:uppercase;white-space:nowrap}",

    /* ---- responsivo ---- */
    "@media(max-width:1100px){.ab-wrap{grid-template-columns:minmax(0,1fr);gap:0;padding:24px 16px 80px}.ab-indice{display:none}",
    ".ab-chips{display:flex;gap:8px;overflow-x:auto;margin:0 0 24px;padding:0 0 4px;-webkit-overflow-scrolling:touch}.ab-chips a{flex:none;padding:6px 12px;border:1px solid var(--border-strong);border-radius:var(--r-full);font:500 12px/16px var(--sans);color:var(--ink-2);text-decoration:none;white-space:nowrap}",
    ".ab-chips a:hover{color:var(--ink)}.ab-chips a:focus-visible{outline:2px solid var(--focus);outline-offset:2px}}",
    "@media(max-width:900px){.ab-ficha-corpo{grid-template-columns:minmax(0,1fr);gap:24px}.ab-ilu{max-width:480px}",
    ".ab-fork{grid-template-columns:minmax(0,1fr);gap:16px}.ab-fork>.ab-fila>li{flex:1 1 190px}}",
    "@media(max-width:700px){.ab-cab h1{font-size:26px;line-height:34px}.ab-card{padding:16px}.ab-ficha-cab,.ab-ficha-corpo,.ab-ficha-pe{padding-left:16px;padding-right:16px}.ab-campos{grid-template-columns:minmax(0,1fr)}",
    ".ab-fila{flex-direction:column;gap:0}.ab-fila>li{flex:none;max-width:none;flex-direction:column}.ab-seta{width:auto;height:24px;transform:rotate(90deg)}",
    ".ab-fork>.ab-fila>li{flex:none}.ab-ramo{padding-left:16px}.ab-ramo:before{width:12px}",
    ".ab-lane+.ab-lane:before{left:12px}.ab-seg{width:100%}.ab-seg a,.ab-seg button{flex:1;justify-content:center;padding:8px 8px}",
    ".ab-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.ab-kpi:nth-child(odd){border-left:0}.ab-kpi:nth-child(n+3){border-top:1px solid var(--border)}.ab-kpi b{font-size:22px;line-height:30px}}"
  ].join("\n");
  K.css = function () {
    if (document.getElementById("ab-css")) return;
    var s = document.createElement("style"); s.id = "ab-css"; s.textContent = CSS; document.head.appendChild(s);
  };

  /* ============================== KIT: componentes ============================== */
  K.estado = function (tipo, titulo, texto, acao) {
    var ic = tipo === "erro" ? "alert" : tipo === "carregando" ? "clock" : "inbox";
    return '<div class="ab-estado ' + tipo + '" role="' + (tipo === "erro" ? "alert" : "status") + '">' + K.icone(ic, 24) + "<b>" + esc(titulo) + "</b>" + (texto ? "<p>" + esc(texto) + "</p>" : "") + (acao || "") + "</div>";
  };
  K.carregando = function () { return '<div role="status" aria-live="polite"><div class="ab-skel" style="width:40%"></div><div class="ab-skel" style="width:90%"></div><div class="ab-skel" style="width:75%"></div><span class="ab-tag">Carregando</span></div>'; };
  K.cabecalho = function (kicker, titulo, lead, meta) {
    return '<header class="ab-cab"><p class="kicker">' + esc(kicker) + "</p><h1>" + esc(titulo) + '</h1><p class="ab-lead">' + esc(lead) + "</p>" + (meta ? '<div class="ab-meta">' + meta + "</div>" : "") + "</header>";
  };
  K.vivo = function (ok, hora, msgOff) {
    return ok ? '<span class="ab-vivo"><i></i>Ao vivo, atualizado às ' + esc(hora) + "</span>" : '<span class="ab-vivo off"><i></i>' + esc(msgOff || "Sem conexão com o painel") + "</span>";
  };
  K.seg = function (itens, atual, rotulo) {   // itens: [[id, rótulo, href]]
    return '<nav class="ab-seg" aria-label="' + esc(rotulo) + '">' + itens.map(function (i) { return '<a href="' + esc(i[2]) + '"' + (i[0] === atual ? ' aria-current="page"' : "") + ">" + esc(i[1]) + "</a>"; }).join("") + "</nav>";
  };
  K.lista = function (itens) { return '<ul class="ab-lista">' + itens.map(function (t) { return "<li>" + K.icone("check", 16) + "<div>" + esc(K.subst(t)) + "</div></li>"; }).join("") + "</ul>"; };
  K.pendencias = function (arr, icone) { return '<ul class="ab-lista">' + arr.map(function (p) { return "<li>" + K.icone(icone || "clock", 16) + "<div><b>" + esc(K.subst(p.t)) + "</b><span>" + esc(K.subst(p.d)) + "</span></div></li>"; }).join("") + "</ul>"; };
  /* índice lateral + faixa de atalhos (mobile). secs: [[id, título]]; hrefBase: hash que não muda a rota. */
  K.indice = function (secs, hrefBase, rotulo) {
    var l = secs.map(function (s) { return '<a href="' + esc(hrefBase) + '" data-alvo="' + s[0] + '">' + esc(s[1]) + "</a>"; }).join("");
    return { lateral: '<nav class="ab-indice" aria-label="' + esc(rotulo) + '"><span class="kicker">Nesta página</span>' + l + "</nav>", chips: '<nav class="ab-chips" aria-label="' + esc(rotulo) + '">' + l + "</nav>" };
  };
  K.ligarIndice = function (raiz, box) {
    [].forEach.call(raiz.querySelectorAll("[data-alvo]"), function (a) {
      a.addEventListener("click", function (ev) { ev.preventDefault(); var el = document.getElementById(a.dataset.alvo); if (el) el.scrollIntoView({ behavior: "smooth", block: "start" }); });
    });
    K.marcarIndice(raiz, box);
  };
  K.marcarIndice = function (raiz, box) {
    var links = [].slice.call(raiz.querySelectorAll(".ab-indice a")); if (!box || !links.length) return;
    var topo = box.getBoundingClientRect().top + 64, atual = links[0];
    links.forEach(function (a) { var h = document.getElementById(a.dataset.alvo); if (h && h.getBoundingClientRect().top <= topo) atual = a; });
    links.forEach(function (a) { a.classList.toggle("on", a === atual); });
  };
  /* dados do painel (cache curto, compartilhado pelas abas) */
  var _cacheDados = null, _cacheT = 0;
  K.dados = function (forcar) {
    if (!forcar && _cacheDados && Date.now() - _cacheT < 8000) return _cacheDados;
    _cacheT = Date.now();
    _cacheDados = fetch("/processo-dados?" + Date.now(), { cache: "no-store" }).then(function (r) { if (!r.ok) throw new Error("http " + r.status); return r.json(); })
      .then(function (j) { if (j && j.erro) throw new Error(j.erro); return j; })
      .catch(function (e) { _cacheDados = null; throw e; });
    return _cacheDados;
  };
  K.abrirCard = function (id) { if (typeof irCard === "function") irCard(id); else location.hash = "#producao"; };
  K.clicarCards = function (raiz) {
    raiz.addEventListener("click", function (ev) { var b = ev.target.closest("[data-card]"); if (b) K.abrirCard(b.getAttribute("data-card")); });
  };
  K.esteira = function (id) { var d = K.dado(); return d && (d.esteiras || []).filter(function (e) { return e.id === id; })[0]; };
  K.nomeColuna = function (esteira, col) {
    var e = K.esteira(esteira), c = e && (e.colunas || []).filter(function (x) { return x.id === col; })[0];
    return c ? K.semNum(c.nome) : col;
  };
  K.cardsDe = function (esteira) { var d = K.dado(); return ((d && d.reels) || []).filter(function (r) { return (r.esteira || "reels") === esteira; }); };

  /* ============================== Processo: ilustração por etapa (molde 640 x 360) ============================== */
  var INK = "var(--ink)", S2 = "var(--ink-2)", S3 = "var(--ink-3)", AC = "var(--accent)", FILL = "var(--surface-2)", BR = "var(--border-strong)";
  function grande(n, x, y, s, sw) { return '<g transform="translate(' + x + " " + y + ") scale(" + s + ')" stroke-width="' + (sw || 1.4) + '"><path d="' + (IC[n] || IC.doc) + '"/></g>'; }
  function peq(n, x, y, s) { return '<g transform="translate(' + x + " " + y + ") scale(" + (s / 24) + ')" stroke-width="2"><path d="' + (IC[n] || IC.doc) + '"/></g>'; }
  function montanha(x, y) { return '<path d="M' + (x + 8) + " " + (y + 66) + "l14-18 12 12 8-8 8 14\"/>"; }
  var MOTIVO = {
    doc: function () { return '<rect x="36" y="8" width="104" height="160" rx="8"/><path d="M56 44h64M56 66h64M56 88h44M56 110h64M56 132h30"/>'; },
    wave: function () { var h = [24, 56, 88, 48, 112, 72, 40, 96, 64, 32, 16], s = ""; h.forEach(function (v, i) { s += "M" + (20 + i * 13.6) + " " + (88 - v / 2) + "v" + v; }); return '<path stroke-width="6" d="' + s + '"/>'; },
    film: function () { var s = ""; for (var i = 0; i < 3; i++) s += '<rect x="' + (6 + i * 56) + '" y="44" width="52" height="88" rx="4"/>'; return s + '<path d="M72 76l24 12-24 12z"/><path stroke="' + S3 + '" stroke-dasharray="2 10" d="M6 30h164M6 146h164"/>'; },
    timeline: function () { return '<rect x="10" y="40" width="90" height="24" rx="4"/><rect x="52" y="76" width="108" height="24" rx="4"/><rect x="10" y="112" width="64" height="24" rx="4"/><rect x="84" y="112" width="78" height="24" rx="4"/><path stroke="' + INK + '" d="M110 12v150"/><path stroke="' + INK + '" fill="' + INK + '" d="M103 12h14l-7 9z"/>'; },
    frame: function () { var s = ""; for (var i = 0; i < 3; i++) { var x = 8 + i * 58; s += '<rect x="' + x + '" y="40" width="52" height="80" rx="4"/>' + montanha(x, 40) + '<text x="' + (x + 26) + '" y="150" font-size="16" fill="' + S3 + '" stroke="none" text-anchor="middle">' + "ABC".charAt(i) + "</text>"; } return s + '<rect x="62" y="36" width="60" height="88" rx="6" stroke="' + INK + '"/>'; },
    gate: function () { return grande("shield", 24, 16, 5.6, 1.1); },
    globe: function () { return '<rect x="8" y="8" width="160" height="26" rx="13"/><path d="M26 21h60"/>' + grande("globe", 34, 50, 4.6, 1.2); },
    flow: function () { return '<circle cx="24" cy="70" r="22"/><circle cx="88" cy="70" r="22"/><circle cx="152" cy="70" r="22"/><path d="M46 70h20M110 70h20"/>' + peq("type", 12, 58, 24) + peq("bot", 76, 58, 24) + peq("chat", 140, 58, 24) + '<rect x="56" y="118" width="64" height="28" rx="14"/><circle cx="104" cy="132" r="9" fill="' + INK + '" stroke="none"/>'; },
    gauge: function () {
      function pt(f, r) { var a = Math.PI * (1 - f); return [88 + r * Math.cos(a), 128 - r * Math.sin(a)]; }
      var a = pt(0, 64), b = pt(1, 64), t1 = pt(0.6, 52), t1b = pt(0.6, 78), t2 = pt(0.75, 52), t2b = pt(0.75, 78), n = pt(0.42, 56);
      return '<path stroke-width="10" d="M' + a[0] + " " + a[1] + " A64 64 0 0 1 " + b[0] + " " + b[1] + '"/><path stroke="' + INK + '" stroke-width="3" d="M' + t1[0] + " " + t1[1] + "L" + t1b[0] + " " + t1b[1] + "M" + t2[0] + " " + t2[1] + "L" + t2b[0] + " " + t2b[1] + '"/><path stroke="' + INK + '" stroke-width="4" d="M88 128L' + n[0] + " " + n[1] + '"/><circle cx="88" cy="128" r="8" fill="' + INK + '" stroke="none"/><path stroke="' + S3 + '" d="M24 150h128"/>';
    },
    cross: function () { return '<circle cx="88" cy="88" r="68" stroke-dasharray="6 9" stroke="' + S3 + '"/><circle cx="88" cy="88" r="46"/><path stroke-width="6" d="M68 68l40 40M108 68l-40 40"/>'; },
    fork: function () {
      var t = ["IG", "TT", "YT"], y = [30, 88, 146], s = '<circle cx="14" cy="88" r="10" fill="' + INK + '" stroke="none"/><path d="M24 88C66 88 66 30 118 30M24 88H118M24 88C66 88 66 146 118 146"/>';
      for (var i = 0; i < 3; i++) s += '<circle cx="138" cy="' + y[i] + '" r="20"/><text x="138" y="' + (y[i] + 5) + '" font-size="14" font-weight="500" fill="' + INK + '" stroke="none" text-anchor="middle">' + t[i] + "</text>";
      return s;
    },
    stack: function () { var s = ""; for (var i = 0; i < 3; i++) s += '<rect x="' + (14 + i * 24) + '" y="' + (12 + i * 14) + '" width="96" height="120" rx="6" fill="' + FILL + '"/>'; return s + '<path d="M72 78h56M72 96h56M72 114h34"/>'; },
    grid: function () { var s = ""; [[16, 16], [92, 16], [16, 92], [92, 92]].forEach(function (p) { s += '<rect x="' + p[0] + '" y="' + p[1] + '" width="68" height="68" rx="6"/>' + montanha(p[0] - 4, p[1] - 12); }); return s + peq("sparkle", 126, 24, 24); },
    checklist: function () { var s = ""; [34, 74, 114].forEach(function (y, i) { s += '<rect x="24" y="' + y + '" width="24" height="24" rx="5"/><path d="M62 ' + (y + 12) + 'h86"' + (i === 2 ? ' stroke-dasharray="4 8" stroke="' + S3 + '"' : "") + "/>" + (i < 2 ? '<path stroke="' + INK + '" d="M30 ' + (y + 13) + 'l5 5 10-11"/>' : ""); }); return s; },
    calendar: function () { return grande("calendar", 20, 12, 5.4, 1.2) + '<circle cx="124" cy="124" r="30" fill="' + FILL + '"/>' + peq("clock", 104, 104, 40); },
    check: function () { return '<circle cx="88" cy="88" r="74" stroke-dasharray="3 9" stroke="' + S3 + '"/><circle cx="88" cy="88" r="56"/><path stroke-width="7" d="M62 90l20 20 36-42"/>'; }
  };
  function quebrar(t, max) {
    var w = String(t).split(" "), l = [""], i = 0;
    w.forEach(function (p) { if ((l[i] + " " + p).trim().length > max && l[i]) { l.push(p); i++; } else l[i] = (l[i] + " " + p).trim(); });
    return l.slice(0, 2);
  }
  function chipZona(x, y, w, h, icone, rotulo, acento) {
    var cor = acento ? AC : S2, ls = quebrar(rotulo, 15), s = '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="12" fill="' + FILL + '" stroke="' + (acento ? AC : BR) + '" stroke-width="' + (acento ? 2 : 1) + '"/>';
    s += '<g stroke="' + cor + '" fill="none" stroke-linecap="round" stroke-linejoin="round">' + grande(icone, x + w / 2 - 36, y + 22, 3, 1.5) + "</g>";
    ls.forEach(function (t, i) { s += '<text x="' + (x + w / 2) + '" y="' + (y + h - 40 + i * 22) + '" font-size="18" font-weight="500" fill="' + INK + '" text-anchor="middle">' + esc(t) + "</text>"; });
    return s;
  }
  function ilustracao(uid, et, n, total) {
    var u = et.ilu || {}, motivo = (MOTIVO[u.core] || MOTIVO.doc)(), nome = K.subst(et.nome);
    var tit = "Etapa " + n + " de " + total + ": " + nome, desc = "Entra: " + K.subst(u.il || "") + ". Transforma: " + K.subst(u.centro || "") + ". Sai: " + K.subst(u.ol || "") + ".";
    var cap = function (x, t, cor) { return '<text x="' + x + '" y="62" font-size="15" font-weight="500" letter-spacing="2.4" fill="' + cor + '" text-anchor="middle">' + esc(t) + "</text>"; };
    return '<svg class="ab-svg" viewBox="0 0 640 360" role="img" aria-labelledby="' + uid + '-t ' + uid + '-d" fill="none" stroke="' + S2 + '" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
      '<title id="' + uid + '-t">' + esc(tit) + '</title><desc id="' + uid + '-d">' + esc(desc) + "</desc>" +
      cap(110, "ENTRA", S3) + '<text x="320" y="62" font-size="16" font-weight="500" fill="' + S2 + '" text-anchor="middle" stroke="none">' + esc(K.subst(u.centro || "")) + "</text>" + cap(530, "SAI", S3) +
      chipZona(30, 96, 160, 176, u.i || "doc", K.subst(u.il || ""), false) +
      '<g transform="translate(232 96)">' + motivo + "</g>" +
      chipZona(450, 96, 160, 176, u.o || "check", K.subst(u.ol || ""), true) +
      '<path stroke="' + S3 + '" d="M196 184h28M216 176l8 8-8 8M416 184h28M436 176l8 8-8 8"/>' +
      '<path stroke="' + BR + '" stroke-width="1" d="M30 312h580"/>' +
      '<text x="30" y="340" font-size="14" font-weight="500" letter-spacing="2.4" fill="' + S3 + '" stroke="none">ETAPA ' + (n < 10 ? "0" + n : n) + " DE " + total + '</text>' +
      '<text x="610" y="340" font-size="16" font-weight="500" fill="' + INK + '" stroke="none" text-anchor="end">' + esc(nome) + "</text></svg>";
  }
  K.ilustracao = ilustracao;

  /* ============================== Processo: a aba ============================== */
  var DADOS = null, ERRO = null, ULT = null, ULT_D = null, FMT = "reels", ULT_JSON = "", tick = null, tickJson = null, raiz = null;
  var SELO = { autor: ["autor", "Você aprova", "shield"], auto: ["", "Segue sozinho", "arrow"], na: ["na", "Sem aprovação", "x"] };

  function formatos() { return (DADOS && DADOS.FORMATOS) || {}; }
  function fmtAtual() { var f = formatos(), r = K.rota(); var id = r.aba === "processo" && f[r.sub] ? r.sub : (f[FMT] ? FMT : Object.keys(f)[0]); return id; }
  function ativa() { return document.body.dataset.aba === "processo"; }

  function nomeEtapa(fmt, et) { return K.nomeColuna(fmt.esteira, et.col) === et.col ? K.subst(et.nome) : K.nomeColuna(fmt.esteira, et.col); }
  function porCol(fmt, col) { return fmt.etapas.filter(function (e) { return e.col === col; })[0]; }
  function numero(fmt, col) { for (var i = 0; i < fmt.etapas.length; i++) if (fmt.etapas[i].col === col) return i + 1; return 0; }

  function noHtml(fid, fmt, col) {
    var et = porCol(fmt, col); if (!et) return "";
    var s = SELO[et.aprova_tipo] || SELO.auto, cls = et.aprova_tipo === "autor" ? "autor" : et.aprova_tipo === "na" ? "na" : "";
    return '<a class="ab-no ' + cls + '" href="#processo/' + fid + "/" + col + '" data-et="' + col + '"><span class="ab-no-n">' + numero(fmt, col) + '</span><span class="ab-no-t">' + esc(K.subst(et.nome)) + '</span><span class="ab-no-c zero" data-cont="' + col + '" aria-label="cards na etapa">–</span><span class="ab-no-m">' + s[1] + "</span></a>";
  }
  var SETA = '<span class="ab-seta" aria-hidden="true">' + K.icone("arrow", 16) + "</span>";
  function fila(fid, fmt, cols, semUltimaSeta) {
    return '<ol class="ab-fila">' + cols.map(function (c, i) { return "<li>" + noHtml(fid, fmt, c) + (i < cols.length - 1 || !semUltimaSeta ? SETA : "") + "</li>"; }).join("") + "</ol>";
  }
  function mapa(fid, fmt) {
    var h = '<div class="ab-legenda" aria-label="Legenda do fluxo"><span><i class="autor"></i>Você aprova</span><span><i></i>Segue sozinho</span><span><i class="na"></i>Sem aprovação, ou fim da linha</span></div><div class="ab-fluxo">';
    fmt.lanes.forEach(function (l) {
      h += '<div class="ab-lane"><p class="kicker ab-lane-t">' + esc(K.subst(l.titulo)) + "</p>";
      if (l.ramos) {
        h += '<div class="ab-fork">' + fila(fid, fmt, l.etapas, false).replace(/<\/ol>$/, "</ol>") + '<div class="ab-ramos">' + l.ramos.map(function (r) {
          return '<div class="ab-ramo"><span class="ab-ramo-r">' + esc(K.subst(r.rotulo)) + "</span>" + fila(fid, fmt, r.etapas, true) + "</div>";
        }).join("") + "</div></div>";
      } else h += fila(fid, fmt, l.etapas, true);
      h += "</div>";
    });
    h += "</div>";
    if (fmt.regra3) h += '<div class="ab-regra3" role="note"><p class="kicker">' + esc(K.subst(fmt.regra3.titulo)) + "</p><p>" + esc(K.subst(fmt.regra3.texto)) + '</p><ol class="ab-passos">' + (fmt.regra3.passos || []).map(function (x) { return "<li>" + esc(K.subst(x)) + "</li>"; }).join("") + "</ol></div>";
    if (fmt.auxiliar) h += '<p class="ab-aux"><b>' + esc(fmt.auxiliar.nome) + "</b> (<span data-cont=\"" + esc(fmt.auxiliar.col) + '">–</span> cards). ' + esc(K.subst(fmt.auxiliar.texto)) + "</p>";
    return h;
  }

  function campo(rot, txt, cheio) { return '<div' + (cheio ? ' class="cheio"' : "") + "><dt>" + rot + "</dt><dd>" + esc(K.subst(txt)) + "</dd></div>"; }
  function ficha(fid, fmt, et, i) {
    var n = i + 1, uid = "ilu-" + fid + "-" + et.col, s = SELO[et.aprova_tipo] || SELO.auto, cls = et.aprova_tipo === "autor" ? "autor" : et.aprova_tipo === "na" ? "na" : "";
    return '<article class="ab-card ab-ficha" id="et-' + fid + "-" + et.col + '" aria-labelledby="' + uid + '-h"><header class="ab-ficha-cab"><span class="ab-num">' + (n < 10 ? "0" + n : n) + '</span><h3 id="' + uid + '-h">' + esc(K.subst(et.nome)) + '</h3><span class="ab-selo ' + cls + '">' + K.icone(s[2], 12) + s[1] + '</span><span class="ab-cont" data-cont-txt="' + et.col + '">–</span></header>' +
      '<div class="ab-ficha-corpo"><figure class="ab-ilu">' + ilustracao(uid, et, n, fmt.etapas.length) + '</figure><dl class="ab-campos">' +
      campo("Objetivo", et.objetivo, true) + campo("O que entra", et.entra) + campo("O que sai", et.sai) + campo("Quem faz", et.quem) + campo("Ferramenta", et.ferramenta) +
      campo("Critério de passagem", et.criterio, true) + campo("Quem aprova", et.aprova) + campo("Tempo típico", et.tempo) + campo("Custo e risco", et.custo) + campo("Se voltar", et.devolve) +
      '</dl></div><footer class="ab-ficha-pe" data-chips="' + et.col + '"></footer></article>';
  }

  function secGates(fid, fmt) {
    var h = '<section class="ab-sec" id="s-gates"><h2>Gates antes de publicar</h2><p class="ab-sub">Nada vai ao ar sem estes itens conferidos.</p>' + K.lista(fmt.gates || []);
    if (fmt.conferencia && fmt.conferencia.length) h += '<h3>Conferência dos cards nas etapas de portão <span class="ab-tag">ao vivo</span></h3><div class="ab-tabela" data-vivo="conferencia"></div>';
    return h + "</section>";
  }
  function secRegras(fmt) {
    if (!fmt.regras) return "";
    return '<section class="ab-sec" id="s-regras"><h2>' + esc(K.subst(fmt.regras_titulo || "Regras de leitura")) + '</h2><p class="ab-sub">' + esc(K.subst(fmt.regras_sub || "")) + '</p><div class="ab-tabela"><table style="min-width:520px"><thead><tr><th>Skip</th><th>Veredicto</th><th>O que fazer</th></tr></thead><tbody>' +
      fmt.regras.map(function (r) { return '<tr><td class="q">' + esc(r.faixa) + '</td><td class="n">' + esc(r.veredicto) + "</td><td>" + esc(K.subst(r.acao)) + "</td></tr>"; }).join("") + "</tbody></table></div></section>";
  }
  function secPend() {
    var P = DADOS.PENDENCIAS || {};
    return '<section class="ab-sec" id="s-pend"><h2>Pendências e decisões <span class="ab-tag">editável em processo-dados.json</span></h2><p class="ab-sub">Atualizado em ' + esc(DADOS.ATUALIZADO || "") + '. Qualquer sessão edita o arquivo; a aba relê a cada 30 segundos.</p><div class="ab-dois"><div><h3>Decisões suas</h3>' + K.pendencias(P.decisoes || [], "clock") + '</div><div><h3>Pendências técnicas</h3>' + K.pendencias(P.tecnicas || [], "alert") + "</div></div></section>";
  }
  function secHist() {
    var H = DADOS.HISTORICO; if (!H) return "";
    var s = (H.sessoes_20_12 && H.sessoes_20_12.itens) || [];
    return '<section class="ab-sec" id="s-hist"><h2>Histórico</h2><p class="ab-sub">Material de fases anteriores, guardado só para consulta. Não faz parte do fluxo vigente.</p>' +
      '<details class="ab-det" data-hist><summary>' + esc(K.subst(H.titulo)) + '</summary><div class="ab-det-c"><p class="ab-sub">' + esc(K.subst(H.resumo)) + '</p><div class="ab-tabela" data-vivo="hist"></div>' +
      '<div class="ab-dois"><div><h3>Gates do lote</h3>' + K.lista(H.gates || []) + "</div><div><h3>Regras de leitura do lote</h3>" + K.lista(H.regras || []) + "</div></div>" +
      (s.length ? '<h3>Sessões em 20/12/2026 (' + esc((H.sessoes_20_12 || {}).atualizado || "") + ')</h3><div class="ab-tabela"><table style="min-width:560px"><thead><tr><th>Sessão</th><th>Etapa</th><th>O que fazia</th></tr></thead><tbody>' + s.map(function (x) { return '<tr><td class="n">' + esc(x.s) + '</td><td class="q">' + esc(x.e) + "</td><td>" + esc(x.f) + "</td></tr>"; }).join("") + "</tbody></table></div>" : "") + "</div></details></section>";
  }

  function montar() {
    if (!raiz) return;
    var box = document.getElementById("proc"), y = box ? box.scrollTop : 0, c = K.cfg();
    if (!DADOS) {
      raiz.innerHTML = '<div class="ab-wrap"><div class="ab-main">' + K.cabecalho(c.handle + " · Processo", "Processo", "O processo de produção de conteúdo, de ponta a ponta.", "") +
        (ERRO ? K.estado("erro", "Não consegui ler processo-dados.json", "O painel não devolveu os dados do processo (" + ERRO + "). Confira se o servidor está no ar.", '<button class="ab-btn" type="button" data-recarregar>' + K.icone("refresh", 16) + "Tentar de novo</button>") : K.carregando()) + "</div></div>";
      return;
    }
    var F = formatos(), fid = fmtAtual(), fmt = F[fid]; FMT = fid;
    if (!fmt) { raiz.innerHTML = '<div class="ab-wrap"><div class="ab-main">' + K.estado("vazio", "Nenhum formato configurado", "processo-dados.json não tem a chave FORMATOS.") + "</div></div>"; return; }
    var secs = [["s-fluxo", "Fluxo"], ["s-etapas", "Etapas"], ["s-gates", "Gates"]]; if (fmt.regras) secs.push(["s-regras", K.subst(fmt.regras_titulo || "Regras")]);
    secs.push(["s-andamento", "Em andamento agora"], ["s-pend", "Pendências"], ["s-hist", "Histórico"]);
    var idx = K.indice(secs, "#processo/" + fid, "Seções do processo");
    var meta = K.seg(Object.keys(F).map(function (k) { return [k, F[k].rotulo, "#processo/" + k]; }), fid, "Formato") + '<span data-meta></span>';
    raiz.innerHTML = '<div class="ab-wrap">' + idx.lateral + '<div class="ab-main">' + K.cabecalho(c.handle + " · Processo do " + fmt.titulo, "Processo", fmt.lead, meta) + idx.chips +
      '<div class="ab-kpis" data-kpis aria-label="Resumo por etapa"></div>' +
      '<section class="ab-sec" id="s-fluxo"><h2>Fluxo <span class="ab-tag">contagem ao vivo</span></h2><p class="ab-sub">Cada caixa é uma coluna do Kanban. Clique para ir à ficha da etapa. Canais: ' + esc(K.subst(fmt.canais || "")) + ".</p>" + mapa(fid, fmt) + "</section>" +
      '<section class="ab-sec" id="s-etapas"><h2>Etapas</h2><p class="ab-sub">Uma ficha por etapa, sempre com os mesmos campos na mesma ordem.</p><div class="ab-fichas">' + fmt.etapas.map(function (e, i) { return ficha(fid, fmt, e, i); }).join("") + "</div></section>" +
      secGates(fid, fmt) + secRegras(fmt) +
      '<section class="ab-sec" id="s-andamento"><h2>Em andamento agora <span class="ab-tag">ao vivo</span></h2><p class="ab-sub">Jobs que estão pendentes, rodando ou com erro neste formato.</p><div data-vivo="andamento"></div></section>' +
      secPend() + secHist() + "</div></div>";
    K.ligarIndice(raiz, box);
    [].forEach.call(raiz.querySelectorAll("[data-et]"), function (a) { a.addEventListener("click", function (ev) { ev.preventDefault(); irEtapa(fid, a.getAttribute("data-et")); try { history.replaceState(null, "", a.getAttribute("href")); } catch (e) { } }); });
    ULT_JSON = "";
    vivo(true);
    if (box) box.scrollTop = y;
  }
  function irEtapa(fid, col) { var el = document.getElementById("et-" + fid + "-" + col); if (el) el.scrollIntoView({ behavior: "smooth", block: "start" }); }

  function jobsEmAndamento(esteira) {
    return K.cardsDe(esteira).filter(function (r) { var j = r.job || {}, s = String(j.status || "").toLowerCase(); return s && ["pronto", "cancelado", "desfeito", "ok"].indexOf(s) < 0 && r.etapa !== "arquivado" && r.etapa !== "publicado"; });
  }
  function setHtml(el, html) { if (el && el.__h !== html) { el.innerHTML = html; el.__h = html; } }
  function setTxt(el, t) { if (el && el.textContent !== t) el.textContent = t; }

  function vivo(forcar) {
    if (!raiz || !DADOS) return;
    var d = K.dado(), F = formatos(), fid = fmtAtual(), fmt = F[fid]; if (!fmt) return;
    var cards = K.cardsDe(fmt.esteira), cont = {}, ok = !!d;
    cards.forEach(function (r) { cont[r.etapa] = (cont[r.etapa] || 0) + 1; });
    [].forEach.call(raiz.querySelectorAll("[data-cont]"), function (el) { var n = ok ? (cont[el.getAttribute("data-cont")] || 0) : "–"; setTxt(el, String(n)); el.classList.toggle("zero", n === 0 || n === "–"); });
    [].forEach.call(raiz.querySelectorAll("[data-cont-txt]"), function (el) { var n = cont[el.getAttribute("data-cont-txt")] || 0; setTxt(el, ok ? n + (n === 1 ? " card agora" : " cards agora") : "sem leitura"); });
    var k = raiz.querySelector("[data-kpis]");
    if (k) setHtml(k, (fmt.kpis || []).map(function (x) { var n = 0; (x.etapas || []).forEach(function (c) { n += cont[c] || 0; }); return '<div class="ab-kpi' + (ok && n ? "" : " zero") + '"><b>' + (ok ? n : "–") + "</b><span>" + esc(K.subst(x.rotulo)) + "</span></div>"; }).join(""));
    [].forEach.call(raiz.querySelectorAll("[data-chips]"), function (el) {
      var col = el.getAttribute("data-chips"), l = cards.filter(function (r) { return r.etapa === col; });
      var h = !ok ? "Sem leitura do painel." : !l.length ? "Nenhum card nesta etapa." : "Cards: " + l.slice(0, 6).map(function (r) { return '<button type="button" class="ab-chip" data-card="' + esc(r.id) + '" title="Abrir ' + esc(r.titulo || r.id) + '">' + esc(r.id) + "</button>"; }).join("") + (l.length > 6 ? '<span class="ab-chip mais">+' + (l.length - 6) + "</span>" : "");
      setHtml(el, h);
    });
    var meta = raiz.querySelector("[data-meta]"); if (meta) setHtml(meta, K.vivo(ok, ULT || K.hora(), "Sem leitura do painel (GET /api). Só a parte escrita aparece."));
    var an = raiz.querySelector('[data-vivo="andamento"]');
    if (an) {
      var j = jobsEmAndamento(fmt.esteira);
      setHtml(an, !ok ? K.estado("erro", "Sem leitura do painel", "Não consegui ler o /api agora.") : !j.length ? K.estado("vazio", "Nenhum job rodando agora", "Os jobs aparecem aqui enquanto estão pendentes, rodando ou com erro.") :
        '<div class="ab-tabela ab-andamento"><table><thead><tr><th>Card</th><th>Etapa</th><th>Job</th><th>Mensagem</th><th>Atualizado</th></tr></thead><tbody>' + j.map(function (r) { var jb = r.job || {}; return '<tr><td class="n"><button type="button" class="ab-chip" data-card="' + esc(r.id) + '">' + esc(r.id) + '</button></td><td class="q">' + esc(K.nomeColuna(fmt.esteira, r.etapa)) + '</td><td class="s">' + esc(jb.status) + "</td><td>" + esc(jb.mensagem || "") + '</td><td class="n">' + esc(jb.atualizado_em || "") + "</td></tr>"; }).join("") + "</tbody></table></div>");
    }
    var cf = raiz.querySelector('[data-vivo="conferencia"]');
    if (cf) {
      var ag = cards.filter(function (x) { return (fmt.conferencia || []).indexOf(x.etapa) >= 0; });
      setHtml(cf, !ag.length ? K.estado("vazio", "Nenhum card nessas etapas", "Quando houver card em " + (fmt.conferencia || []).map(function (c) { return K.nomeColuna(fmt.esteira, c); }).join(", ") + ", a conferência aparece aqui.") :
        '<table style="min-width:760px"><thead><tr><th>Card</th><th>Etapa</th><th>Publica</th><th>Legenda</th><th>Material de DM</th><th>Página</th><th>Automação</th><th>Skip</th></tr></thead><tbody>' + ag.map(function (x) {
          var pub = x.publicacao ? (x.publicacao.data || "").split("-").reverse().slice(0, 2).join("/") + " " + (x.publicacao.hora || "") : "sem data";
          var auto = x.automacao ? (x.automacao.estado || x.automacao.job || "sem estado") : "sem automação", sk = x.teste_ig && x.teste_ig.skip != null ? x.teste_ig.skip + "%" : "–";
          return '<tr><td class="n"><button type="button" class="ab-chip" data-card="' + esc(x.id) + '">' + esc(x.id) + '</button></td><td class="q">' + esc(K.nomeColuna(fmt.esteira, x.etapa)) + "</td><td>" + esc(pub) + "</td><td>" + (x.legenda_ok ? "ok" : "falta") + "</td><td>" + (x.material_dm ? "existe" : "falta") + "</td><td>" + (x.site && x.site.url ? "informada" : "falta") + "</td><td>" + esc(auto) + '</td><td class="n">' + esc(sk) + "</td></tr>";
        }).join("") + "</tbody></table>");
    }
    var hi = raiz.querySelector('[data-vivo="hist"]');
    if (hi && DADOS.HISTORICO) {
      var H = DADOS.HISTORICO, rs = K.cardsDe("reels"), pc = function (cod) { return rs.filter(function (r) { return String(r.id).indexOf(cod + "-") === 0; })[0]; }, lin = "";
      (H.pares || []).forEach(function (par) { [par[1], par[2]].forEach(function (cod, i) {
        var c = pc(cod), bq = (H.bloqueios || {})[cod] || [];
        lin += '<tr' + (i === 0 ? ' class="dia"' : "") + ">" + (i === 0 ? '<td class="n" rowspan="2">' + esc(par[0]) + "</td>" : "") + '<td class="n">' + esc(cod) + "</td><td>" + (c ? '<span class="ab-selo">' + esc(K.nomeColuna("reels", c.etapa)) + "</span>" : '<span class="ab-selo na">' + (ok ? "sem card" : "–") + "</span>") + '</td><td class="q">' + esc(c ? c.gancho : "") + "</td><td>" + (bq.length ? esc(bq.join("; ")) : "Sem [confirmar] no roteiro") + "</td></tr>";
      }); });
      setHtml(hi, '<table style="min-width:820px"><thead><tr><th>Dia</th><th>Teste</th><th>Etapa agora</th><th>Gancho</th><th>Bloqueios ([confirmar] do roteiro)</th></tr></thead><tbody>' + lin + "</tbody></table>");
    }
  }

  /* ---- carga e ciclo ---- */
  function carregar(forcar) {
    return K.dados(forcar).then(function (j) { var s = JSON.stringify(j); if (s !== ULT_JSON || !DADOS) { var mudou = !DADOS || s !== JSON.stringify(DADOS); DADOS = j; ERRO = null; ULT_JSON = s; if (mudou) montar(); } ULT = K.hora(); vivo(); })
      .catch(function (e) { if (!DADOS) { ERRO = (e && e.message) || "erro"; montar(); } });
  }
  function aba() {
    if (ativa()) {
      if (!tick) { carregar(true); tick = setInterval(function () { var d = K.dado(); if (d !== ULT_D) { ULT_D = d; ULT = K.hora(); vivo(); } }, 1500); tickJson = setInterval(function () { carregar(true); }, 30000); }
    } else if (tick) { clearInterval(tick); clearInterval(tickJson); tick = null; tickJson = null; }
  }
  function aoMudarHash() {
    setTimeout(function () {
      aba(); if (!ativa() || !DADOS) return;
      var r = K.rota(), fid = fmtAtual();
      if (raiz.querySelector(".ab-seg") && raiz.querySelector(".ab-seg [aria-current=page]").getAttribute("href") !== "#processo/" + fid) montar();
      if (r.sub2) irEtapa(fid, r.sub2);
    }, 0);
  }
  function iniciar() {
    K.css(); raiz = document.getElementById("proc-raiz"); if (!raiz) return;
    K.clicarCards(raiz);
    raiz.addEventListener("click", function (ev) { if (ev.target.closest("[data-recarregar]")) { ERRO = null; montar(); carregar(true); } });
    var box = document.getElementById("proc"); if (box) box.addEventListener("scroll", function () { K.marcarIndice(raiz, box); }, { passive: true });
    window.addEventListener("hashchange", aoMudarHash);
    window.addEventListener("cm-config", function () { if (DADOS) montar(); });
    var at = document.getElementById("atualizar"); if (at) at.addEventListener("click", function () { if (ativa()) carregar(true); });
    montar(); aba();
    if (ativa() && K.rota().sub2) setTimeout(function () { irEtapa(fmtAtual(), K.rota().sub2); }, 600);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar); else iniciar();
  window.PROCESSO = { atualizar: function () { return carregar(true); } };
})();
