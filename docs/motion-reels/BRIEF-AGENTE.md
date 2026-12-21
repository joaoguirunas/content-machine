---
kind: playbook
status: ativo
summary: Instruções padrão para um agente editar UM reel por código (um reel por vez, em sequência). Atualizado 2026-11-16 com a regra de abertura e as lições dos P04–P09.
---
# Brief do agente — editar 1 reel por código

Você edita **um** reel. Os reels são editados **um por vez** (em sequência): trabalhe só nos SEUS arquivos.

## Variáveis (vêm no pedido): NN (ex. 10), NOME (ex. "Free Claude Code")
```
PRJ="/Volumes/autor | Externo/Google Drive/modelo-base | Projetos/<AUTOR>/<PROJETO>"
REEL="$PRJ/Calendário/Reels/2 - Em Edição/P<NN> | Reel | <NOME>"
WORK=/private/tmp/claude-501/-Volumes-Jo-o---Externo-Google-Drive-modelo-base---Projetos-Jo-o-<AUTOR>-Jo-o-<AUTOR>---Marketing/6c0ba3a0-6ac7-4618-943b-bc26d8a18800/scratchpad/p<NN>
```
Seus arquivos (os ÚNICOS que pode criar/editar): `$PRJ/docs/motion-reels/reels/P<NN>/template.html`, `.../P<NN>/gen.py`, `$REEL/10 - Vídeo Editado.mp4` e `$WORK`. **Nunca** edite `engine/`, outros reels, design-system, nem scripts que estejam rodando. Sem git/worktree. Use aspas nos caminhos (têm espaços e `|`).

## Leia antes (nesta ordem)
1. `$PRJ/docs/design-system/LEIA-ME.md` e `$PRJ/docs/motion-reels/LEIA-ME.md` (**regra de abertura inegociável**).
2. Modelos aprovados (copie o mais parecido e adapte): `reels/P05` (explicação de ferramenta), `P06` (skill/número), `P07` (fluxo/reunião), `P08` (passo a passo), `P09` (**lista de 5 itens** — use p/ listas). Cada um tem `template.html` + `gen.py`.
3. Na pasta do reel: `áudios/textos.json` (**texto exato falado = legenda**; chaves s01…), `1 - Roteiro.txt`, `1.1 - B-roll e Tela.txt` (plano de cenas e fatos permitidos), `2 - Legenda.txt`.

## Passos
1. **Já**, em segundo plano: `bash "$PRJ/docs/motion-reels/engine/prep.sh" "$REEL/9 - Vídeo HeyGen.mp4" "$WORK" > "$WORK.prep.log" 2>&1 &` (whisper+quadros; minutos). Confirme depois `$WORK/a.json` e `$WORK/src/`.
2. Crie `template.html` e `gen.py` (cópia adaptada). Uma cena por bloco de frases. Em `gen.py` edite `SC`, `LAY`, `SWEEPS`, `full_t` com `s('sNN')` = início da frase NN. `SWEEPS` = fronteiras entre cenas **split→split**. Cena overlay (`<div id="ov">`, height 1920) no último trecho = autor em tela cheia + CTA "Comenta <PALAVRA>" (palavra do roteiro) + cartão do perfil.
3. **Teste visual**: `cd "$WORK"; export TEXTOS="$REEL/áudios/textos.json" DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 src.mp4) DS_DIR="$PRJ/docs/design-system/project"; cp <seu template> tpl4.html; python3 <seu gen.py>; cp "$PRJ/docs/motion-reels/engine/render.js" .; node render.js test 0.2 1 3 <mais tempos…>` (tempos como argumentos separados). Monte folha de contato (PIL), **abra com Read** e corrija: texto cortado/sobreposto, título >1 linha (~22 caracteres), elemento vazando do card, emoji, cena vazia, **autor visível no 1º quadro**.
4. **Final** (o finish.sh e o prep.sh já usam um semáforo: etapas pesadas rodam uma por vez; **não rode whisper, ffmpeg de quadros ou renders completos por conta própria**, só via prep.sh/finish.sh): `bash "$PRJ/docs/motion-reels/engine/finish.sh" "$WORK" "$REEL/10 - Vídeo Editado.mp4" "$REEL/áudios/textos.json" "<template>" "<gen.py>" 3`. Rode em segundo plano e acompanhe; ele já roda `check_opening.py` e bloqueia violação; se faltar quadro ele completa sozinho. Não edite arquivos enquanto ele roda.
5. Verifique: ffprobe (duração ≈ HeyGen, 1080×1920), 4–5 quadros do `$WORK/leve.mp4` (incluindo t=0, t=1 e o CTA).

## Regras duras
- **ABERTURA**: o 1º quadro já mostra o autor. Tela dividida desde t=0 (`LAY[0]` r=.5) com o gatilho animado em cima. **Nunca** abrir com tela cheia de gráfico nem foto. **Nenhuma foto** (`assets/bg*`, `hero.jpg`) como fundo de qualquer cena. Tela cheia de gráfico só no meio, 1–2 momentos, em carbono, **no máximo ~4 s cada** (o público precisa ver o autor; em reels curtos prefira nenhuma).
- Identidade: carbono #090A08, azul #2D8FE5 uma vez por tela (título com o resultado em azul), Montserrat, ícones de traço (dicionário `IC`; adicione os novos no SEU template), cards planos com fio, **zero emoji**.
- **Nenhum número/estatística inventado**: só fatos do roteiro/briefing; telas ilustrativas sem valores. Nomes de ferramenta/repositório exatamente como no roteiro. Rótulos que você extrapolou da fala: sinalize no relatório.
- **Ocupação**: os cards/elementos da metade de cima devem **preencher bem a zona** (altura total dos cards ≥ ~420 px de ~650 px; fontes de label ≥ 30 px, ícones ≥ 50 px). Nada de card pequeno flutuando no meio de um espaço vazio.
- Efeitos por `data-sfx` (pop/tick/ding/thud/zap). Easing sem bounce.
- **Nunca `pkill`** nem mate processos que não sejam seus. Bug no `engine/`: não edite, descreva no relatório.

## Relatório final (curto, em português)
Caminho do vídeo; uma linha por cena; **fatos/rótulos não confirmados**; qualquer dúvida. Diga se `check_opening` passou (a linha "regra de abertura ok" aparece no log do finish).
