---
kind: playbook
status: ativo
summary: Processo completo de edição por código - etapas internas do motor, o que é fixo e o que muda por vídeo, emendas de gravação, erros a evitar e uso em paralelo. Complementa LEIA-ME.md.
---
# Processo de edição por código

Complementa `LEIA-ME.md` (padrão visual e ritmo) e `BRIEF-AGENTE.md` (pedido para um agente).

## 1. Passo a passo
**Entrada:** vídeo horizontal 16:9 1080p, `textos.json` com o texto falado e o roteiro do card.

1. **Preparo** (alguns minutos, em segundo plano): `engine/prep.sh <video> <WORK>`. Extrai o áudio, roda o Whisper com tempo por palavra e separa os quadros a 25 fps.
2. **Cenas:** copie `template-reel.html` e `gen.py` e adapte (seção 2).
3. **Teste visual:** `node render.js test 0.2 1 3 8.5`, com os tempos como argumentos separados. Olhe cada quadro.
4. **Final:** `engine/finish.sh <WORK> <saida.mp4> <textos.json> <template.html> <gen.py> 3`. Ordem interna: `gen.py`, `check_opening.py`, eventos, `sfx.py`, render quadro a quadro, montagem com som em -14 LUFS e cópia leve em `WORK/leve.mp4`.
5. **Conferência:** 1080x1920, duração igual à da entrada, quadros do começo, do meio e da chamada final.
6. **Entrega:** o arquivo final fica na pasta do card, nunca só na pasta temporária.

Atalho sem etapas separadas: `engine/build.sh` (ver `LEIA-ME.md`).

## 2. O que muda por vídeo
**No `gen.py`:**
- `SC`: lista de cenas (id, início, fim, altura 960 ou 1920, sobreposição, etapa). Use `s('sNN')` para o início da frase NN. 960 é a metade de cima; 1920 é tela cheia.
- `LAY`: momentos do layout. `r=0.5` dividida, `r=1` gráfico em tela cheia, `r=0` pessoa em tela cheia. O primeiro item tem de ser 0.5 ou 0.
- `SWEEPS`: passagens, só entre duas cenas divididas.
- `full_t`: trechos com a pessoa em tela cheia.
- `KEY`: palavras em destaque na legenda, uma por bloco.

**No `template.html`:** uma `<div class="scene ...">` por cena, com os atributos `data-d`, `data-an` e `data-sfx`.

## 3. Gravação com takes repetidos
Monte antes um vídeo contínuo 16:9 com `engine/takes.py` (`view` lista takes e silêncios; `cut` corta e junta). Regras de emenda:
- Poucas emendas, só em pausas naturais de pelo menos 0,15 s dos dois lados.
- Nunca no meio de frase corrida nem juntando entonações diferentes.
- Ancore o corte em silêncio medido (`silencedetect`): o tempo de palavra do Whisper pode errar mais de 1 s.
- Confira cada emenda transcrevendo a janela em volta e liste todas no relatório, para alguém ouvir.

## 4. Erros que custam retrabalho
- `whisper --initial_prompt` pode devolver transcrição quase vazia. Use `--condition_on_previous_text False`, sem prompt.
- `node render.js test "3 8.5"` (tudo entre aspas) gera quadro inválido.
- Caminho relativo no `finish.sh` falha, porque ele muda de pasta.
- Editar um script enquanto ele roda quebra a execução.
- Zoom acima de 100% com a pessoa em tela cheia pode cortar a testa: confira o quadro.
- Legenda que segue a transcrição em vez do texto falado troca palavras.

## 5. Rodar sem atrapalhar outras sessões
1. Use sempre `prep.sh` e `finish.sh`. Eles passam por `engine/lock.sh`, uma fila que vale para todas as sessões do computador.
2. Uma pasta de trabalho por vídeo.
3. Um vídeo por vez em cada sessão: o Whisper médio usa muita memória.
4. Não edite `engine/` nem arquivos de outros vídeos. Encerre só os seus processos.
5. Só avise "pronto" depois da linha `pronto:` do `finish.sh` e de conferir o arquivo no destino.
