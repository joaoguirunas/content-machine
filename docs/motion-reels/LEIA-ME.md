---
kind: playbook
status: ativo
summary: Padrão de edição de Reel por código - mistura de planos, ritmo, legenda palavra a palavra, som e como rodar o motor. Usar em todo Reel de avatar ou de pessoa falando.
---
# Padrão de edição de Reel por código

Siga a marca de `brand/` (tokens, fontes, símbolo). `brand/default` é neutra: troque pela sua antes de publicar.

## Abertura (o motor bloqueia se violar)
O primeiro quadro já mostra a pessoa: tela dividida desde t=0 (gráfico em cima, pessoa embaixo) ou pessoa em tela cheia com a animação por cima. Nunca abra com foto nem com gráfico em tela cheia, e não use foto de fundo em cena nenhuma. `engine/check_opening.py` roda dentro do `finish.sh`.

## Mistura de planos e ritmo
| Plano | Parte do vídeo (referência) |
|---|---|
| Pessoa em tela cheia | ~36% |
| Animação (3D ou gráfico) em tela cheia | ~42% |
| Tela dividida | ~22% |

- Troque de plano a cada 2 a 8 s, na palavra que pede a troca, nunca no meio de uma ideia. Não deixe a tela dividida o vídeo inteiro.
- Uma ideia por cena, no máximo 3 elementos. A cena mostra literalmente o que a frase diz.
- Zoom na pessoa: só lento e contínuo, de 100% a 108% por plano. Nada de vaivém.
- Entradas em fila, com easing e sem pulo. Nenhum movimento linear.
- **Velocidade 1,2x (opcional):** acelere imagem, voz e efeitos juntos e deixe a **música em velocidade normal**. Gere a legenda depois de acelerar, ou divida os tempos por 1,2, para não sair do ritmo da fala.

As porcentagens são ponto de partida, não regra do motor. O motor daqui faz tela dividida, tela cheia da pessoa e tela cheia de gráfico em HTML. Cena 3D, aceleração e música de fundo são etapas suas, fora do `build.sh`.

## Legenda e textos
- Texto **como foi falado** (pra, tá), palavra a palavra. O Whisper só dá o tempo; o texto vem do `textos.json`.
- No máximo duas linhas, em zona livre: nunca sobre o rosto nem na emenda da tela dividida.
- Título de cena em uma linha (até ~22 caracteres).
- Antes do render, procure texto cortado, sobreposto ou saindo do card.

## Som
- Efeitos sutis (toque, sino curto, impacto baixo, passagem de ar), criados por `engine/sfx.py`.
- Música em volume baixo sob a voz, sem buraco no recomeço: use só o trecho cheio da faixa e emende com crossfade de ~1,5 s. Use música com licença para o seu uso.
- Mix final em -14 LUFS.

## Chamada final
A chamada "Comenta PALAVRA" aparece inteira, com a pessoa em cena, e fica tempo suficiente para ler. A palavra é a do roteiro e a da automação de DM.

## Pessoas e fatos
- Nunca coloque alguém como suspeito, preso ou culpado de um jeito que reforce estereótipo.
- Nenhum número inventado: só fatos do roteiro. Tela ilustrativa não leva valor.
- Geração paga (imagem, vídeo, voz) só com o "sim" do dono e com o custo informado antes.

## Como rodar (1 comando)
```bash
bash docs/motion-reels/engine/build.sh "<video-horizontal.mp4>" "<textos.json>" "<saida.mp4>" [pasta-de-trabalho]
```
- **Vídeo:** horizontal 16:9, 1920x1080. O motor recorta a pessoa para 9:16.
- **textos.json:** `{"s01": "frase exata falada", "s02": "..."}`, na ordem.
- **Saída:** 1080x1920, 25 fps, mais uma cópia `-leve.mp4` para enviar pelo celular.
- **Cenas deste vídeo:** `TEMPLATE=<cenas.html> GEN=<gen.py>` antes do comando.
- **Requisitos:** `docs/INSTALACAO.md`.

## Para um vídeo novo
Fixo: layout, legenda, transições, sons e identidade. Você escreve só as cenas:
1. Copie `engine/template-reel.html` e `engine/gen.py` para a pasta do card.
2. No `gen.py`, ajuste `SC` (cenas), `LAY` (quando abre e fecha a divisão) e `SWEEPS` (passagens), usando o início de cada frase.
3. No HTML, uma `<div class="scene s960" id="cN">` por cena. Animações por `data-d` (atraso), `data-an` (up/l/r/pop/fade) e `data-sfx` (pop/tick/ding/thud/zap).
4. Rode, olhe os quadros de teste, corrija e só então faça o render final.

Passo a passo completo: `PROCESSO-EDICAO-COMPLETO.md`. Pedido pronto para um agente: `BRIEF-AGENTE.md`.
