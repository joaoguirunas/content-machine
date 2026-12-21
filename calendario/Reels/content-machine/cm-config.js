/* Configuração do painel, carregada uma vez no início: window.CM_CONFIG.
   Vem de GET /api/config ({perfil, voz_padrao, look_avatar, canais, modo_teste, somente_leitura}).
   Se o endpoint não existir ou falhar, ficam os valores neutros abaixo e o painel segue funcionando.
   Uso: leia CM_CONFIG.perfil.handle etc. direto; para esperar a carga, use CM_CONFIG.pronto.then(...)
   ou o evento "cm-config" no window. Nenhum ID ou nome do dono mora nos arquivos estáticos. */
(function () {
  var C = window.CM_CONFIG = {
    perfil: { nome: "o autor", handle: "@perfil" },
    voz_padrao: "",
    look_avatar: "",
    canais: [],
    modo_teste: false,
    somente_leitura: false,
    carregada: false
  };
  function mesclar(j) {
    if (!j || typeof j !== "object") return;
    if (j.perfil && typeof j.perfil === "object") {
      Object.keys(j.perfil).forEach(function (k) { if (j.perfil[k] != null && j.perfil[k] !== "") C.perfil[k] = j.perfil[k]; });
    }
    ["voz_padrao", "look_avatar"].forEach(function (k) { if (typeof j[k] === "string") C[k] = j[k]; });
    if (Array.isArray(j.canais)) C.canais = j.canais;
    ["modo_teste", "somente_leitura"].forEach(function (k) { if (typeof j[k] === "boolean") C[k] = j[k]; });
    C.carregada = true;
  }
  C.pronto = fetch("/api/config", { cache: "no-store" })
    .then(function (r) { if (!r.ok) throw new Error("http " + r.status); return r.json(); })
    .then(mesclar)
    .catch(function () { /* fallback neutro: segue com os padrões */ })
    .then(function () { try { window.dispatchEvent(new CustomEvent("cm-config", { detail: C })); } catch (e) { } return C; });
})();
