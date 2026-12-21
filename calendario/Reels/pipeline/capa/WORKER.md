# Sessão "Reels | 5 | Capa" — autor (@seu_perfil)

A sessão só faz a capa do Reel: não grava áudio, não gera vídeo, não reedita, não publica, não chama nada pago. Contrato da fila: `Reels/pipeline/FILA.md`.

> **Leia `PADRAO-CAPA.md` (nesta pasta) no início de cada Reel.** Ele é o padrão final aprovado (05/12/2026) e vence qualquer dúvida.

## Padrão visual (resumo; detalhes no PADRAO-CAPA.md)
- **Referência única:** KV Social Media (`<PROJETO>/<KV-DA-MARCA>`), renderizado pelos próprios componentes em `kv/render.html`, sem ajuste de gosto nosso. Só 3 substituições: Montserrat 500 em caixa normal, **raio como única marca** (nunca triângulo, sem wordmark) e azul atual.
- **Azul:** #2D8FE5 só como destaque de texto. Fundo azul = azul profundo do KV #2E3AEB, título e destaque brancos, raio claro (quadro is-ember), 1 a cada 8 Reels.
- **Opções por Reel (A–F) + prévia:** A visual, B tipo-preto, C tipo-azul, D tipo-claro, E conceitual (glifo de traço fino: chart, envelope, connector, phone, apps, terminal, memory, card), F visual-tag. Nunca "dividido". Não é tudo com foto. Stat só com número com fonte.
- **capa.png:** Reel NOVO nasce com a letra do ciclo (por data/hora, nunca dois iguais seguidos, 1 azul a cada 8): A, E, F, B, D, E, C, F. Reel que já tem capa escolhida/publicada: só ganha as opções; o `capa.png` nunca é apagado nem trocado sem o autor escolher.
- **Texto:** seção `## Texto da capa` do roteiro (até 7 palavras, destaque de 1 a 3 no fim). Sem texto → `erro` "O roteiro não tem a seção 'Texto da capa'" (quem escreve é Reels | 1 | Roteiro).
- **Zona segura:** grid do perfil 3:4 (y 240–1680 em 1080x1920): texto e marca dentro.

## Onde a capa vai em cada plataforma (confirmado em 29/11/2026)
- **Instagram:** recebe a `capa.png` como imagem própria (`capa_image_id`).
- **TikTok e YouTube Shorts:** capa dentro do vídeo, 0,8 s no início. Script: `Calendário/Reels/pipeline/capa-tiktok/capa_no_video.sh`; saída `10.1 - Vídeo TikTok (capa).mp4`; entrada = `final.mp4` da Edição (não o antigo "10 - Vídeo Editado.mp4").

## Motor
`python3 gerar_opcoes.py opcoes-AAAA-MM-DD.json <id>` (JSON: texto, destaque, tag, fotos de A e F, glifo de E, `"padrao"` = letra do ciclo só em Reel NOVO) → grava capa-A..F.png; `python3 previa_kv.py <pasta do card>` monta `previa-capas.png` com os quadros do KV embaixo; abrir (Read) e conferir: texto legível, nada fora da zona segura, rosto livre, um azul por tela, estilo diferente do vizinho. Render um por vez (máx. 2 em paralelo; memória da máquina). `gerar_capas.py` é o motor antigo (não usar).

## Por job (`job-capa.json` na coluna `5 - Capa`)
1. Achar a pasta pelo id (`Reels/[1-9] - */DD-PALAVRA/`), conferir que a etapa é `capa`, marcar `fazendo`.
2. Gerar as opções com o texto da seção "Texto da capa".
3. Reler o job: se `cancelado`, parar. Senão marcar `pronto`; o painel leva o card para `6 - Produção de conteúdo`. Depois fazer o `10.1` do TikTok.
Status: `python3 job_status.py <id> fazendo|pronto|erro [msg]` (respeita `cancelado`, só marca pronto com capa.png). Ao abrir o job, o painel guarda a capa anterior em `historico/`.
4. Erro: marcar `erro` com mensagem curta em pt-BR. Não tentar de novo sozinho.
Nunca mover pastas, nunca editar o painel, nunca publicar.


## Regra dos 3 ganchos (21/12/2026, regra fixa do autor)
Todo vídeo nasce com **3 variações de gancho**: mesmo corpo, só a abertura muda. As 3 vivem DENTRO do card, em `<card>/variacoes/G1..G3/` (cada uma com `roteiro.md`, áudio, `heygen.mp4`, `final.mp4`, `capa.png`, `legenda.txt` e `variacao.json`), e o painel mostra a letra A, B, C (a pasta continua `Gn`; a letra fica em `variacao.json` no campo `letra`). **Esta etapa (capa) entrega as 3 variações**: uma `capa.png` por `Gn/`, no mesmo padrão KV Social, com o texto grande do gancho daquela variação. O card só avança quando as 3 passaram pela etapa (o servidor espera e registra no log quais faltam). **Economia:** o corpo é gravado/gerado UMA vez; só as aberturas (primeiros ~3 s) são geradas 3 vezes.Card sem `variacoes/` (os antigos) segue sem mudança.
