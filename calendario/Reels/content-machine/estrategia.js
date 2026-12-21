/* Aba Planejamento do Content Machine (pauta) + o texto de referencias (window.ESTRATEGIA), uma das visoes da aba.
   Este arquivo mantem o nome estrategia.js porque o servidor so entrega os arquivos da lista ESTATICOS (servidor.py).
   ESTRATEGIA abaixo e um EXEMPLO FICTICIO: troque pelo recorte de pesquisa do seu nicho. O handle do kicker vem de CM_CONFIG. */
window.ESTRATEGIA = {
  "titulo": "Perfis de referência (exemplo)",
  "origem": "exemplo ficticio",
  "copiado_em": "2026-01-01",
  "html": String.raw`<header class="e-cab"><p class="kicker">@seu_perfil · Referências de conteúdo</p><h1>Perfis de referência</h1><p class="e-lead">Exemplo fictício. Liste aqui os perfis que você acompanha e os posts de melhor desempenho do seu nicho.</p></header>
<h2 id="e-1">Os 2 perfis (exemplo)</h2><div class="e-tabela"><table><thead><tr><th>Perfil</th><th>Seguidores</th><th>Observação</th></tr></thead><tbody><tr><td>@perfil_exemplo_a</td><td>(preencher)</td><td>Modelo vazio.</td></tr><tr><td>@perfil_exemplo_b</td><td>(preencher)</td><td>Modelo vazio.</td></tr></tbody></table></div>`
};

/* ============================== Aba Estratégia (antes Planejamento) ==============================
   Página principal: Estratégia (nichos, cadência, hashtags, ganchos, funil, canais, metas), com o texto em processo-dados.json, chave ESTRATEGIA.
   Pauta de calendário (Semana, Mês, Ideias) recolhida no fim da página e ainda acessível em #plano/semana|mes|ideias; o texto de referências (window.ESTRATEGIA, acima) vai recolhido no fim.
   Rota: #estrategia (também #plano).
   Dados: cards de D (o /api do painel, relido a cada 3 s) + PLANEJAMENTO de processo-dados.json (formatos, canais, fila de ideias).
   Usa o kit window.CMABAS (carregado em processo.js) e o padrão de PADRAO-ABAS.md. */
(function () {
  "use strict";
  var K = window.CMABAS; if (!K) { console.error("CMABAS ausente: processo.js precisa carregar antes de estrategia.js"); return; }
  var esc = K.esc, raiz = null, CFG = null, EST = null, ERRO = null, ULT_D = null, ULT = null, tick = null, tickJ = null, ref = null;
  var VISTAS = [["semana", "Semana"], ["mes", "Mês"], ["ideias", "Ideias"]];
  var DIAS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"];
  var MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];

  var CSS = [
    "body:not([data-aba=planejamento]) .so-planejamento{display:none!important}",
    ".ab-wrap.larga{grid-template-columns:minmax(0,1240px)}",
    ".pl-nav{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:0 0 16px}",
    ".pl-nav h2{margin:0 0 0 8px;font:500 18px/26px var(--sans);color:var(--ink);flex:1;min-width:160px}",
    ".pl-ic{width:36px;height:36px;padding:0;display:grid;place-items:center;background:none;color:var(--ink-2);border:1px solid var(--border-strong);border-radius:var(--r-sm);cursor:pointer}",
    ".pl-ic:hover{color:var(--ink);border-color:var(--border-control)}.pl-ic:focus-visible{outline:2px solid var(--focus);outline-offset:2px}",
    ".pl-aviso{display:flex;gap:12px;align-items:flex-start;margin:0 0 24px;padding:12px 16px;border:1px solid var(--warning);border-radius:var(--r-md);color:var(--ink-2)}.pl-aviso svg{flex:none;margin-top:3px;color:var(--warning)}.pl-aviso b{font-weight:500;color:var(--ink)}",
    ".pl-leg{display:flex;flex-wrap:wrap;gap:8px 24px;margin:0 0 16px;font:400 12px/16px var(--sans);color:var(--ink-3)}.pl-leg span{display:inline-flex;align-items:center;gap:8px}.pl-leg i{width:4px;height:16px;border-left:4px solid var(--ink-2);display:inline-block}",
    ".pl-leg i.f-carrosseis{border-left-style:dashed}.pl-leg i.f-linkedin{border-left-style:dotted}",
    ".f-reels{border-left-style:solid}.f-carrosseis{border-left-style:dashed}.f-linkedin{border-left-style:dotted}",
    ".pl-sem{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:8px;margin:0 0 40px}",
    ".pl-dia{min-width:0;display:flex;flex-direction:column;min-height:240px;border:1px solid var(--border);border-radius:var(--r-md);background:var(--surface-1)}",
    ".pl-dia-cab{display:flex;justify-content:space-between;gap:8px;padding:8px 12px;border-bottom:1px solid var(--border);font:500 11px/16px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--ink-3);font-variant-numeric:tabular-nums}",
    ".pl-dia.hoje{border-top:2px solid var(--accent)}.pl-dia.hoje .pl-dia-cab{color:var(--ink)}",
    ".pl-lista{display:flex;flex-direction:column;gap:6px;padding:8px;min-width:0}",
    ".pl-sem-p{padding:8px;font:400 12px/16px var(--sans);color:var(--ink-3)}",
    ".pl-item{display:flex;flex-direction:column;gap:4px;text-align:left;width:100%;min-width:0;padding:8px 8px 8px 10px;background:var(--surface-0);border:1px solid var(--border);border-left:4px solid var(--ink-2);border-radius:var(--r-sm);color:var(--ink-2);cursor:pointer;font:400 12px/16px var(--sans)}",
    ".pl-item:hover{border-color:var(--border-control)}.pl-item:focus-visible{outline:2px solid var(--focus);outline-offset:2px}",
    ".pl-topo{display:flex;justify-content:space-between;gap:8px;font:500 10px/14px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--ink-3)}",
    ".pl-tema{color:var(--ink);font:500 13px/18px var(--sans);overflow-wrap:anywhere;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}",
    ".pl-et{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;color:var(--ink-3)}",
    ".pl-et .ab-selo{padding:0 5px}",
    ".pl-mes{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:1px;background:var(--border);border:1px solid var(--border);border-radius:var(--r-md);overflow:hidden;margin:0 0 40px}",
    ".pl-mes-h{padding:8px;background:var(--surface-1);font:500 10px/14px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--ink-3)}",
    ".pl-cel{min-width:0;min-height:104px;padding:6px;background:var(--surface-0);display:flex;flex-direction:column;gap:3px}.pl-cel.fora{background:var(--surface-1)}.pl-cel.fora .pl-d{color:var(--ink-3)}",
    ".pl-d{align-self:flex-start;padding:0 4px;background:none;border:0;font:500 12px/18px var(--mono);font-variant-numeric:tabular-nums;color:var(--ink);cursor:pointer;border-radius:var(--r-xs)}.pl-d:hover{background:var(--surface-2)}.pl-d:focus-visible{outline:2px solid var(--focus)}",
    ".pl-cel.hoje{box-shadow:inset 0 2px 0 var(--accent)}",
    ".pl-mini{display:flex;gap:4px;align-items:baseline;width:100%;min-width:0;padding:1px 4px 1px 6px;background:none;border:0;border-left:3px solid var(--ink-2);text-align:left;font:400 11px/16px var(--sans);color:var(--ink-2);cursor:pointer}.pl-mini:hover{color:var(--ink);background:var(--surface-2)}.pl-mini span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}.pl-mini b{font:500 9px/16px var(--mono);letter-spacing:.06em;color:var(--ink-3);flex:none}",
    ".pl-mais{align-self:flex-start;padding:0 4px;background:none;border:0;font:500 11px/16px var(--sans);color:var(--ink-3);cursor:pointer}.pl-mais:hover{color:var(--ink)}",
    ".pl-agenda{display:none}",
    ".pl-ideias-t td.q{max-width:420px}",
    ".pl-estr .e-corpo{font:400 15px/24px var(--sans);color:var(--ink-2)}",
    ".pl-escolha{margin:0 0 24px}",
    ".ab-campos dt .ab-selo{margin-left:8px;vertical-align:middle;text-transform:uppercase}.ab-sec .ab-card{margin:0 0 16px}.ab-tabela td a.ab-btn{min-height:28px;padding:2px 10px}",
    "@media(max-width:1100px){.ab-wrap.larga{grid-template-columns:minmax(0,1fr)}.pl-sem{grid-template-columns:minmax(0,1fr)}.pl-dia{min-height:0;flex-direction:row}.pl-dia-cab{flex-direction:column;justify-content:flex-start;width:72px;flex:none;border-bottom:0;border-right:1px solid var(--border)}.pl-dia.hoje{border-top:1px solid var(--border);border-left:2px solid var(--accent)}.pl-lista{flex:1}.pl-sem-p{flex:1}}",
    "@media(max-width:700px){.pl-mes{display:none}.pl-agenda{display:flex;flex-direction:column;gap:8px;margin:0 0 40px}.pl-nav h2{order:3;flex:1 0 100%;margin:8px 0 0}.pl-dia-cab{width:56px}}"
  ].join("\n");
  function css() { if (document.getElementById("pl-css")) return; var s = document.createElement("style"); s.id = "pl-css"; s.textContent = CSS; document.head.appendChild(s); }

  /* ---- datas ---- */
  function p2(n) { return (n < 10 ? "0" : "") + n; }
  function iso(d) { return d.getFullYear() + "-" + p2(d.getMonth() + 1) + "-" + p2(d.getDate()); }
  function dt(s) { var a = s.split("-"); return new Date(+a[0], +a[1] - 1, +a[2], 12); }
  function soma(s, n) { var d = dt(s); d.setDate(d.getDate() + n); return iso(d); }
  function segunda(s) { var d = dt(s); return soma(s, -((d.getDay() + 6) % 7)); }
  function hoje() { return iso(new Date()); }
  function curto(s) { var d = dt(s); return p2(d.getDate()) + "/" + p2(d.getMonth() + 1); }

  function rota() { var r = K.rota(); if (r.aba === "plano" && VISTAS.some(function (x) { return x[0] === r.sub; })) return r.sub; return "estrategia"; }
  function ativa() { return document.body.dataset.aba === "planejamento"; }

  /* ---- cards como itens da pauta ---- */
  function itens() {
    var d = K.dado(); if (!d || !CFG) return null;
    var F = CFG.formatos || {}, ordem = {}, out = [];
    Object.keys(F).forEach(function (k) { var e = K.esteira(F[k].esteira || k); ordem[k] = (e ? e.colunas : []).map(function (c) { return c.id; }); });
    (d.reels || []).forEach(function (r) {
      var k = r.esteira || "reels", f = F[k]; if (!f || r.etapa === "arquivado") return;
      var o = ordem[k], i = o.indexOf(r.etapa), lim = o.indexOf(f.pronto_a_partir), ex = (f.excluir || []).indexOf(r.etapa) >= 0;
      out.push({ id: r.id, fmt: k, tema: r.tema || r.titulo || r.id, etapa: r.etapa, etapaNome: K.nomeColuna(f.esteira || k, r.etapa), data: r.data || r.data_pauta || "", hora: (r.publicacao && r.publicacao.hora) || "",
        pub: r.etapa === "publicado", pronto: !ex && lim >= 0 && i >= lim, reprovado: r.etapa === "reprovado", palavra: r.palavra || "", ord: i,
        canal: (f.canal_etapas && f.canal_etapas[r.etapa]) || f.canal_curto || "" });
    });
    return out;
  }
  function doDia(its, s) { return its.filter(function (x) { return x.data === s; }).sort(function (a, b) { return (a.hora || "99").localeCompare(b.hora || "99") || a.id.localeCompare(b.id); }); }
  function rotuloFmt(k) { var f = (CFG.formatos || {})[k]; return f ? f.curto || f.rotulo : k; }

  function itemHtml(x) {
    var selo = x.pub ? '<span class="ab-selo na">' + K.icone("check", 12) + "Publicado</span>" : x.reprovado ? '<span class="ab-selo na">' + K.icone("x", 12) + "Reprovado</span>" : x.pronto ? '<span class="ab-selo autor">' + K.icone("shield", 12) + "Pronto</span>" : "";
    return '<button type="button" class="pl-item f-' + esc(x.fmt) + '" data-card="' + esc(x.id) + '" title="' + esc(x.tema) + " · " + esc(x.canal) + '"><span class="pl-topo"><span>' + esc(rotuloFmt(x.fmt)) + "</span><span>" + esc(x.hora) + '</span></span><span class="pl-tema">' + esc(x.tema) + '</span><span class="pl-et"><span>' + esc(x.etapaNome) + "</span>" + selo + "</span>" + (x.canal ? '<span class="pl-et">' + esc(x.canal) + "</span>" : "") + "</button>";
  }
  function miniHtml(x) { return '<button type="button" class="pl-mini f-' + esc(x.fmt) + '" data-card="' + esc(x.id) + '" title="' + esc(x.tema) + " · " + esc(x.etapaNome) + '"><b>' + esc(rotuloFmt(x.fmt)) + "</b><span>" + esc(x.tema) + "</span></button>"; }

  function resumo(lista, semData) {
    var pl = lista.length, pu = lista.filter(function (x) { return x.pub; }).length, pr = lista.filter(function (x) { return x.pronto && !x.pub; }).length, rp = lista.filter(function (x) { return x.reprovado; }).length, em = pl - pu - pr - rp;
    var kp = [["Planejadas", pl], ["Em produção", em], ["Prontas", pr], ["Publicadas", pu], ["Sem data", semData]];
    return '<div class="ab-kpis" aria-label="Resumo do período">' + kp.map(function (k) { return '<div class="ab-kpi' + (k[1] ? "" : " zero") + '"><b>' + k[1] + "</b><span>" + k[0] + "</span></div>"; }).join("") + "</div>";
  }
  function avisoProximos(its) {
    var h = hoje(), faltam = [];
    for (var i = 0; i < 3; i++) { var s = soma(h, i); if (!doDia(its, s).some(function (x) { return x.pronto || x.pub; })) faltam.push(DIAS[(dt(s).getDay() + 6) % 7] + " " + curto(s)); }
    if (!faltam.length) return "";
    return '<div class="pl-aviso" role="status">' + K.icone("alert", 16) + "<div><b>Sem peça pronta nos próximos 3 dias:</b> " + esc(faltam.join(", ")) + ". Pronta quer dizer que passou do portão de aprovação do formato.</div></div>";
  }
  function legenda() {
    var F = CFG.formatos || {};
    return '<div class="pl-leg" aria-label="Legenda dos formatos">' + Object.keys(F).map(function (k) { return '<span><i class="f-' + esc(k) + '"></i>' + esc(F[k].rotulo) + ": " + esc(F[k].canal) + "</span>"; }).join("") + "</div>";
  }

  function vistaSemana(its) {
    var ini = segunda(ref), h = hoje(), cols = "";
    for (var i = 0; i < 7; i++) {
      var s = soma(ini, i), l = doDia(its, s);
      cols += '<section class="pl-dia' + (s === h ? " hoje" : "") + '" aria-label="' + DIAS[i] + " " + curto(s) + '"><header class="pl-dia-cab"><span>' + DIAS[i] + "</span><span>" + curto(s) + (s === h ? " · hoje" : "") + "</span></header>" +
        (l.length ? '<div class="pl-lista">' + l.map(itemHtml).join("") + "</div>" : '<p class="pl-sem-p">Nada planejado.</p>') + "</section>";
    }
    var fim = soma(ini, 6), lista = its.filter(function (x) { return x.data >= ini && x.data <= fim; });
    return nav("semana", curto(ini) + " a " + curto(fim) + " de " + dt(fim).getFullYear()) + avisoProximos(its) + resumo(lista, its.filter(function (x) { return !x.data && !x.pub && !x.reprovado; }).length) + legenda() + '<div class="pl-sem">' + cols + "</div>";
  }
  function vistaMes(its) {
    var d = dt(ref), ano = d.getFullYear(), mes = d.getMonth(), prim = iso(new Date(ano, mes, 1, 12)), ult = iso(new Date(ano, mes + 1, 0, 12)), h = hoje();
    var s = segunda(prim), cel = "", ag = "";
    DIAS.forEach(function (x) { cel += '<div class="pl-mes-h">' + x + "</div>"; });
    while (s <= ult || (dt(s).getDay() !== 1)) {
      var l = doDia(its, s), dentro = s >= prim && s <= ult;
      cel += '<div class="pl-cel' + (dentro ? "" : " fora") + (s === h ? " hoje" : "") + '"><button type="button" class="pl-d" data-dia="' + s + '" aria-label="Ver a semana de ' + curto(s) + '">' + dt(s).getDate() + "</button>" + l.slice(0, 3).map(miniHtml).join("") + (l.length > 3 ? '<button type="button" class="pl-mais" data-dia="' + s + '">+' + (l.length - 3) + " mais</button>" : "") + "</div>";
      if (dentro && l.length) ag += '<section class="ab-card" style="padding:12px 16px"><p class="kicker" style="margin:0 0 8px">' + DIAS[(dt(s).getDay() + 6) % 7] + " " + curto(s) + (s === h ? " · hoje" : "") + '</p><div class="pl-lista" style="padding:0">' + l.map(itemHtml).join("") + "</div></section>";
      s = soma(s, 1);
    }
    var lista = its.filter(function (x) { return x.data >= prim && x.data <= ult; });
    return nav("mes", MESES[mes] + " de " + ano) + avisoProximos(its) + resumo(lista, its.filter(function (x) { return !x.data && !x.pub && !x.reprovado; }).length) + legenda() + '<div class="pl-mes" role="group" aria-label="Calendário do mês">' + cel + '</div><div class="pl-agenda">' + (ag || K.estado("vazio", "Nada planejado neste mês", "Os posts com data aparecem aqui.")) + "</div>";
  }
  function nav(v, titulo) {
    return '<div class="pl-nav"><button type="button" class="pl-ic" data-nav="-1" aria-label="Anterior">' + K.icone("left", 16) + '</button><button type="button" class="ab-btn" data-nav="0">Hoje</button><button type="button" class="pl-ic" data-nav="1" aria-label="Próximo">' + K.icone("right", 16) + '</button><h2 aria-live="polite">' + esc(titulo) + "</h2></div>";
  }
  function vistaIdeias(its) {
    var F = CFG.formatos || {}, sem = its.filter(function (x) { return !x.data && !x.pub && !x.reprovado; }).sort(function (a, b) { return a.ord - b.ord || a.id.localeCompare(b.id); });
    var est = (CFG.ideias || []), h = '<section class="ab-sec" style="margin-top:8px"><h2>Fila de ideias <span class="ab-tag">' + (sem.length + est.length) + "</span></h2><p class=\"ab-sub\">Peças ainda sem data na pauta e ideias que ainda não viraram card. " + esc(K.subst(CFG.ideias_nota || "")) + "</p>";
    if (!sem.length && !est.length) return h + K.estado("vazio", "A fila está vazia", "Ideias novas entram em processo-dados.json (PLANEJAMENTO.ideias) ou como card sem data.") + "</section>";
    h += '<div class="ab-tabela pl-ideias-t"><table><thead><tr><th>Origem</th><th>Tema</th><th>Formato</th><th>Etapa</th><th>Palavra de DM</th></tr></thead><tbody>';
    est.forEach(function (i) { h += '<tr><td class="n">Ideia</td><td class="q">' + esc(K.subst(i.tema)) + "<br><span>" + esc(K.subst(i.nota || "")) + "</span></td><td>" + esc((F[i.formato] || {}).rotulo || i.formato || "") + '</td><td><span class="ab-selo na">Sem card</span></td><td class="n">' + esc(i.palavra || "") + "</td></tr>"; });
    sem.slice(0, 120).forEach(function (x) { h += '<tr><td class="n"><button type="button" class="ab-chip" data-card="' + esc(x.id) + '">' + esc(x.id) + '</button></td><td class="q">' + esc(x.tema) + "</td><td>" + esc((F[x.fmt] || {}).rotulo || x.fmt) + '</td><td><span class="ab-selo">' + esc(x.etapaNome) + '</span></td><td class="n">' + esc(x.palavra) + "</td></tr>"; });
    return h + "</tbody></table></div>" + (sem.length > 120 ? '<p class="ab-sub">Mostrando 120 de ' + sem.length + ".</p>" : "") + "</section>";
  }
  /* ---- Estratégia: texto em processo-dados.json (ESTRATEGIA) ---- */
  function lnk(c) { return c && typeof c === "object" ? '<a class="ab-btn" href="' + esc(c.h) + '" target="_blank" rel="noopener">' + esc(c.t) + "</a>" : esc(K.subst(c)); }
  function bloco(b) {
    if (b.tipo === "campos") {
      return '<div class="ab-card"><dl class="ab-campos">' + b.itens.map(function (i) {
        return "<div" + (i.cheio ? ' class="cheio"' : "") + "><dt>" + esc(i.r) + (i.est === "def" ? ' <span class="ab-selo na">' + K.icone("clock", 12) + "A definir</span>" : "") + "</dt><dd>" + esc(K.subst(i.v)) + "</dd></div>";
      }).join("") + "</dl></div>";
    }
    if (b.tipo === "tabela") {
      return (b.titulo ? "<h3>" + esc(b.titulo) + "</h3>" : "") + '<div class="ab-tabela" tabindex="0" role="region" aria-label="' + esc(b.titulo || "Tabela") + '"><table><thead><tr>' + b.cab.map(function (c) { return "<th>" + esc(c) + "</th>"; }).join("") + "</tr></thead><tbody>" +
        b.linhas.map(function (l) { return "<tr>" + l.map(function (c, k) { return "<td" + (k === 0 ? ' class="q"' : "") + ">" + lnk(c) + "</td>"; }).join("") + "</tr>"; }).join("") + "</tbody></table></div>" + (b.nota ? '<p class="ab-aux">' + esc(K.subst(b.nota)) + "</p>" : "");
    }
    if (b.tipo === "lista") return K.lista(b.itens);
    if (b.tipo === "nota") return '<p class="ab-nota">' + esc(K.subst(b.t)) + "</p>";
    return "";
  }
  function secoesEst() {
    return (EST.secoes || []).map(function (s, n) { return ["es-" + (n + 1), s.titulo]; }).concat([["es-pend", "Pendências para decidir"], ["es-arq", "Arquivo e referências"]]);
  }
  function vistaEstrategia() {
    if (!EST) return K.estado("erro", "Não consegui ler a estratégia", "processo-dados.json não trouxe a chave ESTRATEGIA.");
    var h = "";
    var k = [["Reels medidos", "76"], ["Mediana de views", "1.802"], ["Acima de 10 mil", "10"], ["Ganchos por vídeo", "3"], ["Hashtags por post", "3"], ["Pendências", String((EST.pendencias || []).length)]];
    h += '<div class="ab-kpis" aria-label="Números da estratégia">' + k.map(function (x) { return '<div class="ab-kpi"><b>' + x[1] + "</b><span>" + esc(x[0]) + "</span></div>"; }).join("") + "</div>";
    (EST.secoes || []).forEach(function (s, n) {
      h += '<section class="ab-sec" id="es-' + (n + 1) + '"><h2>' + esc(s.titulo) + ' <span class="ab-tag">' + esc(s.tag || "") + '</span></h2><p class="ab-sub">' + esc(s.sub || "") + "</p>" + (s.blocos || []).map(bloco).join("") + "</section>";
    });
    h += '<section class="ab-sec" id="es-pend"><h2>Pendências para decidir <span class="ab-tag">autor</span></h2><p class="ab-sub">O que ninguém registrou ainda ou mudou de regra. Cada item muda a estratégia acima.</p><div class="ab-card">' + K.pendencias(EST.pendencias || [], "clock") + "</div></section>";
    var E = window.ESTRATEGIA, ref = E && E.html ? E.html.replace(/id="e-/g, 'id="ref-').replace(/@seu_perfil\.ai/g, K.cfg().handle) : "";
    h += '<section class="ab-sec" id="es-arq"><h2>Arquivo e referências <span class="ab-tag">recolhido</span></h2><p class="ab-sub">Material antigo, mantido sem alteração.</p>' +
      '<details class="ab-det" style="margin-bottom:16px"><summary>Pauta de calendário: Semana, Mês e Ideias</summary><div class="ab-det-c"><p class="ab-sub">A pauta por data saiu da vista principal. O calendário dos posts também está em Produção, no modo Calendário.</p><div class="ab-meta">' +
      VISTAS.map(function (x) { return '<a class="ab-btn" href="#plano/' + x[0] + '">' + esc(x[1]) + "</a>"; }).join("") + "</div></div></details>" +
      (ref ? '<details class="ab-det"><summary>Perfis de referência e posts de melhor desempenho (coleta de 11/12/2026)</summary><div class="ab-det-c"><article class="e-corpo">' + ref + "</article></div></details>" : "") + "</section>";
    return h;
  }

  /* ---- montagem ---- */
  function montar() {
    if (!raiz) return;
    var v = rota(), c = K.cfg(), est = v === "estrategia";
    if (!CFG) {
      raiz.innerHTML = '<div class="ab-wrap larga"><div class="ab-main">' + K.cabecalho(c.handle + " · Estratégia", "Estratégia", "Nichos, temas, cadência, hashtags, ganchos e canais.", "") +
        (ERRO ? K.estado("erro", "Não consegui ler a estratégia", "O painel não devolveu processo-dados.json (" + ERRO + ").", '<button class="ab-btn" type="button" data-recarregar>' + K.icone("refresh", 16) + "Tentar de novo</button>") : K.carregando()) + "</div></div>";
      return;
    }
    var idx = null, meta, tit, lead, kick;
    if (est) {
      var s = EST ? secoesEst() : [];
      idx = EST ? K.indice(s, "#estrategia", "Seções da estratégia") : null;
      meta = '<span class="ab-vivo"><i></i>' + esc(EST ? "Texto atualizado em " + EST.atualizado + "; números do mLabs de 20/12/2026" : "Sem texto de estratégia") + "</span>";
      tit = "Estratégia"; lead = EST ? K.subst(EST.lead) : ""; kick = c.handle + " · Estratégia";
    } else {
      meta = K.seg(VISTAS.map(function (x) { return [x[0], x[1], "#plano/" + x[0]]; }), v, "Visão da pauta") + '<a class="ab-btn" href="#estrategia">Voltar à Estratégia</a><span data-meta></span>';
      tit = "Pauta de calendário"; lead = "O que será produzido, para quando, em que formato e canal, e em que etapa cada peça está."; kick = c.handle + " · Estratégia · Pauta";
    }
    raiz.innerHTML = '<div class="ab-wrap' + (idx ? "" : " larga") + '">' + (idx ? idx.lateral : "") + '<div class="ab-main">' + K.cabecalho(kick, tit, lead, meta) + (idx ? idx.chips : "") + '<div data-corpo></div></div></div>';
    var box = document.getElementById("estr");
    if (idx) { K.ligarIndice(raiz, box); }
    corpo(true);
  }
  function corpo(forcar) {
    var el = raiz && raiz.querySelector("[data-corpo]"); if (!el || !CFG) return;
    var v = rota(), h;
    if (v === "estrategia") { h = vistaEstrategia(); if (el.__h !== h) { el.innerHTML = h; el.__h = h; } return; }
    var its = itens();
    if (!its) h = K.estado("erro", "Sem leitura do painel", "Não consegui ler o /api agora. A pauta aparece quando o painel responder.");
    else h = v === "mes" ? vistaMes(its) : v === "ideias" ? vistaIdeias(its) : vistaSemana(its);
    if (el.__h !== h) { el.innerHTML = h; el.__h = h; }
    var m = raiz.querySelector("[data-meta]"); if (m) { var t = K.vivo(!!K.dado(), ULT || K.hora(), "Sem leitura do painel (GET /api)"); if (m.__h !== t) { m.innerHTML = t; m.__h = t; } }
  }
  function navegar(n) {
    var v = rota(); if (n === 0) ref = hoje(); else if (v === "mes") { var d = dt(ref); d.setDate(1); d.setMonth(d.getMonth() + n); ref = iso(d); } else ref = soma(ref, 7 * n);
    corpo();
  }
  function carregar() {
    return K.dados(true).then(function (j) { EST = j.ESTRATEGIA || null; CFG = j.PLANEJAMENTO || null; ERRO = CFG ? null : "chave PLANEJAMENTO ausente"; }).catch(function (e) { ERRO = (e && e.message) || "erro"; })
      .then(function () { ULT = K.hora(); if (!raiz.querySelector("[data-corpo]") || !CFG) montar(); else corpo(); });
  }
  function aba() {
    if (ativa()) { if (!tick) { carregar(); tick = setInterval(function () { var d = K.dado(); if (d !== ULT_D) { ULT_D = d; ULT = K.hora(); corpo(); } }, 1500); tickJ = setInterval(carregar, 30000); } }
    else if (tick) { clearInterval(tick); clearInterval(tickJ); tick = null; }
  }
  function iniciar() {
    css(); K.css(); raiz = document.getElementById("plano-raiz"); if (!raiz) return;
    ref = hoje(); K.clicarCards(raiz);
    raiz.addEventListener("click", function (ev) {
      var n = ev.target.closest("[data-nav]"); if (n) return navegar(+n.getAttribute("data-nav"));
      var d = ev.target.closest("[data-dia]"); if (d) { ref = d.getAttribute("data-dia"); location.hash = "#plano/semana"; return; }
      if (ev.target.closest("[data-recarregar]")) { ERRO = null; montar(); carregar(); }
    });
    var box = document.getElementById("estr"); if (box) box.addEventListener("scroll", function () { K.marcarIndice(raiz, box); }, { passive: true });
    window.addEventListener("hashchange", function () { setTimeout(function () { aba(); if (ativa()) montar(); }, 0); });
    window.addEventListener("cm-config", function () { if (CFG) montar(); });
    var at = document.getElementById("atualizar"); if (at) at.addEventListener("click", function () { if (ativa()) carregar(); });
    montar(); aba();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar); else iniciar();
})();
