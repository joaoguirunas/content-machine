#!/usr/bin/env python3
"""Content Machine: planejamento e produção de conteúdo (marca, handle e IDs vêm de config.json; ver config.py).

Duas fontes, ligadas pelo id do post (DD-PALAVRA):
  - conteudo.js  -> planejamento: posts, pauta, gancho, tipo, formato, caminho do roteiro. Este servidor só LÊ.
  - estrategia.js -> texto da aba Estratégia. Este servidor só entrega o arquivo.
  - producao.js  -> estado de produção: colunas do kanban, voz e a etapa de cada post. É o ÚNICO arquivo que este servidor regrava.
Lê também os roteiros em docs/.../roteiros/reel-DD-PALAVRA.md e a fila de jobs.

Pastas = colunas. Cada coluna do kanban é uma pasta em Reels/ com o MESMO nome da coluna (os dois saem de
"colunas" em producao.js). A pasta de cada Reel (DD-PALAVRA) mora dentro da pasta da coluna em que o card está
e se move junto com o card: Reels/<N - Coluna>/DD-PALAVRA/ com roteiro.md, job-<etapa>.json, saídas e historico/.

Esteira por fila de arquivos (sem chave de API aqui: quem gera é um worker do Claude pelos conectores MCP):
  - Só o Roteiro precisa de aprovação. Aprovar (botão ou arrastar) leva o card e a pasta para "2 - Áudio".
  - Ao entrar numa etapa automática (audio, video, edicao) o servidor grava job-<etapa>.json na pasta do Reel,
    com status "pendente" (depois da janela de 5 s do "Desfazer").
  - Um worker (sessão do Claude) acha a pasta pelo id, marca "fazendo", gera, grava a saída e marca "pronto" ou "erro".
  - Este servidor confere a fila a cada poucos segundos: job "pronto" + arquivo de saída existente
    => a pasta vai para a coluna seguinte, o card avança e o job da próxima etapa é gravado. Para em "5 - Finalizado".
  - Mover = renomear a pasta (atômico) + gravar producao.js. Se a pasta não mover, o card não muda.
  - A pasta nunca é movida com job "fazendo" dentro, a não ser quando o usuário volta o card (aí o job é cancelado).
  - A PASTA VENCE: se alguém mover a pasta de um Reel à mão para outra coluna, producao.js acompanha (com as regras
    de um movimento pelo painel) e isso vai para servidor.log. Pasta duplicada ou sumida: o card não se move.
  - Reels (12 colunas): 1 Roteiro · 2 Áudio · 3 Vídeo · 4 Edição · 5 Capa · 6 Conteúdo Site ·
    7 Automação · 8 Aprovação · 9 Reel de Teste · 10 Reprovados · 11 Promovidos · 12 Publicados (+ 0 - Arquivados, auxiliar). SEM Agendamento.
      capa pronta (capa.png)                        -> 6 Conteúdo Site (grava job-conteudo.json)
      site.json com "url" que responde (HTTP < 400) -> 7 Automação (grava job-automacao.json)
      automação ativa                               -> 8 Aprovação (só o autor aprova: Aprovar ou arrastar para Reel de Teste)
      autor aprova (vídeo, capa, legenda, página, DM) -> 9 Reel de Teste (aprovacao-final.json + job-teste-ig.json; só Instagram, mLabs trialReels)
      teste-ig.json veredicto morto (skip > 75)     -> 10 Reprovados (o autor também pode arrastar para lá)
      autor clica Promover (vencedor)                -> 11 Promovidos (grava promocao.json + job-agendamento.json: IG feed, TikTok, Shorts)
      publicado.json na pasta (rotina diária)       -> 12 Publicados
    O avanço automático respeita a janela do "Desfazer" e nunca move pasta com job "fazendo".
  - Carrosséis (sem mudança): 1 Roteiro · 2 Criação de imagens · 3 Produção · 4 Finalização · 5 Finalizado · 6 Automação ·
    7 Agendamento · 8 Publicado. Automação e Agendamento por arrastar, de Finalizado em diante.
  - Id interno de Agendamento continua "agendado". Fluxo do mLabs por PALAVRA-CHAVE em todos os posts (targetScope "all"),
    criado antes da publicação; o worker grava automacao.json (flow_id, canais, estado). Ativar só com "sim" do usuário.
  - "Marcar como publicado" (clique + confirmação) continua como reserva: Reels de Aprovação até Promovidos,
    carrosséis de Finalizado até Agendamento.
  - Legenda obrigatória: o roteiro só é aprovado (botão, arrastar ou pasta movida à mão) com a seção "## Legenda" preenchida.
Contrato completo: Reels/pipeline/FILA.md

Dashboard: GET /dashboard-dados (JSON lido de dados/coleta.txt) · POST /dashboard/atualizar (dispara coletar_composio.py, só com COMPOSIO_API_KEY).

Uso: python3 Reels/content-machine/servidor.py  ->  http://127.0.0.1:8767 (painel.porta)
"""
# Windows: UTF-8 no terminal e ferramentas fora do PATH (no Mac e no Linux não faz nada)
import os as _os, sys as _sys
if _os.name == "nt":
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'scripts', 'windows'))
    try:
        import cm_windows  # noqa: F401
    except ImportError:
        pass
import os, re, json, time, datetime, unicodedata, mimetypes, http.server, socketserver, urllib.parse, threading, sys
import config as _cfg                                  # loader único: config.json na raiz do projeto (cai para config.example.json)

AQUI = os.path.dirname(os.path.abspath(__file__))
try: CONF = _cfg.carregar()
except _cfg.ConfigErro as _x: sys.exit("Content Machine: configuração inválida. %s" % _x)
SOMENTE_LEITURA = os.environ.get("PAINEL_SOMENTE_LEITURA") == "1" or bool(CONF["painel"].get("somente_leitura"))   # sem migrar/reconciliar/mover/fila; POSTs recusados
HANDLE = CONF["marca"]["handle"]
RAIZ = os.path.dirname(os.path.dirname(AQUI))          # <projeto>/Calendário (derivado deste arquivo)
REELS = os.path.join(RAIZ, "Reels")                    # esteira dos Reels: Reels/<N - Coluna>/DD-PALAVRA/
def _achar_carrosseis():
    """Pasta da esteira dos carrosséis, ao lado de Reels/ (o nome pode estar em NFC ou NFD no disco)."""
    try:
        for n in os.listdir(RAIZ):
            if unicodedata.normalize("NFC", n) == "Carrosséis" and os.path.isdir(os.path.join(RAIZ, n)): return os.path.join(RAIZ, n)
    except OSError: pass
    return os.path.join(RAIZ, unicodedata.normalize("NFC", "Carrosséis"))
CARROSSEIS = _achar_carrosseis()                       # esteira dos carrosséis: Carrosséis/<N - Coluna>/DD-C-PALAVRA/
LINKEDIN = os.path.join(RAIZ, "LinkedIn")              # esteira do LinkedIn (29/11): LinkedIn/<N - Coluna>/DD-L-PALAVRA/
ESTEIRAS = {"reels": REELS, "carrosseis": CARROSSEIS, "linkedin": LINKEDIN}
LEGADO = os.path.join(REELS, "producao")              # pasta antiga: o que houver é migrado ao iniciar
LOG = os.path.join(AQUI, "servidor.log")
COLS, ONDE, JA_AVISADO = {"reels": {}, "carrosseis": {}, "linkedin": {}}, {}, set()   # esteira -> {id da coluna: nome (= nome da pasta)}; id do post -> etapa
CONTEUDO = os.path.join(AQUI, "conteudo.js")          # planejamento (só leitura)
ESTADO = os.path.join(AQUI, "producao.js")            # estado de produção (único arquivo regravado)
PREFIXO = "window.PRODUCAO = "
PORTA = int(os.environ.get("KANBAN_PORTA") or CONF["painel"]["porta"])   # KANBAN_PORTA vence a config
ESPERA_DESFAZER = float(os.environ.get("KANBAN_ESPERA", "6"))   # o "Desfazer" dura 5 s: o job só é gravado depois
INTERVALO = float(os.environ.get("KANBAN_INTERVALO", "3"))      # conferência da fila
VOZ_PADRAO = {"voice_id": CONF["tts"]["voice_id"], "nome": CONF["tts"].get("nome", ""), "model_id": CONF["tts"]["model_id"], "prefixo": CONF["tts"].get("prefixo", "")}   # voz em producao.js (voz) vence esta
TRAVA = threading.RLock()
ESTATICOS = {"index.html": "text/html; charset=utf-8", "previa.html": "text/html; charset=utf-8", "conteudo.js": "text/javascript; charset=utf-8",
             "producao.js": "text/javascript; charset=utf-8", "cm-config.js": "text/javascript; charset=utf-8", "original.js": "text/javascript; charset=utf-8",
             "estrategia.js": "text/javascript; charset=utf-8",   # aba Estratégia: só leitura
             "processo.js": "text/javascript; charset=utf-8",     # aba Processo: dados editáveis em processo-dados.json
             "simbolo-lockup.svg": "image/svg+xml", "simbolo.svg": "image/svg+xml",
             "Montserrat-Variable.woff2": "font/woff2", "IBMPlexMono-Regular.woff2": "font/woff2",
             "IBMPlexMono-Medium.woff2": "font/woff2", "IBMPlexMono-SemiBold.woff2": "font/woff2"}

# Etapas com job. Reels: depois de "edicao" o card segue sozinho (conteudo -> automacao -> agendado -> publicado).
# ARQUIVADOS (08/12/2026): coluna "0 - Arquivados" (id arquivado), 1ª de cada esteira até 18/12/2026; desde então é a ÚLTIMA (depois de Publicado; pasta continua "0 - Arquivados"). NÃO está em AUTO/PROXIMA*/avancar_*: nunca gera job,
# automação, agendamento nem avanço. O servidor nunca tira um card de lá; só arrastar à mão. Entrar nela cancela jobs (é "voltar").
ARQUIVADO = "arquivado"
AUTO = ("audio", "video", "edicao", "capa", "finalizacao", "conteudo", "automacao")   # etapas de job; "finalizacao" só no carrossel, "conteudo" só no Reel
PROXIMA = {"audio": "video", "video": "edicao", "edicao": "capa", "capa": "conteudo"}   # Reels: conteudo -> automacao -> aprovacao; aprovacao -> teste_ig (só o autor); teste_ig -> (reprovado | promovido) -> publicado andam por avancar_reel(), /mover e /promover
PROXIMA_CARROSSEL = {"imagens": "edicao", "edicao": "finalizacao", "finalizacao": "finalizado"}   # 1 Roteiro -> 2 Criação de imagens -> 3 Produção -> 4 Finalização -> 5 Finalizado -> 6 Automação -> 7 Agendamento -> 8 Publicado
FORMATO = {}                                                         # id do post -> "Reel" | "Carrossel" | "LinkedIn" (de conteudo.js)

def eh_carrossel(rid): return FORMATO.get(rid) == "Carrossel"
def eh_linkedin(rid): return FORMATO.get(rid) == "LinkedIn"         # LinkedIn: mesmo modelo do carrossel, etapas MANUAIS (sem job, sem mLabs)
def primeira_etapa(rid): return "imagens" if (eh_carrossel(rid) or eh_linkedin(rid)) else "audio"
def est(rid): return "carrosseis" if eh_carrossel(rid) else "linkedin" if eh_linkedin(rid) else "reels"   # esteira do post
def cols(rid): return COLS[est(rid)]                                          # {id da coluna: nome da pasta}
def ordem_logica(rid):
    """Ordem para comparar etapas (index): Arquivados conta como a mais "atrás" (posição 0), embora desde 18/12/2026 seja exibida
    como a ÚLTIMA coluna (depois de Publicado). Só a exibição/ordem de cols() mudou; a lógica de voltar/avançar continua a de antes."""
    return [ARQUIVADO] + [k for k in cols(rid) if k != ARQUIVADO]
def raiz_est(rid): return ESTEIRAS[est(rid)]
def jstage(rid, etapa): return "video" if (etapa == "imagens" and eh_carrossel(rid)) else etapa   # o job de imagens do carrossel é job-video.json
PROXIMA_LINKEDIN = {"roteiro": "imagens", "imagens": "finalizacao", "finalizacao": "agendado", "agendado": "publicado"}
def proxima(rid, e): return (PROXIMA_LINKEDIN if eh_linkedin(rid) else PROXIMA_CARROSSEL if eh_carrossel(rid) else PROXIMA).get(e)
def portao(rid): return "finalizacao" if eh_linkedin(rid) else "finalizado" if eh_carrossel(rid) else "conteudo"   # primeira etapa de post pronto (vídeo/slides feitos)
EM_ESPERA = ()          # nenhuma etapa em espera desde 26/11 (conteúdo liberado; automação tem job, ativação só com "sim")
CANAIS_AUTOMACAO = {e: list(CONF["canais"][e]) for e in ("reels", "carrosseis", "linkedin")}   # vem de config.json (canais)
COLUNAS_PADRAO = [{"id": "roteiro", "nome": "1 - Roteiro"}, {"id": "audio", "nome": "2 - Áudio"},
                  {"id": "video", "nome": "3 - Vídeo"}, {"id": "edicao", "nome": "4 - Edição"},
                  {"id": "capa", "nome": "5 - Capa"},                 # capa depois da edição
                  {"id": "conteudo", "nome": "6 - Conteúdo Site"},    # (id antigo "conteudo", antes "Produção de conteúdo") página do passo a passo no site
                  {"id": "automacao", "nome": "7 - Automação"},       # fluxo de DM da palavra do "comenta X": precisa estar publicado e testado ANTES da Aprovação
                  {"id": "aprovacao", "nome": "8 - Aprovação"},       # tudo pronto (vídeo, capa, legenda, página, DM); o autor só aprova para postar (Aprovar ou arrastar para Reel de Teste)
                  {"id": "teste_ig", "nome": "9 - Reel de Teste"},    # sai SÓ no Instagram como reel de teste (trialReels); métricas 2 a 4 h depois; ver Reels/pipeline/TESTE-INSTAGRAM.md
                  {"id": "reprovado", "nome": "10 - Reprovados"},     # gancho morto no teste (skip > 75) ou reprovado pelo autor
                  {"id": "promovido", "nome": "11 - Promovidos"},     # o autor promoveu o vencedor: sai no TikTok, Instagram (feed) e YouTube Shorts (job-agendamento.json para a sessão do mLabs)
                  {"id": "publicado", "nome": "12 - Publicados"}, {"id": "arquivado", "nome": "0 - Arquivados"}]
# 20/12/2026: a coluna Agendamento dos Reels foi extinta (id "agendado" só existe nos carrosséis e no LinkedIn).
# Colunas que saíram de uma esteira: id antigo -> id que recebe os cards e as pastas de post (migração na subida).
REMOVIDAS = {"reels": {"finalizado": "conteudo", "agendado": "promovido"}, "carrosseis": {}, "linkedin": {"edicao": "imagens", "finalizado": "finalizacao"}}

COLUNAS_CARROSSEL_PADRAO = [{"id": "roteiro", "nome": "1 - Roteiro"}, {"id": "imagens", "nome": "2 - Criação de imagens"},
                            {"id": "edicao", "nome": "3 - Produção"}, {"id": "finalizacao", "nome": "4 - Finalização"},
                            {"id": "finalizado", "nome": "5 - Finalizado"}, {"id": "automacao", "nome": "6 - Automação"},
                            {"id": "agendado", "nome": "7 - Agendamento"}, {"id": "publicado", "nome": "8 - Publicado"}, {"id": "arquivado", "nome": "0 - Arquivados"}]

# LinkedIn (29/11/2026): mesmo modelo do carrossel, sem Automação (DM por palavra é do Instagram). Todas as etapas são
# MANUAIS: o servidor não grava job nenhum nesta esteira e nada é agendado no mLabs daqui. O card anda por arrastar ou
# movendo a pasta à mão (a pasta vence). Post entra pelo conteudo.js com "formato": "LinkedIn".
# 29/11 (2ª versão): 5 colunas, cada uma com sessão e gatilho próprios (avancar_linkedin): Texto -> Arte -> Revisão final -> Agendamento -> Publicado.
COLUNAS_LINKEDIN_PADRAO = [{"id": "roteiro", "nome": "1 - Texto"}, {"id": "imagens", "nome": "2 - Arte"},
                           {"id": "finalizacao", "nome": "3 - Revisão final"}, {"id": "agendado", "nome": "4 - Agendamento"},
                           {"id": "publicado", "nome": "5 - Publicado"}, {"id": "arquivado", "nome": "0 - Arquivados"}]

# Agendamento (a ligação real com o mLabs é de outra etapa; aqui só o formato). Arquivo na pasta do post:
#   agendamento.json = {"quando": "2026-11-28T18:00:00-03:00",   (ISO 8601, obrigatório; com fuso)
#                       "plataforma": "mlabs",                   (quem vai postar)
#                       "id": "abc123",                          (id do agendamento na plataforma; pode faltar)
#                       "status": "agendado",                    (agendado | erro | cancelado; opcional)
#                       "canais": ["instagram", "tiktok"],       (onde vai sair; opcional: aceita instagram_reels, tiktok_business...)
#                       "url": "...", "criado_em": "..."}        (opcionais)
# publicado.json (na pasta, depois de publicar; quem grava é a etapa do mLabs):
#   {"posts": [{"canal": "instagram", "id": "<id do post publicado>", "url": "..."}, {"canal": "tiktok", "id": "...", "url": "..."}],
#    "publicado_em": "2026-11-28T18:00:00-03:00"}       (também aceita um post só: {"canal", "id", "url"})
# O painel lê o arquivo em qualquer etapa e mostra a data/hora no card da coluna Agendamento.
AGENDAMENTO = "agendamento.json"

def ler_agendamento(pasta):
    """agendamento.json da pasta do post, validado. None quando não existe; {"erro": ...} quando está ilegível."""
    p = os.path.join(pasta, AGENDAMENTO)
    if not os.path.isfile(p): return None
    try: a = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError) as x: return {"erro": f"{AGENDAMENTO} ilegível: {x}"}
    if not isinstance(a, dict): return {"erro": f"{AGENDAMENTO} não é um objeto JSON"}
    q = str(a.get("quando") or "")
    try:
        dt = datetime.datetime.fromisoformat(q.replace("Z", "+00:00"))
    except ValueError: return {"erro": f"{AGENDAMENTO} sem 'quando' em ISO 8601", **{k: a.get(k) for k in ("plataforma", "id")}}
    return {"quando": q, "data": dt.strftime("%Y-%m-%d"), "hora": dt.strftime("%H:%M"),
            "plataforma": str(a.get("plataforma") or ""), "id": str(a.get("id") or ""), "status": str(a.get("status") or "agendado"),
            "url": str(a.get("url") or ""), "canais": canais_de(a.get("canais") or a.get("channels") or [])}

def nome_canal(c):
    """instagram_reels -> Instagram, tiktok_business -> TikTok (o resto: como veio)."""
    t = str(c or "").strip(); b = t.lower()
    if b.startswith("instagram") or b in ("ig",): return "Instagram"
    if b.startswith("tiktok"): return "TikTok"
    if b.startswith("facebook"): return "Facebook"
    if b.startswith("threads"): return "Threads"
    if b.startswith("youtube"): return "YouTube"
    return t

def canais_de(lista):
    if isinstance(lista, dict) and not any(k in lista for k in ("canal", "nome", "channel")): lista = list(lista.keys())   # {"instagram_reels": {...}, "tiktok_business": {...}}
    if isinstance(lista, (str, dict)): lista = [lista]
    out = []
    for c in lista if isinstance(lista, list) else []:
        n = nome_canal(c.get("canal") or c.get("nome") or c.get("channel") if isinstance(c, dict) else c)
        if n and n not in out: out.append(n)
    return out

PUBLICADO = "publicado.json"

def ler_publicado(pasta):
    """publicado.json da pasta: {"posts": [{"canal", "id", "url"}], "publicado_em"}. None sem arquivo; {"erro"} se ilegível."""
    p = os.path.join(pasta, PUBLICADO)
    if not os.path.isfile(p): return None
    try: a = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError) as x: return {"erro": f"{PUBLICADO} ilegível: {x}"}
    if not isinstance(a, dict): return {"erro": f"{PUBLICADO} não é um objeto JSON"}
    brutos = a.get("posts") if isinstance(a.get("posts"), list) else [a]
    posts = [{"canal": nome_canal(x.get("canal") or x.get("channel") or a.get("canal") or ""), "id": str(x.get("id") or ""),
              "url": str(x.get("url") or "")} for x in brutos if isinstance(x, dict) and (x.get("id") or x.get("url"))]
    return {"posts": posts, "publicado_em": str(a.get("publicado_em") or "")}

AUTOMACAO_SAIDA = "automacao.json"   # saída do worker de automação: {"flow_id", "canais", "estado": rascunho|testado|ativo|desativado, "palavra", ...}

def ler_automacao(pasta):
    """Estado da automação para o painel: job-automacao.json (status) + automacao.json (estado do fluxo). None se não há nada."""
    j = None
    try: j = json.load(open(os.path.join(pasta, "job-automacao.json"), encoding="utf-8"))
    except (OSError, ValueError): pass
    s = None
    try: s = json.load(open(os.path.join(pasta, AUTOMACAO_SAIDA), encoding="utf-8"))
    except (OSError, ValueError): pass
    if not j and not isinstance(s, dict): return None
    s = s if isinstance(s, dict) else {}; ent = (j or {}).get("entrada") or {}
    return {"job": (j or {}).get("status", ""), "mensagem": (j or {}).get("mensagem", ""), "estado": str(s.get("estado") or ""),
            "flow_id": str(s.get("flow_id") or s.get("id") or ""), "canais": canais_de(s.get("canais") or ent.get("canais") or []),
            "palavra": str(s.get("palavra") or ent.get("palavra") or "")}

def migrar_colunas(e):
    """Migração única, na subida: estado gravado com colunas antigas -> colunas padrão (26/11, final: carrossel ganha
    6 - Automação; Agendado 6->7 e Publicado 7->8; depois "N - Agendado" -> "N - Agendamento"; depois Reels sem Finalizado:
    5 Produção de conteúdo · 6 Automação · 7 Agendamento · 8 Publicado). Os cards guardam o id da etapa, então só muda de
    etapa o card que estava numa coluna removida (REMOVIDAS: Reels "finalizado" -> "conteudo"); as pastas de post dessa
    coluna vão (mv) para a coluna que as recebe e a pasta antiga fica onde está. Pasta de coluna que mudou de nome é
    renomeada (mv) do nome antigo para o novo, da última coluna para a primeira; se o nome novo já existir, nada é movido
    e vai para o log. Nada é apagado. Devolve True quando o estado mudou (e precisa ser gravado)."""
    mudou = False
    for arv, salvas, padrao in (("reels", e["colunas"], COLUNAS_PADRAO),
                                ("carrosseis", e["esteiras"]["carrosseis"]["colunas"], COLUNAS_CARROSSEL_PADRAO),
                                ("linkedin", e["esteiras"]["linkedin"]["colunas"], COLUNAS_LINKEDIN_PADRAO)):
        ids_padrao = [c["id"] for c in padrao]; antigas = {c["id"]: c["nome"] for c in salvas}; fora = REMOVIDAS[arv]
        if [(c["id"], c["nome"]) for c in salvas] == [(c["id"], c["nome"]) for c in padrao]: continue
        extras = [c for c in salvas if c["id"] not in ids_padrao and c["id"] not in fora]
        if extras: log(f"Migração de colunas ({arv}): colunas fora do padrão mantidas no fim: {', '.join(c['nome'] for c in extras)}.")
        raiz = ESTEIRAS[arv]; marca = time.strftime("%Y%m%d-%H%M%S"); fase = []
        # Fase 1: cada pasta que muda de nome vai para um nome temporário (troca circular: 7->9, 8->7, 9->8 sem colisão).
        for c in padrao:
            velho = antigas.get(c["id"])
            if not velho or velho == c["nome"]: continue
            a = os.path.join(raiz, velho)
            if not os.path.isdir(a): continue
            t = os.path.join(raiz, f".migrando-{c['id']}-{marca}")
            if os.path.lexists(t): log(f"Migração de colunas: {rel(t)} já existe; {rel(a)} ficou onde está."); continue
            try: os.rename(a, t); fase.append((a, t, os.path.join(raiz, c["nome"])))
            except OSError as x: log(f"Migração de colunas: não consegui renomear {rel(a)}: {x}")
        # Fase 2: temporário -> nome novo. Se o nome novo já existe, volta para o nome antigo (nada é sobrescrito nem apagado).
        for a, t, b in fase:
            try:
                if os.path.lexists(b):
                    os.rename(t, a); log(f"Migração de colunas: {rel(a)} NÃO foi renomeada porque {rel(b)} já existe. Junte à mão.")
                else: os.rename(t, b); log(f"Migração de colunas: mv {rel(a)} -> {rel(b)}")
            except OSError as x: log(f"Migração de colunas: problema ao renomear {rel(t)}: {x} (a pasta está em {rel(t)}; nada foi apagado)")
        # Fase 3: coluna removida -> as pastas de post dela vão para a coluna que as recebe; os cards mudam de etapa.
        nomes_novos = {c["id"]: c["nome"] for c in padrao}
        for velha, nova in fora.items():
            vnome = antigas.get(velha)
            if not vnome: continue
            a = os.path.join(raiz, vnome); b = os.path.join(raiz, nomes_novos[nova])
            if os.path.isdir(a):
                os.makedirs(b, exist_ok=True)
                for n in sorted(os.listdir(a)):
                    if n == ".DS_Store" or not os.path.isdir(os.path.join(a, n)): continue
                    if os.path.lexists(os.path.join(b, n)): log(f"Migração de colunas: {rel(os.path.join(a, n))} NÃO foi movida porque {rel(os.path.join(b, n))} já existe. Junte à mão."); continue
                    try: os.rename(os.path.join(a, n), os.path.join(b, n)); log(f"Migração de colunas: mv {rel(os.path.join(a, n))} -> {rel(os.path.join(b, n))}")
                    except OSError as x: log(f"Migração de colunas: não consegui mover {rel(os.path.join(a, n))}: {x}")
                log(f"Migração de colunas: {rel(a)} saiu da esteira e ficou no disco ({len([n for n in os.listdir(a) if n != '.DS_Store'])} item(ns) dentro). Nada foi apagado; pode remover à mão se estiver vazia.")
            for rid, it in e.get("itens", {}).items():
                if it.get("etapa") == velha and est(rid) == arv:
                    it["etapa"] = nova; it["entrou_em_ts"] = time.time(); log(f"Migração de colunas: {rid} de {vnome} para {nomes_novos[nova]}.")
        salvas[:] = [dict(c) for c in padrao] + extras
        log(f"Migração de colunas ({arv}): " + " · ".join(c["nome"] for c in salvas)); mudou = True
    if mudou: _lembrar(e)
    return mudou

# ---------------------------------------------------------------- dados
def agora(): return time.strftime("%Y-%m-%d %H:%M:%S")

def log(msg, uma_vez=False):
    """Registro do que o servidor decide sozinho (pasta devolvida, pasta duplicada, erro ao mover)."""
    if uma_vez:
        if msg in JA_AVISADO: return
        JA_AVISADO.add(msg)
    linha = f"{agora()}  {msg}"
    print(linha, flush=True)
    try:
        with open(LOG, "a", encoding="utf-8") as f: f.write(linha + "\n")
    except OSError: pass

def _lembrar(e):
    """Nomes das colunas (= nomes das pastas) e etapa de cada Reel, sempre a partir de producao.js."""
    COLS["reels"].clear(); COLS["reels"].update({c["id"]: c["nome"] for c in e["colunas"]})
    COLS["carrosseis"].clear(); COLS["carrosseis"].update({c["id"]: c["nome"] for c in e["esteiras"]["carrosseis"]["colunas"]})
    COLS["linkedin"].clear(); COLS["linkedin"].update({c["id"]: c["nome"] for c in e["esteiras"]["linkedin"]["colunas"]})
    ONDE.clear(); ONDE.update({rid: it.get("etapa", "roteiro") for rid, it in e["itens"].items()})

def _ler_js(p):
    t = open(p, encoding="utf-8").read()
    return json.loads(t[t.index("{"):t.rindex("}") + 1])

def ler_conteudo():
    """Planejamento. Nunca é gravado por este servidor."""
    c = _ler_js(CONTEUDO); c.setdefault("posts", [])
    for _p in c["posts"]: _p["data"] = _p.get("data") or ""              # sem data (19/12): o autor define depois; "" nunca quebra os cálculos por data
    FORMATO.clear(); FORMATO.update({p["id"]: p.get("formato", "Reel") for p in c["posts"]}); return c

def ler_estado():
    """Estado de produção: {"colunas": [...], "voz": {...}, "itens": {id: {"etapa": ...}}}."""
    try: e = _ler_js(ESTADO)
    except FileNotFoundError: e = {}
    e.setdefault("colunas", [dict(c) for c in COLUNAS_PADRAO]); e.setdefault("itens", {})
    e.setdefault("esteiras", {}).setdefault("carrosseis", {"nome": "Carrosséis", "colunas": [dict(c) for c in COLUNAS_CARROSSEL_PADRAO]})
    e["esteiras"].setdefault("linkedin", {"nome": "LinkedIn", "colunas": [dict(c) for c in COLUNAS_LINKEDIN_PADRAO]})
    garantir_colunas_novas(e)
    _lembrar(e); return e

def garantir_colunas_novas(e):
    """20/12/2026: colunas novas dos Reels (teste_ig, promovido) entram em memória mesmo em modo somente leitura, logo depois da
    coluna que as precede em COLUNAS_PADRAO. Não renomeia nem move pasta nenhuma; o disco só é tocado (mkdir) na subida em modo de escrita."""
    cs = e["colunas"]; ids = [c["id"] for c in cs]
    for i, c in enumerate(COLUNAS_PADRAO):
        if c["id"] in ids or c["id"] not in ("teste_ig", "reprovado", "promovido"): continue
        ant = COLUNAS_PADRAO[i - 1]["id"]
        pos = ids.index(ant) + 1 if ant in ids else len(cs)
        cs.insert(pos, dict(c)); ids.insert(pos, c["id"])

def item(e, rid):
    """Estado de um post. Post novo no conteúdo, ainda sem estado, começa em 1 - Roteiro."""
    return e["itens"].setdefault(rid, {"etapa": "roteiro"})

def gravar(e):
    """Regrava SÓ o estado de produção (producao.js)."""
    tmp = ESTADO + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(PREFIXO + json.dumps(e, ensure_ascii=False, indent=2) + ";\n")
    os.replace(tmp, ESTADO); _lembrar(e)

def juntar(c, e):
    """Posts do conteúdo com o estado de produção por cima (só para leitura; o conteúdo vence em caso de chave repetida)."""
    return [{**item(e, p["id"]), **p} for p in c["posts"]]

# ---------------------------------------------------------------- código curto do post ("06/12 A")
def _letra(n):
    """0 -> A ... 25 -> Z, 26 -> AA, 27 -> AB ..."""
    n += 1; t = ""
    while n: n, r = divmod(n - 1, 26); t = chr(65 + r) + t
    return t

def _data_pub(p):
    d = (p.get("publicacao") or {}).get("data") or p.get("data") or ""
    try: datetime.date.fromisoformat(d); return d
    except ValueError: return None

def atribuir_codigos(c, e):
    """Código = dd/mm da publicação + letra pela ordem do horário no dia (todos os formatos juntos). Grava em
    itens[id]["codigo"] = {"data", "letra"}. Estável: só muda se a data de publicação do post mudar. Devolve True se mudou (o chamador grava)."""
    usados = {}; pend = []; mudou = False
    posts = [(p, _data_pub(p)) for p in c["posts"]]
    for p, d in posts:                                           # 1) códigos válidos que ficam
        cod = item(e, p["id"]).get("codigo")
        ok = bool(d and isinstance(cod, dict) and cod.get("data") == d and cod.get("letra") and cod["letra"] not in usados.setdefault(d, set()))
        if ok: usados[d].add(cod["letra"])
        elif d: pend.append((d, (p.get("publicacao") or {}).get("hora") or "~", p["id"], cod))
    for d, hora, rid, antigo in sorted(pend):                    # 2) quem não tem (ou mudou de data): próxima letra livre
        u = usados.setdefault(d, set()); n = 0
        while _letra(n) in u: n += 1
        u.add(_letra(n)); item(e, rid)["codigo"] = {"data": d, "letra": _letra(n)}; mudou = True
        if isinstance(antigo, dict): log(f"{rid}: data de publicação mudou ({antigo.get('data')} -> {d}); código {antigo.get('letra')} -> {d[8:10]}/{d[5:7]} {_letra(n)}.")
    return mudou

def atribuir_numeros(c, e):
    """Número fixo por peça (19/12): 1, 2, 3... na ordem do conteudo.js (ordem de entrada no painel), em TODOS os posts (Reels, carrosséis,
    LinkedIn, arquivados e publicados). Grava em itens[id]["numero"] (int). Quem já tem número NUNCA muda; peça nova recebe o próximo.
    Devolve True se atribuiu algum (o chamador grava)."""
    usados = set(); mudou = False
    for p in c["posts"]:
        n = item(e, p["id"]).get("numero")
        if isinstance(n, int) and n > 0 and n not in usados: usados.add(n)
        else: item(e, p["id"]).pop("numero", None)
    prox = max(usados, default=0) + 1
    for p in c["posts"]:
        it = item(e, p["id"])
        if "numero" not in it: it["numero"] = prox; usados.add(prox); prox += 1; mudou = True
    return mudou

def codigo_texto(d, letra): return f"{d[8:10]}/{d[5:7]} {letra}" if d and letra else "s/d"

def fila_aprovacao(c=None, e=None):
    """Fila de aprovação (12/12/2026): os Reels que estão na coluna Aprovação, na ordem de publicação (data, letra do código, id).
    Fonte única da tela do card (Fila 3 de 15, Anterior/Próximo) e do avanço depois de aprovar ou devolver."""
    c = c or ler_conteudo(); e = e or ler_estado(); out = []
    for p in c["posts"]:
        if est(p["id"]) != "reels": continue
        r = {**item(e, p["id"]), **p}
        if r.get("etapa") != "aprovacao": continue
        cod = r.get("codigo") if isinstance(r.get("codigo"), dict) else {}
        out.append({"id": p["id"], "codigo": codigo_texto(cod.get("data"), cod.get("letra")), "palavra": p.get("palavra", ""), "titulo": p.get("titulo", ""),
                    "_k": (cod.get("data") or _data_pub(p) or "9999", cod.get("letra") or "~", p["id"])})
    out.sort(key=lambda x: x["_k"])
    for x in out: x.pop("_k")
    return out

def proximo_da_fila(antes, depois, rid):
    """Quem vem depois de `rid` na fila de antes (e ainda está na fila); se `rid` era o último, volta ao primeiro. None = fila vazia."""
    vivos = {x["id"] for x in depois}; ids = [x["id"] for x in antes]
    seq = (ids[ids.index(rid) + 1:] + ids[:ids.index(rid)]) if rid in ids else ids
    pid = next((i for i in seq if i in vivos and i != rid), None)
    return next((x for x in depois if x["id"] == pid), None)

def achar_por_codigo(txt):
    m = re.fullmatch(r"\s*(\d{1,2})\D?(\d{1,2})\W*([A-Za-z]+)\s*", txt or "")
    if not m: return None
    dd, mm, letra = int(m[1]), int(m[2]), m[3].upper(); hoje = datetime.date.today(); achados = []
    with TRAVA:
        c = ler_conteudo(); e = ler_estado()
        for p in c["posts"]:
            cod = (e["itens"].get(p["id"]) or {}).get("codigo")
            if isinstance(cod, dict) and cod.get("letra") == letra and str(cod.get("data", ""))[5:] == f"{mm:02d}-{dd:02d}":
                achados.append((abs((datetime.date.fromisoformat(cod["data"]) - hoje).days), p, cod, (e["itens"].get(p["id"]) or {}).get("etapa", "roteiro")))
    if not achados: return None
    _, p, cod, etapa = min(achados, key=lambda x: x[0])
    return {"id": p["id"], "codigo": codigo_texto(cod["data"], cod["letra"]), "titulo": p.get("titulo") or p.get("tema") or p.get("gancho") or "",
            "etapa": etapa, "formato": p.get("formato", "Reel")}

PROJETO = os.path.dirname(RAIZ)                         # raiz do projeto (onde fica docs/)

def caminho(r):
    """Caminho relativo -> absoluto. No autor, docs/ fica na raiz do projeto (um nível acima de Calendário/)."""
    if not r: return None
    base = PROJETO if r.startswith("docs/") else RAIZ
    p = os.path.normpath(os.path.join(base, r))
    return p if p.startswith(base + os.sep) else None

def rel(p): return os.path.relpath(p, PROJETO if p.startswith(os.path.join(PROJETO, "docs") + os.sep) else RAIZ).replace(os.sep, "/")

def escrever_json(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True); tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(o, f, ensure_ascii=False, indent=2); f.write("\n")
    os.replace(tmp, p)

# ---------------------------------------------------------------- roteiro, pauta e VERA
def trecho_pauta(d, reel):
    """Seção '### DD/11 ...' da pauta, usada enquanto o roteiro não existe."""
    p = caminho(d.get("pauta", ""))
    try: t = open(p, encoding="utf-8").read()
    except (OSError, TypeError): return ""
    _d = reel.get("data") or reel.get("data_pauta") or "0000-00-00"      # sem data: a seção da pauta é achada pela data original (data_pauta)
    dd = _d[8:10] + "/" + _d[5:7]
    m = re.search(r"^### " + re.escape(dd) + r".*?(?=^### |^---)", t, re.M | re.S)
    return m.group(0).strip() if m else ""

def gate_pauta(d):
    """Tabela '## Status do gate de roteiro' da pauta: {dia: texto do veredicto}."""
    p = caminho(d.get("pauta", ""))
    try: t = open(p, encoding="utf-8").read()
    except (OSError, TypeError): return {}
    m = re.search(r"^##\s+Status do gate de roteiro.*?(?=^##\s|\Z)", t, re.M | re.S)
    out = {}
    if not m: return out
    for linha in m.group(0).splitlines():
        c = [x.strip() for x in linha.strip().strip("|").split("|")]
        if len(c) >= 4 and re.fullmatch(r"\d{1,2}", c[0]): out[c[0].zfill(2)] = c[3]
    return out

def selo_vera(texto):
    """LIBERADO (PASS, ou CONCERNS com ajustes feitos) · AJUSTE (ajustes pendentes) · FAIL · '' (sem veredicto)."""
    t = (texto or "").upper()
    if "FAIL" in t: return "FAIL"
    if t.startswith("PASS"): return "LIBERADO"
    if "CONCERNS" in t: return "LIBERADO" if re.search(r"FEIT", t) else "AJUSTE"
    return ""

def secao(md, padrao):
    """Texto de uma seção cujo título casa com o padrão (até o próximo título de nível 1 ou 2)."""
    m = re.search(r"^#{2,4}[ \t][^\n]*(?:" + padrao + r")[^\n]*\n(.*?)(?=^#{1,2}[ \t]|\Z)", md, re.M | re.S | re.I)
    return m.group(1).strip() if m else ""

def narracao_md(md):
    """Bloco 'Narração limpa' do roteiro, com as tags de áudio [..] mantidas (a v4 interpreta) e sem markdown."""
    sec = secao(md, r"narra[çc][ãa]o limpa")
    if not sec: return ""
    f = re.search(r"```[^\n]*\n(.*?)```", sec, re.S)
    linhas = (f.group(1) if f else sec).splitlines()
    if not f: linhas = [l for l in linhas if not l.strip().startswith("|") and not re.match(r"\s*(cerca de|~)\s*\d", l, re.I)]
    limpo = []
    for l in linhas:
        l = re.sub(r"[*_`#>]+", "", l); l = re.sub(r"^\s*[-•]\s+", "", l); l = re.sub(r"[ \t]+", " ", l).strip()
        if l: limpo.append(l)
    return "\n".join(limpo)

def pronuncia(t):
    """Regras da série: n8n e ChatGPT por extenso, do jeito que se fala."""
    t = re.sub(r"\bn8n\b", "ene oito ene", t, flags=re.I)
    t = re.sub(r"\bchat\s*gpt\b", "chat gê pê tê", t, flags=re.I)
    return t

# ---------------------------------------------------------------- fila de jobs
def limpo(rid): return re.sub(r"[^\w-]", "", rid or "")
def pasta_coluna(etapa, rid): return os.path.join(raiz_est(rid), cols(rid).get(etapa) or cols(rid)["roteiro"])

def achar_pastas(rid):
    """Todas as pastas deste post dentro das pastas de coluna da SUA esteira (o normal é haver uma só)."""
    rid = limpo(rid)
    return [p for p in (os.path.join(raiz_est(rid), n, rid) for n in cols(rid).values()) if rid and os.path.isdir(p)]

def achar_erradas(rid):
    """Pastas deste post na árvore de outra esteira (Reel em Carrosséis/, carrossel em Reels/, LinkedIn fora de LinkedIn/): lugar errado."""
    rid = limpo(rid); minha = est(rid)
    return [p for outra in ESTEIRAS if outra != minha
            for p in (os.path.join(ESTEIRAS[outra], n, rid) for n in COLS[outra].values()) if rid and os.path.isdir(p)]

def pasta_reel(rid):
    """Pasta do post: na coluna em que o card está (producao.js). Se não estiver lá, onde for achada."""
    certa = os.path.join(pasta_coluna(ONDE.get(rid, "roteiro"), rid), limpo(rid))
    if os.path.isdir(certa): return certa
    outras = achar_pastas(rid)
    return outras[0] if outras else certa

def arq_job(rid, etapa, pasta=None): return os.path.join(pasta or pasta_reel(rid), f"job-{etapa}.json")

def ler_job(rid, etapa, pasta=None):
    try: return json.load(open(arq_job(rid, etapa, pasta), encoding="utf-8"))
    except (OSError, ValueError): return None

def tem_fazendo(pasta):
    """Há algum job "fazendo" nesta pasta? Enquanto houver, o servidor não move a pasta (só o usuário voltando o card)."""
    return any((ler_job("", et, pasta) or {}).get("status") == "fazendo" for et in AUTO)

def caminho_saida(rid, job, pasta=None):
    """`saida` do job é um nome de arquivo DENTRO da pasta do Reel (a pasta se move; o nome não)."""
    base = pasta or pasta_reel(rid); s = (job or {}).get("saida") or ""
    p = os.path.normpath(os.path.join(base, s))
    return p if s and p.startswith(base + os.sep) else None

def mover_pasta(rid, etapa, criar=True):
    """Leva a pasta do Reel para a pasta da coluna `etapa` (rename atômico). Devolve (ok, erro, origem)."""
    destino = os.path.join(pasta_coluna(etapa, rid), limpo(rid)); atuais = achar_pastas(rid)
    if len(atuais) > 1:
        return False, f"Há mais de uma pasta {rid} em {os.path.basename(raiz_est(rid))}/ ({', '.join(rel(x) for x in atuais)}). Junte as duas à mão e tente de novo.", None
    if atuais == [destino]: return True, "", None
    try:
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        if atuais: os.rename(atuais[0], destino)
        elif criar: os.makedirs(destino)
        else: return False, f"A pasta {rid} não foi encontrada em nenhuma coluna. Devolva a pasta para {os.path.basename(raiz_est(rid))}/ antes de mover o card.", None
    except OSError as x:
        return False, f"Não consegui mover a pasta {rid} para {cols(rid).get(etapa, etapa)}: {x.strerror or x}", None
    return True, "", (atuais[0] if atuais else None)

def trocar_etapa(d, rid, r, etapa):
    """Pasta e estado juntos: move a pasta do Reel e grava producao.js. Se a pasta não mover, nada muda."""
    de = r.get("etapa", "roteiro")
    ok, erro, origem = mover_pasta(rid, etapa, criar=not r.get("tem_pasta"))
    if not ok: log(f"{rid}: {erro}", uma_vez=True); return False, erro
    r["etapa"] = etapa
    try: gravar(d)
    except Exception as x:
        r["etapa"] = de
        if origem:
            try: os.rename(os.path.join(pasta_coluna(etapa, rid), limpo(rid)), origem)
            except OSError: pass
        _lembrar(d)
        erro = f"Não consegui gravar producao.js: {x}"; log(f"{rid}: {erro}"); return False, erro
    return True, ""

# ---------------------------------------------------------------- roteiro.md de cada pasta
TIPOS = {"dor": "Dor do empresário", "ferramenta": "Dica de ferramenta"}
_ROTEIRO_MD = {}

def slides_texto(md):
    """Carrossel: o texto exato de cada slide, da tabela "## Slides" do roteiro (colunas: #, tipo, texto exato, alt)."""
    sec = secao(md, r"\bslides\b")
    out = []
    for l in sec.splitlines():
        c = [x.strip() for x in l.strip().strip("|").split("|")]
        if len(c) >= 3 and re.fullmatch(r"\d{1,2}", c[0]):
            tx = re.sub(r"\*+", "", c[2]); tx = re.sub(r"\s*\(\d+ palavras?\)", "", tx); tx = re.sub(r"\s+·\s+", "\n", tx).strip()
            tipo = re.sub(r"\*+", "", c[1]).strip()
            out.append(f"Slide {c[0]} · {tipo}\n{tx}")
    return "\n\n".join(out)

MATERIAIS = "docs/smart-memory/agents/instagram/estrategia/materiais"

def alt_texto(md, carrossel):
    """Texto alternativo para colar ao postar: o "Alt text" do roteiro (Reel) ou a seção "Texto alternativo geral" (carrossel)."""
    if carrossel:
        sec = secao(md, r"texto alternativo geral")
        out = []
        for l in sec.splitlines():
            if re.match(r"^\*\*(r[óo]tulo|aviso)", l.strip(), re.I): break
            out.append(l)
        return re.sub(r"\*\*", "", "\n".join(out)).strip()
    m = re.search(r"^\*\*Alt text:?\*\*:?\s*(.+)$", md, re.M)
    return re.sub(r"\*\*", "", m.group(1)).strip() if m else ""

def material_dm(rid):
    """Material da palavra (arquivo materiais/material-ID.md): lista de mensagens para colar na DM, uma por seção
    (Mensagem N, Follow-up, Fecho). Vazio quando o arquivo não existe. Lido a cada chamada."""
    p = caminho(f"{MATERIAIS}/material-{limpo(rid)}.md")
    try: md = open(p, encoding="utf-8").read()
    except (OSError, TypeError): return None
    md = re.sub(r"\A---\n.*?\n---\n", "", md, count=1, flags=re.S)
    msgs = []
    for m in re.finditer(r"^##[ \t]+([^\n]+)\n(.*?)(?=^##[ \t]|\Z)", md, re.M | re.S):
        tit, corpo = m.group(1).strip(), m.group(2)
        if not re.match(r"^(mensagem|follow-up|fecho)", tit, re.I): continue
        corpo = re.sub(r"\n\s*---+\s*$", "", corpo.strip()).strip()
        if corpo: msgs.append({"titulo": tit, "texto": corpo})
    return {"arquivo": f"{MATERIAIS}/material-{limpo(rid)}.md", "mensagens": msgs}

def gravar_roteiro_md(p, pasta):
    """roteiro.md: resumo de leitura derivado de conteudo.js + roteiro completo (narração limpa e legenda).
    Regerar é idempotente: só regrava se o texto mudou, e não toca em nenhum outro arquivo da pasta."""
    origem = caminho(p.get("roteiro", "")); destino = os.path.join(pasta, "roteiro.md")
    try: mt = os.path.getmtime(origem)
    except (OSError, TypeError): mt = 0
    chave = (mt, json.dumps(p, sort_keys=True, ensure_ascii=False), destino)
    if _ROTEIRO_MD.get(p["id"]) == chave and os.path.isfile(destino): return
    md = ""
    try: md = open(origem, encoding="utf-8").read()
    except (OSError, TypeError): pass
    a, m, dd = (p.get("data") or p.get("data_pauta") or "s/d-s/d-s/d").split("-")
    tipo = TIPOS.get(str(p.get("tipo", "")).lower(), p.get("tipo", ""))
    car = p.get("formato") == "Carrossel"
    nar = slides_texto(md) if car else narracao_md(md); leg = legenda_limpa(md)
    partes = [f"# {dd}/{m} · {p.get('palavra', '')} · {p.get('tema', '')}", "",
              "> Gerado pelo Content Machine a partir de `conteudo.js` e do roteiro completo. Não edite aqui: este arquivo é regravado.", "",
              f"- **Data:** {p.get('dia', '')} {dd}/{m}/{a}",
              (f"- **Publicação:** {p['publicacao']['data'][8:10]}/{p['publicacao']['data'][5:7]} às {p['publicacao'].get('hora', '')}" if (p.get("publicacao") or {}).get("data") else ""),
              f"- **Palavra:** {p.get('palavra', '')}",
              f"- **Tipo e formato:** {tipo} · {p.get('formato', 'Reel')}",
              f"- **Gancho:** {p.get('gancho', '')}",
              f"- **Roteiro completo:** `{p.get('roteiro', '')}`", "",
              ("## Texto dos slides" if car else "## Narração limpa"), "",
              ("```\n" + nar + "\n```") if nar else ("_O roteiro ainda não tem a tabela de slides._" if car else "_O roteiro ainda não tem a seção \"Narração limpa\"._"), "",
              "## Legenda", "", leg or "_O roteiro ainda não tem a seção \"Legenda\"._", ""]
    partes = [x for x in partes if x is not None and not (x == "" and False)]
    texto = "\n".join(partes)
    try:
        if open(destino, encoding="utf-8").read() == texto: _ROTEIRO_MD[p["id"]] = chave; return
    except OSError: pass
    tmp = destino + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: f.write(texto)
    os.chmod(tmp, 0o444); os.replace(tmp, destino); _ROTEIRO_MD[p["id"]] = chave

# ---------------------------------------------------------------- pastas no lugar
def bloqueio_de(c, rid):
    """Motivo pelo qual o post não pode entrar na produção (campo `bloqueio` em conteudo.js). '' quando liberado."""
    return next((p.get("bloqueio") or "" for p in c["posts"] if p["id"] == rid), "")

def etapa_da_pasta(p):
    """Etapa (id da coluna) de uma pasta de post, pelo nome da pasta de coluna em que ela está (na árvore dela)."""
    nome = os.path.basename(os.path.dirname(p)); base = os.path.dirname(os.path.dirname(p))
    arvore = next((k for k, v in ESTEIRAS.items() if v == base), "reels")
    return next((k for k, v in COLS[arvore].items() if v == nome), None)

def alerta_pasta(rid):
    """Problema que o servidor não resolve sozinho: pasta sumida ou duplicada. '' quando está tudo certo."""
    ach = achar_pastas(rid); erradas = achar_erradas(rid)
    if erradas: return "pasta na esteira errada (" + os.path.basename(os.path.dirname(os.path.dirname(erradas[0]))) + ")"
    if len(ach) == 1: return ""
    if not ach: return f"pasta não encontrada: restaure {os.path.basename(raiz_est(rid))}/<coluna>/{rid} (ou aponte o servidor para a pasta Calendário certa)"
    return "pasta duplicada: " + " e ".join(os.path.basename(os.path.dirname(x)) for x in ach)

def reconciliar(c, e):
    """A PASTA VENCE. A posição do card é a pasta de coluna em que a pasta do Reel está.
    Pasta movida à mão (Finder ou outra sessão) => producao.js passa para essa coluna, com as mesmas regras de um
    movimento pelo painel. Pasta duplicada ou sumida: o card não se move, nada é criado nem apagado, e vai para o log.
    Devolve True quando producao.js mudou e precisa ser gravado."""
    mudou = False
    for arv, raiz in ESTEIRAS.items():
        for nome in COLS[arv].values(): os.makedirs(os.path.join(raiz, nome), exist_ok=True)
    for p in c["posts"]:
        rid = p["id"]; r = item(e, rid); de = r["etapa"]; ordem = ordem_logica(rid)
        certa = os.path.join(pasta_coluna(de, rid), limpo(rid)); achadas = achar_pastas(rid); erradas = achar_erradas(rid)
        try:
            if erradas:
                log(f"{rid}: há uma pasta na esteira errada ({', '.join(rel(x) for x in erradas)}). O servidor não move sozinho: leve para {os.path.basename(raiz_est(rid))}/.", uma_vez=True)
                if not achadas: continue
            if not achadas:
                if r.get("tem_pasta"):
                    log(f"{rid}: pasta não encontrada em nenhuma coluna. O card fica em {cols(rid).get(de, de)} com erro. Nada foi recriado.", uma_vez=True); continue
                os.makedirs(certa); achadas = [certa]; log(f"{rid}: post novo, pasta criada em {rel(certa)}.")
            if len(achadas) > 1:
                log(f"{rid}: pasta duplicada ({', '.join(rel(x) for x in achadas)}). O card fica em {cols(rid).get(de, de)}. Nada foi movido nem apagado: junte à mão.", uma_vez=True); continue
            onde = achadas[0]
            if not r.get("tem_pasta"): r["tem_pasta"] = True; mudou = True
            sem_leg = (not tem_texto(onde)) if eh_linkedin(rid) else (not legenda_do_post(p))
            barra = (p.get("bloqueio") or (("o post está sem texto.md" if eh_linkedin(rid) else SEM_LEGENDA) if de == "roteiro" and sem_leg else "")) \
                if (onde != certa and etapa_da_pasta(onde) not in (None, "roteiro", ARQUIVADO)) else ""
            if barra:                                     # bloqueado, ou roteiro sem legenda saindo de 1 - Roteiro
                alvo = os.path.join(pasta_coluna("roteiro", rid), limpo(rid))
                if not os.path.exists(alvo) and not tem_fazendo(onde):
                    os.rename(onde, alvo)
                    log(f"{rid}: a pasta foi movida para {rel(onde)}, mas o post não pode sair do roteiro ({barra}). Pasta devolvida para {rel(alvo)}.")
                    if r["etapa"] != "roteiro": r["etapa"] = "roteiro"; ONDE[rid] = "roteiro"; mudou = True
                else: log(f"{rid}: post não pode sair do roteiro ({barra}), mas a pasta está em {rel(onde)} e não pôde voltar sozinha.", uma_vez=True)
                continue
            if onde != certa:
                para = etapa_da_pasta(onde); voltou = ordem.index(para) < ordem.index(de); em_curso = tem_fazendo(onde)
                r["etapa"] = para; ONDE[rid] = para
                if (voltou and est(rid) == "reels" and "aprovacao" in ordem and ordem.index(de) >= ordem.index("aprovacao")
                        and ordem.index(para) < ordem.index("teste_ig")):
                    revogar_aprovacao(rid, r, onde, f"a pasta voltou à mão para {cols(rid)[para]}")
                if para == "roteiro": r.pop("aprovado_em", None)
                elif de == "roteiro" and para != ARQUIVADO: r["aprovado_em"] = agora()[:16]
                if para == "finalizado": r["finalizado_em"] = agora()[:16]
                if para == "publicado" and ordem.index(de) < ordem.index("publicado"): r["publicado_em"] = agora()[:16]; r["antes_de_publicar"] = de
                elif ordem.index(para) < ordem.index("publicado"): r.pop("publicado_em", None); r.pop("antes_de_publicar", None)
                if para == "agendado": r["agendado_em"] = agora()[:16]
                elif "agendado" in ordem and ordem.index(para) < ordem.index("agendado"): r.pop("agendado_em", None)
                # Para frente: se já existe job da etapa de destino, vale ele (não cria outro). Para trás ou sem job: entrada nova.
                jp = jstage(rid, para); j = ler_job(rid, jp, onde) if (jp in AUTO and not voltou) else None
                r["entrou_em_ts"] = j["_entrada_ts"] if (j and j.get("status") != "cancelado" and "_entrada_ts" in j) else time.time()
                for et in AUTO:                               # jobs de outras etapas não valem mais (fazendo inclusive)
                    if et != jp: cancelar_job(rid, et, f"Cancelado pelo painel: a pasta foi movida à mão para {cols(rid)[para]}.", onde)
                log(f"{rid}: a pasta foi movida para {rel(onde)}. A pasta vence: card de {cols(rid).get(de, de)} para {cols(rid)[para]}"
                    + (" (voltou; jobs à frente cancelados)" if voltou else "")
                    + (" (havia job em andamento, que foi cancelado)" if em_curso else "")
                    + (" (em espera: sem job)" if (para in EM_ESPERA and not eh_carrossel(rid)) else "") + ".")
                mudou = True
            gravar_roteiro_md(p, onde)
        except (OSError, ValueError) as x: log(f"{rid}: não consegui conferir a pasta: {x}", uma_vez=True)
    return mudou

def _juntar(origem, destino):
    """Move o conteúdo de origem para destino sem sobrescrever nada."""
    os.makedirs(destino, exist_ok=True)
    for n in sorted(os.listdir(origem)):
        a, b = os.path.join(origem, n), os.path.join(destino, n)
        if n == ".DS_Store": continue                       # não apaga nada: se sobrar, a pasta antiga fica
        elif os.path.isdir(a) and not os.path.islink(a): _juntar(a, b)
        elif not os.path.lexists(b): os.rename(a, b)
        else: log(f"Migração: {rel(a)} ficou onde está porque já existe {rel(b)}.", uma_vez=True)
    try: os.rmdir(origem)
    except OSError: pass

def migrar_carrosseis(c, e):
    """Migração única: carrossel que ainda está em Reels/1 - Roteiro/ vai para Carrosséis/1 - Roteiro/ (mv, preservando tudo).
    Só move quem está em 1 - Roteiro; qualquer outro caso fica onde está e o painel avisa pasta na esteira errada."""
    for p in c["posts"]:
        rid = p["id"]
        if not eh_carrossel(rid): continue
        for orig in achar_erradas(rid):
            if etapa_da_pasta(orig) != "roteiro" or item(e, rid)["etapa"] != "roteiro" or achar_pastas(rid): continue
            dest = os.path.join(pasta_coluna("roteiro", rid), limpo(rid))
            try: os.makedirs(os.path.dirname(dest), exist_ok=True); os.rename(orig, dest); log(f"Migração: {rel(orig)} -> {rel(dest)}")
            except OSError as x: log(f"Migração: não consegui mover {rel(orig)}: {x}", uma_vez=True)

def migrar_legado(c):
    """Reels/producao/DD-PALAVRA/ (estrutura antiga) -> pasta do Reel na coluna. Some quando fica vazia."""
    if not os.path.isdir(LEGADO): return
    ids = {p["id"] for p in c["posts"]}
    for n in sorted(os.listdir(LEGADO)):
        a = os.path.join(LEGADO, n)
        if n == ".DS_Store": continue
        elif os.path.isdir(a) and n in ids:
            _juntar(a, pasta_reel(n)); log(f"Migração: {rel(a)} -> {rel(pasta_reel(n))}")
        else: log(f"Migração: {rel(a)} não é pasta de um post do planejamento. Ficou onde está.", uma_vez=True)
    try: os.rmdir(LEGADO); log("Migração: Reels/producao estava vazia e foi removida.")
    except OSError: pass

def arquivar_job(rid, etapa):
    """Guarda o job anterior em historico/ antes de criar outro (nada é apagado)."""
    p = arq_job(rid, etapa)
    if os.path.isfile(p):
        h = os.path.join(pasta_reel(rid), "historico"); os.makedirs(h, exist_ok=True)
        os.replace(p, os.path.join(h, f"job-{etapa}-{time.strftime('%Y%m%d-%H%M%S')}.json"))

def cancelar_job(rid, etapa, motivo, pasta=None):
    """Cancela o job de uma etapa que não vale mais. Nada é apagado.
    pendente -> vai para historico/ com status "cancelado" e a hora.
    fazendo  -> fica no lugar, marcado "cancelado", com o aviso de que o worker já tinha começado.
    pronto, erro e os arquivos de saída ficam como estão."""
    pasta = pasta or pasta_reel(rid); j = ler_job(rid, etapa, pasta)
    if not j or j.get("status") not in ("pendente", "fazendo"): return False
    comecou = j["status"] == "fazendo"
    j.update(status="cancelado", atualizado_em=agora(), cancelado_em=agora(),
             mensagem=motivo + (" O worker já tinha começado este job: se sair um arquivo, ele não é usado sozinho." if comecou else ""))
    if comecou: escrever_json(arq_job(rid, etapa, pasta), j)
    else:
        escrever_json(os.path.join(pasta, "historico", f"job-{etapa}-{time.strftime('%Y%m%d-%H%M%S')}-cancelado.json"), j)
        os.remove(arq_job(rid, etapa, pasta))
    return True

def cancelar_orfaos(e):
    """Regra de segurança: job "pendente" (ou "fazendo") só existe se a etapa atual do card for a etapa do job.
    Roda ao iniciar, a cada conferência da fila e a cada movimento. Olha as pastas de post das duas esteiras."""
    for arv, raiz in ESTEIRAS.items():
        for nome in COLS[arv].values():
            try: rids = os.listdir(os.path.join(raiz, nome))
            except OSError: continue
            for rid in rids:
                pasta = os.path.join(raiz, nome, rid)
                if rid != limpo(rid) or not os.path.isdir(pasta): continue
                atual = e.get("itens", {}).get(rid, {}).get("etapa")
                onde = cols(rid).get(atual, atual) if atual else "nenhuma etapa (post fora do planejamento)"
                ja = jstage(rid, atual) if atual else None
                for et in AUTO:
                    if et != ja: cancelar_job(rid, et, f"Cancelado pelo painel: o card está em {onde}, não nesta etapa.", pasta)

# Nome fixo da saída de cada etapa, dentro da pasta do Reel (o worker nunca sobrescreve: ver arquivar_saida).
SAIDA = {"audio": "audio-autor.mp3", "video": "heygen.mp4", "edicao": "final.mp4", "capa": "capa.png", "conteudo": "site.json", "automacao": AUTOMACAO_SAIDA}
JUNTO = {"edicao": ("final-log.txt",), "capa": ("capa-log.txt",)}   # arquivos que acompanham a saída
EXIGE = {"video": ("heygen.mp4",)}                    # autor: o vídeo é o avatar do HeyGen (horizontal 16:9, look em config.json (avatar.look_id)), um arquivo só
MIDIA = {".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".wav": "audio/wav", ".mp4": "video/mp4", ".mov": "video/quicktime",
         ".webm": "video/webm", ".txt": "text/plain; charset=utf-8", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
MOSTRA = (("audio", "audio-autor.mp3"), ("folha", "carrossel-folha.jpg"), ("broll", "heygen.mp4"), ("final", "final.mp4"), ("capa", "capa.png"))
# Posts feitos antes do Content Machine (nomes antigos das pastas datadas do autor): só para MOSTRAR no painel.
LEGADO_MIDIA = {"audio": (r"8 - narra[cç][aã]o final\.mp3",), "broll": (r"9 - v[ií]deo heygen\.mp4", r"5\.1 - pr[ée]-edit.*\.mp4"),
                "final": (r"10 - v[ií]deo editado\.mp4", r"7 - v[ií]deo editado\.mp4"),
                "capa": (r"7 - capa\.png", r"3 - foto-capa\.png")}

def midia_do_reel(rid):
    """O que já existe na pasta do Reel, para o painel mostrar (player de áudio, B-rolls, vídeo final)."""
    pasta = pasta_reel(rid); m = {}
    for chave, nome in MOSTRA:
        p = os.path.join(pasta, nome)
        try:
            if os.path.isfile(p): m[chave] = {"arq": nome, "v": int(os.path.getmtime(p)), "bytes": os.path.getsize(p)}
        except OSError: pass
    try: soltos = os.listdir(pasta)
    except OSError: soltos = []
    for chave, padroes in LEGADO_MIDIA.items():                       # posts antigos: nomes das pastas datadas
        if chave in m: continue
        for pad in padroes:
            ach = next((n for n in soltos if re.fullmatch(pad, unicodedata.normalize("NFC", n), re.I)), None)
            if ach:
                p = os.path.join(pasta, ach)
                m[chave] = {"arq": ach, "v": int(os.path.getmtime(p)), "bytes": os.path.getsize(p)}; break
    try:                                                              # carrossel: slides e texto alternativo
        sl = sorted(n for n in os.listdir(pasta) if re.fullmatch(r"slide-\d+\.png", n))
        if sl: m["slides"] = [{"arq": n, "v": int(os.path.getmtime(os.path.join(pasta, n)))} for n in sl]
        a = os.path.join(pasta, "alt-text.txt")
        if os.path.isfile(a): m["alt_text"] = open(a, encoding="utf-8", errors="replace").read(4000)
    except OSError: pass
    return m

def legenda_limpa(md):
    """Legenda pronta para colar: o texto do post, do "1ª linha visível" até as hashtags.
    Para antes das notas de produção (Alt text, Aviso de IA, separadores). Sem marcação nem rótulos de apoio."""
    out = []
    for l in secao(md, r"legenda").splitlines():
        l = re.sub(r"\*\*", "", l).strip()
        if re.match(r"^(alt text|aviso de|notas?\b|---+$)", l, re.I): break
        l = re.sub(r"^(1ª linha visível|Linha visível|Corpo)\s*:\s*", "", l, flags=re.I)
        l = re.sub(r"^Hashtags(\s*\(\d+\))?\s*:\s*", "", l, flags=re.I)
        out.append(l)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()

SEM_LEGENDA = "o roteiro está sem legenda: escreva a seção \"## Legenda\" no roteiro antes de aprovar"

def legenda_do_post(p):
    """Legenda do roteiro do post (seção "## Legenda"), limpa. '' quando o roteiro não existe ou a seção falta/está vazia."""
    try: return legenda_limpa(open(caminho(p.get("roteiro", "")), encoding="utf-8").read())
    except (OSError, TypeError): return ""

def arquivar_saida(rid, etapa):
    """Nova versão: antes de criar um job, a saída anterior da etapa vai para historico/ com data e hora.
    Assim o nome da saída é sempre o mesmo e o worker nunca precisa sobrescrever nada."""
    pasta = pasta_reel(rid); marca = time.strftime("%Y%m%d-%H%M%S")
    nomes = list(SAIDAS_CARROSSEL.get(etapa, ())) if eh_carrossel(rid) else [SAIDA[etapa], *JUNTO.get(etapa, ())]
    if eh_carrossel(rid) and etapa == "edicao":                      # os slides saem juntos
        try: nomes += sorted(n for n in os.listdir(pasta) if re.fullmatch(r"slide-\d+\.png", n))
        except OSError: pass
    for nome in nomes:
        p = os.path.join(pasta, nome)
        if not os.path.isfile(p): continue
        if etapa == "capa" and nome == SAIDA["capa"] and not eh_carrossel(rid): continue   # capa já escolhida no card: nunca arquivar nem trocar
        h = os.path.join(pasta, "historico"); os.makedirs(h, exist_ok=True)
        base, ext = os.path.splitext(nome); alvo = os.path.join(h, f"{base}-{marca}{ext}"); n = 2
        while os.path.exists(alvo): alvo = os.path.join(h, f"{base}-{marca}-{n}{ext}"); n += 1
        os.replace(p, alvo); log(f"{rid}: {nome} anterior guardado em {rel(alvo)} (nova versão pedida).")

# Carrossel (PROVISÓRIO até existir pipeline/carrossel/CONTRATO.md): nomes que o painel confere para marcar "pronto".
SAIDAS_CARROSSEL = {"video": ("cenas.json",), "edicao": ("carrossel-folha.jpg", "alt-text.txt"), "finalizacao": ("pacote-postagem.txt",),
                    "automacao": (AUTOMACAO_SAIDA,)}

def saida_audio(rid): return os.path.join(pasta_reel(rid), SAIDA["audio"])

def ultimo_audio(rid):
    j = ler_job(rid, "audio")
    p = caminho_saida(rid, j) if j else None
    return p if (j and j.get("status") == "pronto" and p and os.path.isfile(p)) else None

def montar_job(d, r, etapa, entrada_ts):
    """Entrada de cada etapa. O worker lê só o job: tudo que ele precisa está aqui."""
    rid = r["id"]; roteiro = caminho(r.get("roteiro", "")); md = ""
    try: md = open(roteiro, encoding="utf-8").read()
    except (OSError, TypeError): pass
    voz = {**VOZ_PADRAO, **d.get("voz", {})}; audio = ultimo_audio(rid); aviso = ""
    if etapa == "audio":
        nar = narracao_md(md)
        if not nar: aviso = "O roteiro não tem a seção 'Narração limpa'."
        saida = saida_audio(rid)
        entrada = {"texto": pronuncia(((voz.get("prefixo") or "").strip() + " " + nar).strip()),
                   "voice_id": voz["voice_id"], "voz": voz.get("nome", "autor"),
                   "model_id": voz["model_id"], "model_id_reserva": "eleven_v3",
                   "interpretacao": voz.get("interpretacao", "expressiva"),
                   "output_format": "mp3_44100_128", "saida": os.path.basename(saida)}
    elif etapa == "video" and eh_carrossel(rid):
        saida = os.path.join(pasta_reel(rid), SAIDAS_CARROSSEL["video"][0])
        entrada = {"formato": "carrossel", "roteiro": "roteiro.md", "roteiro_completo": rel(roteiro) if roteiro else "",
                   "gerador": "Magnific, imagens de cena (sem vídeo)", "saida": os.path.basename(saida), "saidas": list(SAIDAS_CARROSSEL["video"])}
    elif etapa == "edicao" and eh_carrossel(rid):
        saida = os.path.join(pasta_reel(rid), SAIDAS_CARROSSEL["edicao"][0])
        entrada = {"formato": "carrossel", "roteiro": "roteiro.md", "roteiro_completo": rel(roteiro) if roteiro else "",
                   "cenas": SAIDAS_CARROSSEL["video"][0], "palavra_cta": r.get("palavra", ""), "conta": HANDLE,
                   "saida": os.path.basename(saida), "saidas": list(SAIDAS_CARROSSEL["edicao"]), "slides": "slide-NN.png"}
    elif etapa == "finalizacao":                       # só existe na esteira do carrossel (PROVISÓRIO até o contrato do motor)
        saida = os.path.join(pasta_reel(rid), SAIDAS_CARROSSEL["finalizacao"][0])
        entrada = {"formato": "carrossel", "roteiro": "roteiro.md", "roteiro_completo": rel(roteiro) if roteiro else "",
                   "folha": "carrossel-folha.jpg", "alt_text": "alt-text.txt", "slides": "slide-NN.png",
                   "tarefa": "montar o pacote de postagem (legenda, texto alternativo, ordem dos slides) e conferir a peça",
                   "saida": os.path.basename(saida), "saidas": list(SAIDAS_CARROSSEL["finalizacao"])}
    elif etapa == "conteudo":                          # 6 - Produção de conteúdo (Reels): pedido à sessão do site; contrato em pipeline/conteudo/WORKER.md
        saida = os.path.join(pasta_reel(rid), SAIDA["conteudo"]); mat = f"{MATERIAIS}/material-{limpo(rid)}.md"
        if not os.path.isfile(caminho(mat) or ""): aviso = f"Falta o material da DM ({mat}). Sem material não se faz pedido ao site."
        entrada = {"roteiro": "roteiro.md", "roteiro_completo": rel(roteiro) if roteiro else "", "palavra": r.get("palavra", ""),
                   "tema": r.get("tema", ""), "material": mat, "pedido_modelo": "Reels/pipeline/conteudo/PEDIDO-MODELO.md",
                   "pedido": f"Reels/pipeline/conteudo/pedidos/PC-{limpo(rid)}.md", "registro": "Reels/pipeline/conteudo/pedidos.md",
                   "sessao_site": CONF["sessoes"].get("site", ""), "conta": HANDLE,
                   "tarefa": "gerar o pedido a partir do modelo, enviar à sessão do site, conferir o retorno e gravar site.json",
                   "saida": SAIDA["conteudo"], "saida_campos": ["url", "titulo", "resumo", "data"]}
    elif etapa == "automacao":                         # Automação (antes de Agendamento): fluxo do mLabs por palavra-chave, RASCUNHO
        pasta = pasta_reel(rid); saida = os.path.join(pasta, SAIDA["automacao"])
        entrada = {"formato": "carrossel" if eh_carrossel(rid) else "reel", "roteiro": "roteiro.md",
                   "roteiro_completo": rel(roteiro) if roteiro else "", "palavra": r.get("palavra", ""),
                   "fluxo": secao(md, r"fluxo de mensagem"), "material": f"{MATERIAIS}/material-{limpo(rid)}.md",
                   "plataforma": "mlabs", "canais": list(CANAIS_AUTOMACAO[est(rid)]),
                   "gatilho": {"instagram": "comentário com a palavra, targetScope 'all' + includingTexts (palavra única; excludingTexts contra colisão)",
                               "tiktok": "DM por palavra-chave (dm_tiktok_business); TikTok não tem gatilho de comentário"},
                   "regras": "criar o fluxo em RASCUNHO (published:false) antes da publicação; ativar só depois do 'sim' explícito do usuário",
                   "saida": SAIDA["automacao"], "saida_campos": ["flow_id", "canais", "estado"]}
    elif etapa == "video":
        saida = os.path.join(pasta_reel(rid), SAIDA["video"])
        entrada = {"roteiro": "roteiro.md", "roteiro_completo": rel(roteiro) if roteiro else "",
                   "audio": os.path.basename(audio) if audio else SAIDA["audio"],
                   "abertura": secao(md, r"abertura de cinema|prompt d[oa] (?:cena de )?b-roll"),
                   "estilo": secao(md, r"estilo (?:visual )?da s[ée]rie"),
                   "duracao_s": "a da narração", "formato": "16:9 1920x1080 (o motor de edição recorta para 9:16)", "resolucao": "1080p",
                   "gerador": "HeyGen · avatar do apresentador (look %s), horizontal 16:9 1080p, com a narração do job de áudio" % CONF["avatar"]["look_id"],
                   "saida": SAIDA["video"],                                   # avatar HeyGen com a narração do autor
                   "saidas": list(EXIGE["video"])}
    elif etapa == "capa":                              # Reel: capa 1080x1920 (contrato: Reels/pipeline/capa/WORKER.md)
        saida = os.path.join(pasta_reel(rid), SAIDA["capa"])
        texto = secao(md, r"texto da capa") or r.get("titulo", "")
        entrada = {"roteiro": "roteiro.md", "roteiro_completo": rel(roteiro) if roteiro else "",
                   "video": SAIDA["edicao"], "texto_capa": texto, "palavra_cta": r.get("palavra", ""),
                   "conta": HANDLE, "formato": "9:16, 1080x1920, PNG",
                   "estilos": "variar: visual (foto do autor) · tipográfico carbono · tipográfico azul (KV Social Media + design system)",
                   "zona_segura": "1080x1440 centralizada (y 240 a 1680): é o que aparece no grid do perfil (3:4)",
                   "saida": os.path.basename(saida)}
        if os.path.isfile(saida): entrada["capa_escolhida"] = "capa.png já escolhida: não sobrescrever; gere só as opções"
    else:  # edicao
        saida = os.path.join(pasta_reel(rid), SAIDA["edicao"])
        entrada = {"roteiro": "roteiro.md", "roteiro_completo": rel(roteiro) if roteiro else "",   # nomes dentro da pasta do Reel
                   "audio": os.path.basename(audio) if audio else SAIDA["audio"],
                   "broll": SAIDA["video"],                                    # vídeo do avatar (HeyGen)
                   "roteiro_de_edicao": secao(md, r"roteiro de edi[çc][ãa]o"),
                   "palavra_cta": r.get("palavra", ""), "conta": HANDLE,
                   "formato": "9:16, 1080x1920", "saida": os.path.basename(saida)}
    return {"reel": rid, "etapa": etapa, "status": "erro" if aviso else "pendente", "mensagem": aviso,
            "criado_em": agora(), "atualizado_em": agora(), "saida": entrada["saida"],
            **({"saidas": list(entrada["saidas"])} if "saidas" in entrada else {"saidas": list(EXIGE[etapa])} if etapa in EXIGE else {}), "entrada": entrada,
            "_entrada_ts": entrada_ts}

def criar_job(d, r, etapa, entrada_ts):
    arquivar_job(r["id"], etapa); arquivar_saida(r["id"], etapa)
    job = montar_job(d, r, etapa, entrada_ts)
    escrever_json(arq_job(r["id"], etapa), job)
    return job

def conferir_fila():
    """Coração da esteira: pastas no lugar, jobs que faltam, e avanço dos cards com job pronto + saída existente."""
    with TRAVA:
        c = ler_conteudo(); d = ler_estado()
        ch = reconciliar(c, d)
        if atribuir_codigos(c, d): ch = True                 # código curto dos posts (estável; só muda com a data)
        if atribuir_numeros(c, d): ch = True                 # número fixo da peça (#001...), nunca muda
        if ch: gravar(d)                                     # pasta movida à mão: producao.js acompanha
        cancelar_orfaos(d)
        for p in c["posts"]:
            rid = p["id"]; r = item(d, rid); ce = r["etapa"]; e = jstage(rid, ce)       # ce: etapa do card; e: etapa do job
            if p.get("bloqueio"): continue
            if ce == "teste_ig" and not eh_carrossel(rid) and garantir_horario(rid, r): gravar(d)
            if eh_linkedin(rid): avancar_linkedin(d, rid, r); continue              # LinkedIn: sem job; avança por arquivo na pasta (+ aprovação do autor)
            if avancar_reel(d, rid, r, p): continue                                    # Reels: conteúdo -> automação -> agendamento -> publicado; carrossel: só agendado -> publicado
            if e not in AUTO: continue
            entrou = r.get("entrou_em_ts", 0)
            job = ler_job(rid, e)
            if job is None or job.get("_entrada_ts", -1) != entrou:      # ainda não há job desta entrada na etapa
                if time.time() - entrou >= ESPERA_DESFAZER:             # passou a janela do "Desfazer"
                    criar_job(d, p, e, entrou)
                continue
            if e == "automacao" and job.get("status") == "pronto":         # o job registra o resultado do worker (id do flow, canais, estado)
                a = ler_automacao(pasta_reel(rid)) or {}
                res = {k: a.get(k) for k in ("flow_id", "canais", "estado")}
                if a.get("flow_id") and job.get("resultado") != res:
                    job["resultado"] = res; job["atualizado_em"] = agora(); escrever_json(arq_job(rid, e), job)
                    log(f"{rid}: fluxo {res['flow_id']} ({res['estado'] or 'sem estado'}, {', '.join(res['canais']) or 'sem canais'}) registrado em job-automacao.json.")
            if job.get("status") == "pronto":
                nomes = job.get("saidas") or EXIGE.get(e) or (job.get("saida") or SAIDA.get(e, ""),)
                faltam = [n for n in nomes if not os.path.isfile(caminho_saida(rid, {"saida": n}) or "")]
                fv = faltam_variacoes(pasta_reel(rid), ce) if not faltam else []   # card com variações: só avança quando TODAS passaram pela etapa (espera, não é erro)
                if fv: log(f"{rid}: {ce} pronto, mas faltam variações de gancho: {', '.join(fv)}. O card espera.", uma_vez=True); continue
                if not faltam:
                    if not proxima(rid, ce): continue                   # conteudo e automacao: pronto não move o card
                    if tem_fazendo(pasta_reel(rid)):                     # nunca move a pasta com job em andamento
                        log(f"{rid}: {ce} pronto, mas há outro job em andamento na pasta. Avança quando terminar.", uma_vez=True); continue
                    antes = dict(r); prox = proxima(rid, ce)
                    r["entrou_em_ts"] = time.time() - ESPERA_DESFAZER    # avanço automático: o próximo job já sai, na pasta nova
                    if prox == "finalizado" or ce == "edicao": r["finalizado_em"] = agora()[:16]   # edição (ou slides) concluída
                    ok, erro = trocar_etapa(d, rid, r, prox)             # pasta + producao.js
                    if not ok: r.clear(); r.update(antes)                # a pasta não moveu: o card fica onde está
                else:
                    job.update(status="erro", atualizado_em=agora(),
                               mensagem="O job foi marcado pronto, mas falta na pasta do Reel: " + ", ".join(faltam))
                    escrever_json(arq_job(rid, e), job)

# ---------------------------------------------------------------- Reels: avanço automático depois da edição
URL_OK, URL_COD, URL_TRAVA, URL_REPETE = {}, {}, threading.Lock(), float(os.environ.get("KANBAN_URL_REPETE", "60"))

def _checar_url(url):
    import urllib.request, urllib.error
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "ContentMachine/1.0 (checagem de link)"}, method="GET")
        with urllib.request.urlopen(req, timeout=10) as resp: ok = resp.status < 400; cod = resp.status
    except urllib.error.HTTPError as x: ok, cod = False, x.code
    except Exception as x: ok, cod = False, type(x).__name__
    with URL_TRAVA: URL_OK[url] = (ok, time.time()); URL_COD[url] = cod
    if not ok: log(f"site.json: {url} não respondeu ({cod}). Confiro de novo em {int(URL_REPETE)} s.", uma_vez=True)

def url_responde(url):
    """True quando a URL respondeu (HTTP < 400). A checagem roda numa thread (não segura a fila): None = ainda não sei."""
    if not re.match(r"https?://", url or ""): return False
    with URL_TRAVA:
        v = URL_OK.get(url)
        if v and (v[0] is True or v[0] is None or time.time() - v[1] < URL_REPETE): return v[0]
        URL_OK[url] = (None, time.time())
    threading.Thread(target=_checar_url, args=(url,), daemon=True).start(); return None

def ler_site(pasta):
    try: s = json.load(open(os.path.join(pasta, SAIDA["conteudo"]), encoding="utf-8"))
    except (OSError, ValueError): return ""
    return str(s.get("url") or "").strip() if isinstance(s, dict) else ""

def site_do_post(pasta):
    """Conteúdo do site do card (site.json): {url, titulo, resumo, no_ar} ou None. Só lê o arquivo; no_ar = "tem url http(s)" (sem rede)."""
    try: j = json.load(open(os.path.join(pasta, SAIDA["conteudo"]), encoding="utf-8"))
    except (OSError, ValueError): return None
    if not isinstance(j, dict): return None
    u = str(j.get("url") or "").strip()
    if not re.match(r"https?://", u, re.I): u = ""
    t, rs = str(j.get("titulo") or "").strip(), str(j.get("resumo") or "").strip()
    if not (u or t or rs): return None
    return {"url": u, "titulo": t, "resumo": rs, "no_ar": bool(u)}

def automacao_ativa(pasta):
    """Fluxo ativo: automacao.json com estado/status "ativo", ou job-automacao.json com status "ativo" (ou resultado ativo)."""
    s, j = {}, {}
    try: s = json.load(open(os.path.join(pasta, AUTOMACAO_SAIDA), encoding="utf-8"))
    except (OSError, ValueError): pass
    try: j = json.load(open(os.path.join(pasta, "job-automacao.json"), encoding="utf-8"))
    except (OSError, ValueError): pass
    s = s if isinstance(s, dict) else {}; j = j if isinstance(j, dict) else {}
    return "ativo" in (str(s.get("estado") or "").lower(), str(s.get("status") or "").lower(),
                       str(j.get("status") or "").lower(), str((j.get("resultado") or {}).get("estado") or "").lower())

# ---------------------------------------------------------------- Aprovação (12/12/2026): tudo pronto -> o autor vê e aprova -> arrastar para Agendamento agenda
APROVACAO_FINAL = "aprovacao-final.json"        # gravado ao aprovar: {"aprovado_por": "autor (painel)", "em": ...}
JOB_AGENDAMENTO = "job-agendamento.json"        # pedido de agendamento para a sessão do mLabs: contrato em Reels/pipeline/AGENDAMENTO-AUTOMATICO.md
DEVOLUCAO = "devolucao.json"                    # gravado ao devolver: etapa, nota e histórico
VIDEO_POSTAR = "final.mp4"   # TODOS os canais (IG, TikTok, Shorts) usam final.mp4: quadro 0 = clone falando, SEM capa. capa.png só existe como arte de referência
CANAIS_PREVISTOS = (("instagram_reels", "IG Reels"), ("tiktok_business", "TikTok Business"), ("youtube_shorts", "YouTube Shorts"))

def achar_arquivo(pasta, nome):
    """Nome real do arquivo na pasta (compara em NFC: o disco pode guardar o nome em NFD). None se não existe."""
    try: nomes = os.listdir(pasta)
    except OSError: return None
    alvo = unicodedata.normalize("NFC", nome)
    return next((n for n in nomes if unicodedata.normalize("NFC", n) == alvo and os.path.isfile(os.path.join(pasta, n))), None)

def _agend_raw(pasta):
    try: a = json.load(open(os.path.join(pasta, AGENDAMENTO), encoding="utf-8"))
    except (OSError, ValueError): return None
    return a if isinstance(a, dict) else None

def ja_agendado(pasta):
    """Post que já foi agendado ou publicado (agendamento.json com data, ou publicado.json): não passa pela Aprovação."""
    a = _agend_raw(pasta) or {}; pub = ler_publicado(pasta)
    return bool((a.get("quando") and str(a.get("status") or "agendado") == "agendado") or (pub and not pub.get("erro") and (pub["posts"] or pub["publicado_em"])))

def automacao_estado(pasta):
    """'ativo' | 'rascunho' | 'testado' quando a automação está pronta para a Aprovação; '' quando falta (sem fluxo ou desativada)."""
    if automacao_ativa(pasta): return "ativo"
    try: s = json.load(open(os.path.join(pasta, AUTOMACAO_SAIDA), encoding="utf-8"))
    except (OSError, ValueError): return ""
    if not isinstance(s, dict): return ""
    estado = str(s.get("estado") or s.get("status") or "").lower()
    return estado if (estado in ("rascunho", "testado") and (s.get("flow_id") or s.get("id") or s.get("flows"))) else ""

def legenda_do_card(post, pasta):
    try: leg = open(os.path.join(pasta, "legenda.txt"), encoding="utf-8", errors="replace").read().strip()
    except OSError: leg = ""
    return leg or (post.get("legenda") or legenda_do_post(post) or "").strip()

def data_hora_prevista(post):
    """Data e hora de publicação previstas (conteudo.js): ISO com fuso -03:00, ou None se faltar a hora."""
    pub = post.get("publicacao") or {}; d = pub.get("data") or post.get("data"); h = pub.get("hora")
    return f"{d}T{h}:00-03:00" if (d and h) else None

def arquivos_aprovacao(rid, pasta, post, r):
    """Os 5 itens que o card precisa ter para ser aprovado (a página do site e a automação vêm DEPOIS da aprovação): [{id, nome, ok, motivo}]."""
    m = midia_do_reel(rid); out = []
    def add(i, nome, ok, sim, nao): out.append({"id": i, "nome": nome, "ok": bool(ok), "motivo": sim if ok else nao})
    add("final", "Vídeo editado", m.get("final"), "final.mp4 na pasta", "falta o vídeo editado (final.mp4)")
    add("capa", "Capa", m.get("capa"), "capa.png na pasta", "falta a capa (capa.png)")
    add("legenda", "Legenda", legenda_do_card(post, pasta), "legenda do roteiro pronta", 'falta a legenda (seção "## Legenda" do roteiro)')
    rp = caminho(post.get("roteiro", "")); tem_rot = bool((rp and os.path.isfile(rp)) or os.path.isfile(os.path.join(pasta, "roteiro.md")))
    ordem = ["arquivado"] + [k for k in COLS["reels"] if k != "arquivado"]; aprov = bool(r.get("aprovado_em")) or (r.get("etapa") in ordem and ordem.index(r["etapa"]) > ordem.index("roteiro"))
    add("roteiro", "Roteiro aprovado", tem_rot and aprov, "roteiro aprovado", "roteiro sem aprovação ou sem arquivo")
    add("audio", "Áudio", m.get("audio"), "áudio da narração na pasta", "falta o áudio (audio-autor.mp3)")
    return out

def url_agora(url):
    """Checagem síncrona (usada só ao aprovar): True se a página responde. Aproveita um 'sim' recente do cache."""
    with URL_TRAVA: v = URL_OK.get(url)
    if v and v[0] is True and time.time() - v[1] < 120: return True
    _checar_url(url)
    with URL_TRAVA: return bool((URL_OK.get(url) or (False, 0))[0])

def checklist_aprovacao(rid, pasta, post, r, agora_url=False, fase="aprovacao"):
    """fase "aprovacao" (botão Aprovar): vídeo final, capa, legenda, roteiro, áudio, página no ar e DM ligada. fase "teste" (job-teste-ig.json): aceita o fluxo pronto em rascunho/testado.
    Checklist visual da Aprovação: os itens de todo Reel (itens) + os arquivos exigidos (arquivos).
    Cada item: {id, nome, ok (True|False|None=conferindo), motivo, previsto?, aviso?}. Itens que só o mLabs confirma (canais, Teste, rótulo de IA)
    ficam "previstos" (verdes) até existir agendamento.json; com ele, são conferidos de verdade."""
    arq = arquivos_aprovacao(rid, pasta, post, r); ag = _agend_raw(pasta) or {}
    canais = ag.get("canais") if isinstance(ag.get("canais"), dict) else {}; ig = canais.get("instagram_reels") if isinstance(canais.get("instagram_reels"), dict) else {}
    A = {a["id"]: a for a in arq}; itens = []
    def it(i, nome, ok, motivo, dep=(), **extra): itens.append({"id": i, "nome": nome, "ok": ok, "motivo": motivo, "dep": list(dep), **extra})
    nomes_c = ", ".join(n for _, n in CANAIS_PREVISTOS)
    if fase == "aprovacao": canais = {}          # na aprovação nada foi postado ainda: só o que está previsto
    if canais:
        falt = [n for k, n in CANAIS_PREVISTOS if k not in canais]
        it("canais", "3 canais (IG Reels, TikTok Business, YouTube Shorts)", not falt, "agendados nos 3 canais" if not falt else "faltam: " + ", ".join(falt))
    else: it("canais", "Teste só no Instagram; TikTok, Instagram (feed) e Shorts só depois de Promover", True, f"teste: IG Reels; depois de promover: {nomes_c}", previsto=True)
    if canais: it("teste", "Instagram como Reel de Teste", ig.get("teste") == "SS_PERFORMANCE", "Reel de Teste (SS_PERFORMANCE)" if ig.get("teste") == "SS_PERFORMANCE" else "o Instagram não está como Reel de Teste")
    else: it("teste", "Instagram como Reel de Teste", True, "previsto: o Instagram sai como Reel de Teste (SS_PERFORMANCE)", previsto=True)
    capa_ok = A["capa"]["ok"]
    NOME_CAPA = "Quadro 0 = clone falando, SEM capa (capa.png só como arte de referência)"
    if ag.get("video") and unicodedata.normalize("NFC", str(ag["video"])) != VIDEO_POSTAR:
        it("capa", NOME_CAPA, False, f"o agendamento usa {ag['video']}, não o {VIDEO_POSTAR} (todos os canais usam final.mp4)", dep=("capa", "final"))
    else: it("capa", NOME_CAPA, capa_ok and A["final"]["ok"], "todos os canais: final.mp4 (quadro 0 = clone falando, NÃO é a capa; capa.png só como arte de referência)" if (capa_ok and A["final"]["ok"]) else "falta " + " e ".join(A[k]["nome"].lower() for k in ("capa", "final") if not A[k]["ok"]), dep=("capa", "final"))
    leg = legenda_do_card(post, pasta); nh = len(re.findall(r"(?<![\w#&/])#\w+", leg)) if leg else 0
    it("legenda", "Legenda do roteiro", bool(leg), (f"legenda pronta ({nh} hashtags)" + ("" if nh == 3 else "; a regra é 3")) if leg else 'falta a legenda ("## Legenda" do roteiro)', dep=("legenda",), aviso=bool(leg and nh != 3))
    if canais: it("rotulo_ia", "Rótulo de IA no Instagram", ig.get("rotuloIA") is True, "rótulo de IA ligado (contentAiGenerated)" if ig.get("rotuloIA") is True else "rótulo de IA desligado no Instagram")
    else: it("rotulo_ia", "Rótulo de IA no Instagram", True, "previsto: ligado ao agendar (contentAiGenerated)", previsto=True)
    s = site_do_post(pasta) or {}; url = s.get("url") or ""
    if not url: it("pagina", "Página do site no ar (HTTP 200)", False, "a página ainda não está no ar (sem endereço no site.json)", dep=("site",))
    else:
        resp = url_agora(url) if agora_url else url_responde(url)
        cod = URL_COD.get(url)
        it("pagina", "Página do site no ar (HTTP 200)", resp, (f"no ar: {url}" if resp else f"não respondeu ({cod}): {url}") if resp is not None else "conferindo a página…", dep=("site",))
    est = automacao_estado(pasta)
    if fase != "teste": it("automacao", "DM ligada", est == "ativo", "DM ligada (fluxo ativo)" if est == "ativo" else (f"a DM ainda não está ligada (fluxo em {est})" if est else "falta a DM (sem fluxo de automação)"))
    else: it("automacao", "Automação ligada/pronta", bool(est), ("fluxo ativo (ligado)" if est == "ativo" else f"fluxo pronto em {est}: a sessão do mLabs liga ao agendar") if est else "sem fluxo de automação pronto (automacao.json)", aviso=est in ("rascunho", "testado"))
    faltam = [f"{a['nome']}: {a['motivo']}" for a in arq if not a["ok"]]
    mortos = {a["id"] for a in arq if not a["ok"]}
    faltam += [f"{i['nome']}: {i['motivo']}" for i in itens if i["ok"] is not True and not (set(i["dep"]) & mortos)]
    return {"itens": itens, "arquivos": arq, "ok": not faltam, "faltam": faltam}

def ler_json_pasta(pasta, nome):
    try: j = json.load(open(os.path.join(pasta, nome), encoding="utf-8"))
    except (OSError, ValueError): return None
    return j if isinstance(j, dict) else None

TESTE_IG = "teste-ig.json"           # resultado do teste no Instagram: {"post_id","publicado_em","lido_em","skip","watch","save"}; quem grava é a sessão/rotina de leitura (ou o autor à mão)
PROMOCAO = "promocao.json"           # gravado por POST /promover: {"status":"promovido","aprovado_por","em","canais","veredicto"}
JOB_TESTE_IG = "job-teste-ig.json"   # pedido de postagem de teste no Instagram (a sessão do mLabs lê; o painel não posta)

def _num(v):
    """Aceita 54, 54.2, "54,2%" -> float; None se não der."""
    if isinstance(v, (int, float)) and not isinstance(v, bool): return float(v)
    try: return float(str(v).replace("%", "").replace(",", ".").strip())
    except ValueError: return None

def linha_corte():
    """config.json teste_gancho.linha_corte_views. None (chave ausente) = regra antiga, pelo skip."""
    v = (CONF.get("teste_gancho") or {}).get("linha_corte_views")
    return None if v is None else _num(v)

def veredicto_teste(t):
    """Veredicto do teste do gancho pelo skip rate (protocolo em Reels/pipeline/TESTE-INSTAGRAM.md): < 60 vencedor; 60 a 70 vivo (decide o save);
    > 70 e <= 75 limite (o protocolo não cobre; decisão do autor); > 75 morto. Sem skip: 'aguardando'."""
    if not isinstance(t, dict): return "aguardando"
    corte = linha_corte()
    if corte is not None:                       # decide por views; skip, tempo e save são só diagnóstico (nunca "morto")
        views = _num(_metricas_de(t)["views"])
        return "aguardando" if views is None else "vencedor" if views > corte else "abaixo"
    sk = _num(t.get("skip"))
    if sk is None: return "aguardando"
    if sk < 60: return "vencedor"
    if sk <= 70: return "vivo"
    if sk <= 75: return "limite"
    return "morto"

# ---------------------------------------------------------------- variações de gancho (21/12/2026): vivem DENTRO do card
VARIACOES = "variacoes"       # <card>/variacoes/G1..G5/{roteiro.md, audio-autor.mp3, final.mp4, capa.png, legenda.txt, variacao.json}
VARIACAO = "variacao.json"    # {"gancho","status","post_id","skip","watch","save","views","nao_seguidores","veredicto","aprovacao":{"status","em","por"}}
ARQ_VARIACAO = {"roteiro": ("roteiro.md",), "clone": ("heygen.mp4", "clone.mp4"), "audio": ("audio-autor.mp3", "audio-autor-1x.mp3", "audio.mp3"), "video": ("final.mp4",), "capa": ("capa.png",), "legenda": ("legenda.txt",)}
_ORDEM_VERED = {"vencedor": 4, "vivo": 3, "limite": 2, "abaixo": 1, "aguardando": 1, "morto": 0}

def _id_variacao_ok(v): return bool(re.fullmatch(r"G\d{1,2}", v or ""))

def _gancho_do_roteiro(md):
    m = re.search(r"\*\*Frase falada[^*\n]*:\*\*\s*(.+)", md or "")
    if m: return m.group(1).strip()
    return narracao_md(md or "").split("\n")[0].strip() if md else ""

def _arq_info(pasta, nomes):
    for n in nomes:
        p = os.path.join(pasta, n)
        try:
            if os.path.isfile(p): return {"arq": n, "v": int(os.path.getmtime(p)), "bytes": os.path.getsize(p)}
        except OSError: pass
    return None

def _metricas_de(j):
    j = j if isinstance(j, dict) else {}; m = j.get("teste") if isinstance(j.get("teste"), dict) else j.get("metricas") if isinstance(j.get("metricas"), dict) else j
    pega = lambda *ks: next((m.get(k) for k in ks if m.get(k) not in (None, "")), None)
    return {"skip": pega("skip"), "watch": pega("watch", "tempo_medio", "tempo_medio_s"), "save": pega("save"), "views": pega("views", "visualizacoes"),
            "nao_seguidores": pega("nao_seguidores", "nao_seguidores_pct"),
            "curtidas": pega("curtidas", "likes"), "comentarios": pega("comentarios", "comments"), "salvos": pega("salvos"), "compart": pega("compart", "compartilhamentos", "shares"),
            "interacoes": pega("interacoes"), "atualizado_em": pega("atualizado_em", "coletado_em", "lido_em")}

def ler_variacoes(pasta):
    """Variações de gancho do card: a ORIGINAL (o vídeo que já foi postado, lido de teste-ig.json + publicado.json) + G1..G5 em <card>/variacoes/.
    [] quando o card não tem variacoes/ (cards sem variação seguem a regra antiga, do teste-ig.json). Só lê."""
    base = os.path.join(pasta, VARIACOES)
    try: ids = sorted(n for n in os.listdir(base) if _id_variacao_ok(n) and os.path.isdir(os.path.join(base, n)))
    except OSError: return []
    if not ids: return []
    ids.sort(key=lambda n: int(n[1:]))
    out = []
    t = ler_json_pasta(pasta, TESTE_IG) or {}; pub = ler_publicado(pasta)
    orig_md = ""
    try: orig_md = open(os.path.join(pasta, "roteiro.md"), encoding="utf-8", errors="replace").read()
    except OSError: pass
    mt = _metricas_de(t.get("original") if isinstance(t.get("original"), dict) else t); pid = t.get("post_id") or (((pub or {}).get("posts") or [{}])[0].get("id") if pub and not pub.get("erro") else "") or ""
    tem_original = bool(t) or bool(pub)
    if tem_original: out.append({"id": "original", "ordem": 0, "original": True, "gancho": (t.get("gancho") or _gancho_do_roteiro(orig_md) or "Gancho original").strip(),
                "status": "no ar" if (pid or pub) else "roteiro", "post_id": str(pid or ""),
                "publicado": [{"canal": x["canal"], "post_id": x["id"], "url": x["url"], "em": (pub or {}).get("publicado_em", "")} for x in ((pub or {}).get("posts") or [])] if pub and not pub.get("erro") else [], "publicado_em": (t.get("publicado_em") or (pub or {}).get("publicado_em") or ""),
                "arquivos": {"video": _arq_info(pasta, ("final.mp4",)), "capa": _arq_info(pasta, ("capa.png",))}, "metricas": mt,
                "veredicto": veredicto_teste(mt), "aprovacao": None, "promovida": False,
                "observacao": t.get("observacao") or "", "legenda": legenda_limpa(orig_md)})
    for n in ids:
        vp = os.path.join(base, n); j = ler_json_pasta(vp, VARIACAO) or {}
        md = ""
        try: md = open(os.path.join(vp, "roteiro.md"), encoding="utf-8", errors="replace").read()
        except OSError: pass
        arq = {k: _arq_info(vp, nomes) for k, nomes in ARQ_VARIACAO.items()}
        try: leg_v = open(os.path.join(vp, "legenda.txt"), encoding="utf-8", errors="replace").read().strip()
        except OSError: leg_v = ""
        mt = _metricas_de(j); st = str(j.get("status") or "").strip()
        if not st: st = "pronta para aprovar" if arq["video"] else "gravando" if arq["audio"] else "roteiro"
        vered = str(j.get("veredicto") or "").lower()
        if linha_corte() is not None: vered = veredicto_teste(mt)      # com linha de corte, o veredicto gravado por skip não vale
        elif vered not in _ORDEM_VERED: vered = veredicto_teste({"skip": mt["skip"]}) if mt["skip"] is not None else "aguardando"
        nome = _sem_acento(st).lower(); pid = str(j.get("post_id") or (j.get("teste") or {}).get("post_id") or "")
        pubs = [{"canal": nome_canal(x.get("canal") or ""), "post_id": str(x.get("post_id") or x.get("id") or ""), "url": str(x.get("url") or ""), "em": str(x.get("em") or "")}
                for x in (j.get("publicado") if isinstance(j.get("publicado"), list) else []) if isinstance(x, dict)]
        if not pid and pubs: pid = next((x["post_id"] for x in pubs if x["post_id"]), "")
        apr = j.get("aprovacao") if isinstance(j.get("aprovacao"), dict) else None
        out.append({"id": n, "ordem": int(n[1:]), "original": False, "gancho": (j.get("gancho") or _gancho_do_roteiro(md) or n).strip(), "status": st,
                    "post_id": pid, "publicado_em": j.get("publicado_em") or "", "arquivos": arq, "metricas": mt, "veredicto": vered, "aprovacao": apr,
                    "publicado": pubs, "promovida": bool(j.get("promovida")) or nome.startswith("promovid"), "observacao": j.get("observacao") or "", "legenda": leg_v,
                    "texto_tela": (re.search(r"\*\*Texto grande na tela:\*\*\s*(.+)", md) or [None, ""])[1].strip()})
    deslocar = 1 if tem_original else 0                       # com original postada: A = original, G1 = B...; sem original: G1 = A
    for v in out:
        j = ler_json_pasta(os.path.join(base, v["id"]), VARIACAO) if not v["original"] else {}
        v["letra"] = (str((j or {}).get("letra") or "").strip().upper()[:2]) or chr(65 + v["ordem"] - (0 if tem_original else 1) + (0 if v["original"] else 0))
        v["no_ar"] = _sem_acento(v["status"]).lower().replace("_", " ").startswith("no ar") or bool(v["post_id"]) or bool(v["publicado"])
        v["pedido_metricas"] = os.path.isfile(os.path.join(pasta if v["original"] else os.path.join(base, v["id"]), "job-metricas.json"))
        a = v["arquivos"]                                   # progresso por etapa (existe o arquivo da etapa)
        v["etapas"] = {"roteiro": v["original"] or bool(a.get("roteiro")), "audio": v["original"] or bool(a.get("audio")), "video": v["original"] or bool(a.get("clone") or a.get("video")),
                       "edicao": bool(a.get("video")), "capa": bool(a.get("capa"))}
    return out

ETAPA_ARQ_VARIACAO = {"audio": "audio", "video": "clone", "edicao": "video", "capa": "capa"}   # etapa do card -> chave de ARQ_VARIACAO
def faltam_variacoes(pasta, etapa):
    """Variações (opcional): o card com variacoes/ só sai de Áudio, Vídeo, Edição e Capa quando cada variação tem o arquivo da etapa. Sem variacoes/: [] (cards antigos)."""
    k = ETAPA_ARQ_VARIACAO.get(etapa); base = os.path.join(pasta, VARIACOES)
    if not k: return []
    try: ids = sorted(n for n in os.listdir(base) if _id_variacao_ok(n) and os.path.isdir(os.path.join(base, n)))
    except OSError: return []
    return [f"{n}/{ARQ_VARIACAO[k][0]}" for n in ids if not _arq_info(os.path.join(base, n), ARQ_VARIACAO[k])]

def variacao_morta(v):
    return v["veredicto"] == "morto" or _sem_acento(v["status"]).lower().startswith("reprovad")

def variacoes_resumo(vs):
    """Selo do card: '6 variações · 1 no ar'. Veredicto do card = o melhor entre as variações; 'morto' só quando TODAS morreram."""
    if not vs: return None
    melhor = max((v["veredicto"] for v in vs), key=lambda x: _ORDEM_VERED.get(x, 1))
    todas = all(variacao_morta(v) for v in vs)
    n = len(vs); a = sum(1 for v in vs if v["no_ar"]); m = sum(1 for v in vs if variacao_morta(v))
    letras = " ".join(v["letra"] for v in vs); pubs = ", ".join(v["letra"] for v in vs if v["no_ar"])
    txt = f"{letras} · {pubs + ' publicado' if a == 1 else pubs + ' publicados'}" if a else f"{letras} · nenhum publicado"
    txt0 = f"{n} {'gancho' if n == 1 else 'ganchos'} · {a} {'publicado' if a == 1 else 'publicados'}" + (f" · {m} {'morto' if m == 1 else 'mortos'}" if m else "")
    return {"total": n, "no_ar": a, "publicadas": a, "mortas": m, "aprovadas": sum(1 for v in vs if (v["aprovacao"] or {}).get("status") == "aprovada"), "todas_mortas": todas,
            "letras": [v["letra"] for v in vs], "texto_n": txt0, "veredicto": "morto" if todas else ("aguardando" if melhor == "morto" else melhor), "texto": txt}

def gravar_variacao(pasta, vid, mudancas):
    """Mescla mudanças em <card>/variacoes/<vid>/variacao.json (lê de novo na hora, para não pisar em campos que outra sessão gravou)."""
    vp = os.path.join(pasta, VARIACOES, vid)
    if not _id_variacao_ok(vid) or not os.path.isdir(vp): return None
    j = ler_json_pasta(vp, VARIACAO) or {}; j.update(mudancas); escrever_json(os.path.join(vp, VARIACAO), j)
    return j

# ---------------------------------------------------------------- horários do Reel de Teste: o painel escolhe, o autor só aprova
GRADE_HORAS = tuple(CONF["teste_gancho"]["horas"])  # grade do dia (config.json teste_gancho.horas; única definição)
FOLGA_MIN = 20                                      # antecedência mínima para o mLabs conseguir programar
FUSO = datetime.timezone(datetime.timedelta(hours=CONF["teste_gancho"]["fuso_horas"]))   # config.json teste_gancho.fuso_horas (padrão -3, São Paulo)
ETAPAS_APROVADO = ("conteudo", "automacao", "aprovacao", "teste_ig")     # etapas em que pode existir aprovação/horário reservado
POS_APROVACAO = ("teste_ig", "reprovado", "promovido", "publicado")      # já passou pelo autor: a aprovação vale como está

def _ts_local(q):
    try: return datetime.datetime.fromisoformat(str(q or "").replace("Z", "+00:00")).timestamp()
    except ValueError: return None

def aprovacao_valida(pasta):
    """aprovacao-final.json do autor, mais recente que o final.mp4 da pasta. Aprovação de vídeo antigo não vale: None."""
    ap = ler_json_pasta(pasta, APROVACAO_FINAL)
    if not ap or not str(ap.get("aprovado_por") or "").lower().startswith("autor"): return None
    t = _ts_local(ap.get("aprovado_em") or ap.get("em"))
    try: v = os.path.getmtime(os.path.join(pasta, VIDEO_POSTAR))
    except OSError: return None
    return ap if t is not None and t >= int(v) else None

def ap_do_card(pasta, etapa):
    return ler_json_pasta(pasta, APROVACAO_FINAL) if etapa in POS_APROVACAO else aprovacao_valida(pasta)

def revogar_aprovacao(rid, r, pasta, motivo):
    """Desfazer/devolver: a aprovação sai da pasta (vai para historico/) e o pedido de teste é cancelado. Só tira, nunca aprova."""
    feito = False
    try:
        p = os.path.join(pasta, APROVACAO_FINAL)
        if os.path.isfile(p):
            h = os.path.join(pasta, "historico"); os.makedirs(h, exist_ok=True)
            os.replace(p, os.path.join(h, f"aprovacao-final-{time.strftime('%Y%m%d-%H%M%S')}-desfeita.json")); feito = True
        j = ler_json_pasta(pasta, JOB_TESTE_IG)
        if j and j.get("status") != "cancelado":
            aviso = " O mLabs já tinha começado: conferir se ficou algo programado lá." if j.get("status") in ("fazendo", "agendado", "pronto") else ""
            j.update(status="cancelado", atualizado_em=agora(), cancelado_em=agora(), mensagem=motivo + aviso)
            escrever_json(os.path.join(pasta, JOB_TESTE_IG), j); feito = True
    except OSError as x: log(f"{rid}: não consegui desfazer a aprovação: {x}")
    r.pop("programar_para", None)
    if feito:
        log(f"{rid}: aprovação desfeita ({motivo})")
        gravar_evento("aprovacao_desfeita", rid, None, motivo, pasta)

def devolvido_preso(r, etapa, pasta, saida):
    """Card voltado pelo autor para esta etapa: arrastado à mão fica parado; devolvido com nota segue quando a saída for refeita."""
    dv = r.get("devolvido") or {}
    if dv.get("etapa") != etapa: return False
    if not dv.get("nota"): return True
    t = _ts_local(dv.get("em"))
    try: m = os.path.getmtime(os.path.join(pasta, saida))
    except OSError: return True
    return t is None or m <= t
EVENTOS = os.path.join(REELS, "pipeline", "eventos.jsonl")  # uma linha JSON por evento, para a sessão que orquestra

def agora_local(): return datetime.datetime.now(FUSO)

def ler_quando(q):
    """ISO -> datetime no fuso do config (texto sem fuso é lido nesse fuso). None se não der."""
    try: t = datetime.datetime.fromisoformat(str(q or "").strip().replace("Z", "+00:00"))
    except ValueError: return None
    return t.replace(tzinfo=FUSO) if t.tzinfo is None else t.astimezone(FUSO)

def chave_slot(t): return t.strftime("%Y-%m-%d %H") if t else None

def horarios_ocupados(exceto=""):
    """{"AAAA-MM-DD HH": id} dos horários já usados por outros Reels: programar_para de card aprovado, job-teste-ig.json
    (mesmo sem programar_para), agendamento.json ativo e card em Promovidos. Chamar com TRAVA e depois de ler_estado()."""
    c = ler_conteudo(); e = ler_estado(); out = {}
    for p in c["posts"]:
        rid = p["id"]
        if rid == exceto or est(rid) != "reels": continue
        r = item(e, rid); pasta = pasta_reel(rid); usados = []
        if r["etapa"] in ETAPAS_APROVADO + ("promovido",): usados += [(ap_do_card(pasta, r["etapa"]) or {}).get("programar_para"), r.get("programar_para")]
        j = ler_json_pasta(pasta, JOB_TESTE_IG)
        if j and j.get("status") != "cancelado": usados.append(j.get("data_hora"))
        a = _agend_raw(pasta) or {}
        if str(a.get("status") or "agendado") == "agendado": usados.append(a.get("quando"))
        for q in usados:
            k = chave_slot(ler_quando(q))
            if k: out.setdefault(k, rid)
    return out

def horarios_livres(n=1, exceto="", agora_=None, ocupados=None):
    """Os próximos n horários livres da grade: no futuro, com pelo menos FOLGA_MIN de folga e sem outro Reel."""
    ag = agora_ or agora_local(); oc = horarios_ocupados(exceto) if ocupados is None else ocupados; out = []
    for d in range(0, 120):
        dia = ag.date() + datetime.timedelta(days=d)
        for h in GRADE_HORAS:
            t = datetime.datetime(dia.year, dia.month, dia.day, h, tzinfo=FUSO)
            if t - ag >= datetime.timedelta(minutes=FOLGA_MIN) and chave_slot(t) not in oc:
                out.append(t.isoformat(timespec="seconds"))
                if len(out) >= n: return out
    return out

def validar_horario(q, exceto=""):
    """(iso, "") quando o horário serve; ("", motivo) quando não."""
    t = ler_quando(q); grade = ", ".join("%02dh" % h for h in GRADE_HORAS)
    if not t or len(str(q)) < 16: return "", "Horário inválido."
    if t.hour not in GRADE_HORAS or t.minute or t.second: return "", "Horário inválido: a grade é " + grade + "."
    if t <= agora_local(): return "", "Esse horário já passou."
    if t - agora_local() < datetime.timedelta(minutes=FOLGA_MIN): return "", "Faltam menos de %d min para esse horário." % FOLGA_MIN
    dono = horarios_ocupados(exceto).get(chave_slot(t))
    if dono: return "", "Esse horário já está com %s." % dono
    return t.isoformat(timespec="seconds"), ""

def gravar_evento(tipo, rid, programar_para=None, comentario="", pasta=None):
    """Acrescenta uma linha em pipeline/eventos.jsonl. Falha aqui nunca derruba a ação: só vai para o log."""
    try:
        os.makedirs(os.path.dirname(EVENTOS), exist_ok=True)
        linha = {"em": agora_local().isoformat(timespec="seconds"), "tipo": tipo, "id": rid, "programar_para": programar_para,
                 "comentario": comentario, "pasta": rel(pasta or pasta_reel(rid))}
        with TRAVA, open(EVENTOS, "a", encoding="utf-8") as f: f.write(json.dumps(linha, ensure_ascii=False) + "\n")
    except Exception as x: log(f"{rid}: não consegui gravar o evento {tipo} em eventos.jsonl: {x}")

def horario_do_card(pasta, r):
    """{"quando", "confirmado"} do card aprovado (kanban e single), ou None. Ordem: confirmação do mLabs, job-teste-ig.json, programar_para.
    agendamento.json só confirma se for do mesmo horário ou gravado depois do pedido atual: um agendamento antigo não conta."""
    teste = r.get("etapa") == "teste_ig"
    j = (ler_json_pasta(pasta, JOB_TESTE_IG) if teste else None) or {}
    if j.get("status") == "cancelado": j = {}
    alvo = j.get("data_hora") or (ap_do_card(pasta, r.get("etapa")) or {}).get("programar_para") or r.get("programar_para")
    a = _agend_raw(pasta) or {}; t = ler_quando(a.get("quando"))
    if t and str(a.get("status") or "agendado") in ("agendado", "publicado"):
        feito, pedido = ler_quando(a.get("agendado_em")), ler_quando(j.get("pedido_em"))
        if chave_slot(t) == chave_slot(ler_quando(alvo)) or (feito and pedido and feito >= pedido): return {"quando": a["quando"], "confirmado": True}
    if j.get("status") in ("agendado", "pronto") and alvo: return {"quando": alvo, "confirmado": True}
    lido = (ler_json_pasta(pasta, TESTE_IG) if teste else None) or {}
    q = lido.get("publicado_em") or (alvo if lido.get("post_id") else None)
    if ler_quando(q): return {"quando": q, "confirmado": True}
    return {"quando": alvo, "confirmado": False} if ler_quando(alvo) else None

def garantir_horario(rid, r):
    """Card em Reel de Teste nunca fica sem data: atribui o próximo horário livre. True quando mudou producao.js (chamar gravar)."""
    pasta = pasta_reel(rid)
    if r.get("etapa") != "teste_ig" or horario_do_card(pasta, r): return False
    q = (horarios_livres(1, rid) or [None])[0]
    if not q: return False
    j = ler_json_pasta(pasta, JOB_TESTE_IG); ap = ler_json_pasta(pasta, APROVACAO_FINAL); estado = False
    try:
        if ap: escrever_json(os.path.join(pasta, APROVACAO_FINAL), {**ap, "programar_para": q})
        if j and j.get("status") != "cancelado": j.update(data_hora=q, atualizado_em=agora()); escrever_json(os.path.join(pasta, JOB_TESTE_IG), j)
        elif not ap: r["programar_para"] = q; estado = True     # sem aprovação nem pedido: guarda no estado (não inventa aprovação)
    except OSError as x: log(f"{rid}: não consegui gravar o horário: {x}", uma_vez=True); return False
    log(f"{rid}: estava em Reel de Teste sem data; horário {q} atribuído.")
    return estado

def programacao(rid, pasta, r):
    """Linha da single: o que já está pronto e quando sai. None fora de Conteúdo Site -> Reel de Teste."""
    etapa = r.get("etapa")
    if etapa not in ETAPAS_APROVADO: return None
    url = ler_site(pasta); pagina = etapa == "teste_ig" or bool(url and url_responde(url))
    ap = ap_do_card(pasta, etapa)
    if etapa == "aprovacao" and not ap:
        return {"proximo": (horarios_livres(1, rid) or [None])[0], "aprovado": False, "pagina": pagina, "dm": automacao_estado(pasta) == "ativo", "programado": False}
    h = horario_do_card(pasta, r) or {}; quando = h.get("quando"); prog = bool(h.get("confirmado"))
    t = ler_quando(quando); perdeu = bool(t and not prog and t - agora_local() <= datetime.timedelta(minutes=FOLGA_MIN))
    j = ler_json_pasta(pasta, JOB_TESTE_IG) if etapa == "teste_ig" else None
    pode = bool(ap) and not prog and (perdeu or (j or {}).get("status") != "fazendo")
    return {"quando": quando, "aprovado": bool(ap), "pagina": pagina, "dm": automacao_estado(pasta) == "ativo", "programado": prog, "perdeu": perdeu,
            "pode_trocar": pode, "livres": horarios_livres(12, rid) if pode else [],
            "erro": "O mLabs não conseguiu programar: " + str(j.get("mensagem") or "sem mensagem") if j and j.get("status") == "erro" else ""}

def criar_job_teste_ig(rid, pasta, post, r, chk):
    """Depois do "sim" do autor (arrastar de Aprovação para Teste Instagram): pedido de postagem de TESTE só no Instagram Reels.
    Não vai para TikTok nem Shorts. O painel não chama o mLabs; a sessão de agendamento lê este arquivo."""
    em = agora(); leg = legenda_do_card(post, pasta); site = site_do_post(pasta) or {}
    ap = aprovacao_valida(pasta)
    if not ap: raise OSError("sem aprovação do autor para este vídeo")
    ap = {**ap, "para": "teste_instagram"}            # "em" (quando o autor aprovou) não muda
    quando = ap.get("programar_para") or r.get("programar_para")
    if quando and not validar_horario(quando, rid)[0]:      # o horário reservado passou ou foi ocupado: próximo livre
        quando = ap["programar_para"] = (horarios_livres(1, rid) or [None])[0]
    if not quando:                                  # sem horário escolhido: vale o do planejamento se ainda servir, senão o próximo livre
        quando = validar_horario(data_hora_prevista(post), rid)[0]
        if not quando: quando = ap["programar_para"] = (horarios_livres(1, rid) or [None])[0]
    escrever_json(os.path.join(pasta, APROVACAO_FINAL), ap)
    job = {"reel": rid, "etapa": "teste_ig", "status": "pendente", "mensagem": "", "pedido_em": em, "atualizado_em": em,
           "aprovado_por": "autor (painel)", "canais": ["instagram_reels"], "data_hora": quando,
           "entrada": {"video": {"instagram_reels": VIDEO_POSTAR}, "capa": "capa.png", "legenda": leg, "palavra": post.get("palavra", ""),
                       "site_url": site.get("url", ""), "automacao_estado": automacao_estado(pasta), "roteiro": "roteiro.md",
                       "roteiro_completo": post.get("roteiro", ""), "instagram": {"reel_de_teste": "preferir trialReels (mLabs); se recusar, post normal no Instagram", "rotulo_ia": True},
                       "leitura_depois": "2 a 4 h depois: skip rate, tempo médio assistido e save -> teste-ig.json",
                       "checklist": [{"id": i["id"], "ok": i["ok"], "motivo": i["motivo"]} for i in chk["itens"]]},
           "saida": TESTE_IG, "contrato": "Reels/pipeline/TESTE-INSTAGRAM.md"}
    escrever_json(os.path.join(pasta, JOB_TESTE_IG), job)
    gravar_evento("pronto_para_agendar", rid, job["data_hora"], "", pasta)
    return job

def criar_job_agendamento(rid, pasta, post, r, chk):
    """Depois de o autor PROMOVER o vencedor do Reel de Teste: pedido para a sessão do mLabs postar no Instagram (feed), TikTok e YouTube Shorts."""
    em = agora(); leg = legenda_do_card(post, pasta); site = site_do_post(pasta) or {}
    _ap = ler_json_pasta(pasta, APROVACAO_FINAL) or {}
    escrever_json(os.path.join(pasta, APROVACAO_FINAL), {**_ap, "aprovado_por": "autor (painel)", "em": _ap.get("em") or em})
    job = {"reel": rid, "etapa": "agendamento", "status": "pendente", "mensagem": "", "pedido_em": em, "atualizado_em": em,
           "aprovado_por": "autor (painel)", "canais": [k for k, _ in CANAIS_PREVISTOS], "data_hora": data_hora_prevista(post),
           "entrada": {"video": {"instagram_reels": VIDEO_POSTAR, "tiktok_business": VIDEO_POSTAR, "youtube_shorts": VIDEO_POSTAR}, "capa": "capa.png", "legenda": leg, "palavra": post.get("palavra", ""),
                       "site_url": site.get("url", ""), "automacao_estado": automacao_estado(pasta), "roteiro": "roteiro.md",
                       "roteiro_completo": post.get("roteiro", ""), "instagram": {"reel_de_teste": False, "modo": "feed normal (o teste já rodou)", "rotulo_ia": True},
                       "checklist": [{"id": i["id"], "ok": i["ok"], "motivo": i["motivo"]} for i in chk["itens"]]},
           "saida": AGENDAMENTO, "contrato": "Reels/pipeline/AGENDAMENTO-AUTOMATICO.md"}
    escrever_json(os.path.join(pasta, JOB_AGENDAMENTO), job)
    return job

def avancar_reel(d, rid, r, p=None):
    """Reels andam sozinhos só onde não precisa do autor (12 colunas, 20/12/2026):
      5 Capa                -> 6 Conteúdo Site : job de capa pronto (PROXIMA)
      6 Conteúdo Site       -> 7 Automação     : site.json com "url" que responde
      7 Automação           -> 8 Aprovação     : automação ATIVA (publicada e testada) e arquivos completos; não grava job-teste-ig.json.
                                                 Se já houver aprovação do autor mais recente que o final.mp4, vai direto para 9 Reel de Teste.
      8 Aprovação           -> 9 Reel de Teste : SÓ o autor (Aprovar ou arrastar); grava aprovacao-final.json + job-teste-ig.json (só Instagram)
      9 Reel de Teste       -> 10 Reprovados   : veredicto "morto" (skip > 75) em teste-ig.json; com variacoes/ só se TODAS morrerem; o autor também pode arrastar
      9 Reel de Teste       -> 11 Promovidos   : SÓ o autor, no botão Promover (POST /promover): grava promocao.json + job-agendamento.json (IG feed, TikTok, Shorts)
      11 Promovidos         -> 12 Publicados   : publicado.json (rotina diária)
      Carrossel (sem mudança): Agendamento -> Publicado por publicado.json."""
    ce = r["etapa"]
    if ce not in ("conteudo", "automacao", "teste_ig", "promovido", "agendado"): return False
    if eh_carrossel(rid) and ce != "agendado": return False      # carrossel: único avanço automático é agendado -> publicado (publicado.json)
    if not eh_carrossel(rid) and ce == "agendado": return False  # Reels não têm mais Agendamento
    if time.time() - r.get("entrou_em_ts", 0) < ESPERA_DESFAZER: return True      # janela do "Desfazer"
    pasta = pasta_reel(rid); pub = None; extra = None
    if ce == "conteudo":
        if devolvido_preso(r, "conteudo", pasta, SAIDA["conteudo"]): return False   # voltado/devolvido pelo autor para cá
        url = ler_site(pasta)
        if not url: return False
        resp = url_responde(url)
        if resp is None: return True                              # checagem em curso: não grava job novo (guardaria o site.json)
        if not resp: return False
        prox, motivo = "automacao", f"conteúdo pronto ({url} respondeu)"
    elif ce == "automacao":
        if not p or "teste_ig" not in cols(rid): return False
        if devolvido_preso(r, "automacao", pasta, AUTOMACAO_SAIDA): return False   # voltado/devolvido pelo autor para cá
        if automacao_estado(pasta) != "ativo": return False       # precisa estar publicada (ativa) e testada
        if [a for a in arquivos_aprovacao(rid, pasta, p, r) if not a["ok"]]: return False   # fica em Automação; o painel mostra o que falta
        if aprovacao_valida(pasta): prox, motivo, extra = "teste_ig", "automação ativa e vídeo já aprovado pelo autor", "teste"
        else: prox, motivo = "aprovacao", "automação ativa; falta só a aprovação do autor"
    elif ce == "teste_ig":
        if "reprovado" not in cols(rid): return False
        vs = ler_variacoes(pasta)                                  # com variações, o card só reprova quando TODAS (original + G1..G5) morreram
        if vs:
            if not variacoes_resumo(vs)["todas_mortas"]: return False
            prox, motivo, extra = "reprovado", "todas as variações de gancho morreram no teste", "reprovado"
        else:
            if veredicto_teste(ler_json_pasta(pasta, TESTE_IG)) != "morto": return False
            prox, motivo, extra = "reprovado", "gancho morto no teste (skip rate acima de 75%)", "reprovado"
    else:
        pub = ler_publicado(pasta)
        if not pub or pub.get("erro") or not (pub["posts"] or pub["publicado_em"]): return False
        prox, motivo = "publicado", "publicado.json registrado"
    if tem_fazendo(pasta):
        log(f"{rid}: {motivo}, mas há job em andamento na pasta. Avança quando terminar.", uma_vez=True); return True
    antes = dict(r)
    r["entrou_em_ts"] = time.time() - ESPERA_DESFAZER          # o job da próxima etapa (se houver) já sai
    if extra == "reprovado": r["reprovado"] = {"motivo": "veredicto morto no teste", "em": agora()}
    if prox == "publicado":
        r["publicado_em"] = (pub["publicado_em"].replace("T", " ")[:16] or agora()[:16]); r["antes_de_publicar"] = ce
    ok, erro = trocar_etapa(d, rid, r, prox)
    if not ok: r.clear(); r.update(antes); return True
    if extra == "teste":                                        # a pasta já está em Reel de Teste: grava o pedido lá (a sessão do mLabs posta; o painel não)
        pst = pasta_reel(rid)
        try: criar_job_teste_ig(rid, pst, p, r, checklist_aprovacao(rid, pst, p, r, fase="teste"))
        except OSError as x: log(f"{rid}: card em Reel de Teste, mas não consegui gravar job-teste-ig.json: {x}")
    log(f"{rid}: {motivo}. Card de {cols(rid)[ce]} para {cols(rid)[prox]} (automático).")
    return True

# ---------------------------------------------------------------- LinkedIn: avanço automático por arquivo + aprovação
def tem_texto(pasta):
    try: return os.path.getsize(os.path.join(pasta, "texto.md")) > 0 and bool(open(os.path.join(pasta, "texto.md"), encoding="utf-8", errors="replace").read().strip())
    except OSError: return False

def _ts_iso(q):
    try: return datetime.datetime.fromisoformat(str(q).replace("Z", "+00:00")).timestamp()
    except (ValueError, TypeError): return None

def _aprovado_apos(pasta, etapa, arquivo):
    """aprovacao.json 'aprovado' desta etapa, dada depois da última mudança de `arquivo` (quando >= mtime)."""
    ap = ler_aprovacao(pasta)
    if not ap or ap.get("status") != "aprovado" or ap.get("etapa") != etapa: return False
    t = _ts_iso(ap.get("quando")); 
    try: m = os.path.getmtime(os.path.join(pasta, arquivo))
    except OSError: return False
    return t is not None and t >= int(m)

def _arte_valida(pasta):
    """arte.json: {"sem_arte": true} ou {"arquivos": [nomes soltos na pasta, todos existentes]}. Devolve (ok, motivo)."""
    p = os.path.join(pasta, "arte.json")
    if not os.path.isfile(p): return False, "Falta: arte.json"
    try: a = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return False, "Falta: arte.json válido (JSON ilegível)"
    if not isinstance(a, dict): return False, "Falta: arte.json válido (não é um objeto)"
    if a.get("sem_arte") is True: return True, ""
    arqs = a.get("arquivos")
    if not isinstance(arqs, list) or not arqs: return False, 'Falta: arte.json válido ({"sem_arte": true} ou "arquivos")'
    for n in arqs:
        if not isinstance(n, str) or not n or n != os.path.basename(n) or n.startswith(".") or not os.path.isfile(os.path.join(pasta, n)):
            return False, f"Falta: arte.json válido (arquivo não encontrado na pasta: {str(n)[:40]})"
    return True, ""

def estado_linkedin(rid, etapa, pasta):
    """(proxima etapa ou None, o que falta, motivo do avanço) do post LinkedIn na etapa dada. Só lê a pasta."""
    if etapa == "roteiro":
        if not tem_texto(pasta): return None, "Falta: texto.md", ""
        if not _aprovado_apos(pasta, "roteiro", "texto.md"):
            ap = ler_aprovacao(pasta)
            return None, ("Falta: nova aprovação do autor (o texto mudou depois da aprovação)" if ap and ap.get("etapa") == "roteiro" and ap.get("status") == "aprovado"
                          else "Falta: aprovação do autor no texto"), ""
        return "imagens", "", "texto.md aprovado pelo autor"
    if etapa == "imagens":
        ok, falta = _arte_valida(pasta)
        if not ok: return None, falta, ""
        if not _aprovado_apos(pasta, "imagens", "arte.json"): return None, "Falta: aprovação do autor na arte", ""
        return "finalizacao", "", "arte.json aprovada pelo autor"
    if etapa == "finalizacao":
        try: rv = json.load(open(os.path.join(pasta, "revisao.json"), encoding="utf-8"))
        except (OSError, ValueError): return None, "Falta: revisao.json ok", ""
        if not (isinstance(rv, dict) and rv.get("ok") is True): return None, "Falta: revisao.json ok", ""
        return "agendado", "", "revisao.json ok"
    if etapa == "agendado":
        pub = ler_publicado(pasta)
        if not pub or pub.get("erro") or not (pub["posts"] or pub["publicado_em"]): return None, "Aguardando publicado.json", ""
        return "publicado", "", "publicado.json registrado"
    return None, "", ""

def avancar_linkedin(d, rid, r):
    """Um gatilho por coluna, sempre na pasta do post: Texto -> Arte -> Revisão final -> Agendamento -> Publicado. Respeita a janela do Desfazer."""
    ce = r["etapa"]
    if ce not in ("roteiro", "imagens", "finalizacao", "agendado"): return False
    if time.time() - r.get("entrou_em_ts", 0) < ESPERA_DESFAZER: return False
    pasta = pasta_reel(rid)
    if not os.path.isdir(pasta): return False
    prox, _falta, motivo = estado_linkedin(rid, ce, pasta)
    if not prox: return False
    antes = dict(r); r["entrou_em_ts"] = time.time()
    if ce == "roteiro": r["aprovado_em"] = agora()[:16]
    if prox == "agendado": r["agendado_em"] = agora()[:16]
    if prox == "publicado":
        pub = ler_publicado(pasta) or {}
        r["publicado_em"] = ((pub.get("publicado_em") or "").replace("T", " ")[:16] or agora()[:16]); r["antes_de_publicar"] = ce
    ok, erro = trocar_etapa(d, rid, r, prox)
    if not ok: r.clear(); r.update(antes); return True
    log(f"{rid}: {motivo}. Card de {cols(rid)[ce]} para {cols(rid)[prox]} (automático).")
    return True

def laco_fila():
    while True:
        try: conferir_fila()
        except Exception as x: log(f"Erro na conferência da fila: {x!r}", uma_vez=True)
        time.sleep(INTERVALO)

def estado_job(r):
    """Resumo para o painel: status do job da etapa atual (só nas etapas automáticas)."""
    e = r["etapa"]; je = jstage(r["id"], e)
    if je not in AUTO or eh_linkedin(r["id"]): return None
    job = ler_job(r["id"], je)
    if job is None or job.get("_entrada_ts", -1) != r.get("entrou_em_ts", 0):
        return {"etapa": e, "status": "aguardando", "mensagem": ""}
    return {"etapa": e, "status": job.get("status", "pendente"), "mensagem": job.get("mensagem", ""),
            "saida": job.get("saida", ""), "atualizado_em": job.get("atualizado_em", "")}

def api():
    c = ler_conteudo(); e = ler_estado(); gate = gate_pauta(c)
    d = {"app": "Content Machine", "conta": c.get("conta", HANDLE), "pauta": c.get("pauta", ""),
         "colunas": e["colunas"], "voz": e.get("voz") or dict(VOZ_PADRAO), "reels": juntar(c, e)}
    for r in d["reels"]:
        r.setdefault("formato", "Reel"); r["esteira"] = est(r["id"])
        p = caminho(r.get("roteiro", ""))
        r["roteiro_existe"] = bool(p and os.path.isfile(p))
        dia = (r.get("data") or r.get("data_pauta") or "")[8:10]
        if r.get("formato") in ("Carrossel", "LinkedIn"): r["vera"] = ""      # o PASS do Reel não vale para carrossel nem LinkedIn
        elif dia in gate: r["vera"] = selo_vera(gate[dia])
        elif r["roteiro_existe"]:
            v = re.findall(r"\*\*Veredicto:\*\*\s*(PASS|CONCERNS|FAIL)", open(p, encoding="utf-8").read())
            r["vera"] = selo_vera(v[-1]) if v else ""
        else: r["vera"] = ""
        r["aprovacao"] = ler_aprovacao(pasta_reel(r["id"]))              # selo de aprovação da prévia (status/comentario/quando) ou null
        if r.get("formato") == "LinkedIn":
            r["linkedin_espera"] = estado_linkedin(r["id"], r["etapa"], pasta_reel(r["id"]))[1] if r["etapa"] != "publicado" else ""
        _cod = r.get("codigo") if isinstance(r.get("codigo"), dict) else {}
        r["codigo_data"], r["codigo_letra"] = _cod.get("data"), _cod.get("letra")
        r["codigo"] = codigo_texto(_cod.get("data"), _cod.get("letra"))
        r["numero_txt"] = f"#{r['numero']:03d}" if isinstance(r.get("numero"), int) else ""
        r["publicacao"] = r.get("publicacao") or None; r["revisao"] = r.get("revisao") or ""
        try: md_t = open(p, encoding="utf-8").read() if r["roteiro_existe"] else ""
        except OSError: md_t = ""
        leg_rot = legenda_limpa(md_t); r["legenda_ok"] = bool(leg_rot)      # legenda obrigatória: a do roteiro ("## Legenda")
        r["hashtags"] = len(re.findall(r"(?<![\w#&/])#\w+", leg_rot)) if leg_rot else 0   # regra: exatamente 3 (aviso, não bloqueio)
        r["legenda"] = r.get("legenda") or leg_rot
        r["alt_texto"] = alt_texto(md_t, r.get("formato") in ("Carrossel", "LinkedIn")); r["material_dm"] = material_dm(r["id"])
        _v = video_para_thumb(pasta_reel(r["id"]))                          # só a URL; o jpg é gerado quando o card pedir /thumb
        try: r["thumb_card"] = r["thumb_video"] = f"/thumb?id={urllib.parse.quote(limpo(r['id']))}&v={int(os.path.getmtime(_v))}" if _v and os.path.isfile(_v) else None
        except OSError: r["thumb_card"] = r["thumb_video"] = None
        r["job"] = estado_job(r); r["pasta"] = rel(pasta_reel(r["id"])); r["midia"] = midia_do_reel(r["id"])
        r["agendamento"] = ler_agendamento(pasta_reel(r["id"])); r["site"] = site_do_post(pasta_reel(r["id"]))
        r["post_publicado"] = ler_publicado(pasta_reel(r["id"])); r["automacao"] = ler_automacao(pasta_reel(r["id"]))
        r["alerta"] = alerta_pasta(r["id"]) if r.get("tem_pasta") else ""
        if r.get("esteira") == "reels":                                       # Aprovação (12/12): o que falta, estado do agendamento e devolução
            _pa = pasta_reel(r["id"]); r["aprovacao_falta"] = []; r["aprovacao_resumo"] = None
            if r["etapa"] == "automacao":                                      # o que falta para entrar em Aprovação
                r["aprovacao_falta"] = [f"{a['nome']}: {a['motivo']}" for a in arquivos_aprovacao(r["id"], _pa, r, r) if not a["ok"]]
                if automacao_estado(_pa) != "ativo": r["aprovacao_falta"].append("Automação: o fluxo precisa estar ativo (publicado e testado)")
            if r["etapa"] == "aprovacao":
                _ck = checklist_aprovacao(r["id"], _pa, r, r); r["aprovacao_resumo"] = {"ok": _ck["ok"], "faltam": _ck["faltam"], "pendentes": sum(1 for i in _ck["itens"] if i["ok"] is None)}
            _ja = ler_json_pasta(_pa, JOB_AGENDAMENTO)
            r["job_agendamento"] = {k: _ja.get(k) for k in ("status", "mensagem", "pedido_em", "atualizado_em")} if _ja else None
            r["aprovacao_final"] = ler_json_pasta(_pa, APROVACAO_FINAL)
            _t = ler_json_pasta(_pa, TESTE_IG); _jt = ler_json_pasta(_pa, JOB_TESTE_IG)         # Teste Instagram (20/12): resultado, veredicto e pedido
            r["teste_ig"] = ({**{k: _t.get(k) for k in ("post_id", "publicado_em", "lido_em", "skip", "watch", "save")}, "veredicto": veredicto_teste(_t)} if _t
                             else ({"veredicto": "aguardando"} if r["etapa"] in ("teste_ig", "reprovado", "promovido") else None))
            if r["teste_ig"] is not None and linha_corte() is not None:
                r["teste_ig"].update(linha_corte=linha_corte(), views=_metricas_de(_t)["views"])
            r["job_teste_ig"] = {k: _jt.get(k) for k in ("status", "mensagem", "pedido_em", "atualizado_em")} if _jt else None
            r["horario"] = horario_do_card(_pa, r) if r["etapa"] in ETAPAS_APROVADO else None
            r["variacoes"] = ler_variacoes(_pa) if r["etapa"] in ("teste_ig", "reprovado", "promovido", "agendado", "publicado") else []   # variações de gancho vivem dentro do card
            r["variacoes_resumo"] = variacoes_resumo(r["variacoes"])
            if r["variacoes_resumo"] and r["teste_ig"] is not None:   # o veredicto do card olha as variações; o da original fica à parte
                r["teste_ig"]["veredicto_original"] = next((v["veredicto"] for v in r["variacoes"] if v["original"]), None); r["teste_ig"]["veredicto"] = r["variacoes_resumo"]["veredicto"]
            r["promocao"] = ler_json_pasta(_pa, PROMOCAO) if r["etapa"] in ("promovido", "agendado", "publicado") else None
        a = ultimo_audio(r["id"]); r["audio_arquivo"] = rel(a) if a else ""
        ja = ler_job(r["id"], "audio")
        r["job_audio"] = {k: ja.get(k) for k in ("status", "mensagem", "saida")} if ja else None
    d["esteiras"] = [{"id": "reels", "nome": "Reels + TikTok + Shorts", "pasta": os.path.basename(REELS), "colunas": e["colunas"], "em_espera": list(EM_ESPERA)},
                     {"id": "carrosseis", "nome": e["esteiras"]["carrosseis"].get("nome", "Carrosséis"), "pasta": os.path.basename(CARROSSEIS),
                      "colunas": e["esteiras"]["carrosseis"]["colunas"], "em_espera": []},
                     {"id": "linkedin", "nome": e["esteiras"]["linkedin"].get("nome", "LinkedIn"), "pasta": os.path.basename(LINKEDIN),
                      "colunas": e["esteiras"]["linkedin"]["colunas"], "em_espera": [], "manual": True}]
    d["em_espera"] = list(EM_ESPERA); d["slots_dia"] = c.get("slots_dia", []); d["slots_reels"] = [{"formato": "Reel", "hora": "%02d:00" % h} for h in GRADE_HORAS]; d["slots_periodo"] = c.get("slots_periodo")
    return d

# ---------------------------------------------------------------- Estratégia do LinkedIn (só leitura do .md) e aprovação dela
ESTRATEGIA_LI = os.path.join(PROJETO, "docs", "smart-memory", "agents", "linkedin", "estrategia-linkedin.md")
APROVACAO_LI = os.path.join(os.path.dirname(ESTRATEGIA_LI), "aprovacao-estrategia.json")

def _celulas(linha): return [x.strip().replace("\\|", "|") for x in re.split(r"(?<!\\)\|", linha.strip().strip("|"))]
def _tabela(md):
    """Primeira tabela markdown do texto -> lista de linhas (listas de células), sem cabeçalho nem separador."""
    ls = [l for l in md.splitlines() if l.strip().startswith("|")]
    return [_celulas(l) for l in ls[2:]] if len(ls) > 2 else []
def _sem_md(t): return re.sub(r"\*\*|`", "", t or "").strip()

def ler_estrategia_linkedin():
    """Lê estrategia-linkedin.md: texto sem frontmatter, seções, pilares (seção 3) e calendário (seção 5). None se o arquivo não existe."""
    try: txt = open(ESTRATEGIA_LI, encoding="utf-8").read()
    except OSError: return None
    md = re.sub(r"\A---\n.*?\n---\n", "", txt, count=1, flags=re.S).strip()
    secoes = []
    for m in re.finditer(r"^## (\d+)\.\s*(.+?)\n(.*?)(?=^## \d+\.|\Z)", md, flags=re.S | re.M):
        secoes.append({"n": int(m[1]), "titulo": m[2].strip(), "md": m[0].strip()})
    sec = {s_["n"]: s_["md"] for s_ in secoes}
    pilares = []
    for c in _tabela(sec.get(3, "")):
        if len(c) >= 5 and re.fullmatch(r"P\d+", c[0]):
            pilares.append({"cod": c[0], "nome": _sem_md(c[1]), "peso": _sem_md(c[2]), "descricao": _sem_md(c[4]), "origem": _sem_md(c[3]),
                            "formato_tipico": _sem_md(c[5]) if len(c) > 5 else ""})
    nomes = {p["cod"]: p["nome"] for p in pilares}; cal = []
    for c in _tabela(sec.get(5, "")):
        if len(c) < 6 or not c[0].isdigit(): continue
        c[5] = c[5].replace("`", "")
        mk = re.findall(r"\[(?:CONFIRMAR|FONTE)[^\]]*\]", c[5])
        g = re.sub(r"\s*\[(?:CONFIRMAR|FONTE)[^\]]*\]", "", c[5]).strip(); nota = ""
        if g.startswith('"') and g.count('"') >= 2:
            fim = g.rindex('"'); nota = g[fim + 1:].strip(); g = g[1:fim].strip()
        dm = re.search(r"(\d{2})/(\d{2})", c[1]); fmt = _sem_md(c[2]); pil = _sem_md(c[3])
        cal.append({"num": int(c[0]), "data": f"2026-{dm[2]}-{dm[1]}" if dm else "", "dia_txt": c[1], "formato": fmt, "pilar": pil,
                    "pilar_nome": nomes.get(pil, ""), "tema": _sem_md(c[4]), "gancho": g, "nota": nota, "confirmar": [x[1:-1] for x in mk]})
    return {"md": md, "secoes": secoes, "pilares": pilares, "calendario": cal,
            "atualizado": datetime.datetime.fromtimestamp(os.path.getmtime(ESTRATEGIA_LI)).astimezone().isoformat(timespec="seconds")}

def estrategia_linkedin_json():
    e = ler_estrategia_linkedin()
    if e is None: return None
    with TRAVA: posts = [p for p in ler_conteudo()["posts"] if p.get("formato") == "LinkedIn"]
    por_data = {p["data"]: p["id"] for p in posts}
    for l in e["calendario"]: l["id"] = por_data.get(l["data"])
    try: e["aprovacao"] = json.load(open(APROVACAO_LI, encoding="utf-8"))
    except (OSError, ValueError): e["aprovacao"] = None
    return e

# ---------------------------------------------------------------- Planejamento (GET /planejamento): abas lidas de planejamento.json + arquivos .md
PLANEJAMENTO = os.environ.get("KANBAN_PLANEJAMENTO") or os.path.join(AQUI, "planejamento.json")
MEMORIA_DIR = CONF["caminhos"].get("memoria_dir", "")          # opcional (config.json caminhos.memoria_dir); vazio = só a raiz do projeto
BLOCO_MAX = 20000

def _norm(t): return re.sub(r"\s+", " ", _sem_acento(re.sub(r"[#*`]", "", t or ""))).strip()

def _caminho_plan(arq):
    """Só dentro da raiz do projeto ou da pasta de memória; sem '..'. Devolve (caminho, erro)."""
    if not arq or ".." in arq.replace("\\", "/").split("/") or "\x00" in arq: return None, "caminho inválido"
    p = os.path.realpath(arq if os.path.isabs(arq) else os.path.join(PROJETO, arq))
    for base in [os.path.realpath(PROJETO)] + ([os.path.realpath(MEMORIA_DIR)] if MEMORIA_DIR else []):
        if p == base or p.startswith(base + os.sep): return (p, None) if os.path.isfile(p) else (None, "arquivo não encontrado: " + arq)
    return None, "caminho fora da área permitida: " + arq

def _linhas_md(arq):
    p, erro = _caminho_plan(arq)
    if erro: return None, erro
    try: txt = open(p, encoding="utf-8").read()
    except OSError as x: return None, f"não consegui ler {arq}: {x.__class__.__name__}"
    off = 0
    m = re.match(r"---\n.*?\n---\n", txt, flags=re.S)
    if m: off = txt[:m.end()].count("\n"); txt = txt[m.end():]
    return (txt.splitlines(), off), None

def _headings(ls):
    out, fence = [], False
    for i, l in enumerate(ls):
        if l.lstrip().startswith("```"): fence = not fence; continue
        m = None if fence else re.match(r"(#{1,6})\s+(.*?)\s*#*\s*$", l)
        if m: out.append((i, len(m[1]), _norm(m[2]), m[2].strip()))
    return out

_PARADAS = {"para", "como", "com", "uma", "que", "dos", "das", "por", "mais", "sem", "nao", "sao", "ser", "seu", "sua", "the", "and"}
def _palavras(t): return {w for w in re.findall(r"[a-z0-9]+", _norm(t).lower()) if len(w) > 2 and w not in _PARADAS and not w.isdigit()}
def _numero(t):
    m = re.match(r"\s*#*\s*(\d+(?:\.\d+)*)\s*(?:[.\-–—|):]|\s)", t or "")
    return m[1] if m else None

def _casar(hs, secao, chaves=None):
    """Heading que melhor casa com `secao`. Devolve (heading, tipo) ou (None, None). Ordem: exato, prefixo, número, chaves, aproximado."""
    alvo = _norm(secao)
    h = next((x for x in hs if x[2] == alvo), None)
    if h: return h, "exato"
    h = next((x for x in hs if alvo and (x[2].startswith(alvo) or (len(x[2]) >= 6 and alvo.startswith(x[2])))), None)
    if h: return h, "prefixo"
    n = _numero(secao)
    if n:
        h = next((x for x in hs if _numero(x[3]) == n), None)
        if h: return h, "numero"
    ks = {w for k in (chaves or []) for w in _palavras(k)} or None
    if ks:
        pont = [(len(ks & _palavras(x[3] + " " + x[2])), x) for x in hs]
        if pont:
            m, h = max(pont, key=lambda t: t[0])
            if m >= max(1, (len(ks) + 1) // 2): return h, "chaves"
    ps = _palavras(secao)
    if ps:
        pont = [(len(ps & _palavras(x[3])) / len(ps), x) for x in hs]
        if pont:
            m, h = max(pont, key=lambda t: t[0])
            if m >= 0.6: return h, "aproximado"
    return None, None

def _limpar_md(t):
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S).strip()
    if len(t) <= BLOCO_MAX: return t
    corte = t[:BLOCO_MAX]; i = corte.rfind("\n\n")                 # fim do parágrafo/tabela anterior
    corte = corte[:i] if i > 0 else corte
    if corte.count("```") % 2: corte = corte[:corte.rfind("```")].rstrip()      # nunca no meio de bloco de código
    return corte.rstrip() + "\n\n…(continua no arquivo)"

def _secao_md(arq, secao, ate=None, chaves=None):
    """-> dict(md, linha, erro, casamento, secao_usada, aviso). secao None = arquivo inteiro sem frontmatter."""
    r, erro = _linhas_md(arq)
    if erro: return {"md": "", "linha": None, "erro": erro, "casamento": None, "secao_usada": None, "aviso": "Conteúdo indisponível: arquivo de origem não encontrado."}
    ls, off = r
    if not secao: return {"md": _limpar_md("\n".join(ls)), "linha": off + 1, "erro": "", "casamento": "exato", "secao_usada": None, "aviso": ""}
    hs = _headings(ls); h, tipo = _casar(hs, secao, chaves)
    if not h: return {"md": "", "linha": None, "erro": f"seção não encontrada em {arq}: {secao}", "casamento": None, "secao_usada": None,
                      "aviso": "Conteúdo indisponível: a seção de origem mudou de nome."}
    fim = len(ls); depois = [x for x in hs if x[0] > h[0]]
    lim = _casar(depois, ate)[0] if ate else None
    for x in depois:
        if x[1] <= h[1] or (lim and x[0] >= lim[0]): fim = x[0]; break
    return {"md": _limpar_md("\n".join(ls[h[0] + 1:fim])), "linha": h[0] + 1 + off, "erro": "", "casamento": tipo, "secao_usada": h[3], "aviso": ""}

def _bloco(b):
    r = _secao_md(b.get("arquivo"), b.get("secao"), b.get("ate"), b.get("chaves"))
    return {"titulo": b.get("titulo", ""), "grupo": b.get("grupo", ""), "md": r["md"],
            "fonte": {"arquivo": b.get("arquivo"), "secao": b.get("secao"), "linha": r["linha"]},
            "destaque": bool(b.get("destaque")), "recolhido": bool(b.get("recolhido")), "erro": r["erro"],
            "casamento": r["casamento"], "secao_usada": r["secao_usada"], "aviso": r["aviso"]}

def _tabelas_md(md):
    """Todas as tabelas markdown do texto -> [(cabeçalho, [linhas])]."""
    out, atual = [], []
    for l in md.splitlines() + [""]:
        if l.strip().startswith("|"): atual.append(_celulas(l))
        elif atual:
            if len(atual) > 2: out.append((atual[0], atual[2:]))
            atual = []
    return out

def _status_card(rid, r):
    nome = cols(rid).get(r.get("etapa", "roteiro"), r.get("etapa", ""))
    ap = ler_aprovacao(pasta_reel(rid)); j = estado_job(r) if not eh_linkedin(rid) else None
    extra = [f"job {j['status']}" for _ in [0] if j and j.get("status") not in (None, "aguardando")] + ([("aprovado" if ap.get("status") == "aprovado" else "ajuste pedido")] if ap else [])
    return nome + (" · " + " · ".join(extra) if extra else "")

def _info_card(p, d):
    rid = p["id"]; r = {**item(d, rid), **p}; cod = r.get("codigo") if isinstance(r.get("codigo"), dict) else {}
    nome = cols(rid).get(r["etapa"], r["etapa"])
    return {"id": rid, "codigo": codigo_texto(cod.get("data"), cod.get("letra")) if cod else None, "etapa": r["etapa"], "etapa_nome": nome,
            "aprovacao": ler_aprovacao(pasta_reel(rid)), "status_card": _status_card(rid, r)}

def _ligar(linha, fmt, posts, por_id, dados):
    """Linha da pauta -> post do conteúdo: id citado (do mesmo formato) ou data dd/mm + palavra/tema."""
    texto = " ".join(str(v) for v in linha.values() if v)
    for m in re.finditer(r"\b\d{2}-(?:[CL]-)?[A-Za-z0-9]+\b", texto):
        p = por_id.get(m[0].upper()) or por_id.get(m[0])
        if p and p.get("formato", "Reel") == fmt: return p
    cand = []
    for v in linha.values():
        m = re.search(r"(\d{1,2})/(\d{1,2})(?!\d)", str(v or "")); mm = re.search(r"\d{4}[_-](\d{2})[_-](\d{2})", str(v or ""))
        if m: cand = [p for p in posts if p.get("formato", "Reel") == fmt and p["data"][5:] == f"{int(m[2]):02d}-{int(m[1]):02d}"]; break
        if mm: cand = [p for p in posts if p.get("formato", "Reel") == fmt and p["data"][5:] == f"{mm[1]}-{mm[2]}"]; break
    if len(cand) <= 1: return cand[0] if cand else None
    nt = _norm(texto)
    def pont(p):
        pal = _norm(p.get("palavra") or ""); pt = 3 if pal and re.search(r"\b" + re.escape(pal) + r"\b", nt) else 0
        return pt + len({w for w in _norm(p.get("tema") or p.get("titulo") or "").split() if len(w) > 3} & set(nt.split()))
    best = max(cand, key=pont)
    return best if pont(best) > 0 else None

def _pauta(a, posts, por_id, dados):
    pa = a.get("pauta") or {}
    if pa.get("tipo") == "cards":
        fmt = pa.get("formato", a.get("formato", "Reel")); et = {_norm(x) for x in (pa.get("etapas") or [])}
        linhas = []
        for p in posts:
            if p.get("formato", "Reel") != fmt: continue
            r = {**item(dados, p["id"]), **p}; nome = cols(p["id"]).get(r["etapa"], r["etapa"])
            if et and r["etapa"] not in et and _norm(r["etapa"]) not in et and _norm(nome) not in et: continue
            i = _info_card(p, dados); ag = ler_agendamento(pasta_reel(p["id"]))
            linhas.append({**i, "data": p.get("data"), "hora": (p.get("publicacao") or {}).get("hora") or "", "titulo": p.get("titulo") or p.get("tema") or "",
                           "gancho": p.get("gancho") or "", "agendamento": {"data": ag.get("data"), "hora": ag.get("hora")} if ag and not ag.get("erro") else None})
        linhas.sort(key=lambda x: (x["data"] or "", x["hora"]))
        return {"tipo": "cards", "fonte": None, "colunas": ["data", "hora", "codigo", "titulo", "gancho", "etapa_nome", "agendamento", "aprovacao"],
                "linhas": linhas, "nota": pa.get("nota", ""), "erro": ""}
    rs = _secao_md(pa.get("arquivo"), pa.get("secao"), None, pa.get("chaves")); md, linha, erro = rs["md"], rs["linha"], rs["erro"]
    mapa = pa.get("colunas") or {}; linhas = []; fmt = a.get("formato", "Reel")
    for cab, rows in _tabelas_md(md):
        ncab = [_norm(x) for x in cab]; idx = {}
        for k, nome in mapa.items():
            n = _norm(nome); i = next((i for i, x in enumerate(ncab) if x == n), None)
            if i is None: i = next((i for i, x in enumerate(ncab) if x.startswith(n) or n in x), None)
            if i is not None: idx[k] = i
        if not idx: continue
        for c in rows:
            lin = {k: _sem_md(c[i]) if i < len(c) else "" for k, i in idx.items()}
            p = _ligar(lin, fmt, posts, por_id, dados)
            lin.update(_info_card(p, dados) if p else {"id": None, "codigo": None, "etapa": None, "etapa_nome": None, "aprovacao": None, "status_card": None})
            linhas.append(lin)
    return {"tipo": "tabela_md", "fonte": {"arquivo": pa.get("arquivo"), "secao": pa.get("secao"), "linha": linha}, "colunas": list(mapa),
            "linhas": linhas, "nota": pa.get("nota", ""), "erro": erro, "casamento": rs["casamento"], "secao_usada": rs["secao_usada"], "aviso": rs["aviso"]}

def planejamento_json():
    try: plano = json.load(open(PLANEJAMENTO, encoding="utf-8"))
    except OSError: return None, "planejamento.json não encontrado"
    except ValueError as x: return None, f"planejamento.json inválido: {x}"
    with TRAVA:
        c = ler_conteudo(); d = ler_estado()
        posts = c["posts"]; por_id = {p["id"]: p for p in posts}
        abas = []
        for a in plano.get("abas") or []:
            abas.append({"id": a.get("id"), "nome": a.get("nome"), "formato": a.get("formato"),
                         "estrategia": [_bloco(b) for b in a.get("estrategia") or []], "diretrizes": [_bloco(b) for b in a.get("diretrizes") or []],
                         "pauta": _pauta(a, posts, por_id, d)})
    quebrados, aprox = [], []
    for a in abas:
        for b in a["estrategia"] + a["diretrizes"] + [{"titulo": "pauta", **a["pauta"]}]:
            fo = b.get("fonte") or {}
            if b.get("erro"): quebrados.append({"aba": a["id"], "titulo": b.get("titulo"), "arquivo": fo.get("arquivo"), "secao": fo.get("secao"), "erro": b["erro"]})
            elif b.get("casamento") in ("chaves", "aproximado"):
                aprox.append({"aba": a["id"], "titulo": b.get("titulo"), "arquivo": fo.get("arquivo"), "secao": fo.get("secao"), "secao_usada": b.get("secao_usada"), "casamento": b["casamento"]})
    return {"quebrados": quebrados, "aproximados": aprox, "abas": abas, "atualizado": datetime.datetime.fromtimestamp(os.path.getmtime(PLANEJAMENTO)).astimezone().isoformat(timespec="seconds")}, None

# ---------------------------------------------------------------- Planejamento v2 (GET /planejamento-v2): conteúdo curado em planejamento/<aba>.md
PLAN_DIR = os.environ.get("KANBAN_PLAN_DIR") or os.path.join(AQUI, "planejamento")
PLAN_ABAS = (("reels", "Reels", "Reel"), ("carrosseis", "Carrosséis", "Carrossel"), ("linkedin", "LinkedIn", "LinkedIn"))

def _itens(linhas):
    """Linhas '- a | b | c' -> listas de campos."""
    return [[x.strip() for x in re.split(r"\s\|\s", l.strip()[2:].strip())] for l in linhas if l.strip().startswith("- ")]

def _titulo_guia(arq):
    p, erro = _caminho_plan(arq)
    if erro: return None
    try:
        for l in open(p, encoding="utf-8", errors="replace"):
            m = re.match(r"#\s+(.+)", l)
            if m: return m[1].strip()
    except OSError: return None
    return os.path.splitext(os.path.basename(p))[0]

def _plan_secoes(corpo):
    """Corpo sem frontmatter -> {titulo normalizado do '## ': {"linhas": [...], "sub": {titulo normalizado do '### ': [linhas]}}}."""
    out, atual, sub, fence = {}, None, None, False
    for l in corpo.splitlines():
        if l.lstrip().startswith("```"): fence = not fence
        m2 = None if fence else re.match(r"##\s+(.+?)\s*$", l); m3 = None if fence else re.match(r"###\s+(.+?)\s*$", l)
        if m2 and not l.startswith("###"): atual = out.setdefault(_norm(m2[1]), {"linhas": [], "sub": {}}); sub = None
        elif m3 and atual is not None: sub = atual["sub"].setdefault(_norm(m3[1]), [])
        elif atual is not None: (sub if sub is not None else atual["linhas"]).append(l)
    return out

def _chave_sec(secs, *nomes):
    for n in nomes:
        n = _norm(n)
        for k in secs:
            if k == n or k.startswith(n): return secs[k]
    return None

def _numeros_abas():
    """Números por formato, do mesmo cálculo do /dashboard-dados (mediana de 90 dias, melhor post, seguidores, posts do mês)."""
    dd = dashboard_dados(); posts = dd.get("posts") or []; col = dd.get("coleta") or ""
    mes = col[:7] if re.match(r"\d{4}-\d{2}", col) else datetime.date.today().strftime("%Y-%m")
    out = {}
    with TRAVA:
        e = ler_estado()
    for fmt in ("Reel", "Carrossel"):
        ps = [p for p in posts if p["formato"] == fmt]; com = [p for p in ps if p["views"] is not None]
        mp = None
        if com:
            b = max(com, key=lambda p: p["views"]); cod = None
            if b.get("id_local"):
                c_ = (e["itens"].get(b["id_local"]) or {}).get("codigo")
                if isinstance(c_, dict): cod = codigo_texto(c_.get("data"), c_.get("letra"))
            mp = {"titulo": b["titulo"], "views": b["views"], "multiplo": b["multiplo"], "url": b["url"], "codigo": cod}
        out[fmt] = {"mediana_views": (dd.get("formatos") or {}).get(fmt, {}).get("mediana_views"), "melhor_post": mp,
                    "seguidores": (dd.get("conta") or {}).get("seguidores"), "posts_mes": sum(1 for p in ps if p["data"][:7] == mes), "fonte": "dashboard"}
    return out

def _pauta_v2(fmt, fonte, secao, posts, por_id, dados, aviso):
    linhas = []
    def card(p, **extra):
        i = _info_card(p, dados); ap = i["aprovacao"]
        return {"data": extra.get("data") or p.get("data"), "hora": extra.get("hora") or (p.get("publicacao") or {}).get("hora") or "", "codigo": i["codigo"], "id": i["id"],
                "tema": extra.get("tema") or p.get("titulo") or p.get("tema") or "", "formato": p.get("formato", "Reel"), "referencia": extra.get("referencia", p.get("gancho") or ""),
                "etapa": i["etapa"], "etapa_nome": i["etapa_nome"], "status_card": i["status_card"], "aprovacao": ap,
                "pendente": bool(i["etapa"] == "roteiro" or (ap and ap.get("status") == "ajuste"))}
    if (fonte or "").strip().lower() in ("cards", "card"):
        mes0 = datetime.date.today().strftime("%Y-%m-01")
        for p in sorted(posts, key=lambda p: (p["data"], (p.get("publicacao") or {}).get("hora") or "")):
            if p.get("formato", "Reel") == fmt and p["data"] >= mes0: linhas.append(card(p))
        return {"tipo": "cards", "fonte": "cards", "linhas": linhas}
    md, _l, erro = None, None, ""
    rs = _secao_md(fonte, secao)
    if rs["erro"]: aviso("pauta", f"fonte da pauta indisponível ({rs['erro']})"); return {"tipo": "tabela_md", "fonte": fonte, "linhas": []}
    for cab, rows in _tabelas_md(rs["md"]):
        nc = [_norm(x) for x in cab]
        ach = lambda *ks: next((i for i, x in enumerate(nc) if any(k in x for k in ks)), None)
        ix = {"data": ach("DATA"), "hora": ach("HORA", "HORARIO"), "tema": ach("TEMA", "TITULO", "NOME", "POST"), "formato": ach("FORMATO"), "referencia": ach("REFERENCIA", "GANCHO", "MOTIVO", "REF")}
        for c in rows:
            g = lambda k: _sem_md(c[ix[k]]) if ix[k] is not None and ix[k] < len(c) else ""
            lin = {k: g(k) for k in ix}; p = _ligar(lin, fmt, posts, por_id, dados)
            base = {"data": lin["data"], "hora": lin["hora"], "tema": lin["tema"], "formato": lin["formato"] or fmt, "referencia": lin["referencia"]}
            if p: base.update(card(p, data=p.get("data"), hora=lin["hora"] or None, tema=lin["tema"] or None, referencia=lin["referencia"]))
            else: base.update({"codigo": None, "id": None, "etapa": None, "etapa_nome": None, "status_card": None, "aprovacao": None, "pendente": False})
            base["formato"] = lin["formato"] or base["formato"]; linhas.append(base)
    return {"tipo": "tabela_md", "fonte": fonte, "linhas": linhas}

def _aba_v2(aid, nome_pad, fmt_pad, numeros, posts, por_id, dados, avisos):
    arq = os.path.join(PLAN_DIR, aid + ".md")
    aviso = lambda sec, msg: avisos.append({"aba": aid, "secao": sec, "msg": msg})
    aba = {"id": aid, "nome": nome_pad, "formato": fmt_pad, "atualizado": None, "arquivo": f"planejamento/{aid}.md",
           "visao": {"itens": [], "numeros": None}, "pilares": [], "formulas": [], "nao_fazer": [],
           "cadencia": {"itens": [], "mix": None, "datas": []}, "processo": [], "padroes": {"visual": [], "edicao": [], "guias": []},
           "pauta": {"tipo": "cards", "fonte": "cards", "linhas": [], "pendencias": ""}}
    try: txt = open(arq, encoding="utf-8").read()
    except OSError: aviso("arquivo", f"planejamento/{aid}.md não encontrado"); txt = None
    fm = {}
    if txt is not None:
        txt = re.sub(r"<!--.*?-->", "", txt, flags=re.S)
        m = re.match(r"\s*---\n(.*?)\n---\n", txt, flags=re.S)
        if m:
            for l in m[1].splitlines():
                k, _, v = l.partition(":")
                if _: fm[k.strip().lower()] = re.sub(r"\s+#.*$", "", v).strip().strip("\"'")
            txt = txt[m.end():]
        else: aviso("cabeçalho", "frontmatter ausente; usei os valores padrão")
    aba["nome"] = fm.get("nome") or nome_pad; aba["formato"] = fm.get("formato") or fmt_pad; aba["atualizado"] = fm.get("atualizado") or None
    fmt = aba["formato"]; aba["visao"]["numeros"] = numeros.get(fmt)
    if txt is None: return aba
    secs = _plan_secoes(txt)
    def pega(rot, *nomes):
        sc = _chave_sec(secs, *nomes)
        if sc is None: aviso(rot, "seção ausente")
        return sc
    sc = pega("Visão geral", "Visão geral")
    if sc:
        for l in sc["linhas"]:
            if l.strip().startswith("- "):
                r, sep, t = l.strip()[2:].partition(":")
                if sep and t.strip(): aba["visao"]["itens"].append({"rotulo": r.strip(), "texto": t.strip()})
                else: aviso("Visão geral", f"linha sem 'Rótulo: texto': {l.strip()[:60]}")
        if not aba["visao"]["itens"]: aviso("Visão geral", "sem itens")
    sc = pega("Pilares", "Pilares")
    if sc:
        for c in _itens(sc["linhas"]):
            pm = re.search(r"\d+", c[1]) if len(c) > 1 else None
            if len(c) >= 2 and pm: aba["pilares"].append({"nome": c[0], "peso": int(pm[0]), "texto": c[2] if len(c) > 2 else ""})
            else: aviso("Pilares", f"linha mal formatada: {' | '.join(c)[:60]}")
        if not aba["pilares"]: aviso("Pilares", "sem itens")
    sc = pega("Fórmulas que funcionam", "Fórmulas que funcionam", "Fórmulas")
    if sc:
        for c in _itens(sc["linhas"]):
            if len(c) >= 2: aba["formulas"].append({"formula": c[0], "prova": c[1], "texto": c[2] if len(c) > 2 else ""})
            else: aviso("Fórmulas que funcionam", f"linha mal formatada: {c[0][:60]}")
        if not aba["formulas"]: aviso("Fórmulas que funcionam", "sem itens")
    sc = pega("O que não fazer", "O que não fazer")
    if sc:
        aba["nao_fazer"] = [c[0] for c in _itens(sc["linhas"]) if c and c[0]]
        if not aba["nao_fazer"]: aviso("O que não fazer", "sem itens")
    sc = pega("Cadência", "Cadência")
    if sc:
        for l in sc["linhas"]:
            if l.strip().startswith("- "):
                r, sep, v = l.strip()[2:].partition(":")
                if sep and v.strip(): aba["cadencia"]["itens"].append({"rotulo": r.strip(), "valor": v.strip()})
        if not aba["cadencia"]["itens"]: aviso("Cadência", "sem itens")
        mix = next((k for k in sc["sub"] if k.startswith("MIX")), None)
        tb = _tabelas_md("\n".join(sc["sub"][mix])) if mix else []
        if tb: aba["cadencia"]["mix"] = {"colunas": [_sem_md(x) for x in tb[0][0]], "linhas": [[_sem_md(x) for x in r] for r in tb[0][1]]}
        else: aviso("Cadência / Mix semanal", "tabela ausente ou mal formatada")
        dk = next((k for k in sc["sub"] if k.startswith("DATAS")), None)
        for c in _itens(sc["sub"].get(dk, [])):
            if len(c) >= 2: aba["cadencia"]["datas"].append({"data": c[0], "texto": c[1]})
    sc = pega("Processo", "Processo")
    if sc:
        for c in _itens(sc["linhas"]):
            if len(c) < 2: aviso("Processo", f"linha mal formatada: {c[0][:60]}"); continue
            g = None
            if len(c) > 3 and c[3]:
                t = _titulo_guia(c[3])
                if t: g = {"arquivo": c[3], "titulo": t}
                else: aviso("Processo", f"guia de {c[0]} não encontrado: {c[3]}")
            aba["processo"].append({"etapa": c[0], "regra": c[1], "aprova": c[2] if len(c) > 2 else "", "guia": g})
        if not aba["processo"]: aviso("Processo", "sem itens")
    sc = pega("Padrões", "Padrões")
    if sc:
        for rot, ch in (("Visual e marca", "visual"), ("Edição", "edicao")):
            k = next((k for k in sc["sub"] if k.startswith(_norm(rot))), None)
            aba["padroes"][ch] = [c[0] for c in _itens(sc["sub"].get(k, [])) if c and c[0]]
            if not aba["padroes"][ch]: aviso("Padrões / " + rot, "sem itens")
        k = next((k for k in sc["sub"] if k.startswith("GUIAS")), None)
        for c in _itens(sc["sub"].get(k, [])):
            if len(c) >= 2 and _titulo_guia(c[1]): aba["padroes"]["guias"].append({"titulo": c[0], "arquivo": c[1]})
            else: aviso("Padrões / Guias", f"guia inexistente ou mal formatado: {' | '.join(c)[:70]}")
    sc = pega("Pauta", "Pauta")
    campos = {}
    if sc:
        for l in sc["linhas"]:
            if l.strip().startswith("- "):
                r, sep, v = l.strip()[2:].partition(":")
                if sep: campos[_norm(r)] = v.strip()
    aba["pauta"] = _pauta_v2(fmt, campos.get("FONTE", "cards"), campos.get("SECAO") or campos.get("SEÇÃO"), posts, por_id, dados, aviso)
    aba["pauta"]["pendencias"] = next((v for k, v in campos.items() if k.startswith("PENDENCIAS")), "")
    return aba

def planejamento_v2_json():
    avisos = []
    try: numeros = _numeros_abas()
    except Exception as x: numeros = {}; avisos.append({"aba": "*", "secao": "números", "msg": f"dashboard indisponível ({type(x).__name__})"})
    with TRAVA:
        c = ler_conteudo(); d = ler_estado(); posts = c["posts"]; por_id = {p["id"]: p for p in posts}
        abas = []
        for aid, nome, fmt in PLAN_ABAS:
            try: abas.append(_aba_v2(aid, nome, fmt, numeros, posts, por_id, d, avisos))
            except Exception as x: avisos.append({"aba": aid, "secao": "*", "msg": f"erro ao montar a aba ({type(x).__name__}: {x})"[:200]})
    ats = [os.path.getmtime(os.path.join(PLAN_DIR, a + ".md")) for a, _n, _f in PLAN_ABAS if os.path.isfile(os.path.join(PLAN_DIR, a + ".md"))]
    return {"atualizado": datetime.datetime.fromtimestamp(max(ats) if ats else time.time()).astimezone().isoformat(timespec="seconds"), "abas": abas, "avisos": avisos}

# ---------------------------------------------------------------- Prévia (/previa/<id>) e aprovação
# aprovacao.json na pasta do post = {"status": "aprovado" | "ajuste", "comentario": "...", "quando": "2026-11-28T18:00:00-03:00"}
# Só registra a decisão da prévia: não publica, não agenda e não move o card.
APROVACAO = "aprovacao.json"

def ler_aprovacao(pasta):
    try: a = json.load(open(os.path.join(pasta, APROVACAO), encoding="utf-8"))
    except (OSError, ValueError): return None
    return a if isinstance(a, dict) else None

def aprovacao_dados(rid, post, r, pasta):
    """Tudo que a single mostra para o autor aprovar (Reels): vídeo a postar, quadro 0, legendas por canal, site, automação, roteiro,
    agendamento previsto, checklist de 7 itens e o estado do pedido de agendamento."""
    chk = checklist_aprovacao(rid, pasta, post, r)
    nome10 = achar_arquivo(pasta, VIDEO_POSTAR); v10 = None
    try: v10 = {"arq": nome10, "v": int(os.path.getmtime(os.path.join(pasta, nome10)))} if nome10 else None
    except OSError: pass
    md = ""
    try: md = open(caminho(post.get("roteiro", "")), encoding="utf-8").read()
    except (OSError, TypeError): pass
    leg = legenda_do_card(post, pasta); s = site_do_post(pasta) or {}; au = ler_automacao(pasta) or {}
    pub = post.get("publicacao") or {}; ag = ler_agendamento(pasta)
    return {"checklist": chk, "video_postar": v10, "quadro0": f"/quadro0?id={urllib.parse.quote(limpo(rid))}&v={v10['v']}" if v10 else None,
            "legendas": {"Instagram": leg, "TikTok": leg, "YouTube Shorts": ("O passo a passo está aqui: " + s["url"]) if s.get("url") else ""},
            "titulo_shorts": post.get("titulo") or post.get("tema") or "",
            "site": {**s, "status": "ok" if (s.get("url") and (URL_OK.get(s["url"]) or (None,))[0] is True) else ("fora" if s.get("url") and (URL_OK.get(s["url"]) or (None,))[0] is False else "conferindo")} if s else None,
            "automacao": {"estado": automacao_estado(pasta) or (au.get("estado") or ""), "palavra": post.get("palavra", ""), "canais": au.get("canais") or [],
                          "flow_id": au.get("flow_id", ""), "dm": secao(md, r"fluxo de mensagem")},
            "narracao": narracao_md(md),
            "previsto": {"quando": data_hora_prevista(post), "data": pub.get("data") or post.get("data"), "hora": pub.get("hora") or "", "canais": [n for _, n in CANAIS_PREVISTOS]},
            "agendamento": ag, "job_agendamento": ler_json_pasta(pasta, JOB_AGENDAMENTO), "aprovacao_final": ler_json_pasta(pasta, APROVACAO_FINAL),
            "devolvido": r.get("devolvido"), "devolucao": ler_json_pasta(pasta, DEVOLUCAO),
            "etapas_devolver": [{"id": k, "nome": v} for k, v in cols(rid).items() if k not in (ARQUIVADO, "aprovacao", "agendado", "publicado") and ordem_logica(rid).index(k) < ordem_logica(rid).index("aprovacao")]}

def quadro0(rid):
    """JPEG do quadro 0 do final.mp4 (o que vira capa no feed; deve ser o clone falando, sem capa). Gerado sob demanda, em dados/thumbs/<id>-q0.jpg."""
    rid = limpo(rid)
    with TRAVA:
        if not any(p["id"] == rid for p in ler_conteudo()["posts"]): return None
        ler_estado(); pasta = pasta_reel(rid)
    n = achar_arquivo(pasta, VIDEO_POSTAR)
    if not n: return None
    video = os.path.join(pasta, n); saida = os.path.join(THUMBS_DIR, rid + "-q0.jpg")
    try:
        if os.path.getmtime(saida) >= os.path.getmtime(video): return saida
    except OSError: pass
    os.makedirs(THUMBS_DIR, exist_ok=True); tmp = saida + ".tmp.jpg"
    try:
        with _THUMB_SEM: r = subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", video, "-frames:v", "1", "-vf", "scale=540:-2", "-q:v", "3", tmp], capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError): return None
    if r.returncode == 0 and os.path.isfile(tmp) and os.path.getsize(tmp) > 0: os.replace(tmp, saida); return saida
    return None

def previa_dados(rid):
    """Tudo que a página da prévia precisa: slides (vídeo quando existe slide-NN.mp4), vídeo final + capa (Reel), legenda e aprovação."""
    with TRAVA:
        c = ler_conteudo(); post = next((x for x in c["posts"] if x["id"] == rid), None)
        if not post: return None
        e = ler_estado(); r = {**item(e, rid), **post}; pasta = pasta_reel(rid)
    def info(n):
        p = os.path.join(pasta, n)
        try: return {"arq": n, "v": int(os.path.getmtime(p))} if os.path.isfile(p) else None
        except OSError: return None
    try: nomes = os.listdir(pasta)
    except OSError: nomes = []
    slides = []
    for n in sorted(x for x in nomes if re.fullmatch(r"slide-\d+\.png", x)):
        s = {"img": info(n)}; v = info(n[:-4] + ".mp4")
        if v: s["video"] = v
        slides.append(s)
    leg = ""
    try: leg = open(os.path.join(pasta, "legenda.txt"), encoding="utf-8", errors="replace").read().strip()
    except OSError: pass
    if not leg: leg = (post.get("legenda") or legenda_do_post(post) or "").strip()
    alt = ""
    try: alt = open(os.path.join(pasta, "alt-text.txt"), encoding="utf-8", errors="replace").read(4000).strip()
    except OSError: pass
    _mr = midia_do_reel(rid)                  # autor: o vídeo final pode ser "10 - Vídeo Editado.mp4" (nome legado)
    ap = aprovacao_dados(rid, post, r, pasta) if (post.get("formato", "Reel") == "Reel" and "aprovacao" in cols(rid)) else None
    prog = None
    if ap:
        with TRAVA: ler_estado(); prog = programacao(rid, pasta, r)
    return {"id": rid, "programacao": prog, "aprovacao_painel": ap, "formato": post.get("formato", "Reel"), "palavra": post.get("palavra", ""), "titulo": post.get("titulo") or post.get("gancho") or "",
            "conta": c.get("conta", HANDLE), "data": post.get("data", ""), "etapa": r.get("etapa", "roteiro"),
            "etapa_nome": cols(rid).get(r.get("etapa", "roteiro"), ""), "slides": slides, "final": _mr.get("final"), "capa": _mr.get("capa"),
            "legenda": leg, "alt_text": alt, "aprovacao": ler_aprovacao(pasta), "agendamento": ler_agendamento(pasta),
            "site": site_do_post(pasta),
            # tela única (12/12): código curto, mídia da pasta, histórico e notas do card
            "codigo": codigo_texto((r.get("codigo") or {}).get("data"), (r.get("codigo") or {}).get("letra")) if isinstance(r.get("codigo"), dict) and r.get("codigo") else None,
            "midia": {k: v for k, v in _mr.items() if isinstance(v, dict)},
            "historico": _historico_pasta(pasta), "bloqueio": r.get("bloqueio"), "aprovado_em": r.get("aprovado_em"),
            "agendado_em": r.get("agendado_em"), "publicado_em": r.get("publicado_em"), "antes_de_publicar": r.get("antes_de_publicar"),
            "narracao": _narracao_do_post(post),
            "variacoes": ler_variacoes(pasta) if r.get("etapa") in ("teste_ig", "reprovado", "promovido", "agendado", "publicado") else [],
            "variacoes_resumo": variacoes_resumo(ler_variacoes(pasta)) if r.get("etapa") in ("teste_ig", "reprovado", "promovido", "agendado", "publicado") else None}

def _historico_pasta(pasta):
    """Versões antigas guardadas em historico/ (só nomes, tamanho e data; nada é apagado nem movido)."""
    h = os.path.join(pasta, "historico"); out = []
    try:
        for n in sorted(os.listdir(h), reverse=True)[:40]:
            p = os.path.join(h, n)
            if os.path.isfile(p) and not n.startswith("."): out.append({"arq": n, "bytes": os.path.getsize(p), "quando": time.strftime("%d/%m %H:%M", time.localtime(os.path.getmtime(p)))})
    except OSError: pass
    return out

def _narracao_do_post(post):
    try: return narracao_md(open(caminho(post.get("roteiro", "")), encoding="utf-8").read())
    except (OSError, TypeError): return ""

# ---------------------------------------------------------------- ORIGINAL × NOSSO (só leitura)
def _secao_md(md, titulo):
    """Texto da seção '## <titulo>' (até o próximo '## ' ou o fim), sem cercas ``` e sem linhas em branco nas pontas."""
    m = re.search(r"^##[ \t]+" + re.escape(titulo) + r"[ \t]*$", md, re.M | re.I)
    if not m: return ""
    resto = md[m.end():]; f = re.search(r"^##[ \t]+\S", resto, re.M)
    t = resto[:f.start()] if f else resto
    return "\n".join(l for l in t.splitlines() if not l.strip().startswith("```")).strip()

def _linhas(t): return [l.strip() for l in (t or "").splitlines() if l.strip()]

def _palavras_diff(a, b):
    """Dentro de uma linha trocada: segmentos [(texto, mudou)] para cada lado."""
    import difflib
    pa, pb = re.findall(r"\S+|\s+", a), re.findall(r"\S+|\s+", b)
    sm = difflib.SequenceMatcher(None, pa, pb, autojunk=False); sa, sb = [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        x, y = "".join(pa[i1:i2]), "".join(pb[j1:j2])
        if x: sa.append([x, op != "equal"])
        if y: sb.append([y, op != "equal"])
    return sa, sb

def comparar_linhas(orig, nosso):
    """Linha a linha: 'igual' | 'mudou' (existe nos dois, texto diferente) | 'so' (só de um lado). Cada linha traz segmentos para marcar as palavras."""
    import difflib
    A, B = _linhas(orig), _linhas(nosso); sm = difflib.SequenceMatcher(None, A, B, autojunk=False); lo, ln = [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            lo += [{"t": x, "s": "igual", "seg": [[x, False]]} for x in A[i1:i2]]; ln += [{"t": x, "s": "igual", "seg": [[x, False]]} for x in B[j1:j2]]
        else:
            ca, cb = A[i1:i2], B[j1:j2]
            for k in range(max(len(ca), len(cb))):
                x = ca[k] if k < len(ca) else None; y = cb[k] if k < len(cb) else None
                if x is not None and y is not None:
                    sa, sb = _palavras_diff(x, y)
                    lo.append({"t": x, "s": "mudou", "seg": sa}); ln.append({"t": y, "s": "mudou", "seg": sb})
                elif x is not None: lo.append({"t": x, "s": "so", "seg": [[x, True]]})
                else: ln.append({"t": y, "s": "so", "seg": [[y, True]]})
    return lo, ln

def original_dados(rid):
    """Original × Nosso de um Reel: conta/link/plays do post de referência, texto original, nosso texto e as linhas que mudaram. Só lê."""
    with TRAVA:
        c = ler_conteudo(); post = next((x for x in c["posts"] if x["id"] == rid), None)
        if not post: return None
        ler_estado(); pasta = pasta_reel(rid)
    def ler(p):
        try: return open(p, encoding="utf-8", errors="replace").read()
        except (OSError, TypeError): return ""
    card = ler(os.path.join(pasta, "roteiro.md"))
    tipo = (re.search(r"^-\s*\*\*Tipo e formato:\*\*(.*)$", card, re.M) or [None, ""])[1].strip()
    # caminho do roteiro completo: o do card, o do job, ou o padrão reel-<id>.md
    cam = (re.search(r"^-\s*\*\*Roteiro completo:\*\*\s*`?([^`\n]+?)`?\s*$", card, re.M) or [None, ""])[1].strip()
    if not cam:
        for et in AUTO:
            cam = ((ler_job(rid, et, pasta) or {}).get("entrada") or {}).get("roteiro_completo") or ""
            if cam: break
    p = caminho(cam) if cam else None
    if not p or not os.path.isfile(p): p = caminho(f"docs/smart-memory/agents/instagram/estrategia/roteiros/reel-{limpo(rid)}.md")
    full = ler(p) if p and os.path.isfile(p) else ""
    original = _secao_md(full, "Roteiro original")
    nosso = _secao_md(card, "Narração limpa") or _secao_md(full, "Narração limpa") or _secao_md(full, "Roteiro para produção")
    fonte_nosso = "Narração limpa" if _secao_md(card, "Narração limpa") or _secao_md(full, "Narração limpa") else "Roteiro para produção"
    conta = codigo = ""
    m = re.search(r"(@[\w.]+)\s+([A-Za-z0-9_-]{9,12})(?![\w-])", tipo)
    if m: conta, codigo = m.group(1), m.group(2)
    summ = (re.search(r"^summary:\s*(.*)$", full, re.M) or [None, ""])[1]
    pl = re.search(r"(\d{1,3}(?:[.\s]\d{3})+|\d+)\s*plays", summ, re.I)
    plays = pl.group(1).replace(" ", "") if pl else ""
    lo, ln = comparar_linhas(original, nosso) if original else ([], [{"t": x, "s": "igual", "seg": [[x, False]]} for x in _linhas(nosso)])
    nota = bool(original) and not codigo and len(lo) <= 2      # sem post de referência: o "original" é só uma descrição (modelo/ideia), não dá para comparar linha a linha
    if nota:
        lo = [{"t": x["t"], "s": "igual", "seg": [[x["t"], False]]} for x in lo]; ln = [{"t": x["t"], "s": "igual", "seg": [[x["t"], False]]} for x in ln]
    mr = midia_do_reel(rid); vid = mr.get("final") or mr.get("broll")
    return {"id": rid, "tem_original": bool(original), "nota": nota,
            "conta": conta, "codigo": codigo, "link": f"https://www.instagram.com/reel/{codigo}/" if codigo else "", "plays": plays, "tipo": tipo,
            "original": lo, "nosso": ln, "fonte_nosso": fonte_nosso, "mudou": 0 if nota else sum(1 for x in ln if x["s"] != "igual"),
            "video": ({"arq": vid["arq"], "v": vid["v"], "rotulo": "Vídeo final" if mr.get("final") else "Vídeo do clone (HeyGen)"} if vid else None)}

# ---------------------------------------------------------------- DASHBOARD (só leitura de dados/coleta.txt)
import subprocess, sys, statistics
COLETA_ARQS = [os.path.join(AQUI, "dados", "coleta.txt"), os.path.join(RAIZ, "Reels", "_painel-kanban-v1-antigo", "dados", "coleta.txt")]
JANELA_DIAS = 90      # mediana e outliers: posts dos últimos 90 dias até a data da coleta; múltiplo = views ÷ mediana do MESMO formato nessa janela
ATUALIZAR = {"rodando": False, "erro": "", "fim": ""}
ATUALIZAR_TRAVA = threading.Lock()

def _int(x):
    try: return int(str(x).strip())
    except ValueError: return None

def _mediana(v): return int(round(statistics.median(v))) if v else 0

THUMBS_DIR = os.path.join(AQUI, "dados", "thumbs")
MINIATURAS_DIR = os.path.join(AQUI, "dados", "miniaturas")

FFMPEG = (os.environ.get("FFMPEG_PATH") or __import__("shutil").which("ffmpeg")
          or next((p for p in ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg") if os.path.exists(p)), "ffmpeg"))
_THUMB_TRAVAS, _THUMB_TRAVAS_L, _THUMB_SEM = {}, threading.Lock(), threading.Semaphore(2)    # uma trava por id; no máx. 2 ffmpeg ao mesmo tempo

def video_para_thumb(pasta, nomes=None):
    """Fonte da miniatura, em ordem: capa.png, capa legada, slide-01.png, final.mp4, final legado, heygen.mp4. Caminho ou None. Só lê."""
    if nomes is None:
        try: nomes = os.listdir(pasta)
        except OSError: return None
    nfc = lambda n: unicodedata.normalize("NFC", n)
    for fixo in ("capa.png",):
        if fixo in nomes: return os.path.join(pasta, fixo)
    for pad in LEGADO_MIDIA["capa"]:
        for n in nomes:
            if re.fullmatch(pad, nfc(n), re.I): return os.path.join(pasta, n)
    if "slide-01.png" in nomes: return os.path.join(pasta, "slide-01.png")
    if "final.mp4" in nomes: return os.path.join(pasta, "final.mp4")
    for pad in LEGADO_MIDIA["final"]:
        for n in nomes:
            if re.fullmatch(pad, nfc(n), re.I): return os.path.join(pasta, n)
    return os.path.join(pasta, "heygen.mp4") if "heygen.mp4" in nomes else None

def extrair_quadro(video, saida):
    """Imagem inteira, ou 1 quadro do vídeo (~1 s; se for menor, o 1º), em JPEG de 360 px, q4. Atômico (.tmp + rename). True se gravou."""
    tmp = saida + ".tmp.jpg"
    imagem = video.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
    for ss in (("0",) if imagem else ("1", "0")):
        try: os.remove(tmp)
        except OSError: pass
        try:
            r = subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-ss", ss, "-i", video, "-frames:v", "1", "-vf", "scale=360:-2",
                                "-q:v", "4", tmp], capture_output=True, timeout=20)
        except (OSError, subprocess.SubprocessError): r = None
        if r is not None and r.returncode == 0 and os.path.isfile(tmp) and os.path.getsize(tmp) > 0:
            os.replace(tmp, saida); return True
    try: os.remove(tmp)
    except OSError: pass
    return False

def thumb_do_video(rid):
    """Caminho do jpg em dados/thumbs/<id>.jpg, gerado sob demanda (se faltar ou for mais velho que o vídeo). None se não dá."""
    rid = limpo(rid)
    with TRAVA:
        if not any(p["id"] == rid for p in ler_conteudo()["posts"]): return None
        ler_estado(); pasta = pasta_reel(rid)
    video = video_para_thumb(pasta)
    if not video or not os.path.isfile(video): return None
    saida = os.path.join(THUMBS_DIR, rid + ".jpg")
    def em_dia():
        try: return os.path.getmtime(saida) >= os.path.getmtime(video)
        except OSError: return False
    if em_dia(): return saida
    with _THUMB_TRAVAS_L: trava = _THUMB_TRAVAS.setdefault(rid, threading.Lock())
    with trava:                                          # o mesmo id não é gerado duas vezes em paralelo
        if em_dia(): return saida
        os.makedirs(THUMBS_DIR, exist_ok=True)
        with _THUMB_SEM: ok = extrair_quadro(video, saida)
    if not ok: log(f"thumb: não consegui extrair um quadro de {os.path.basename(video)} ({rid}).", uma_vez=True)
    return saida if ok else None

def _sem_acento(t): return unicodedata.normalize("NFD", t or "").encode("ascii", "ignore").decode().upper().strip()

def _enriquecer_posts(posts):
    """Acrescenta id_local (post do planejamento), thumb, dow e hora_n a cada post do Instagram. Lê conteudo/estado uma vez."""
    with TRAVA:
        c = ler_conteudo(); ler_estado()                 # ler_estado atualiza ONDE (coluna de cada card), usado por pasta_reel
    plan = []
    for x in c["posts"]:
        try: d = datetime.date.fromisoformat((x.get("publicacao") or {}).get("data") or x.get("data") or "")
        except ValueError: continue
        plan.append((_sem_acento(x.get("palavra")), d, x["id"]))
    cache = {}
    def thumb(rid):
        if rid in cache: return cache[rid]
        pasta = pasta_reel(rid); url = None
        try: nomes = os.listdir(pasta)
        except OSError: nomes = []
        alvo = next((n for n in ("capa.png", "slide-01.png") if n in nomes), None)
        if not alvo:
            for pad in LEGADO_MIDIA["capa"]:
                alvo = next((n for n in nomes if re.fullmatch(pad, unicodedata.normalize("NFC", n), re.I)), None)
                if alvo: break
        if alvo:
            try: url = f"/midia?id={urllib.parse.quote(rid)}&arq={urllib.parse.quote(alvo)}&v={int(os.path.getmtime(os.path.join(pasta, alvo)))}"
            except OSError: pass
        if not url:                                      # sem capa: miniatura extraída do vídeo final (dados/thumbs, gerada por gerar_thumbs.py)
            try: url = f"/thumb?id={urllib.parse.quote(limpo(rid))}&v={int(os.path.getmtime(os.path.join(THUMBS_DIR, limpo(rid) + '.jpg')))}"
            except OSError: pass
        cache[rid] = url; return url
    for p in posts:
        try: d = datetime.date.fromisoformat(p["data"])
        except ValueError: d = None
        oficial = None                                   # 1) miniatura oficial do Instagram (dados/miniaturas/<code>.jpg)
        if re.fullmatch(r"[A-Za-z0-9_-]+", p.get("code") or ""):
            try: oficial = f"/thumb?code={p['code']}&v={int(os.path.getmtime(os.path.join(MINIATURAS_DIR, p['code'] + '.jpg')))}"
            except OSError: pass
        best = None; pal = _sem_acento(p.get("palavra"))
        if d and pal:
            for pp, dd, rid in plan:
                dist = abs((dd - d).days)
                if pp == pal and dist <= 2 and (best is None or dist < best[0]): best = (dist, rid)
        p["id_local"] = best[1] if best else None
        p["thumb"] = oficial or (thumb(best[1]) if best else None)
        try: p["hora_n"] = int(p["hora"][:2])
        except (ValueError, TypeError): p["hora_n"] = None
        p["dow"] = d.weekday() if d else None

def _periodos(serie, posts, ref):
    """7d/30d e os N dias anteriores. O fim da janela é o último dia COMPLETO da série (views); null se a série não cobre o período."""
    por = {s["data"]: s for s in serie}
    dias_v = sorted(d for d, s in por.items() if s.get("views") is not None and d <= ref.isoformat())
    fim = datetime.date.fromisoformat(dias_v[-1]) if dias_v else ref
    campos = (("views", "views"), ("alcance", "alcance"), ("interacoes", "interacoes"), ("seguidores_novos", "seguidores_novos"))
    def bloco(n, ate):
        ini = ate - datetime.timedelta(days=n - 1); di, df = ini.isoformat(), ate.isoformat()
        dias = [(ini + datetime.timedelta(days=i)).isoformat() for i in range(n)]
        b = {"de": di, "ate": df}
        for nome, chave in campos:
            vs = [por.get(d, {}).get(chave) for d in dias]
            b[nome] = sum(vs) if all(v is not None for v in vs) else None
        no = [p for p in posts if di <= p["data"] <= df]
        b["posts"] = len(no); b["views_posts"] = sum(p["views"] for p in no if p["views"] is not None)
        return b
    r = {}
    for n in (7, 30):
        r[f"{n}d"] = bloco(n, fim); r[f"{n}d_ant"] = bloco(n, fim - datetime.timedelta(days=n))
    return r

def dashboard_dados():
    arq = next((a for a in COLETA_ARQS if os.path.isfile(a)), None)
    out = {"coleta": None, "fonte": os.path.relpath(arq, PROJETO) if arq else None, "conta": {}, "tot30": {}, "serie": [], "posts": [],
           "mediana_views": 0, "outliers": 0, "formatos": {}}
    brutos, serie = [], {}
    if arq:
        try: linhas = open(arq, encoding="utf-8").read().splitlines()
        except OSError: linhas = []
        for ln in linhas:
            if not ln.strip(): continue
            c = ln.split("|")
            try:
                if c[0] == "#COLETA": out["coleta"] = c[1].strip()
                elif c[0] == "#CONTA": out["conta"] = {"usuario": c[1], "seguidores": int(c[2]), "seguindo": int(c[3]), "posts": int(c[4])}
                elif c[0] == "#TOT30": out["tot30"] = {k: int(v) for k, v in (x.split("=", 1) for x in c[1:] if "=" in x)}
                elif c[0] in ("#REACH", "#SEGUIDORES"):
                    campo = "alcance" if c[0] == "#REACH" else "seguidores_novos"
                    for x in c[1:]:
                        if "=" in x:
                            dia, v = x.split("=", 1); serie.setdefault(dia, {})[campo] = _int(v)
                elif c[0] == "#DIA":     # #DIA|data|interacoes|views|visitas|engajadas|curtidas|coment|compart|salvos
                    d = serie.setdefault(c[1], {}); d["interacoes"] = _int(c[2]); d["views"] = _int(c[3]); d["compart"] = _int(c[8]); d["salvos"] = _int(c[9])
                elif not c[0].startswith("#") and len(c) >= 13: brutos.append(c)
            except (ValueError, IndexError): continue
    out["serie"] = [{"data": dia, "alcance": v.get("alcance"), "seguidores_novos": v.get("seguidores_novos"), "views": v.get("views"),
                     "interacoes": v.get("interacoes"), "salvos": v.get("salvos"), "compart": v.get("compart")} for dia, v in sorted(serie.items())]
    posts = []
    for c in brutos:
        try: ts = datetime.datetime.strptime(c[0].strip(), "%Y-%m-%dT%H:%M") - datetime.timedelta(hours=3)   # UTC -> Brasília
        except ValueError: continue
        reel = c[1].strip() == "REELS"; ms = _int(c[11])
        posts.append({"code": c[2], "data": ts.strftime("%Y-%m-%d"), "hora": ts.strftime("%H:%M"), "formato": "Reel" if reel else "Carrossel",
                      "palavra": c[3], "titulo": "|".join(c[12:]).strip(), "url": f"https://www.instagram.com/{'reel' if reel else 'p'}/{c[2]}/",
                      "views": _int(c[4]), "alcance": _int(c[5]), "curtidas": _int(c[6]), "comentarios": _int(c[7]), "salvos": _int(c[8]),
                      "compart": _int(c[9]), "interacoes": _int(c[10]), "retencao_s": round(ms / 1000, 1) if ms is not None else None, "multiplo": None})
    try: ref = datetime.datetime.strptime(out["coleta"][:10], "%Y-%m-%d").date()
    except (TypeError, ValueError): ref = datetime.date.today()
    corte = (ref - datetime.timedelta(days=JANELA_DIAS)).strftime("%Y-%m-%d")
    na_janela = lambda p: corte <= p["data"] <= ref.strftime("%Y-%m-%d") and p["views"] is not None
    med = {f: _mediana([p["views"] for p in posts if p["formato"] == f and na_janela(p)]) for f in ("Reel", "Carrossel")}
    for p in posts:
        m = med.get(p["formato"])
        p["multiplo"] = round(p["views"] / m, 1) if p["views"] is not None and m else None
    posts.sort(key=lambda p: (p["data"], p["hora"]), reverse=True)
    try: _enriquecer_posts(posts)
    except Exception as ex: log(f"dashboard: enriquecer posts falhou: {type(ex).__name__}: {ex}")
    out["posts"] = posts
    try: out["periodos"] = _periodos(out["serie"], posts, ref)
    except Exception as ex: log(f"dashboard: periodos falhou: {type(ex).__name__}: {ex}"); out["periodos"] = {}
    out["mediana_views"] = _mediana([p["views"] for p in posts if na_janela(p)])
    out["outliers"] = sum(1 for p in posts if na_janela(p) and p["multiplo"] is not None and p["multiplo"] >= 2)
    for f in ("Reel", "Carrossel", "LinkedIn"):
        jan = [p for p in posts if p["formato"] == f and na_janela(p)]
        out["formatos"][f] = {"posts": len([p for p in posts if p["formato"] == f]), "mediana_views": med.get(f, 0),
                              "total_views": sum(p["views"] for p in posts if p["formato"] == f and p["views"] is not None),
                              "outliers": sum(1 for p in jan if p["multiplo"] is not None and p["multiplo"] >= 2)}
    tem = bool(os.environ.get("COMPOSIO_API_KEY"))
    with ATUALIZAR_TRAVA: est_ = dict(ATUALIZAR)
    out["atualizar"] = {"disponivel": tem, "rodando": est_["rodando"], "erro": est_["erro"], "fim": est_["fim"],
                        "instrucao": "" if tem else _instrucao_atualizar(out["coleta"])}
    return out

def _instrucao_atualizar(coleta):
    return ("A coleta usa o Composio, que hoje está conectado só aos agentes do Claude (não há chave no servidor). "
            f"Para atualizar: peça numa sessão do Claude 'atualizar o dashboard'. Última coleta: {(coleta[8:10] + '/' + coleta[5:7] + ' às ' + coleta[11:16].replace(':', 'h')) if coleta and len(coleta) >= 16 else (coleta or 'nenhuma')}.")

def _rodar_coleta():
    try:
        r = subprocess.run([sys.executable, os.path.join(AQUI, "coletar_composio.py")], capture_output=True, text=True, timeout=600, cwd=AQUI, encoding="utf-8", errors="replace")
        erro = "" if r.returncode == 0 else ((r.stderr or r.stdout).strip().splitlines() or ["falha na coleta"])[-1][:300]
    except (OSError, subprocess.SubprocessError) as ex: erro = f"{type(ex).__name__}: {ex}"[:300]
    with ATUALIZAR_TRAVA: ATUALIZAR.update(rodando=False, erro=erro, fim=agora())
    log("dashboard: coleta Composio " + ("ok" if not erro else "falhou: " + erro))

def dashboard_atualizar():
    if not os.environ.get("COMPOSIO_API_KEY"):
        return {"ok": False, "motivo": "sem_chave", "instrucao": _instrucao_atualizar(dashboard_dados().get("coleta"))}
    with ATUALIZAR_TRAVA:
        if ATUALIZAR["rodando"]: return {"ok": True, "rodando": True}
        ATUALIZAR.update(rodando=True, erro="", fim="")
    threading.Thread(target=_rodar_coleta, daemon=True).start()
    return {"ok": True, "rodando": True}

# ---------------------------------------------------------------- HTTP
class H(http.server.BaseHTTPRequestHandler):
    def enviar(self, b, t, code=200):
        self.send_response(code); self.send_header("Content-Type", t); self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def json(self, o, code=200): self.enviar(json.dumps(o, ensure_ascii=False).encode(), "application/json; charset=utf-8", code)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query)
        if u.path.startswith("/previa/") or u.path == "/previa":      # página da prévia; o id vem no caminho e é lido pelo JS
            return self.enviar(open(os.path.join(AQUI, "previa.html"), "rb").read(), ESTATICOS["previa.html"])
        if u.path == "/fila-aprovacao": return self.json({"fila": fila_aprovacao()})
        if u.path == "/previa-dados":
            d = previa_dados(q.get("id", [""])[0])
            return self.json(d) if d else self.json({"erro": "post não encontrado"}, 404)
        if u.path == "/original-dados":
            d = original_dados(q.get("id", [""])[0])
            return self.json(d) if d else self.json({"erro": "post não encontrado"}, 404)
        if u.path == "/processo-dados":                   # aba Processo: JSON editável por qualquer sessão, relido do disco a cada chamada
            try: return self.json(json.load(open(os.path.join(AQUI, "processo-dados.json"), encoding="utf-8")))
            except (OSError, ValueError) as e: return self.json({"erro": "processo-dados.json ilegível: %s" % e}, 500)
        if u.path == "/dashboard-dados": return self.json(dashboard_dados())
        if u.path == "/api/config": return self.json(_cfg.publica(CONF, SOMENTE_LEITURA))
        if u.path.startswith("/api"): return self.json(api())
        if u.path == "/texto":
            d = ler_conteudo(); r = next((x for x in d["posts"] if x["id"] == q.get("id", [""])[0]), None)
            if not r: return self.send_error(404)
            p = caminho(r.get("roteiro", ""))
            if p and os.path.isfile(p): return self.json({"fonte": "roteiro", "texto": open(p, encoding="utf-8").read()})
            return self.json({"fonte": "pauta", "texto": trecho_pauta(d, r)})
        if u.path == "/midia": return self.midia(q)
        if u.path == "/planejamento-v2": return self.json(planejamento_v2_json())
        if u.path == "/planejamento":
            pl, erro = planejamento_json()
            return self.json(pl) if pl else self.json({"abas": [], "erro": erro}, 404)
        if u.path == "/estrategia-linkedin":
            e = estrategia_linkedin_json()
            return self.json(e) if e else self.send_error(404)
        if u.path == "/codigo":
            achado = achar_por_codigo(q.get("c", [""])[0])
            return self.json(achado) if achado else self.send_error(404)
        if u.path == "/quadro0":                         # quadro 0 do final.mp4 (Aprovação)
            p = quadro0(q.get("id", [""])[0])
            if not p or not os.path.isfile(p): return self.send_error(404)
            try: b = open(p, "rb").read()
            except OSError: return self.send_error(404)
            self.send_response(200); self.send_header("Content-Type", "image/jpeg"); self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(b); return
        if u.path == "/thumb":                           # só dados/thumbs/<id limpo>.jpg
            cod = q.get("code", [""])[0]
            if cod:                                      # miniatura oficial: só [A-Za-z0-9_-]
                if not re.fullmatch(r"[A-Za-z0-9_-]+", cod): return self.send_error(404)
                p = os.path.join(MINIATURAS_DIR, cod + ".jpg")
            else: p = thumb_do_video(q.get("id", [""])[0])        # sob demanda: gera com ffmpeg se faltar ou estiver velho
            if not p or not os.path.isfile(p): return self.send_error(404)
            try: b = open(p, "rb").read()
            except OSError: return self.send_error(404)
            self.send_response(200); self.send_header("Content-Type", "image/jpeg"); self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "public, max-age=3600"); self.end_headers(); self.wfile.write(b); return
        if u.path == "/audio":
            p = ultimo_audio(q.get("id", [""])[0])
            if not p or not p.startswith(REELS + os.sep): return self.send_error(404)
            return self.enviar(open(p, "rb").read(), "audio/mpeg")
        nome = os.path.basename(u.path) or "index.html"
        if nome not in ESTATICOS: nome = "index.html"
        if nome == "index.html":   # KANBAN_INDEX: serve outro arquivo (ex.: index-dev.html) no lugar do index.html
            alt = os.path.basename(os.environ.get("KANBAN_INDEX", ""))
            if alt and os.path.isfile(os.path.join(AQUI, alt)): return self.enviar(open(os.path.join(AQUI, alt), "rb").read(), ESTATICOS["index.html"])
        self.enviar(open(os.path.join(AQUI, nome), "rb").read(), ESTATICOS[nome])

    def midia(self, q):
        """Arquivo de mídia da pasta do Reel, pelo id (a pasta é resolvida na hora, porque ela se move).
        Só nome de arquivo solto, só extensão de mídia conhecida, nada fora da pasta. Aceita Range (o vídeo toca e avança)."""
        rid = q.get("id", [""])[0]; arq = q.get("arq", [""])[0]; ext = os.path.splitext(arq)[1].lower()
        if (not arq or arq != os.path.basename(arq) or arq.startswith(".") or "\\" in arq or "\x00" in arq
                or ".." in arq or (ext not in MIDIA and arq != "alt-text.txt")): return self.send_error(404)
        if arq == "alt-text.txt": ext = ".txt"
        with TRAVA:
            if not any(p["id"] == rid for p in ler_conteudo()["posts"]): return self.send_error(404)
            ler_estado(); pasta = pasta_reel(rid)
        var = q.get("var", [""])[0]
        if var:                                                       # arquivo de uma variação de gancho: <card>/variacoes/Gn/
            if not _id_variacao_ok(var): return self.send_error(404)
            pasta = os.path.join(pasta, VARIACOES, var)
        p = os.path.join(pasta, arq)
        if os.path.islink(p) or not os.path.isfile(p) or os.path.dirname(os.path.realpath(p)) != os.path.realpath(pasta):
            return self.send_error(404)
        try: f = open(p, "rb")
        except OSError: return self.send_error(404)
        with f:
            total = os.fstat(f.fileno()).st_size; ini, fim, code = 0, total - 1, 200
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", (self.headers.get("Range") or "").strip())
            if m and (m.group(1) or m.group(2)):
                if m.group(1): ini = int(m.group(1)); fim = min(int(m.group(2)), total - 1) if m.group(2) else total - 1
                else: ini = max(0, total - int(m.group(2)))
                if ini > fim or ini >= total:
                    self.send_response(416); self.send_header("Content-Range", f"bytes */{total}")
                    self.send_header("Content-Length", "0"); self.end_headers(); return
                code = 206
            self.send_response(code); self.send_header("Content-Type", MIDIA[ext]); self.send_header("Accept-Ranges", "bytes")
            self.send_header("Cache-Control", "no-store"); self.send_header("Content-Length", str(fim - ini + 1))
            if code == 206: self.send_header("Content-Range", f"bytes {ini}-{fim}/{total}")
            self.end_headers(); f.seek(ini); falta = fim - ini + 1
            try:
                while falta > 0:
                    b = f.read(min(262144, falta))
                    if not b: break
                    self.wfile.write(b); falta -= len(b)
            except (BrokenPipeError, ConnectionResetError): pass

    def do_POST(self):
        u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query)
        if SOMENTE_LEITURA: return self.json({"ok": False, "erro": "Painel em modo somente leitura: esta ação altera dados e foi recusada. Reinicie sem PAINEL_SOMENTE_LEITURA=1 (e com painel.somente_leitura=false em config.json) para editar."}, 403)
        if u.path == "/dashboard/atualizar": return self.json(dashboard_atualizar())
        if u.path == "/estrategia-linkedin/aprovacao":
            try:
                n = int(self.headers.get("Content-Length") or 0)
                corpo = json.loads(self.rfile.read(min(n, 65536)).decode("utf-8") or "{}") if n else {}
            except (ValueError, UnicodeDecodeError): return self.json({"ok": False, "erro": "Pedido inválido"}, 400)
            status = str(corpo.get("status", "")); com = str(corpo.get("comentario", "")).strip()[:4000]
            if status not in ("aprovado", "ajuste"): return self.json({"ok": False, "erro": "status deve ser aprovado ou ajuste"}, 400)
            if status == "ajuste" and not com: return self.json({"ok": False, "erro": "Escreva o que precisa ajustar"}, 400)
            if not os.path.isfile(ESTRATEGIA_LI): return self.json({"ok": False, "erro": "estrategia-linkedin.md não encontrada"}, 409)
            a = {"status": status, "comentario": com, "quando": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}
            escrever_json(APROVACAO_LI, a); log("estratégia LinkedIn: " + status + (f" ({com[:80]})" if com else ""))
            return self.json({"ok": True, "aprovacao": a})
        rid = q.get("id", [""])[0]
        with TRAVA:
            post_c = ler_conteudo(); post = next((x for x in post_c["posts"] if x["id"] == rid), None)   # conteúdo: só leitura
            if not post: return self.send_error(404)
            d = ler_estado(); r = item(d, rid)                                           # estado: o que é gravado
            if u.path in ("/mover", "/aprovar", "/refazer", "/publicar") and post.get("bloqueio") and (u.path != "/mover" or q.get("etapa", [""])[0] not in ("roteiro", ARQUIVADO)):
                return self.json({"ok": False, "erro": "Este post está bloqueado: " + post["bloqueio"].rstrip(".") + ("" if post["bloqueio"].rstrip().endswith("?") else ".")}, 409)
            programar = None                                  # só o /aprovar preenche; arrastar segue sem horário
            if u.path in ("/aprovar", "/horario"):
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                    corpo = json.loads(self.rfile.read(min(n, 65536)).decode("utf-8") or "{}") if n else {}
                    pedido = str(corpo.get("programar_para") or "").strip()
                except (ValueError, UnicodeDecodeError, AttributeError): return self.json({"ok": False, "erro": "Pedido inválido"}, 400)
                if est(rid) != "reels": return self.json({"ok": False, "erro": "Só Reels têm horário de teste"}, 409)
                ap = ap_do_card(pasta_reel(rid), r["etapa"])
                if u.path == "/aprovar":
                    if r["etapa"] in ETAPAS_APROVADO and r["etapa"] != "aprovacao" and (ap or {}).get("programar_para"):   # clique repetido: devolve o mesmo horário
                        return self.json({"ok": True, "ja": True, "etapa": r["etapa"], "programar_para": ap["programar_para"]})
                    if r["etapa"] != "aprovacao": return self.json({"ok": False, "erro": "Este card não está em Aprovação"}, 409)
                else:
                    if r["etapa"] not in ETAPAS_APROVADO or not ap: return self.json({"ok": False, "erro": "Só dá para trocar o horário de um Reel aprovado e ainda não postado"}, 409)
                    if not pedido: return self.json({"ok": False, "erro": "Escolha o horário"}, 400)
                if pedido: programar, erro = validar_horario(pedido, rid)
                else: programar, erro = (horarios_livres(1, rid) or [""])[0], "Não há horário livre na grade."   # escolhido e gravado sob a mesma TRAVA
                if not programar: return self.json({"ok": False, "erro": erro}, 400)
            if u.path == "/horario":
                pst = pasta_reel(rid); j = ler_json_pasta(pst, JOB_TESTE_IG) if r["etapa"] == "teste_ig" else None
                h = horario_do_card(pst, r) or {}; t = ler_quando(h.get("quando"))
                if h.get("confirmado"): return self.json({"ok": False, "erro": "O mLabs já programou este Reel."}, 409)
                if j and j.get("status") == "fazendo" and not (t and t - agora_local() <= datetime.timedelta(minutes=FOLGA_MIN)):
                    return self.json({"ok": False, "erro": "O mLabs está programando agora. Tente daqui a pouco."}, 409)
                try:
                    escrever_json(os.path.join(pst, APROVACAO_FINAL), {**ap, "programar_para": programar})
                    if j:
                        j.update(data_hora=programar, status="pendente", mensagem="", atualizado_em=agora())
                        escrever_json(os.path.join(pst, JOB_TESTE_IG), j)
                except OSError as x:
                    log(f"{rid}: não consegui trocar o horário: {x}"); return self.json({"ok": False, "erro": f"Não consegui gravar o horário: {x}"}, 500)
                log(f"{rid}: horário trocado pelo autor para {programar}.")
                gravar_evento("pronto_para_agendar" if j else "aprovado", rid, programar, "horário trocado", pst)
                return self.json({"ok": True, "programar_para": programar})
            if u.path in ("/mover", "/aprovar"):
                etapa = "teste_ig" if programar else q.get("etapa", [""])[0]; de = r["etapa"]
                if etapa not in cols(rid): return self.send_error(400)
                if etapa == de: return self.json({"ok": True, "de": de, "etapa": etapa})
                ordem = ordem_logica(rid)
                if etapa == "promovido" and de != "publicado":
                    return self.json({"ok": False, "erro": "Para promover use o botão Promover (POST /promover): ele registra a promoção do vencedor. Nada é postado."}, 409)
                via_teste = False
                if etapa == "teste_ig" and not eh_carrossel(rid) and de != "aprovacao":   # de Aprovação: é a aprovação do autor, conferida abaixo
                    if de not in ("automacao", "reprovado"):
                        return self.json({"ok": False, "erro": f"Só entra em {cols(rid)['teste_ig']} um post que passou por {cols(rid)['conteudo']}, {cols(rid)['automacao']} e {cols(rid)['aprovacao']}."}, 409)
                    if de == "automacao":
                        pst = pasta_reel(rid); falta = [f"{a['nome']}: {a['motivo']}" for a in arquivos_aprovacao(rid, pst, post, r) if not a["ok"]]
                        if not aprovacao_valida(pst): falta.append("Aprovação: o autor ainda não aprovou este vídeo (o card passa pela Aprovação)")
                        if automacao_estado(pst) != "ativo": falta.append("Automação: o fluxo precisa estar ativo (publicado e testado)")
                        if falta: return self.json({"ok": False, "erro": "Falta para o Reel de Teste: " + "; ".join(falta), "faltam": falta}, 400)
                        via_teste = True
                if etapa == "reprovado" and de == "teste_ig":
                    r["reprovado"] = {"motivo": "reprovado pelo autor no painel", "em": agora()}
                if etapa == "publicado":
                    return self.json({"ok": False, "erro": f"Use Marcar como publicado (no card de {cols(rid)[portao(rid)]} até Promovidos)."}, 409)
                if etapa == "automacao" and ordem.index(de) < ordem.index(portao(rid)):
                    return self.json({"ok": False, "erro": f"Só entra em {cols(rid)['automacao']} um post que já está em {cols(rid)[portao(rid)]}."}, 409)
                fila_antes = fila_aprovacao(post_c, d) if de == "aprovacao" else None   # a fila como estava antes de este card sair
                via_aprovacao = False; chk = None
                if etapa == "aprovacao" and not eh_carrossel(rid) and ordem.index(de) < ordem.index("capa"):
                    return self.json({"ok": False, "erro": f"Só entra em {cols(rid)['aprovacao']} um post que já passou por {cols(rid)['capa']}."}, 409)
                if de == "aprovacao" and not eh_carrossel(rid) and ordem.index(etapa) > ordem.index("aprovacao"):   # aprovação do autor: só daqui para Reel de Teste
                    if etapa != "teste_ig":
                        return self.json({"ok": False, "erro": f"Depois da {cols(rid)['aprovacao']} o card vai para {cols(rid)['teste_ig']}."}, 409)
                    via_aprovacao = True; pst = pasta_reel(rid)
                    chk = checklist_aprovacao(rid, pst, post, r, agora_url=True)
                    if not chk["ok"]:
                        return self.json({"ok": False, "erro": "Não dá para aprovar. Falta: " + "; ".join(chk["faltam"]), "faltam": chk["faltam"]}, 400)
                    if not programar: programar = (horarios_livres(1, rid) or [None])[0]   # arrastar também reserva o horário
                    if not programar: return self.json({"ok": False, "erro": "Não há horário livre na grade."}, 400)
                if de == "roteiro" and etapa != ARQUIVADO:
                    # Aprovar o roteiro (botão ou arrastar) sempre começa a esteira pelo áudio.
                    if etapa in EM_ESPERA and not eh_carrossel(rid): return self.json({"ok": False, "erro": f"Aprove o roteiro: o card desce sozinho até {cols(rid)[portao(rid)]}."}, 409)
                    if eh_linkedin(rid):
                        if not tem_texto(pasta_reel(rid)): return self.json({"ok": False, "erro": "Falta o texto.md na pasta"}, 409)
                    elif not legenda_do_post(post):
                        return self.json({"ok": False, "erro": f"Não dá para aprovar: o roteiro está sem legenda. Escreva a seção \"## Legenda\" em {post.get('roteiro') or 'o roteiro'} e tente de novo."}, 409)
                    etapa = primeira_etapa(rid); r["aprovado_em"] = agora()[:16]
                if etapa == "agendado" and ordem.index(de) < ordem.index(portao(rid)):
                    return self.json({"ok": False, "erro": f"Só entra em {cols(rid)['agendado']} um post que já está em {cols(rid)[portao(rid)]}."}, 409)
                if etapa == "roteiro": r.pop("aprovado_em", None)          # voltar (ou desfazer) tira a aprovação
                if "promovido" in ordem and ordem.index(etapa) < ordem.index("promovido") and ordem.index(de) >= ordem.index("promovido"):
                    r.pop("promocao", None)                                 # voltar de Promovido desfaz a promoção (o arquivo fica como "desfeito")
                    _pp = ler_json_pasta(pasta_reel(rid), PROMOCAO)
                    if _pp: _pp["status"] = "desfeito"; _pp["desfeito_em"] = agora(); escrever_json(os.path.join(pasta_reel(rid), PROMOCAO), _pp)
                if ordem.index(etapa) < ordem.index("publicado"): r.pop("publicado_em", None); r.pop("antes_de_publicar", None)
                if etapa == "agendado": r["agendado_em"] = agora()[:16]
                elif "agendado" in ordem and ordem.index(etapa) < ordem.index("agendado"): r.pop("agendado_em", None)
                voltando = ordem.index(etapa) < ordem.index(de)
                if not voltando and tem_fazendo(pasta_reel(rid)):          # só o "voltar" mexe em pasta com job em andamento
                    return self.json({"ok": False, "erro": "Tem um job em andamento neste Reel. Espere terminar, ou volte o card para cancelar."}, 409)
                r["entrou_em_ts"] = time.time()                             # o job só é gravado depois do "Desfazer"
                if not voltando: r.pop("devolvido", None)                   # arrastar para a frente à mão libera o avanço automático
                elif de in ("aprovacao", "automacao", "teste_ig"): r["devolvido"] = {"etapa": etapa, "nota": "", "em": agora()}   # voltar à mão: não bate de volta sozinho
                desfaz = (voltando and est(rid) == "reels" and "aprovacao" in ordem and ordem.index(de) >= ordem.index("aprovacao")
                          and ordem.index(etapa) < ordem.index("teste_ig"))
                ok, erro = trocar_etapa(d, rid, r, etapa)                   # move a pasta e grava producao.js
                if not ok: return self.json({"ok": False, "erro": erro}, 409)
                if desfaz: revogar_aprovacao(rid, r, pasta_reel(rid), f"o autor voltou o card para {cols(rid)[etapa]}"); gravar(d)
                if via_aprovacao:                                           # a pasta já está em Reel de Teste: registra a aprovação do autor e o pedido de teste
                    pst = pasta_reel(rid)
                    try:
                        escrever_json(os.path.join(pst, APROVACAO_FINAL), {"aprovado_por": "autor (painel)", "em": agora(), "para": "teste_instagram", "programar_para": programar})
                        escrever_json(os.path.join(pst, APROVACAO), {"status": "aprovado", "comentario": "", "quando": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "etapa": "aprovacao"})
                        criar_job_teste_ig(rid, pst, post, r, checklist_aprovacao(rid, pst, post, r, fase="teste"))
                    except OSError as x:
                        log(f"{rid}: não consegui gravar a aprovação/pedido de teste: {x}")
                        revogar_aprovacao(rid, r, pst, "falha ao gravar a aprovação"); trocar_etapa(d, rid, r, "aprovacao")
                        return self.json({"ok": False, "erro": f"Não consegui gravar a aprovação; o card voltou para a Aprovação: {x}"}, 500)
                    r.pop("devolvido", None); gravar(d)
                    log(f"{rid}: APROVADO pelo autor no painel. Card de {cols(rid)['aprovacao']} para {cols(rid)['teste_ig']}, previsto {programar}.")
                    gravar_evento("aprovado", rid, programar, "", pst)
                if via_teste:                                               # a pasta já está em Reel de Teste: grava o pedido lá (só Instagram)
                    pst = pasta_reel(rid)
                    try: criar_job_teste_ig(rid, pst, post, r, checklist_aprovacao(rid, pst, post, r, fase="teste")); log(f"{rid}: job-teste-ig.json gravado (pendente; só Instagram).")
                    except OSError as x: log(f"{rid}: card movido para Reel de Teste, mas não consegui gravar job-teste-ig.json: {x}")
                if voltando:                                                # desfazer ou arrastar para trás
                    for et in AUTO:                                         # jobs das etapas à frente não valem mais
                        ce = "imagens" if (et == "video" and eh_carrossel(rid)) else et
                        if ce in ordem and ordem.index(ce) > ordem.index(etapa):
                            cancelar_job(rid, et, f"Cancelado pelo painel: o card voltou para {cols(rid)[etapa]}.")
                cancelar_orfaos(d)
                if etapa == "teste_ig" and not eh_carrossel(rid) and garantir_horario(rid, r): gravar(d)
                resp = {"ok": True, "de": de, "etapa": etapa}
                if programar: resp["programar_para"] = programar
                if fila_antes is not None:                                  # saiu da Aprovação: já diz qual é o próximo da fila (a tela abre direto nele)
                    fila_dep = fila_aprovacao(post_c, d); resp["fila"] = fila_dep; resp["proximo"] = proximo_da_fila(fila_antes, fila_dep, rid)
                return self.json(resp)
            if u.path == "/promover":                      # Teste Instagram -> Promovido: SÓ registra a intenção do autor. Não posta nada, não chama mLabs.
                if "promovido" not in cols(rid) or r["etapa"] != "teste_ig": return self.json({"ok": False, "erro": "Só dá para promover um card que está em Reel de Teste"}, 409)
                pst = pasta_reel(rid); t = ler_json_pasta(pst, TESTE_IG); ver = veredicto_teste(t)
                vs = ler_variacoes(pst); escolhida = None                 # com variações, só se promove UMA variação (ou a original): variacao=G2 | original
                if vs:
                    alvo = q.get("variacao", [""])[0].strip()
                    if not alvo: return self.json({"ok": False, "erro": "Este card tem variações de gancho: escolha qual vence (variacao=original ou G1..G5).", "variacoes": [v["id"] for v in vs]}, 400)
                    escolhida = next((v for v in vs if v["id"].lower() == alvo.lower()), None)
                    if not escolhida: return self.json({"ok": False, "erro": f"Variação {alvo} não existe neste card."}, 404)
                    if not escolhida["original"] and not escolhida["arquivos"].get("video"): return self.json({"ok": False, "erro": f"A variação {escolhida['id']} ainda não tem final.mp4."}, 409)
                    ver = escolhida["veredicto"]
                if ver == "morto": return self.json({"ok": False, "erro": "O gancho morreu no teste (skip rate acima de 75%). Morto não é promovido."}, 409)
                if ver != "vencedor" and q.get("forcar", [""])[0] != "1":
                    return self.json({"ok": False, "erro": f"Veredicto do teste: {ver}. Só o vencedor é promovido; se quiser promover mesmo assim, confirme (forcar=1).", "veredicto": ver, "precisa_confirmar": True}, 409)
                em = agora(); promo = {"status": "promovido", "aprovado_por": "autor (painel)", "em": em, "canais": ["instagram_reels", "tiktok_business", "youtube_shorts"], "no_feed_ig": True, "veredicto": ver,
                                       "forcado": ver != "vencedor", **({"variacao": escolhida["id"], "variacao_gancho": escolhida["gancho"]} if escolhida else {}), "nota": "O painel não posta: grava promocao.json e job-agendamento.json; a sessão do mLabs posta no Instagram (feed), TikTok e Shorts."}
                r["promocao"] = promo; r["entrou_em_ts"] = time.time(); r.pop("devolvido", None)
                ok, erro = trocar_etapa(d, rid, r, "promovido")
                if not ok: r.pop("promocao", None); return self.json({"ok": False, "erro": erro}, 409)
                try:
                    escrever_json(os.path.join(pasta_reel(rid), PROMOCAO), promo)
                    jb = criar_job_agendamento(rid, pasta_reel(rid), post, r, checklist_aprovacao(rid, pasta_reel(rid), post, r, fase="teste"))
                    if escolhida and not escolhida["original"]:           # vence uma variação: o job aponta para os arquivos dela
                        vd = f"{VARIACOES}/{escolhida['id']}"; ent = jb["entrada"]; a = escolhida["arquivos"]
                        ent["video"] = {k: f"{vd}/final.mp4" for k in ent["video"]}
                        if a.get("capa"): ent["capa"] = f"{vd}/capa.png"
                        if a.get("legenda"):
                            try: ent["legenda"] = open(os.path.join(pasta_reel(rid), vd, "legenda.txt"), encoding="utf-8", errors="replace").read().strip() or ent["legenda"]
                            except OSError: pass
                        if a.get("roteiro"): ent["roteiro"] = f"{vd}/roteiro.md"
                        jb["variacao"] = escolhida["id"]; escrever_json(os.path.join(pasta_reel(rid), JOB_AGENDAMENTO), jb)
                        gravar_variacao(pasta_reel(rid), escolhida["id"], {"promovida": True, "status": "promovida", "promovida_em": em})
                except OSError as x: log(f"{rid}: promovido, mas não consegui gravar promocao.json / job-agendamento.json: {x}")
                log(f"{rid}: PROMOVIDO pelo autor (veredicto {ver}). Card de {cols(rid)['teste_ig']} para {cols(rid)['promovido']}{(' (variação ' + escolhida['id'] + ')') if escolhida else ''}. Nada foi postado (job-agendamento.json pendente para a sessão do mLabs).")
                return self.json({"ok": True, "de": "teste_ig", "etapa": "promovido", "promocao": promo})
            if u.path == "/variacao-metricas":             # pede leitura de métricas: só grava job-metricas.json (original: na pasta do card; Gn: em variacoes/Gn). Quem coleta é a sessão do mLabs.
                vid = q.get("variacao", [""])[0].strip(); pst = pasta_reel(rid)
                alvo = pst if vid.lower() == "original" else os.path.join(pst, VARIACOES, vid.upper())
                if vid.lower() != "original" and not (_id_variacao_ok(vid.upper()) and os.path.isdir(alvo)): return self.json({"ok": False, "erro": f"Variação {vid} não existe neste card."}, 404)
                try: escrever_json(os.path.join(alvo, "job-metricas.json"), {"tipo": "metricas", "card": rid, "variacao": vid.upper() if vid.lower() != "original" else "original", "pedido_em": agora(), "por": "autor (painel)"})
                except OSError as x: return self.json({"ok": False, "erro": f"Não consegui gravar o pedido: {x}"}, 500)
                log(f"{rid}: pedido de métricas da variação {vid}.")
                return self.json({"ok": True})
            if u.path == "/variacao":                      # aprovar / reprovar uma variação de gancho: só grava "aprovacao" em variacao.json (não posta, não move o card)
                vid = q.get("variacao", [""])[0].strip().upper(); acao = q.get("acao", [""])[0]
                if acao not in ("aprovar", "reprovar"): return self.json({"ok": False, "erro": "acao deve ser aprovar ou reprovar"}, 400)
                if not _id_variacao_ok(vid): return self.json({"ok": False, "erro": "Só G1..G5 têm aprovação; a original já foi postada."}, 400)
                pst = pasta_reel(rid)
                if not os.path.isdir(os.path.join(pst, VARIACOES, vid)): return self.json({"ok": False, "erro": f"Variação {vid} não existe neste card."}, 404)
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                    corpo = json.loads(self.rfile.read(min(n, 65536)).decode("utf-8") or "{}") if n else {}
                except (ValueError, UnicodeDecodeError): corpo = {}
                com = str((corpo or {}).get("comentario", "")).strip()[:4000]
                ap = {"status": "aprovada" if acao == "aprovar" else "reprovada", "por": "autor (painel)", "em": agora(), "comentario": com}
                atual = next((v for v in ler_variacoes(pst) if v["id"] == vid), None) or {}
                mud = {"aprovacao": ap}
                if acao == "reprovar" or not (atual.get("no_ar") or atual.get("promovida")): mud["status"] = ap["status"]   # aprovar não rebaixa quem já está no ar
                try: gravar_variacao(pst, vid, mud)
                except OSError as x: return self.json({"ok": False, "erro": f"Não consegui gravar variacao.json: {x}"}, 500)
                log(f"{rid}: variação {vid} {ap['status']} pelo autor.")
                return self.json({"ok": True, "variacao": vid, "aprovacao": ap})
            if u.path == "/devolver":                      # Aprovação -> etapa anterior, com nota (volta o card como um arraste para trás)
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                    corpo = json.loads(self.rfile.read(min(n, 65536)).decode("utf-8") or "{}") if n else {}
                except (ValueError, UnicodeDecodeError): return self.json({"ok": False, "erro": "Pedido inválido"}, 400)
                para = str(corpo.get("etapa", "")); nota = str(corpo.get("nota", "")).strip()[:4000]; ordem = ordem_logica(rid)
                if r["etapa"] != "aprovacao": return self.json({"ok": False, "erro": "Só dá para devolver um card que está em Aprovação"}, 409)
                fila_antes = fila_aprovacao(post_c, d)
                if para not in ordem or para == ARQUIVADO or ordem.index(para) >= ordem.index("aprovacao"): return self.json({"ok": False, "erro": "Escolha uma etapa anterior à Aprovação"}, 400)
                if not nota: return self.json({"ok": False, "erro": "Escreva a nota: o que precisa mudar"}, 400)
                if para == "roteiro": r.pop("aprovado_em", None)
                if ordem.index(para) < ordem.index("publicado"): r.pop("publicado_em", None); r.pop("antes_de_publicar", None)
                r.pop("agendado_em", None); r["entrou_em_ts"] = time.time(); r["devolvido"] = {"etapa": para, "nota": nota, "em": agora()}
                ok, erro = trocar_etapa(d, rid, r, para)
                if not ok: r.pop("devolvido", None); return self.json({"ok": False, "erro": erro}, 409)
                for et in AUTO:                                             # jobs das etapas à frente não valem mais
                    ce = "imagens" if (et == "video" and eh_carrossel(rid)) else et
                    if ce in ordem and ordem.index(ce) > ordem.index(para): cancelar_job(rid, et, f"Cancelado pelo painel: o card foi devolvido para {cols(rid)[para]}.")
                pst = pasta_reel(rid); em = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
                try:
                    hist = (ler_json_pasta(pst, DEVOLUCAO) or {}).get("historico") or []
                    hist.append({"de": "aprovacao", "para": para, "nota": nota, "em": em})
                    escrever_json(os.path.join(pst, DEVOLUCAO), {"de": "aprovacao", "para": para, "nota": nota, "em": em, "historico": hist})
                    escrever_json(os.path.join(pst, APROVACAO), {"status": "ajuste", "comentario": nota, "quando": em, "etapa": "aprovacao", "devolvido_para": para})
                except OSError as x: log(f"{rid}: devolvido, mas não consegui gravar devolucao.json: {x}")
                gravar_evento("ajuste", rid, None, nota, pst)
                log(f"{rid}: DEVOLVIDO pelo autor de {cols(rid)['aprovacao']} para {cols(rid)[para]}: {nota[:120]}")
                cancelar_orfaos(d)
                fila_dep = fila_aprovacao(post_c, d)
                return self.json({"ok": True, "de": "aprovacao", "etapa": para, "fila": fila_dep, "proximo": proximo_da_fila(fila_antes, fila_dep, rid)})
            if u.path == "/aprovacao":                     # prévia: só grava aprovacao.json na pasta (não publica, não agenda, não move)
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                    corpo = json.loads(self.rfile.read(min(n, 65536)).decode("utf-8") or "{}") if n else {}
                except (ValueError, UnicodeDecodeError): return self.json({"ok": False, "erro": "Pedido inválido"}, 400)
                status = str(corpo.get("status", "")); com = str(corpo.get("comentario", "")).strip()[:4000]
                if status not in ("aprovado", "ajuste"): return self.json({"ok": False, "erro": "status deve ser aprovado ou ajuste"}, 400)
                if status == "ajuste" and not com: return self.json({"ok": False, "erro": "Escreva o que precisa ajustar"}, 400)
                pasta = pasta_reel(rid)
                if not os.path.isdir(pasta): return self.json({"ok": False, "erro": "A pasta do post não existe ainda"}, 409)
                a = {"status": status, "comentario": com, "quando": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "etapa": r["etapa"]}
                escrever_json(os.path.join(pasta, APROVACAO), a)
                if status == "ajuste": gravar_evento("ajuste", rid, None, com, pasta)
                log(f"{rid}: prévia {status}" + (f" ({com[:80]})" if com else ""))
                return self.json({"ok": True, "aprovacao": a})
            if u.path == "/refazer":                       # "Tentar de novo" / "Gerar de novo": só por clique
                etapa = q.get("etapa", [r["etapa"]])[0]; je = jstage(rid, etapa)
                if je not in AUTO or eh_linkedin(rid): return self.json({"ok": False, "erro": "Essa etapa não tem job"}, 409)
                if etapa != r["etapa"]:                    # job pendente só na etapa em que o card está
                    return self.json({"ok": False, "erro": f"Para gerar de novo, volte o card para {cols(rid).get(etapa, etapa)}."}, 409)
                j = ler_job(rid, je)
                if j and j.get("status") in ("pendente", "fazendo"): return self.json({"ok": False, "erro": "Esse job já está na fila"}, 409)
                criar_job(d, post, je, r.get("entrou_em_ts", 0))
                return self.json({"ok": True})
            if u.path == "/publicar":                      # só marca a data, por clique + confirmação no painel
                ordem = ordem_logica(rid)                  # Reels: Aprovação até Promovidos; carrossel: Finalizado até Agendamento
                if r["etapa"] not in ordem or not (ordem.index(portao(rid)) <= ordem.index(r["etapa"]) < ordem.index("publicado")):
                    return self.json({"ok": False, "erro": f"Só dá para marcar como publicado um post que está em {cols(rid)[portao(rid)]} até {cols(rid).get('promovido') or cols(rid)['agendado']}"}, 409)
                r["antes_de_publicar"] = r["etapa"]; r["publicado_em"] = agora()[:16]
                ok, erro = trocar_etapa(d, rid, r, "publicado")
                return self.json({"ok": True}) if ok else self.json({"ok": False, "erro": erro}, 409)
        self.send_error(404)

    def log_message(self, *a): pass

class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True; allow_reuse_address = os.name != "nt"

if __name__ == "__main__":
    with TRAVA:                                           # ao iniciar: pastas no lugar e nenhum job pendente fora da etapa do card
        _c, _e = ler_conteudo(), ler_estado()
        if SOMENTE_LEITURA:
            log("Modo somente leitura: sem migração, reconciliação, órfãos, mover pasta nem fila; POSTs recusados (403).")
        else:
            if migrar_colunas(_e): gravar(_e)                 # colunas antigas -> padrão (Reels sem Finalizado), com mv das pastas renomeadas
            for _arv, _raiz in ESTEIRAS.items():
                for _n in COLS[_arv].values(): os.makedirs(os.path.join(_raiz, _n), exist_ok=True)
            migrar_carrosseis(_c, _e); migrar_legado(_c)
            reconciliar(_c, _e); atribuir_codigos(_c, _e); atribuir_numeros(_c, _e); gravar(_e)                   # grava sempre uma vez: producao.js passa a ter as esteiras
            cancelar_orfaos(_e)
    if SOMENTE_LEITURA or os.environ.get("KANBAN_SEM_FILA") == "1": print("Fila desligada nesta instância (somente leitura ou KANBAN_SEM_FILA=1): só painel e API.")
    else: threading.Thread(target=laco_fila, daemon=True).start()
    print(f"Content Machine em http://127.0.0.1:{PORTA}")
    S(("127.0.0.1", PORTA), H).serve_forever()
