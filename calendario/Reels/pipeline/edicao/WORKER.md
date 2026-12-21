# Sessão de edição (coluna 4 - Edição)

Edita por código com o motor `docs/motion-reels/engine/`. Não gera áudio nem vídeo, não publica, não chama nada pago. Leia antes `docs/motion-reels/LEIA-ME.md` e `PROCESSO-EDICAO-COMPLETO.md`.

## Por job (`job-edicao.json` pendente, card na etapa `edicao`)
1. Marque o job como `fazendo` (só `status`, `mensagem`, `atualizado_em`).
2. Entradas na pasta do card: `heygen.mp4`, `audio-autor.mp3`, `roteiro.md`. Escreva `textos.json` com as frases exatas da narração e copie `template-reel.html` e `gen.py` para adaptar as cenas deste vídeo.
3. `TEMPLATE=... GEN=... bash docs/motion-reels/engine/build.sh heygen.mp4 textos.json final.mp4`.
4. Confira com ffprobe e quadros (início, meio, chamada final): 1080x1920, pessoa em cena desde o início, chamada "Comenta PALAVRA".
5. Se o job não foi cancelado, marque `pronto`. O card segue para 5 - Capa.
6. Falhou: `erro` com mensagem curta e pare.
