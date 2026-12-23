/* Original × Nosso: bloco fixo lado a lado (usado pela página single, previa.html, e pelo detalhe do card, index.html).
   Só lê: GET /original-dados?id=<id>. Linhas diferentes ficam marcadas em âmbar nos dois lados. */
(function(){
const CSS=`
.oxn{width:100%;margin:0 0 32px;font:400 14px/22px "Montserrat",system-ui,sans-serif;color:#F2F3F0}
.oxn *{box-sizing:border-box}
.oxn-cab{display:flex;align-items:baseline;justify-content:space-between;gap:16px;margin-bottom:12px}
.oxn-rot{font:500 11px/16px "Montserrat",system-ui,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#8F948D}
.oxn-leg{font:400 12px/16px "Montserrat",system-ui,sans-serif;color:#8F948D}
.oxn-grade{display:grid;grid-template-columns:1fr 1fr;gap:12px;align-items:start}
.oxn-col{background:#131412;border:1px solid #2A2D29;border-radius:10px;padding:14px 16px;min-width:0}
.oxn-tit{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:6px}
.oxn-tit b{font-weight:500;font-size:15px;line-height:20px}
.oxn-meta{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:12px;line-height:18px;color:#A7ACA5;margin-bottom:12px;min-height:18px}
.oxn-meta a{color:#F2F3F0;text-decoration:underline;text-underline-offset:2px;overflow-wrap:anywhere}
.oxn-meta a:hover{color:#A7ACA5}
.oxn-l{margin:0;padding:5px 8px;border-left:2px solid transparent;border-radius:4px;overflow-wrap:anywhere}
.oxn-l.mudou,.oxn-l.so{background:#E8B66022;border-left-color:#E8B660}
.oxn-l mark{background:#E8B66045;color:inherit;border-radius:3px;padding:0 2px}
.oxn-vazio{color:#8F948D;font-size:13px;padding:8px 0}
.oxn-vid{margin-top:14px;display:flex;flex-direction:column;gap:6px;align-items:flex-start}
.oxn-vid video{display:block;height:min(42vh,360px);width:auto;max-width:100%;aspect-ratio:9/16;object-fit:contain;background:#090A08;border:1px solid #2A2D29;border-radius:8px}
.oxn-n{font:500 11px/16px "Montserrat",system-ui,sans-serif;color:#A7ACA5;white-space:nowrap}
@media (max-width:760px){.oxn-grade{grid-template-columns:1fr}}
`;
const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function linha(x){return`<p class="oxn-l ${x.s}">${(x.seg||[[x.t,false]]).map(([t,m])=>m&&x.s==='mudou'?`<mark>${esc(t)}</mark>`:esc(t)).join('')}</p>`}
function html(d,opt){
  const o=d.original||[],n=d.nosso||[];
  const meta=d.tem_original?[d.conta?`<span>${esc(d.conta)}</span>`:'',d.link?`<a href="${esc(d.link)}" target="_blank" rel="noopener noreferrer">instagram.com/reel/${esc(d.codigo)}</a>`:'',d.plays?`<span>${esc(d.plays)} plays</span>`:'',(!d.conta&&!d.link&&d.tipo)?`<span>${esc(d.tipo.replace(/\s*·\s*Reel$/,''))}</span>`:''].join(''):'<span>Reel sem post de referência</span>';
  const vid=d.video&&opt.url?`<div class="oxn-vid"><span class="oxn-n">${esc(d.video.rotulo)}</span><video controls playsinline preload="metadata" src="${opt.url(d.video)}"></video></div>`:'';
  const ch=d.nota?'':d.mudou?`${d.mudou} ${d.mudou===1?'linha mudou':'linhas mudaram'} do original`:(d.tem_original?'Texto igual ao original':'');
  return`<div class="oxn-cab"><span class="oxn-rot">Original × Nosso</span><span class="oxn-leg">${esc(ch)}</span></div>
  <div class="oxn-grade">
    <section class="oxn-col original" aria-label="Original"><div class="oxn-tit"><b>Original</b></div><div class="oxn-meta">${meta}</div>
      ${d.tem_original?o.map(linha).join(''):'<p class="oxn-vazio">Sem original (ideia nossa)</p>'}</section>
    <section class="oxn-col nosso" aria-label="Nosso"><div class="oxn-tit"><b>Nosso</b><span class="oxn-n">${esc(d.fonte_nosso||'')}</span></div><div class="oxn-meta"><span>${esc(opt.conta||((window.CM_CONFIG&&window.CM_CONFIG.perfil&&window.CM_CONFIG.perfil.handle)||'@perfil'))}</span></div>
      ${n.length?n.map(linha).join(''):'<p class="oxn-vazio">Roteiro ainda não escrito</p>'}${vid}</section>
  </div>`}
let css=false;
async function render(el,id,opt){opt=opt||{};if(!css){const s=document.createElement('style');s.textContent=CSS;document.head.appendChild(s);css=true}
  el.classList.add('oxn');
  let d;try{const r=await fetch('/original-dados?id='+encodeURIComponent(id),{cache:'no-store'});if(!r.ok)throw 0;d=await r.json()}catch(_){el.hidden=true;return false}
  if(opt.ativo&&!opt.ativo())return false;
  const h=html(d,opt);if(el.__h===h)return true;el.__h=h;el.innerHTML=h;el.hidden=false;return true}
window.OriginalXNosso={render};
})();
