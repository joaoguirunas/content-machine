---
kind: template
status: ativo
summary: Padrão FINAL e aprovado das capas de Reel (05/12/2026) - KV Social, opções A-F + fundo azul KV, só raio. Prevalece sobre qualquer linha antiga do WORKER.md.
---
# Padrão de capa de Reel (aprovado pelo autor em 05/12/2026: "está muito bom")

Este arquivo VALE MAIS que linhas antigas do WORKER.md (ex.: "azul #2D8FE5 como fundo", "triângulo", "dividido", "só visual/visual-tag").

## Regras fixas
1. Referência única: KV Social Media (`<PROJETO>/<KV-DA-MARCA>`), via `kv/render.html` (frames/reels.jsx + social-components.jsx + social-system.css).
2. Marca = SÓ o raio (bolt). Nunca triângulo. Sem wordmark nas capas.
3. Fundo azul = azul profundo do KV `--azure #2E3AEB`, título e destaque TODO brancos, raio claro (quadro is-ember). Entra 1 a cada 8 Reels.
4. Azul claro `#2D8FE5` = só destaque de texto nos outros quadros. NUNCA fundo azul claro.
5. Nunca "dividido". Nem todas com foto: variar foto, tipográfico, conceitual, visual-tag, claro, azul.
6. Montserrat 500, caixa normal (o autor decide caixa alta só se pedir), um azul por tela, sem emoji.
7. Cada Reel tem opções A-F + prévia (`gerar_opcoes.py` -> capa-A..F.png + previa-capas.png). `capa.png` só muda quando o autor escolher. Nunca dois estilos iguais seguidos.
8. Máx. 2 renders em paralelo (memória da máquina).

## Fluxo
`gerar_opcoes.py <id>` -> conferir prévia (Read) -> mandar previa-capas.png ao autor -> ele escolhe a letra -> `capa.png` + `capa_no_video.sh`.
