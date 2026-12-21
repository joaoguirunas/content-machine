# Carrossel: contrato do motor

Slides 1080x1350 (4:5), de **7 a 10**. O motor (`renderizar.py` + `motor/`) usa HTML capturado no Chrome.

## `carrossel.json`
```json
{"id": "13-C-CHECKLIST", "formato": "carrossel", "slides": [
  {"tipo": "capa", "titulo": "Sua ideia *parada*?", "alt": "..."},
  {"tipo": "gancho", "titulo": "...", "apoio": "...", "alt": "..."},
  {"tipo": "cta", "variante": "salva", "texto": "Salva para fazer esta *semana*", "alt": "..."}
]}
```
`*palavra*` sai na cor de destaque, no máximo um trecho por slide. `tipo` e `alt` são obrigatórios.

| tipo | campos |
|---|---|
| `capa` | `titulo` (até 6 palavras), `imagem` opcional, `rosto`, `foco` |
| `capa_video` (opcional, slide 1) | `titulo`, `clipe` (padrão `capa-clipe.mp4`), `segurar`, `rosto` |
| `gancho` | `titulo`, `apoio` |
| `conversa` | `titulo`, `mensagens[]` (`de`, `texto`, `hora`), `contato` |
| `ponto` | `titulo`, `apoio` |
| `lista`, `recap` | `titulo`, `itens[]` |
| `antes_depois` | `titulo`, `antes {rotulo, texto}`, `depois {rotulo, texto}` |
| `numero` | `numero`, `titulo`, `apoio`, `fonte` |
| `cena` | `citacao`, `imagem`, `rosto` |
| `cta` (último) | `variante: "salva"` + `texto`, ou `palavra` |

## `cenas.json`
```json
{"prompt_padrao": "photorealistic, soft light, no text", "imagens": [{"arquivo": "imagem-01.png", "slide": 7, "prompt": "..."}]}
```

## Saídas
`slide-NN.png`, `slide-01.mp4` (capa em vídeo), `carrossel-folha.jpg`, `miniaturas/`, `alt-text.txt`, `carrossel-auditoria.json`, `carrossel-log.txt`; na finalização, `pacote-postagem.txt` e `conferencia.txt`. A saída anterior vai para `historico/`.

O motor recusa: fora de 7 a 10 slides, slide sem `alt`, capa com mais de 6 palavras, último slide sem `cta`, imagem declarada e ausente. A auditoria reprova texto fora da margem, cortado ou sobre o rosto.
