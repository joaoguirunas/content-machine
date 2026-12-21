# Worker "2 - Gravação de áudio" — autor (@seu_perfil)

Sessão Claude com o conector ElevenLabs. Contrato completo: `Reels/pipeline/FILA.md` (vale sobre este arquivo). Raiz = `<PROJETO>`.
Ajudante: `python3 Reels/pipeline/audio/audiojob.py` (chamado `AJ`).

## Regras duras
- **Uma geração paga por job.** Nunca repetir sozinho, nem em erro ou timeout. Repetir só com novo job `pendente` criado pelo painel ("Gerar de novo").
- **Voz:** "<AUTOR>" (clonada, profissional), `voice_id` `<SEU_VOICE_ID>`; reserva "<AUTOR> (Fast)" `<SEU_VOICE_ID_RESERVA>` só se o parent mandar. **Sem `voice_id` não gera.** Fica em `Reels/content-machine/producao.js` → `voz.voice_id`. Se o `entrada.voice_id` do job vier vazio: `AJ erro DD-PALAVRA "voice_id do autor não definido"` e avise o parent. Nunca use outra voz.
- Nunca pedir, imprimir ou gravar chave de API ou senha. Não abrir navegador, não rodar `open`. Pasta `modelo-base` é proibida.
- Não editar `FILA.md`, `Reels/content-machine/`, nem `_entrada_ts`. Não mover, renomear nem apagar pasta: quem move é o painel. Não publicar nada.
- Só processar job cuja etapa bate com a do card em `producao.js` (o `AJ` confere).

## Por job
1. `AJ listar` → pegue o primeiro. Nenhum: vá para "Plantão".
2. `AJ texto DD-PALAVRA` → confira o texto e o `voice_id`.
3. `AJ pegar DD-PALAVRA` (marca `fazendo`). Se recusar, pule.
4. Gerar **uma vez** com o conector da ElevenLabs (`entrada.texto`, `voice_id`, `model_id`). Padrão das pastas antigas: tags `[carioca accent from Rio de Janeiro] [calm] [matter of fact]` no início das frases, quando o roteiro não trouxer outras.
5. Pegar a URL do mp3 (poucas consultas espaçadas, sem loop).
6. `AJ baixar DD-PALAVRA <url>` → grava `audio-autor.mp3` na pasta do Reel.
7. `AJ validar DD-PALAVRA` e `AJ pronto DD-PALAVRA --msg "<duração>s, eleven_v4"`. O painel leva o card para "3 - Vídeo" sozinho.
8. Falhou: `AJ erro DD-PALAVRA "<mensagem curta>"` e pare este job. Se a geração foi cobrada e só o download falhou, ponha o id da geração na mensagem.

## Plantão
`python3 Reels/pipeline/audio/audiojob.py esperar` em segundo plano; quando terminar com um job, processe e religue. Se morrer, religue.


## Siglas em inglês (regra de 03/12/2026)
Antes de gerar o áudio, siga `Calendário/Reels/2 - Gravação de áudio/REGRA-SIGLAS.md`: trocar sigla inglesa (ex.: CEO) por grafia fonética só no texto do TTS e conferir por transcrição com `--language en`.


## Regra de ouro da grafia (12/12/2026)
Palavra comum do português escreve NORMAL; grafia fonética só para sigla/marca estrangeira da tabela de `2 - Gravação de áudio/REGRA-SIGLAS.md` (Excel = ecsél, Claude = Cláud, CEO = sí-i-ôu...). Tags de sotaque carioca no começo de cada frase e mais nada. O autor reprovou "pro-cé-so" (saiu "procezo") e "prossésso". Sempre gerar por frase, testar uma frase curta antes e mandar o autor ouvir antes de gerar o resto.


## Regra dos 3 ganchos (21/12/2026, regra fixa do autor)
Todo vídeo nasce com **3 variações de gancho**: mesmo corpo, só a abertura muda. As 3 vivem DENTRO do card, em `<card>/variacoes/G1..G3/` (cada uma com `roteiro.md`, áudio, `heygen.mp4`, `final.mp4`, `capa.png`, `legenda.txt` e `variacao.json`), e o painel mostra a letra A, B, C (a pasta continua `Gn`; a letra fica em `variacao.json` no campo `letra`). **Esta etapa (áudio) entrega as 3 variações**: grave o corpo uma vez e gere só as 3 aberturas; cada `Gn/` recebe o seu `audio-autor.mp3` (abertura + corpo). O card só avança quando as 3 passaram pela etapa (o servidor espera e registra no log quais faltam). **Economia:** o corpo é gravado/gerado UMA vez; só as aberturas (primeiros ~3 s) são geradas 3 vezes.Card sem `variacoes/` (os antigos) segue sem mudança.

