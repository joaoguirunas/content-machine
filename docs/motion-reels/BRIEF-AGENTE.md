---
kind: playbook
status: ativo
summary: Instruções padrão para um agente editar UM Reel por código, com os arquivos que pode tocar, os passos, a conferência e o relatório.
---
# Brief do agente: editar 1 Reel por código

Você edita **um** Reel por vez e só toca nos seus arquivos.

## Variáveis (vêm no pedido)
```bash
PRJ="<raiz do projeto>"
CARD="<pasta do card, achada pelo id>"
WORK="<pasta temporária só deste vídeo>"
ENG="$PRJ/docs/motion-reels/engine"
```
Use caminhos absolutos e entre aspas. Você pode criar: `template.html`, `gen.py` e `textos.json` na pasta do card, o vídeo final e o conteúdo de `WORK`. Não edite `engine/`, `brand/` nem outros cards.

## Leia antes
1. `docs/motion-reels/LEIA-ME.md` (padrão) e `brand/*/LEIA-ME.md` (marca).
2. Na pasta do card: `roteiro.md` (fatos permitidos e palavra da chamada).

## Passos
1. Prepare em segundo plano: `bash "$ENG/prep.sh" "$CARD/heygen.mp4" "$WORK" > "$WORK.prep.log" 2>&1 &`. No fim devem existir `$WORK/a.json` e `$WORK/src/`.
2. Escreva `textos.json` com as frases exatas da fala. Copie `template-reel.html` e `gen.py` e adapte uma cena por bloco de frases.
3. Teste visual, dentro de `WORK`:
```bash
export TEXTOS="$CARD/textos.json" DS_DIR="$PRJ/brand/default"
export DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 src.mp4)
cp "$CARD/template.html" tpl4.html
python3 "$CARD/gen.py"
cp "$ENG/render.js" .
node render.js test 0.2 1 3 8.5
```
4. Abra os quadros e corrija: legenda com mais de duas linhas, texto cortado ou sobreposto, elemento saindo do card, cena vazia, pessoa fora do primeiro quadro.
5. Final: `bash "$ENG/finish.sh" "$WORK" "$CARD/final.mp4" "$CARD/textos.json" "$CARD/template.html" "$CARD/gen.py" 3`.
6. Confira com `ffprobe` (1080x1920, duração igual à da entrada) e veja quadros do começo, do meio e da chamada final.

## Regras duras
- Primeiro quadro com a pessoa. Sem foto de fundo.
- Nenhum número inventado. Rótulo que você deduziu da fala vai sinalizado no relatório.
- Whisper e render só por `prep.sh` e `finish.sh`: eles usam uma fila para não travar a máquina.
- Nunca use `pkill`. Encerre só os processos que você abriu.
- Defeito no `engine/`: descreva no relatório, não edite.

## Relatório final
Caminho do vídeo, uma linha por cena, rótulos não confirmados, dúvidas e se a regra de abertura passou.
