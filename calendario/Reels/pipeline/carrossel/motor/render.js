#!/usr/bin/env node
/* Captura os slides da página do carrossel no Chrome headless (protocolo DevTools, sem dependências npm).
   Mesma técnica do motor de edição (Reels/pipeline/edicao/motor/render.js), adaptada para 1080x1350 e PNG por slide.
   Uso: node render.js config.json
   config: { html, pasta, n, auditoria_json }  -> pasta/slide-01.png … e o JSON da auditoria por slide */
const fs = require('fs');
const path = require('path');
const os = require('os');
const { spawn } = require('child_process');

const cfg = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const W = 1080, H = 1350;
const CHROME = process.env.CHROME_PATH || [
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/Applications/Chromium.app/Contents/MacOS/Chromium',
  '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
  ...(process.platform === 'win32' ? [
    ...(process.env.PATH || '').split(';').filter(Boolean).map(d => d + '\\chrome.exe'),
    ...['ProgramFiles', 'ProgramFiles(x86)', 'LOCALAPPDATA'].filter(v => process.env[v]).map(v => process.env[v] + '\\Google\\Chrome\\Application\\chrome.exe'),
  ] : []),
].find(p => fs.existsSync(p));
if (!CHROME) { console.error('Chrome não encontrado (defina CHROME_PATH)'); process.exit(2); }

function lancarChrome() {
  const perfil = fs.mkdtempSync(path.join(os.tmpdir(), 'cm-carrossel-chrome-'));
  const ch = spawn(CHROME, [
    '--headless=new', '--remote-debugging-port=0', `--user-data-dir=${perfil}`,
    '--no-first-run', '--no-default-browser-check', '--hide-scrollbars', '--mute-audio',
    '--disable-extensions', '--force-device-scale-factor=1', `--window-size=${W},${H}`,
    '--allow-file-access-from-files', 'about:blank',
  ], { stdio: ['ignore', 'ignore', 'pipe'] });
  return new Promise((ok, falha) => {
    let buf = '';
    const t = setTimeout(() => falha(new Error('Chrome não respondeu em 30 s')), 30000);
    ch.stderr.on('data', d => {
      buf += d.toString();
      const m = buf.match(/DevTools listening on (ws:\/\/\S+)/);
      if (m) { clearTimeout(t); ok({ ch, ws: m[1], perfil }); }
    });
    ch.on('exit', c => falha(new Error('Chrome saiu com código ' + c)));
  });
}

class CDP {
  constructor(url) {
    this.id = 0; this.pend = new Map(); this.ouv = [];
    this.ws = new WebSocket(url);
    this.aberto = new Promise((ok, f) => { this.ws.onopen = ok; this.ws.onerror = f; });
    this.ws.onmessage = ev => {
      const m = JSON.parse(ev.data);
      if (m.id && this.pend.has(m.id)) {
        const { ok, falha } = this.pend.get(m.id); this.pend.delete(m.id);
        m.error ? falha(new Error(m.error.message)) : ok(m.result);
      } else if (m.method) this.ouv.forEach(f => f(m));
    };
  }
  send(method, params = {}, sessionId) {
    const id = ++this.id;
    this.ws.send(JSON.stringify({ id, method, params, sessionId }));
    return new Promise((ok, falha) => this.pend.set(id, { ok, falha }));
  }
  esperar(method) { return new Promise(ok => { const f = m => { if (m.method === method) { this.ouv = this.ouv.filter(x => x !== f); ok(m); } }; this.ouv.push(f); }); }
}

async function main() {
  const { ch, ws, perfil } = await lancarChrome();
  try {
    const cdp = new CDP(ws); await cdp.aberto;
    const { targetId } = await cdp.send('Target.createTarget', { url: 'about:blank' });
    const { sessionId: s } = await cdp.send('Target.attachToTarget', { targetId, flatten: true });
    await cdp.send('Page.enable', {}, s);
    await cdp.send('Runtime.enable', {}, s);
    const erros = [];
    cdp.ouv.push(m => { if (m.method === 'Runtime.exceptionThrown') erros.push(JSON.stringify(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text)); });
    await cdp.send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false }, s);
    const carregou = cdp.esperar('Page.loadEventFired');
    await cdp.send('Page.navigate', { url: cfg.html }, s);
    await carregou;
    if (erros.length) throw new Error('página falhou: ' + erros.join(' | '));
    const r = await cdp.send('Runtime.evaluate', { expression: 'window.pronto', awaitPromise: true, returnByValue: true }, s);
    if (r.exceptionDetails) throw new Error('página falhou: ' + JSON.stringify(r.exceptionDetails.exception?.description || r.exceptionDetails.text));
    const n = r.result.value;
    fs.mkdirSync(cfg.pasta, { recursive: true });
    const aud = [];
    const quadro2 = () => cdp.send('Runtime.evaluate', { expression: 'new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))', awaitPromise: true }, s);
    if (cfg.video) {
      // camada de cima da capa em vídeo: PNG com transparência, um por quadro
      const v = cfg.video;
      fs.mkdirSync(v.pasta_quadros, { recursive: true });
      await cdp.send('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } }, s);
      await cdp.send('Runtime.evaluate', { expression: `document.documentElement.classList.add('transparente'); mostrar(${v.slide}); renderAt(${v.slide}, ${v.t_forte})` }, s);
      await quadro2();
      await cdp.send('Runtime.evaluate', { expression: `mostrar(${v.slide})` }, s);   // posiciona com o título inteiro
      await quadro2();
      const n = Math.round(v.duracao * v.fps);
      for (let f = 0; f < n; f++) {
        await cdp.send('Runtime.evaluate', { expression: `renderAt(${v.slide}, ${(f / v.fps).toFixed(5)})` }, s);
        const { data } = await cdp.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false, clip: { x: 0, y: 0, width: W, height: H, scale: 1 } }, s);
        fs.writeFileSync(path.join(v.pasta_quadros, `q${String(f).padStart(4, '0')}.png`), Buffer.from(data, 'base64'));
      }
      await cdp.send('Runtime.evaluate', { expression: `renderAt(${v.slide}, ${v.t_forte})` }, s);
      const a = await cdp.send('Runtime.evaluate', { expression: `JSON.stringify(auditar(${v.slide}))`, returnByValue: true }, s);
      fs.writeFileSync(v.auditoria_json, a.result.value);
      await cdp.send('Emulation.setDefaultBackgroundColorOverride', {}, s);
      await cdp.send('Runtime.evaluate', { expression: `document.documentElement.classList.remove('transparente')` }, s);
      console.log('capa em vídeo: ' + n + ' quadros');
    }
    for (let i = 0; i < n; i++) {
      const e = await cdp.send('Runtime.evaluate', { expression: `mostrar(${i})`, returnByValue: true }, s);
      if (e.exceptionDetails) throw new Error('mostrar falhou no slide ' + (i + 1));
      // o layout do título (text-wrap: balance) pode assentar só no quadro seguinte: espera, reposiciona e espera de novo
      await quadro2();
      await cdp.send('Runtime.evaluate', { expression: `mostrar(${i})`, returnByValue: true }, s);
      await quadro2();
      const { data } = await cdp.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false, clip: { x: 0, y: 0, width: W, height: H, scale: 1 } }, s);
      const nome = path.join(cfg.pasta, `slide-${String(i + 1).padStart(2, '0')}.png`);
      fs.writeFileSync(nome, Buffer.from(data, 'base64'));
      const a = await cdp.send('Runtime.evaluate', { expression: `JSON.stringify(auditar(${i}))`, returnByValue: true }, s);
      if (a.exceptionDetails) throw new Error('auditoria falhou no slide ' + (i + 1) + ': ' + JSON.stringify(a.exceptionDetails.exception?.description));
      aud.push(JSON.parse(a.result.value));
      console.log(nome);
    }
    fs.writeFileSync(cfg.auditoria_json, JSON.stringify(aud, null, 1));
  } finally {
    ch.kill('SIGTERM');
    setTimeout(() => { try { fs.rmSync(perfil, { recursive: true, force: true }); } catch (e) { } }, 1500);
  }
}
main().then(() => setTimeout(() => process.exit(0), 1800)).catch(e => { console.error('ERRO render: ' + e.message); setTimeout(() => process.exit(1), 1800); });
