---
kind: playbook
status: ativo
summary: Padrão de edição de Reel por código (tela dividida, legenda palavra a palavra, transições, tela cheia, zoom, SFX) na identidade <AUTOR>. Aprovado pelo autor em 2026-11-15 (P04 v4). Usar em todo Reel de avatar/talking head.
atualizado: 2026-11-29
---

## Padrão de qualidade 18/12 (PERMANENTE, vale sobre o resto deste arquivo; fonte: `docs/smart-memory/_inbox/padrao-qualidade-edicao-broll-2026-12-18.md`)
- Enterprise e limpo: subtrair, 1 ideia por cena, máx. 3 elementos, carbono + 1 azul `#2D8FE5` por tela, cartões planos fio 1px. Sem orbe, anéis, símbolos, etiquetas flutuando, cartões soltos sobrepostos, vidro plano.
- Ritmo: alternar autor cheia / dividida / 3D cheia; corte seco ou push; orbit só no 3D; zoom no autor só 100%→108% lento por plano, nunca vaivém nem na cena 3D. Nunca dividida o tempo todo.
- 3D: materiais físicos, luz key/fill/rim, sombras suaves, DoF, easing com peso, cartões com espessura, sem pop, sem texto cortado nem objeto atravessando.
- Legenda e título em zona livre, nunca na emenda cheia/dividida.
- Autoconferência obrigatória: 8 quadros em sequência, abrir cada um (sobreposição, corte, excesso), só então 1 render. Nunca entregar com falha conhecida.
- B-roll: imagem aprovada pelo autor, depois animação (voz do autor: OmniHuman `video_speak`; mudo: Seedance 2.5 com start frame); `simulate_cost` sempre; "inspirado em", nunca marca de terceiros; teto ~2.500-3.000 créd/peça, relatar gasto. Abertura sempre autor; após gancho B-roll, dividida/cheia dinâmica.
- Não esperar o autor cobrar: qualidade é o padrão.

## ★★★ PADRÃO APROVADO DE REEL (06-MEMORIA v3, aprovado pelo autor em 29/11/2026: "ficou muito bom, perfeito agora, salve todas essas configurações")
**Projeto-modelo:** `docs/motion-reels/reels/R06-MEMORIA-3D/` (copiar dele, não do kit cru). Leia `MODELO.md` lá.
1. **Clone:** HeyGen look `<LOOK_ANTIGO>…` em **16:9 1920×1080**. A montagem recorta para 9:16:
   - tela cheia: janela 608×1080 no rosto;
   - close: 1,3× (punch-in);
   - dividida: edição nos 1080 px de cima e clone embaixo, com o **topo da cabeça logo abaixo da edição** e os olhos no terço de cima.
   - Medir o rosto num quadro e ajustar `CHEIA/CLOSE/DIVIDIDA/TOPO` em `montar.py` (no 06: rosto x≈1060, olhos y≈360).
2. **Abertura:** sempre o autor (clone em tela cheia) desde t=0, nunca B-roll nem gráfico.
3. **Edição:** kit 3D Three.js (cards de vidro, orbes com rastro, Sprite de glow, GridHelper + Fog, câmera em mola), legenda palavra a palavra do P04 e selo do CTA "Comenta PALAVRA". Azul uma vez por tela. Ritmo: trocar a cada ≤10 s (no 06: clone 29% · B-roll 11% · dividida 28% · 3D 33%).
4. **B-roll:** método da modelo-base, 3 planos por Reel:
   - quadro-chave gerado (modo auto, 9:16) + Kling 3.0 Omni 1080p 3 s;
   - elenco fixo (`docs/motion-reels/broll/ELENCO.md`);
   - ilustra **literalmente** a frase, com pessoas e expressão, sem estereótipo;
   - tela cheia ancorada na palavra, câmera lenta de 1,4× e gradação leve;
   - custo de ~1.260 créditos.
5. **Música:** `musica-padrao.mp3` em loop **sem buraco** (trecho cheio 0,5–43 s com crossfade de 1,5 s, `cama_musica()`), ducking sob a voz e mix final em **−14 LUFS** (pico −1,5 dB).
6. **Fluxo:**
   - o vídeo do clone é aprovado pelo autor antes da edição;
   - **trecho de teste** (~15–23 s, mostrando as divididas e os B-rolls) e o ok do autor antes do render inteiro;
   - entrega como `final.mp4` e `10 - Vídeo Editado.mp4`, com os gastos registrados no `job-edicao.json`.
7. **Gerações:** pré-autorizadas pelo autor até ~3.000 créditos por Reel quando a sessão principal pede; relatar o gasto.

# Padrão de edição de Reel por código — "P04 v4"

## ★ PADRÃO 3D — vale para os próximos vídeos (definido pelo autor em 2026-11-29)
As VSLs da modelo-base (mktOS, Mentory, buildOS, revOS) criaram um padrão de animação 3D muito melhor, e o autor mandou adotá-lo nos próximos Reels. **Ler antes de editar:** `Calendário/Reels/pipeline/motion-3d/kit/PADRAO.md`. O kit já está local e na paleta do autor.
- Stack: HTML + Three.js 0.187 local + Chrome headless quadro a quadro (`render.cjs`) + ffmpeg. Sem Remotion ou Hyperframes. 25 fps, 1080×1920, −14 LUFS, voz +23 ms para o lip sync.
- `renderAt(t)` determinístico (nunca requestAnimationFrame); câmera sempre em movimento suave (s5 + respiração); sem luz real (MeshBasicMaterial + textura de canvas, glow em Sprite aditivo, piso GridHelper com Fog).
- Animação ancorada em palavra da fala (`T('s09@palavra')`), via Whisper + `alinhar.py`.
- Ritmo: alternar clone (~40%) / edição 3D (~45%) / dividida pontual (~15%), troca a cada 4–10 s. Nunca dividida o vídeo inteiro; nunca cartão 2D "pobre" no meio do 3D.
- As regras abaixo (abertura com o autor, sem foto de fundo, legenda do P04) continuam valendo por cima.

Aprovado pelo autor ("simplesmente sensacional"). Reproduz o estilo que a Gabi faz (tela dividida) **na identidade do autor** (`docs/design-system/` — ler o LEIA-ME de lá primeiro).
- **B-roll = gerado sob medida** (decisão do autor, 29/11): "mas pq banco de vídeo? quero criar novos brolls". Primeiro um quadro de cinema dirigido (lente, luz, expressão, ação, estética Succession, paleta carbono + azul), depois animado por IA de vídeo (Kling/Veo via Freepik) em 3–5 s. Banco de vídeo só em último caso.
- Cada B-roll **ilustra literalmente a frase** em que entra (plano bonito sem relação com a fala não serve) e tem **pessoas com expressão** (tensão, surpresa, segredo). Objeto parado e sala vazia foram reprovados.
- Folha com 2 opções por cena (quadros grandes, frase escrita embaixo) para o autor escolher antes de animar.

## ★ MÉTODO DE B-ROLL (cópia do método da modelo-base, adotado pelo autor em 29/11/2026)
Fonte (só leitura): `<PROJETO>/Reels/pipeline/video/WORKER.md`, `SERIE.md` e `edicao/COMO-FUNCIONA.md`.
1. **Quadro-chave gerado:** Magnific `images_generate`, modo `auto`, 9:16, 1 por plano (~135 créditos). O prompt tem o bloco do personagem (elenco fixo, copiado palavra por palavra), a cena que ilustra **literalmente** a frase e o sufixo de imagem.
2. **Clipe:** `video_generate` com **Kling 3.0 Omni** (`kling-omni3`), 9:16, 1080p, **3 s**, sem som, `keyframes.start` = o quadro (~285 créditos). O prompt de vídeo começa com "Same shot." e descreve gesto, expressão e câmera lenta; boca fechada.
3. **Na edição:** B-roll do meio ancorado na frase, em tela cheia, com a mesma gradação de cinema (carbono + azul), legenda por cima, corte seco ou dissolução curta. **A abertura continua sendo o autor**: o B-roll de abertura da modelo-base NÃO entra aqui.
4. **Custo típico:** 2–3 planos ≈ 840–1.260 créditos por Reel.
5. **Elenco e prompts:** `docs/motion-reels/broll/ELENCO.md` (personagens fictícios, adultos, sem estereótipo). Prompts usados ficam em `docs/motion-reels/reels/<REEL>/broll/prompts-usados.md`.

## ⛔ MÚSICA DE FUNDO SEM BURACO (definida pelo autor em 2026-11-29)
- Reclamação dele: "quando acaba ela demora para recomeçar, fica um espaço grande sem áudio de fundo". A `musica-padrao.mp3` (58,4 s) tem fade-out a partir de ~43 s e 4,4 s de silêncio no fim.
- Padrão: o loop usa só o trecho cheio (0,5–43,0 s) e emenda as voltas com crossfade de 1,5 s (`cama_musica()` no `montar.py` do kit). Nunca usar `-stream_loop` na faixa inteira.
- O começo fica como estava (fade-in de 1,5 s), com ducking sob a voz e mix final em −14 LUFS.

## ⛔ CLONE EM 16:9 (definido pelo autor em 2026-11-29)
- O clone vem **horizontal 1920×1080** e a montagem recorta para 9:16 (janela 9:16 em tela cheia, close e dividida pelo recorte), como antes. O clone vertical foi testado e reprovado ("não gostei o clone vertical").
- Na dividida, a cabeça fica perto do topo da metade do clone, sem espaço vazio em cima (aprovado no 06-MEMORIA v2).

## ⛔ REGRA INEGOCIÁVEL — B-ROLL COM PESSOAS (definida pelo autor em 2026-11-29, ajustada no mesmo dia)
- **Pessoas no B-roll são boas e desejadas** (estilo cinema, Succession). O cuidado é mínimo e inegociável: **nunca** colocar alguém como suspeito, investigado, preso ou culpado de um jeito que reforce estereótipo. Nunca associar pessoa negra (ou qualquer grupo) a crime, polícia ou interrogatório.
- O 06-MEMORIA v1 foi reprovado: num B-roll de investigação aparecia uma mulher negra, e a leitura foi "mulher negra sendo investigada", ou seja, estereótipo racista.
- Em tema de polícia ou crime, mostrar o lado de quem investiga (detetive ou policial analisando o quadro de pistas, de costas ou à meia-luz) ou objetos (lâmpada, pastas, lupa, anotações). Ninguém no papel de suspeito.
- Escolher planos bonitos, com critério. Mandar ao autor prints dos candidatos (prévia com marca d'água) **antes** de comprar. Não comprar sem o ok dele.

## ⛔ REGRA INEGOCIÁVEL — ABERTURA (definida pelo autor em 2026-11-16)
**O reel NUNCA abre com foto nem com tela cheia de gráfico ("slide de data show").** O público se identifica com o autor: **o primeiro quadro já mostra o autor** — ou tela dividida desde t=0 (gráfico do gatilho inicial em cima, autor embaixo) ou autor em tela cheia com a animação do gatilho em sobreposição. Além disso: **sem foto (assets/bg, bg-vertical) como fundo de nenhuma cena** — só gráficos em carbono. Tela cheia de gráfico só mais adiante, em 1–2 momentos de impacto, sem foto. `engine/check_opening.py` roda dentro do `finish.sh` e bloqueia o render se violar (LAY[0] em r=1, 1ª cena full, ou foto como fundo).

## Como rodar (1 comando)
```bash
bash docs/motion-reels/engine/build.sh "<video-horizontal.mp4>" "<textos.json>" "<saida.mp4>" [pasta-de-trabalho]
```
- **video**: horizontal 16:9 1080p (HeyGen ou gravação). O horizontal é de propósito: permite recortar a metade de baixo sem perder o rosto.
- **textos.json**: `{"s01":"frase exata falada", "s02":"..."}` na ordem. É o texto **como foi falado** (pra/tá), não a transcrição — a legenda usa este texto e o Whisper só dá o tempo de cada palavra. Em áudios do ElevenLabs, usar o `áudios/textos.json` da pasta do reel.
- Saída: 1080×1920, 25 fps, áudio −14 LUFS, qualidade alta (para publicar) + cópia `-leve.mp4` (~27 MB, para enviar pelo chat).
- **Sempre salvar o resultado na pasta do reel** (ex.: `Calendário/Reels/2 - Em Edição/<reel>/10 - Vídeo Editado.mp4`, número seguinte ao último arquivo da pasta) e dizer ao autor o caminho. Nunca deixar só na pasta temporária.
- Requisitos: node, ffmpeg, `whisper` (modelo medium), python3+numpy, Google Chrome. Render leva ~3 min por 90 s de vídeo.

## O que o padrão faz
| Elemento | Regra |
|---|---|
| Layout | Tela dividida 50/50: gráfico animado em cima (fundo carbono + textura de pontos), avatar embaixo recortado do horizontal (gradação roxa leve + vinheta). Linha azul de 2px no divisor |
| Tela cheia | Divisão abre/fecha (0,4s). Gráfico cheio: abertura (KV com foto + raio + wordmark) e terminal "100% deste vídeo". Avatar cheio: pergunta "Publicar?" e o final com CTA |
| Zoom do avatar | (substituído em 18/12) só lento e contínuo, 100% a 108% por plano; nunca vaivém |
| Transições | Faixa inclinada (surface-2 + borda azul) varrendo entre cenas split; abertura/fecho da divisão nas demais |
| Legenda | Montserrat 800 branco 60px, palavra a palavra no tempo real; **1 palavra-chave por bloco em Dancing Script azul-claro** (única exceção cursiva, a pedido do autor — a Gabi usa). Fica na parede, acima da cabeça (talker deslocado 48px com fundo borrado) |
| Cenas | Menu de 6 etapas (pills) que acende; título 500 com o resultado em azul; cards `#131412` com fio `#2A2D29`; agente = círculo com anel azul + halo; ícones de traço; **zero emoji** |
| Motion | Easing quint-out, 0,55s, sem bounce; barras crescem, contadores sobem, linhas se desenham, raio "cai" (strike 0,28s) |
| Som | Sutil, estilo produto: toque suave, sino curto de confirmação, impacto grave baixo, "air swish" nas transições, zap no raio, swell no hero. Sintetizado em `engine/sfx.py` (pico 0,42 antes do loudnorm) |

## Arquivos
- `engine/template-reel.html` — motor + **cenas do P04** (HTML/JS único; todas as animações, layout e legenda)
- `engine/gen.py` — alinha texto↔áudio, define **cenas, tempos, layout e zooms** (listas `SC`, `LAY`, `SWEEPS`)
- `engine/render.js` — Chrome headless renderiza cada quadro; `engine/sfx.py` — efeitos; `engine/build.sh` — pipeline
- `exemplo-P04/` — folhas de referência visual e `plan.json` do P04
- `reels/<reel>/template.html` + `gen.py` — cenas e tempos **por reel**. Rodar: `TEMPLATE=docs/motion-reels/reels/P05/template.html GEN=docs/motion-reels/reels/P05/gen.py bash docs/motion-reels/engine/build.sh ...`. Feitos: **P05** (xtool). O P04 usa o template padrão do `engine/`

## Para um reel NOVO (o que é fixo e o que se escreve)
**Fixo (não mexer):** layout, legenda, zoom, transições, sons, identidade.
**Escrever por reel (~15 min):** as cenas de gráfico. Copiar `template-reel.html` e `gen.py`, e:
1. Em `gen.py`: ajustar a lista `SC` (id, início, fim, altura 960/1920, overlay?, etapa) usando `S[...]` = início de cada frase de `textos.json`; `LAY` (quando abre/fecha a divisão); `SWEEPS`.
2. No HTML: uma `<div class="scene s960" id="cN">` por cena, no padrão das existentes (título `.t`, `.zone` central, `.card`, `.node`, `.chip`, `.btn`); animações por atributos `data-d` (atraso s), `data-an` (up/l/r/pop/fade), `data-sfx` (pop/tick/ding/thud/zap).
3. Conteúdo das cenas = o que a frase diz (ícone + nome). **Nada de número inventado**: use barras/ícones sem valor se não houver dado com fonte. Prints reais do sistema entram quando existirem.
4. Rodar `build.sh`, olhar quadros de teste (`node render.js test <tempos>`), ajustar, render final.

## Lições do P04 (não repetir)
- Legenda fiel = texto falado, não a transcrição do Whisper ("pra", não "para"). Casou 297/298 palavras.
- Cursiva maior que a branca desalinha: usar `align-items: baseline` e 1.2em.
- Avatar em tela cheia cortava a testa com zoom >1.0.
- Usar Google Fonts só para a cursiva; Montserrat vem do arquivo local do design system.
- `sed -i` no macOS exige `''`; `api/tokens.md` do design system está desatualizado.
- Vídeo > 30 MB não vai para o celular: manter bitrate ~2,3 Mbps.

- Whisper: **não usar `--initial_prompt`** (no P05 devolveu só 'Xtool'); usar `--condition_on_previous_text False`.
- Render: se um worker travar ao fechar, os quadros já estão completos — o `build.sh` agora encerra sozinho.
- Título de cena: manter ≤ 1 linha (ex.: "duas saídas"); frase longa quebra com palavra solta.
- `node render.js test 3 8.5 12` — os tempos vão como argumentos separados (uma string só gera `f_NaN.jpg`).
- Foto de fundo via `file://` com espaço/`|` no caminho pode falhar no 1º carregamento (ERR_FILE_NOT_FOUND): se acontecer, copiar a foto para `hero.jpg` na pasta de trabalho (como no P07).
- Agentes em paralelo: usar 3 workers de render por agente (`finish.sh ... 3`); `prep.sh`/`finish.sh` já existem em `engine/`. Rótulos extrapolados da fala (ex.: "Médio") devem ser sinalizados no relatório.
- **Nunca `pkill` global** no render (vários reels/agentes renderizam ao mesmo tempo e se matam). `finish.sh` agora mata só os PIDs próprios e completa quadros faltantes (`render.js` pula quadros já prontos).

## Padrão de motion (28/11/2026)
Todo motion, 3D e animação de reel, carrossel animado e VSL segue o estilo "Content Machine": tudo desliza, nada pula. As entradas vêm em fila, com easing e sem movimento linear, névoa, grão de 7% e cards em vidro fosco. Ler `docs/smart-memory/_inbox/lead-2026-11-28-padrao-motion-content-machine.md` antes de editar. Na conta do autor o acento é o Azul Elétrico #2D8FE5, não o lime da modelo-base.
