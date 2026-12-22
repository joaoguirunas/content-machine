#!/usr/bin/env python3
"""Coleta as métricas do Instagram (@seu_perfil) pelo Composio e regrava dados/coleta.txt.

!! NÃO TESTADO contra a API real: foi escrito sem chave do Composio na máquina. Os slugs, os nomes de argumentos
!! e o formato das respostas seguem a documentação da API REST v3, mas podem precisar de ajuste na primeira execução.

- Lê COMPOSIO_API_KEY SÓ do ambiente (nunca imprime, loga nem grava a chave).
- Conta conectada: "<SUA_CONTA_COMPOSIO>" (@seu_perfil). Override: env COMPOSIO_IG_CONTA. (NÃO usar <CONTA-ALVO>.)
- Só LEITURA no Instagram: INSTAGRAM_GET_USER_INFO, INSTAGRAM_GET_USER_INSIGHTS, INSTAGRAM_GET_IG_USER_MEDIA
  (+ INSTAGRAM_GET_IG_MEDIA_INSIGHTS por post, também só leitura, para views/alcance/salvos/compart).
- Grava dados/coleta.txt no formato do painel; o arquivo anterior vira dados/coleta.txt.anterior (nada é apagado).
- Palavra-chave e título de posts já conhecidos vêm do coleta.txt anterior; post novo usa a 1ª linha da legenda.
- Miniaturas: baixa thumbnail_url (Reel; ou media_url quando for imagem) para dados/miniaturas/<code>.jpg (reduz a ~360 px com ffmpeg se
  houver; senão grava como veio). Pula se já existir; falha de download só vai para stderr. Também NÃO TESTADO contra a API real
  (os campos thumbnail_url/media_url dependem do que o Composio devolver; as URLs da Meta expiram, por isso o download é imediato).
- Erros: mensagem clara em stderr e código de saída 1 (o coleta.txt anterior fica intacto).
Uso: COMPOSIO_API_KEY=... python3 coletar_composio.py
"""
# Windows: UTF-8 no terminal e ferramentas fora do PATH (no Mac e no Linux não faz nada)
import os as _os, sys as _sys
if _os.name == "nt":
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'scripts', 'windows'))
    try:
        import cm_windows  # noqa: F401
    except ImportError:
        pass
import os, re, sys, json, shutil, datetime, subprocess, urllib.request, urllib.error

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, "dados", "coleta.txt")
BASE = "https://backend.composio.dev/api/v3/tools/execute/"
CONTA = os.environ.get("COMPOSIO_IG_CONTA", "<SUA_CONTA_COMPOSIO>")
USER_ID = os.environ.get("COMPOSIO_USER_ID", "")        # opcional: se a conta exigir user_id além do connected_account_id
DIAS = 30
MINIATURAS = os.path.join(AQUI, "dados", "miniaturas")
FFMPEG = (os.environ.get("FFMPEG_PATH") or __import__("shutil").which("ffmpeg")
          or next((p for p in ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg") if os.path.exists(p)), "ffmpeg"))

def baixar_miniatura(m, tipo, code):
    """Só leitura no Instagram: baixa a imagem pública da mídia. Nunca levanta exceção (a coleta não pode cair por causa disso)."""
    try:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", code or ""): return
        destino = os.path.join(MINIATURAS, code + ".jpg")
        if os.path.isfile(destino): return
        mu, tu = m.get("media_url"), m.get("thumbnail_url")
        eh_video = m.get("media_type") == "VIDEO" or tipo == "REELS" or re.search(r"\.mp4(\?|$)", mu or "")
        url = tu if (eh_video or not mu) else mu
        if not url: return
        os.makedirs(MINIATURAS, exist_ok=True)
        bruto = destino + ".baixando"
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=15) as r, open(bruto, "wb") as o:
            shutil.copyfileobj(r, o)
        tmp = destino + ".tmp.jpg"
        try:
            rc = subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", bruto, "-vf", "scale=360:-2", "-q:v", "4", tmp], capture_output=True, timeout=20).returncode
        except (OSError, subprocess.SubprocessError): rc = 1
        if rc == 0 and os.path.isfile(tmp) and os.path.getsize(tmp) > 0: os.replace(tmp, destino); os.remove(bruto)
        else:
            if os.path.isfile(tmp): os.remove(tmp)
            os.replace(bruto, destino)                       # sem ffmpeg: grava como veio
    except Exception as ex:
        print(f"coletar_composio: miniatura de {code} falhou ({type(ex).__name__}: {ex})"[:300], file=sys.stderr)
        for x in (destino + ".baixando", destino + ".tmp.jpg"):
            try: os.remove(x)
            except Exception: pass

def erro(msg):
    print("coletar_composio: " + msg, file=sys.stderr); sys.exit(1)

def chamar(slug, args):
    chave = os.environ.get("COMPOSIO_API_KEY")
    if not chave: erro("COMPOSIO_API_KEY não está no ambiente.")
    corpo = {"connected_account_id": CONTA, "arguments": args}
    if USER_ID: corpo["user_id"] = USER_ID
    req = urllib.request.Request(BASE + slug, data=json.dumps(corpo).encode(), method="POST",
                                 headers={"x-api-key": chave, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r: res = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as ex:
        erro(f"{slug}: HTTP {ex.code} ({ex.read().decode('utf-8', 'replace')[:200]})")
    except (urllib.error.URLError, OSError, ValueError) as ex:
        erro(f"{slug}: falha de rede ou resposta inválida ({type(ex).__name__})")
    if not res.get("successful", True): erro(f"{slug}: o Composio recusou ({str(res.get('error'))[:200]})")
    return res.get("data") or {}

def achar(o, *chaves):
    """Primeiro valor encontrado para qualquer das chaves, olhando dentro de data/response_data."""
    for n in (o, o.get("data") if isinstance(o.get("data"), dict) else {}, o.get("response_data") if isinstance(o.get("response_data"), dict) else {}):
        for k in chaves:
            if k in n: return n[k]
    return None

def valores(ins, nome):
    """Lista de {value, end_time} de uma métrica da resposta de insights."""
    itens = achar(ins, "data") or ins.get("data") or []
    for m in itens if isinstance(itens, list) else []:
        if m.get("name") == nome: return m.get("values") or []
    return []

def total(ins, nome):
    itens = achar(ins, "data") or []
    for m in itens if isinstance(itens, list) else []:
        if m.get("name") == nome:
            t = (m.get("total_value") or {}).get("value")
            if t is not None: return int(t)
            return sum(int(v.get("value") or 0) for v in m.get("values") or [])
    return 0

def anterior():
    """code -> (palavra, titulo) do coleta.txt atual."""
    r = {}
    try:
        for ln in open(SAIDA, encoding="utf-8").read().splitlines():
            c = ln.split("|")
            if c and not c[0].startswith("#") and len(c) >= 13: r[c[2]] = (c[3], "|".join(c[12:]).strip())
    except OSError: pass
    return r

def main():
    hoje = datetime.datetime.utcnow(); ini = hoje - datetime.timedelta(days=DIAS)
    since, until = int(ini.timestamp()), int(hoje.timestamp())
    info = chamar("INSTAGRAM_GET_USER_INFO", {"ig_user_id": "me"})
    conta = (achar(info, "username"), achar(info, "followers_count"), achar(info, "follows_count"), achar(info, "media_count"))
    if conta[0] is None: erro("INSTAGRAM_GET_USER_INFO não devolveu o usuário; confira a conta conectada.")
    def ins(metrica, **extra):
        return chamar("INSTAGRAM_GET_USER_INSIGHTS", {"ig_user_id": "me", "metric": metrica, "period": "day", "since": since, "until": until, **extra})
    reach = ins("reach"); seg = ins("follower_count")
    tot = {m: ins(m, metric_type="total_value") for m in ("views", "profile_views", "accounts_engaged", "total_interactions", "website_clicks")}
    midia = chamar("INSTAGRAM_GET_IG_USER_MEDIA", {"ig_user_id": "me", "limit": 100,
                   "fields": "id,caption,media_product_type,permalink,shortcode,timestamp,like_count,comments_count,thumbnail_url,media_url"})
    itens = achar(midia, "data") or []
    if not itens: erro("INSTAGRAM_GET_IG_USER_MEDIA não devolveu posts.")
    ant = anterior(); linhas = []
    for m in itens:
        tipo = "REELS" if m.get("media_product_type") == "REELS" else "FEED"
        code = m.get("shortcode") or (m.get("permalink") or "").rstrip("/").split("/")[-1]
        baixar_miniatura(m, tipo, code)
        mi = {}
        try:
            r = chamar("INSTAGRAM_GET_IG_MEDIA_INSIGHTS", {"ig_media_id": m["id"], "metric": "views,reach,saved,shares,total_interactions" + (",ig_reels_avg_watch_time" if tipo == "REELS" else "")})
            for x in achar(r, "data") or []:
                v = (x.get("values") or [{}])[0].get("value", (x.get("total_value") or {}).get("value"))
                mi[x.get("name")] = v
        except SystemExit: pass          # métrica indisponível em algum post: deixa em branco e segue
        pal, tit = ant.get(code, ("", ((m.get("caption") or "").strip().splitlines() or [""])[0][:120]))
        f = lambda v: "" if v is None else str(int(v))
        ts = (m.get("timestamp") or "")[:16].replace("+", "")
        linhas.append("|".join([ts, tipo, code, pal, f(mi.get("views")), f(mi.get("reach")), f(m.get("like_count")), f(m.get("comments_count")),
                                f(mi.get("saved")), f(mi.get("shares")), f(mi.get("total_interactions")), f(mi.get("ig_reels_avg_watch_time")), tit.replace("|", "/")]))
    dia = lambda i: {v["end_time"][:10]: int(v.get("value") or 0) for v in valores(i, "reach")}
    reach_d = {v["end_time"][:10]: int(v.get("value") or 0) for v in valores(reach, "reach")}
    seg_d = {v["end_time"][:10]: int(v.get("value") or 0) for v in valores(seg, "follower_count")}
    out = ["#COLETA|" + hoje.strftime("%Y-%m-%dT%H:%M"), "#CONTA|%s|%s|%s|%s" % tuple(conta),
           "#TOT30|" + "|".join(f"{k}={total(v, k)}" for k, v in tot.items()),
           "#REACH|" + "|".join(f"{d}={v}" for d, v in sorted(reach_d.items())),
           "#SEGUIDORES|" + "|".join(f"{d}={v}" for d, v in sorted(seg_d.items())),
           "#POSTS ts_utc|tipo|code|palavra|views|alcance|curtidas|coment|salvos|compart|interacoes|avg_watch_ms|titulo"] + sorted(linhas, reverse=True)
    # #DIA (views/interações por dia) não vem desta coleta: preserva as linhas do arquivo anterior para não perder a série.
    try: dias = [l for l in open(SAIDA, encoding="utf-8").read().splitlines() if l.startswith("#DIA")]
    except OSError: dias = []
    out[5:5] = dias
    os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
    if os.path.isfile(SAIDA): shutil.copy2(SAIDA, SAIDA + ".anterior")
    tmp = SAIDA + ".novo"
    open(tmp, "w", encoding="utf-8").write("\n".join(out) + "\n"); os.replace(tmp, SAIDA)
    print(f"coletar_composio: ok, {len(linhas)} posts gravados em {os.path.relpath(SAIDA, AQUI)}")

if __name__ == "__main__": main()
