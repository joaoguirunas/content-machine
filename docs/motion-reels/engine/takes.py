#!/usr/bin/env python3
"""Gravação real do autor (não é HeyGen): escolha de takes + montagem do pré-edit.
uso:
  takes.py view  <raw.json>                    -> imprime a fala com tempos, pausas e palavras duvidosas (para escolher takes)
  takes.py cut   <raw.mov> <cortes.json> <saida.mp4>   -> monta o pré-edit (1920x1080, 25 fps, cortes secos)
cortes.json = [[inicio_s, fim_s], ...] na ordem final (ex.: [[3.3, 16.4]] ou vários trechos de takes diferentes)."""
# Windows: UTF-8 no terminal e ferramentas fora do PATH (no Mac e no Linux não faz nada)
import os as _os, sys as _sys
if _os.name == "nt":
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'scripts', 'windows'))
    try:
        import cm_windows  # noqa: F401
    except ImportError:
        pass
import sys,json,subprocess
def view(p):
    d=json.load(open(p, encoding="utf-8"))
    for s in d['segments']:
        print(f"[{s['start']:.2f}-{s['end']:.2f}]"); prev=None; out=[]
        for w in s['words']:
            gap=(w['start']-prev) if prev is not None else 0; f=''
            if gap>0.45: f+=f' <pausa {gap:.1f}s>'
            if w['probability']<0.6: f+='?'
            out.append(f"{f}{w['word'].strip()}@{w['start']:.1f}"); prev=w['end']
        print('  '+' '.join(out))
def cut(raw,cl,out):
    cuts=json.load(open(cl, encoding="utf-8")); n=len(cuts); parts=[]; ins=''
    for i,(a,b) in enumerate(cuts):
        d=b-a
        parts.append(f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS,fps=25,scale=1920:1080,setsar=1[v{i}]")
        parts.append(f"[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=0.012,afade=t=out:st={max(0,d-0.02):.3f}:d=0.02[a{i}]")
        ins+=f"[v{i}][a{i}]"
    parts.append(f"{ins}concat=n={n}:v=1:a=1[v][a]")
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-i',raw,'-filter_complex',';'.join(parts),'-map','[v]','-map','[a]','-c:v','libx264','-preset','slow','-crf','14','-pix_fmt','yuv420p','-r','25','-c:a','aac','-b:a','256k','-movflags','+faststart',out]
    subprocess.check_call(cmd); print('pré-edit:',out)
    t=0; em=[]
    for a,b in cuts[:-1]: t+=b-a; em.append(round(t,2))
    print('emendas (s no pré-edit):',em)
if __name__=='__main__':
    c=sys.argv[1]
    if c=='view': view(sys.argv[2])
    elif c=='cut': cut(sys.argv[2],sys.argv[3],sys.argv[4])
    else: print(__doc__)
