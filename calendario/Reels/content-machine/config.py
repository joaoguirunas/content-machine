"""Loader único da configuração do painel (sem dependências externas).

Procura config.json na raiz do projeto (derivada deste arquivo, nunca caminho fixo) e cai para config.example.json.
Valida as chaves obrigatórias com mensagem clara. Esquema: docs/config.schema.json.
"""
import os, json

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ_PROJETO = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))   # content-machine -> Reels -> Calendário -> raiz do projeto
OBRIGATORIAS = [("marca", "nome"), ("marca", "handle"), ("painel", "porta"), ("tts", "voice_id"), ("tts", "model_id"),
                ("avatar", "look_id"), ("canais", "reels"), ("canais", "carrosseis"), ("canais", "linkedin")]
PADRAO = {"marca": {"apresentador": "", "idioma": "pt-BR"}, "painel": {"modo_teste": False, "somente_leitura": False},
          "tts": {"nome": "", "prefixo": ""}, "avatar": {"resolucao": "1920x1080"}, "sessoes": {"site": ""}, "caminhos": {"memoria_dir": ""},
          "teste_gancho": {"horas": [9, 13, 18], "fuso_horas": -3}}

class ConfigErro(Exception): pass

def achar():
    """Caminho do config em uso: config.json, senão config.example.json (None se nenhum existir)."""
    for nome in ("config.json", "config.example.json"):
        p = os.path.join(RAIZ_PROJETO, nome)
        if os.path.isfile(p): return p
    return None

def carregar(caminho=None):
    p = caminho or achar()
    if not p: raise ConfigErro("config.json não encontrado em %s (copie config.example.json para config.json e preencha)." % RAIZ_PROJETO)
    try:
        with open(p, encoding="utf-8") as f: c = json.load(f)
    except ValueError as x: raise ConfigErro("%s: JSON inválido (%s)." % (p, x))
    if not isinstance(c, dict): raise ConfigErro("%s: a raiz deve ser um objeto JSON." % p)
    for sec, vals in PADRAO.items():
        if not isinstance(c.get(sec), dict): c[sec] = {}
        for k, v in vals.items(): c[sec].setdefault(k, v)
    faltam = []
    for sec, k in OBRIGATORIAS:
        v = (c.get(sec) or {}).get(k)
        if v is None or v == "": faltam.append("%s.%s" % (sec, k))
    if faltam: raise ConfigErro("%s: faltam chaves obrigatórias: %s." % (p, ", ".join(faltam)))
    if not isinstance(c["painel"]["porta"], int): raise ConfigErro("%s: painel.porta deve ser inteiro." % p)
    for e in ("reels", "carrosseis", "linkedin"):
        if not isinstance(c["canais"][e], list): raise ConfigErro("%s: canais.%s deve ser uma lista." % (p, e))
    tg = c["teste_gancho"]; hs = tg["horas"]
    if not isinstance(hs, list) or not hs or any(type(h) is not int or not 0 <= h <= 23 for h in hs):
        raise ConfigErro("%s: teste_gancho.horas deve ser uma lista de horas inteiras de 0 a 23 (ex.: [9, 13, 18])." % p)
    tg["horas"] = sorted(set(hs)); fz = tg["fuso_horas"]
    if isinstance(fz, bool) or not isinstance(fz, (int, float)) or not -12 <= fz <= 14:
        raise ConfigErro("%s: teste_gancho.fuso_horas deve ser um número de -12 a 14 (ex.: -3)." % p)
    c["_origem"] = p
    return c

def publica(c, somente_leitura):
    """Parte pública (sem caminhos locais) para GET /api/config."""
    canais, vistos = [], set()
    for e in ("reels", "carrosseis", "linkedin"):
        for n in c["canais"][e]:
            if n not in vistos: vistos.add(n); canais.append(n)
    m = c["marca"]
    return {"perfil": {"nome": m["nome"], "handle": m["handle"], "apresentador": m.get("apresentador", ""), "idioma": m.get("idioma", "pt-BR")},
            "voz_padrao": c["tts"]["voice_id"], "look_avatar": c["avatar"]["look_id"], "canais": canais,
            "canais_por_esteira": {e: list(c["canais"][e]) for e in ("reels", "carrosseis", "linkedin")},
            "modo_teste": bool(c["painel"]["modo_teste"]), "somente_leitura": bool(somente_leitura)}
