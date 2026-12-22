# Windows: UTF-8 no terminal e ferramentas fora do PATH (no Mac e no Linux não faz nada)
import os as _os, sys as _sys
if _os.name == "nt":
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'scripts', 'windows'))
    try:
        import cm_windows  # noqa: F401
    except ImportError:
        pass
import json,re,difflib,unicodedata,os,subprocess
TX=os.environ['TEXTOS']  # json {s01:'frase',...} = texto EXATO falado (pra/tá), na ordem
def norm(w):
    w=unicodedata.normalize('NFD',w.lower()); w=''.join(c for c in w if not unicodedata.combining(c)); w=re.sub(r'[^a-z0-9]','',w)
    return {'para':'pra','esta':'ta','estou':'to','cloud':'claude','ira':'ia'}.get(w,w)
d=json.load(open('a.json', encoding="utf-8"))
ww=[x for s in d['segments'] for x in s['words'] if norm(x['word'])]
tx=json.load(open(TX, encoding="utf-8")); keys=sorted(tx)
sw=[];sid=[]
for k in keys:
    for w in tx[k].split(): sw.append(w); sid.append(k)
a=[norm(w) for w in sw]; b=[norm(x['word']) for x in ww]
sm=difflib.SequenceMatcher(None,a,b,autojunk=False)
n=len(sw); st=[None]*n; en=[None]*n
for blk in sm.get_matching_blocks():
    for i in range(blk.size): st[blk.a+i]=ww[blk.b+i]['start']; en[blk.a+i]=ww[blk.b+i]['end']
TOT=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0','src.mp4']))
i=0
while i<n:
    if st[i] is None:
        j=i
        while j<n and st[j] is None: j+=1
        t0=en[i-1] if i>0 else 0.0; t1=st[j] if j<n else TOT
        for k in range(i,j): st[k]=t0+(t1-t0)*(k-i)/(j-i); en[k]=t0+(t1-t0)*(k-i+1)/(j-i)
        i=j
    else: i+=1
print('palavras',n,'casadas',sum(x.size for x in sm.get_matching_blocks()))
words=[dict(w=sw[i],s=st[i],e=en[i],k=sid[i]) for i in range(n)]
S={}
for w in words: S.setdefault(w['k'],w['s'])
def s(k): return round(S[k],3)
SC=[ # id,start,end,h,ov,dk,stage
 ('c1',0,s('s02'),960,0,0,-1),('c2',s('s02'),s('s03'),1920,0,1,-1),('c3',s('s03'),s('s05'),960,0,0,-1),('c4',s('s05'),s('s06'),960,0,0,-1),
 ('c5',s('s06'),s('s08'),960,0,0,0),('c6',s('s08'),s('s09'),960,0,0,1),('c7',s('s09'),s('s10'),960,0,0,2),('c8',s('s10'),s('s12'),960,0,0,3),
 ('c9',s('s12'),s('s13'),1920,0,1,-1),('c10',s('s13'),s('s14'),960,0,0,4),('c10b',s('s14'),s('s15'),1920,1,0,-1),('c11',s('s15'),s('s17'),960,0,0,5),
 ('c12',s('s17'),s('s18'),1920,1,0,-1),('c13',s('s18'),TOT+0.5,1920,1,0,-1)]
LAY=[[0,0,.5],[s('s02'),0,1],[s('s03'),0,.5],[s('s12'),0,1],[s('s13'),0,.5],[s('s14'),0,0],[s('s15'),0,.5],[s('s17'),0,0]]
SWEEPS=[s('s05'),s('s06'),s('s08'),s('s09'),s('s10')]
full_t=[(s('s14'),s('s15')),(s('s17'),TOT+1)]
ks=sorted(S,key=lambda k:S[k]); Z=[];
for i,k in enumerate(ks):
    full=any(a0<=S[k]<b0 for a0,b0 in full_t)
    z=1.0 if i%2==0 else (1.0 if full else 1.13)
    Z.append([round(S[k],3),z])
KEY={'exemplo','teste','vídeo','cena','legenda','título'}
def nk(w): return re.sub(r'[^\wÀ-ÿ%]','',w.lower())
chunks=[];cur=[]
for w in words:
    cur.append(w)
    if re.search(r'[.,:;!?]$',w['w']) or len(cur)>=3 or sum(len(x['w'])+1 for x in cur)>=22: chunks.append(cur);cur=[]
if cur: chunks.append(cur)
caps=[]
for i,c in enumerate(chunks):
    t0=c[0]['s']-0.03; t1=c[-1]['e']+0.4
    if i+1<len(chunks): t1=min(t1,chunks[i+1][0]['s']-0.02)
    t1=max(t1,c[-1]['e']+0.05)
    used=False; ws=[]
    for x in c:
        k=nk(x['w']) in KEY and not used
        if k: used=True
        ws.append(dict(t=re.sub(r'[.,;:]+$','',x['w']),s=round(x['s']-0.03,3),k=k))
    caps.append(dict(s=round(t0,3),e=round(t1,3),w=ws))
html=open('tpl4.html', encoding="utf-8").read()
rep={'__SC__':json.dumps([dict(id=a,s=b,e=c,h=h,ov=o,dk=dk,st=st) for a,b,c,h,o,dk,st in SC]),'__CAPS__':json.dumps(caps,ensure_ascii=False),'__LAY__':json.dumps(LAY),'__ZOOMS__':json.dumps(Z),'__SWEEPS__':json.dumps(SWEEPS),'__NF__':str(round(TOT*25))}
rep['__DS__']=os.environ.get('DS_DIR') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../../brand/default'))
for k,v in rep.items(): html=html.replace(k,v)
html=html.replace("left:-1500px;width:1400px","left:-1900px;width:1700px").replace("SW.style.left=(-1500+eio(p)*(1500+1080+400)+0)+'px'","SW.style.left=(-1900+eio(p)*3480)+'px'")
open('scene4.html','w', encoding="utf-8").write(html)
json.dump(dict(SC=SC,LAY=LAY,SWEEPS=SWEEPS),open('plan.json','w', encoding="utf-8"))
print(len(caps),'legendas');print([(a,round(b,1),round(c,1)) for a,b,c,*_ in SC])
