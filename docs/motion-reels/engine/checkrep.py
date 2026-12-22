#!/usr/bin/env python3
"""Revisão de repetições de um pré-edit. Transcreve CADA trecho (clip) do cortes.json isolado (whisper não "limpa" repetição
em trecho curto), imprime o texto de cada um e sinaliza:
  - começo do trecho repetindo o final do anterior (n>=2 palavras);
  - sequência repetida dentro do trecho ou entre trechos vizinhos (n-grama >=3, ou bigrama com 4+ letras no total, em janela de 12 palavras);
  - trecho que termina/começa colado em outro (<0,12 s) sem pausa.
uso: checkrep.py <raw.wav> <cortes.json> [pasta-tmp]   (roda whisper pelo semáforo)"""
# Windows: UTF-8 no terminal e ferramentas fora do PATH (no Mac e no Linux não faz nada)
import os as _os, sys as _sys
if _os.name == "nt":
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'scripts', 'windows'))
    try:
        import cm_windows  # noqa: F401
    except ImportError:
        pass
import sys, json, os, re, subprocess, unicodedata
raw, cj = sys.argv[1], sys.argv[2]
tmp = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(raw)), 'chk')
os.makedirs(tmp, exist_ok=True)
ENG = os.path.dirname(os.path.abspath(__file__))
def norm(w):
    w = unicodedata.normalize('NFD', w.lower()); w = ''.join(c for c in w if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]', '', w)
cuts = json.load(open(cj, encoding="utf-8")); texts = []
for i, (a, b) in enumerate(cuts):
    wav = f'{tmp}/c{i:02d}.wav'
    subprocess.check_call(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', str(a), '-t', str(b - a), '-i', raw, '-ac', '1', '-ar', '16000', wav])
    subprocess.call([os.environ.get('CM_BASH', 'bash'), f'{ENG}/lock.sh'.replace(os.sep, '/'), 'whisper', '1', '--', 'whisper', wav, '--language', 'pt', '--model', 'medium',
                     '--condition_on_previous_text', 'False', '--output_format', 'txt', '--output_dir', tmp], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    t = open(f'{tmp}/c{i:02d}.txt', encoding="utf-8").read().strip()
    texts.append(t); print(f'[{i+1:02d}] {a:.2f}-{b:.2f}  {t}')
flags = []
W = [[x for x in map(norm, t.split()) if x] for t in texts]
for i in range(len(W)):
    w = W[i]
    for n in (3, 2):  # repetição interna
        seen = {}
        for k in range(len(w) - n + 1):
            g = tuple(w[k:k + n])
            if n == 2 and sum(len(x) for x in g) < 5: continue
            if g in seen and k - seen[g] <= 12: flags.append(f'trecho {i+1}: repete "{" ".join(g)}" ({texts[i][:70]})')
            seen[g] = k
    if i:  # borda entre trechos
        p = W[i - 1]
        for n in range(min(6, len(p), len(w)), 1, -1):
            if p[-n:] == w[:n] or any(p[j:j + n] == w[:n] for j in range(max(0, len(p) - 10), len(p) - n + 1)):
                flags.append(f'emenda {i}->{i+1}: começo do trecho {i+1} repete o fim do {i} ("{" ".join(w[:n])}")'); break
        if len(p) and len(w) and p[-1] == w[0] and len(p[-1]) > 2: flags.append(f'emenda {i}->{i+1}: mesma palavra "{w[0]}" no fim e no começo')
        if cuts[i][0] - cuts[i - 1][1] < 0.12 and cuts[i][0] > cuts[i - 1][1]: flags.append(f'emenda {i}->{i+1}: trechos quase colados no bruto')
print('\n== SINALIZAÇÕES ==')
print('\n'.join(flags) if flags else 'nenhuma repetição detectada')

# bordas: nível de áudio logo ANTES do início e logo DEPOIS do fim de cada trecho (fora do corte) — se alto, cortou palavra
print('\n== BORDAS (dB nos 80 ms fora do corte; > -38 = suspeito de palavra cortada) ==')
def level(t0, dur):
    t0 = max(0, t0)
    r = subprocess.run(['ffmpeg', '-hide_banner', '-ss', str(t0), '-t', str(dur), '-i', raw, '-af', 'volumedetect', '-f', 'null', '-'], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = re.search(r'mean_volume: (-?[\d.]+)', r); return float(m.group(1)) if m else -99
for i, (a, b) in enumerate(cuts):
    la, lb = level(a - 0.08, 0.08), level(b, 0.08)
    bad = [x for x, l in (('início', la), ('fim', lb)) if l > -38]
    print(f'[{i+1:02d}] antes={la:.0f} depois={lb:.0f}' + (f'  <-- SUSPEITO ({", ".join(bad)})' if bad else ''))
