---
kind: playbook
status: ativo
summary: Processo completo e atual de edição por código (Reels de avatar HeyGen e posts gravados): passo a passo, o que é fixo x por vídeo, regras do autor, erros a evitar e como rodar sem atrapalhar outras sessões. Complementa LEIA-ME.md (P04 v4). Atualizado 2026-11-16.
---
# Processo de edição por código — completo (estado em 2026-11-16)

Complementa `LEIA-ME.md` (padrão visual P04 v4) e `BRIEF-AGENTE.md` / `BRIEF-AGENTE-GRAVACAO.md` (briefs dos agentes). Aqui está o que não está lá ou mudou depois.

PRJ = `/Volumes/autor | Externo/Google Drive/modelo-base | Projetos/<AUTOR>/<PROJETO>` (caminhos têm espaços e `|`: sempre entre aspas e **absolutos**, pois o `finish.sh` faz `cd`).

## 1. Passo a passo real (vídeo de avatar já pronto, horizontal 16:9 1080p)

**Entrada:** (a) o vídeo horizontal (HeyGen: `9 - Vídeo HeyGen.mp4`); (b) `textos.json` = `{"s01":"frase exata falada","s02":...}` na ordem, **texto como foi falado** ("pra", "tá"), que vira a legenda. Whisper só fornece o tempo de cada palavra. (c) briefing/roteiro (`0 - Briefing.txt`, `1 - Roteiro.txt`, `1.1 - B-roll e Tela.txt`) para fatos permitidos.

1. **prep** (lento, ~3–6 min, rodar em segundo plano): `bash "$PRJ/docs/motion-reels/engine/prep.sh" "<video.mp4>" "<WORK>" > "<WORK>.prep.log" 2>&1 &`
   Faz: copia o vídeo para `src.mp4`, extrai `a.wav`, roda **whisper medium** (`--word_timestamps True --condition_on_previous_text False`, saída `a.json`) e extrai todos os quadros a 25 fps em `src/%05d.jpg`. Termina com a linha `prep ok: N quadros`.
2. **cenas por vídeo** (~15 min): copiar `template.html` + `gen.py` do reel mais parecido (`reels/P05` explicação de ferramenta, `P06` skill/número, `P07` fluxo, `P08` passo a passo, `P09` lista de 5; recorded: `reels/2026_10_26`, `2026_10_28`) e adaptar (ver seção 2).
3. **teste visual:** em `WORK`: `export TEXTOS=... DUR=$(ffprobe ... src.mp4) DS_DIR="$PRJ/docs/design-system/project"; cp template tpl4.html; python3 gen.py; cp engine/render.js .; node render.js test 0.2 1 3 8.5 ...` (tempos como argumentos separados). Montar folha de contato e **olhar**: texto cortado, título >1 linha, card vazando, emoji, cena vazia, **autor no 1º quadro**.
4. **final:** `bash "$PRJ/docs/motion-reels/engine/finish.sh" "<WORK>" "<SAIDA.mp4>" "<textos.json>" "<template.html>" "<gen.py>" 3` (tudo absoluto; 3 workers de render). Ordem interna: gen.py (alinha texto↔áudio e gera `plan.json`) → **`check_opening.py`** (bloqueia se `LAY[0]` r=1, 1ª cena em tela cheia ou foto como fundo) → `render.js events` → `sfx.py` (sons sintetizados) → render quadro a quadro (Chrome headless, 1080×1920, 25 fps) → ffmpeg: vídeo + narração + SFX, `loudnorm I=-14 TP=-1`, x264 crf 17 (alta) + `leve.mp4` (~2,3 Mbps) em `WORK`. Linha final: `pronto: <saida> | leve: <WORK>/leve.mp4`. Tempo: ~8–12 min para 40–60 s de vídeo.
5. **verificar:** ffprobe (1080×1920, duração ≈ entrada), 4–5 quadros do leve (t=0, t=1, meio, CTA), log com "regra de abertura ok".
6. **entregar:** o arquivo final fica **na pasta do reel** (nunca só no tmp): HeyGen → `10 - Vídeo Editado.mp4`; posts gravados → `7 - Vídeo Editado.mp4` (pré-edit em `5.1 - Pré-edit 16x9.mp4`). Mandar ao autor o `leve.mp4` (<30 MB; se >100 s recomprimir em 1700–1800k) com a lista do que ele deve conferir.

Atalho de 1 comando (sem etapas separadas): `engine/build.sh <video> <textos.json> <saida.mp4> [pasta]` com `TEMPLATE=` e `GEN=` apontando para os do reel.

## 2. Fixo x por vídeo

**Fixo (não mexer; mora em `engine/`):** layout 50/50 com talker recortado do horizontal (âncora do rosto fx=0.54, fy=0.40, preenchimento borrado acima da cabeça), legenda palavra a palavra, alternância de zoom 1.0↔1.13 (1.0 em tela cheia de autor), varrida inclinada entre cenas, overlay de CTA, SFX, loudness, identidade (design system). Motor: `template-reel.html`, `gen.py`, `render.js`, `sfx.py`, `finish.sh`, `prep.sh`, `lock.sh`, `check_opening.py`, `takes.py`, `mktextos.py`.

**Escrito por vídeo (no `gen.py` do reel):**
- `SC` = lista de cenas `(id, início, fim, altura 960|1920, overlay 0|1, "dk" 0|1, etapa)`; início/fim usam `s('sNN')` = tempo de início da frase NN do `textos.json`. Cena de altura 960 = gráfico na metade de cima; 1920 = tela cheia de gráfico; overlay = autor em tela cheia com cena sobreposta (CTA).
- `LAY` = lista `[tempo, ?, r]` do layout: r=0.5 dividido, r=1 gráfico em tela cheia, r=0 autor em tela cheia, com transição suave entre eles. **`LAY[0]` tem de ser r=0.5 ou 0** (abertura).
- `SWEEPS` = tempos das varridas, **só** nas fronteiras split→split.
- `full_t` = intervalos em que o autor está em tela cheia (zoom 1.0 nesses).
- `KEY` = palavras que viram a palavra-chave cursiva (1 por bloco).
- No `template.html`: uma `<div class="scene s960" id="cN">` por cena, com `data-d` (atraso), `data-an` (up/l/r/pop/fade), `data-sfx` (pop/tick/ding/thud/zap/whoosh/swell); ícones de traço no dicionário `IC`.
- Último trecho: CTA "Comenta <PALAVRA>" (do roteiro) + cartão do perfil, com autor em tela cheia.

## 3. Regras do autor vigentes
- **Abertura:** o 1º quadro mostra o autor (tela dividida desde t=0 com o gatilho em cima, ou autor em tela cheia com animação sobreposta). Nunca foto nem tela cheia de gráfico no início. **Nenhuma foto de fundo em cena nenhuma.** Tela cheia de gráfico só no meio, 1–2 vezes, ≤ ~4 s.
- **Legenda:** Montserrat 800 branco 60 px (não arredondada), palavra a palavra, texto **exatamente falado**; 1 palavra-chave por bloco em Dancing Script 600 azul-claro, alinhada pela linha de base; fica acima da cabeça, posição acompanha o layout.
- **Identidade:** design system v5 "Raio Elétrico": carbono #090A08, azul #2D8FE5 **uma vez por tela** (texto sobre azul = carbono), Montserrat, símbolo raio, cards planos com fio 1 px, ícones de traço, **sem emoji**, easing quint-out, sem bounce.
- **Som:** sutil, estilo produto (toque, sino curto, impacto grave baixo, swish nas transições, zap no raio); mix com a narração; −14 LUFS.
- **Tamanho:** `leve.mp4` < 30 MB para o celular (~2,3 Mbps; mais baixo se longo).
- **Nenhum número/estatística inventado;** só fatos do roteiro/briefing; telas ilustrativas sem valores; rótulos extrapolados da fala são sinalizados no relatório. Afirmações do briefing marcadas "PRECISA CONFIRMAR" são avisadas ao autor.
- **Ocupação da metade de cima:** cards somam ≥ ~420 px de ~650; labels ≥ 30 px; ícones ≥ 50 px; título ≤ 1 linha (~22 caracteres).
- **Um reel por vez** (5 agentes em paralelo travaram o Mac por causa do whisper/RAM).
- Entrega: sempre enviar ao autor o vídeo pronto no chat e dizer onde está na pasta.

## 4. Variações já usadas e erros a não repetir
**Variações:** (a) avatar HeyGen horizontal → vertical 9:16 dividido (P04–P40); (b) **gravação real com takes repetidos**: monta-se antes um pré-edit contínuo 16:9 com `engine/takes.py` (`view` lista takes/silêncios; `cut` corta e concatena com fade 12 ms/20 ms e imprime os tempos das emendas) e depois segue o fluxo normal; (c) CTA final em tela cheia do autor com cartão do perfil; (d) momentos de tela cheia de gráfico no meio.

**Regras de emenda (gravados):** poucas emendas; só em pausas naturais ≥ 0,15 s nos dois lados; nunca no meio de frase corrida nem juntando entonações diferentes; prefira take contínuo da frase inteira; ancore o corte em silêncio medido (`silencedetect -35…-38 dB`), porque o tempo de palavra do whisper erra até ~1–1,5 s; verifique cada emenda transcrevendo a janela ±1,5 s; tire pausas >0,6 s dentro de frase; liste as emendas (tempo no vídeo final) no relatório. O autor ouve as emendas e reclama de "micro erros" e repetições. Nenhum agente ouve áudio: sempre dizer o que conferir.

**Erros que custaram retrabalho:**
- Abrir com foto/gráfico em tela cheia (o autor reprovou; agora bloqueado por `check_opening.py`).
- `whisper --initial_prompt` devolve transcrição quase vazia; usar sempre `--condition_on_previous_text False` sem prompt.
- `pkill` global mata os renders de outros agentes; o `finish.sh` já mata só os próprios PIDs.
- Editar um script enquanto ele roda quebra a execução: escrever arquivo novo e `mv`.
- `node render.js test "3 8.5"` (string única) gera `f_NaN.jpg`: tempos separados.
- Caminhos relativos no `finish.sh` (ele faz `cd`): use absolutos.
- macOS: `sed -i ''`; zsh não divide palavras em `set -- $var`; o diretório tmp pode ser apagado em reinício.
- Título de cena com >1 linha; cursiva maior que a branca desalinha; talker em tela cheia com zoom >1.0 corta a testa.
- Foto de fundo via `file://` com espaço/`|` pode falhar (irrelevante agora que foto é proibida).
- `api/tokens.md` do design system está desatualizado: fonte da verdade é `docs/design-system/project/tokens.json`.
- Whisper confunde "agente"/"gente" e "Claude"/"cloud": a legenda segue o texto esperado, mas o `textos.json` tem de bater com o que o autor realmente falou.

## 5. Anúncios (I2 e 56 roteiros) e como rodar sem atrapalhar
**Não há decisão do autor ainda sobre anúncio.** Proposta técnica, para confirmar com ele:
- Reaproveitar o motor como está (entrada 16:9 do avatar, saída 1080×1920). Para anúncio costuma valer: CTA final com botão/oferta em vez de "Comenta PALAVRA", sem cartão de perfil de Reel, e conferir o limite de duração/legenda da plataforma (Meta: manter texto fora das zonas de interface; ver skill social-format-specs).
- Linguagem do roteiro de anúncio vem do roteiro (voz do autor em 1ª pessoa, sem inventar fato); o `textos.json` deve ser o texto falado de cada anúncio.
- O que muda é só: `gen.py`/`template.html` da cena final (CTA), nome do arquivo de saída e a pasta de destino definidas pela sessão de campanhas. Layout, legenda, SFX e loudness ficam iguais.
- Em escala (56 vídeos): copiar o `gen.py`/`template.html` mais parecido e variar só `SC` e textos; gerar um `textos.json` por vídeo.

**Como outra sessão roda o motor sem atrapalhar:**
1. Usar **sempre** `prep.sh` e `finish.sh` (nunca `whisper`, `ffmpeg` de quadros ou `render.js run` por conta própria). Eles passam por `engine/lock.sh`, um semáforo **global** em `/tmp/reel-locks/<nome>` válido entre todas as sessões do computador: whisper 1 por vez, render 1 por vez, extração de quadros 2 por vez. Se outro reel estiver rodando, o seu espera na fila automaticamente.
2. **Pasta de trabalho própria** por vídeo, dentro do scratchpad da sua sessão (ex.: `<scratchpad>/ad_<id>`); nunca compartilhe `WORK` com outro vídeo. Dependência compartilhada: `/private/tmp/reel-shared/node_modules` (puppeteer-core, criado pelo `prep.sh`); Google Chrome instalado; `whisper`, `ffmpeg`, `node`, `python3` com `numpy` no PATH.
3. **Um vídeo por vez** em cada sessão; não dispare vários `prep.sh` em paralelo (a fila serializa, mas a RAM do whisper medium é pesada). `finish.sh ... 3` usa 3 workers de Chrome; não aumente.
4. Não edite nada em `engine/` nem nos `reels/` de outros vídeos; arquivos de uma sessão ficam em `docs/motion-reels/reels/<seu-id>/` (template.html, gen.py, textos.json).
5. Nunca `pkill` global; só mate PIDs seus.
6. Sem worktree nem branch nova neste projeto (regra do CLAUDE.md): trabalhar na branch ativa com arquivos disjuntos.
7. Ordem: **prep → gen/teste → finish → verificação → entrega**; só avise "pronto" depois da linha `pronto:` do `finish.sh` e de o arquivo existir no destino.
8. Estimativa por vídeo de ~40–60 s: prep 3–6 min + finish 8–12 min, mais o tempo de espera na fila se houver outro render. Para 56 anúncios, conte ~15 min cada em sequência (~14 h de máquina), então vale priorizar e rodar à noite.
