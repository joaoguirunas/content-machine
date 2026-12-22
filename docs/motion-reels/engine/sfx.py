# Windows: UTF-8 no terminal e ferramentas fora do PATH (no Mac e no Linux não faz nada)
import os as _os, sys as _sys
if _os.name == "nt":
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'scripts', 'windows'))
    try:
        import cm_windows  # noqa: F401
    except ImportError:
        pass
import numpy as np,json,wave
SR=44100; rng=np.random.default_rng(11)
def ex(n,k): return np.exp(-np.arange(n)/SR*k)
def lp(x,a):
    y=np.zeros_like(x);p=0.0
    for i in range(len(x)): p+=a*(x[i]-p); y[i]=p
    return y
def tap():
    n=int(.11*SR); t=np.arange(n)/SR; ph=2*np.pi*np.cumsum(620-260*np.minimum(t/0.05,1))/SR
    return np.sin(ph)*ex(n,38)*(1-np.exp(-t*900))
def tick():
    n=int(.04*SR); x=np.diff(rng.standard_normal(n+1)); x=lp(x,.5); return x*ex(n,170)*1.2
def chime():
    n=int(1.0*SR); t=np.arange(n)/SR; a=(1-np.exp(-t*600))
    return (np.sin(2*np.pi*988*t)*ex(n,5.5)+.55*np.sin(2*np.pi*1482*t)*ex(n,6.5)+.18*np.sin(2*np.pi*2964*t)*ex(n,10))*a*.7
def thud():
    n=int(.8*SR); t=np.arange(n)/SR; f=48+34*np.exp(-t*18); ph=2*np.pi*np.cumsum(f)/SR
    return np.sin(ph)*ex(n,7)*(1-np.exp(-t*500))
def swish(d=.46,f0=350,f1=2600):
    n=int(d*SR); x=rng.standard_normal(n); y=np.zeros(n); lo=0.0;bp=0.0
    f=np.geomspace(f0,f1,n); q=0.35
    for i in range(n):
        g=2*np.sin(np.pi*f[i]/SR); hi=x[i]-lo-q*bp; bp+=g*hi; lo+=g*bp; y[i]=bp
    e=np.sin(np.pi*np.arange(n)/n)**3; y=y*e; return y/np.max(np.abs(y))
def zap():
    n=int(.28*SR); t=np.arange(n)/SR; x=np.diff(rng.standard_normal(n+1)); x=x*ex(n,40)
    ph=2*np.pi*np.cumsum(2600*np.exp(-t*14)+300)/SR; s=np.sin(ph)*ex(n,16)
    return (x*.5+s*.8)*(1-np.exp(-t*2000))
def swell(d=1.0):
    n=int(d*SR); x=rng.standard_normal(n); y=lp(x,.02)*8; y=y*np.linspace(0,1,n)**2.2; return y/np.max(np.abs(y))
S={'pop':(tap(),.16),'tick':(tick(),.10),'ding':(chime(),.13),'thud':(thud(),.34),'whoosh':(swish(),.12),'zap':(zap(),.17),'swell':(swell(),.11)}
ev=json.load(open('events.json', encoding="utf-8")); plan=json.load(open('plan.json', encoding="utf-8"))
for b in plan['SWEEPS']: ev.append(dict(t=b-0.22,k='whoosh'))
prev=plan['LAY'][0][2]
for t,_,r in plan['LAY'][1:]:
    if r!=prev: ev.append(dict(t=t-0.14,k='whoosh'))
    prev=r
ev.append(dict(t=plan['LAY'][1][0]-0.75,k='swell'))
import os
TOT=int((float(os.environ['DUR'])+1)*SR); out=np.zeros(TOT); last={}
for e in sorted(ev,key=lambda e:e['t']):
    w,g=S[e['k']]; s=int(max(0,e['t'])*SR)
    if e['k'] in last and e['t']-last[e['k']]<0.07: g*=0.5
    last[e['k']]=e['t']; m=min(len(w),TOT-s); out[s:s+m]+=w[:m]*g
out=np.tanh(out*1.05)
pcm=(out*32767).astype(np.int16); print("pico",float(np.max(np.abs(out))))
with wave.open('sfx.wav','wb') as f: f.setnchannels(1);f.setsampwidth(2);f.setframerate(SR);f.writeframes(pcm.tobytes())
print(len(ev),'efeitos')
