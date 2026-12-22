const puppeteer=require('puppeteer-core');const fs=require('fs');
const mode=process.argv[2];
(async()=>{const b=await puppeteer.launch({executablePath:process.env.CHROME_PATH||['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','/Applications/Chromium.app/Contents/MacOS/Chromium','/usr/bin/google-chrome','/usr/bin/chromium','/usr/bin/chromium-browser',...(process.platform === 'win32' ? [ ...(process.env.PATH || '').split(';').filter(Boolean).map(d => d + '\\chrome.exe'), ...['ProgramFiles', 'ProgramFiles(x86)', 'LOCALAPPDATA'].filter(v => process.env[v]).map(v => process.env[v] + '\\Google\\Chrome\\Application\\chrome.exe'), ] : [])].find(p=>fs.existsSync(p)),headless:'new',args:['--no-sandbox','--allow-file-access-from-files']});
const p=await b.newPage();p.on('pageerror',e=>console.log('PAGEERR',e.message));p.on('console',m=>{if(m.type()==='error')console.log('CONSOLE',m.text())});
await p.setViewport({width:1080,height:1920,deviceScaleFactor:1});
await p.goto(require('url').pathToFileURL(require('path').resolve('scene4.html')).href);
await p.evaluate(d=>{window.FRDIR=d},(process.platform==='win32'?'/'+process.cwd().replace(/\\/g,'/'):process.cwd())+'/src');
await p.evaluate(async()=>{await init()});
if(mode==='events'){const ev=await p.evaluate(()=>getEvents());fs.writeFileSync('events.json',JSON.stringify(ev));console.log(ev.length,'events');await b.close();return}
if(mode==='test'){fs.mkdirSync('test',{recursive:true});
 for(const t of process.argv.slice(3).map(Number)){await p.evaluate(async t=>{await render(t)},t);await p.screenshot({path:`test/f_${t}.jpg`,type:'jpeg',quality:88});}
 await b.close();return}
const W=+process.argv[3],N=+process.argv[4],FPS=25,TOTAL=Math.round(parseFloat(process.env.DUR)*FPS);
fs.mkdirSync('fr',{recursive:true});
for(let f=W;f<TOTAL;f+=N){const _id=String(f).padStart(5,'0');if(fs.existsSync(`fr/f_${_id}.jpg`)&&fs.statSync(`fr/f_${_id}.jpg`).size>2000)continue;await p.evaluate(async t=>{await render(t)},f/FPS);
 await p.screenshot({path:`fr/f_${String(f).padStart(5,'0')}.jpg`,type:'jpeg',quality:90});}
await b.close()})();
