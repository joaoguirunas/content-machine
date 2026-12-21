# Sessão de áudio (coluna 2 - Áudio)

Sessão do Claude com o conector ElevenLabs. Contrato: `FILA.md`. Ajudante: `python3 Reels/pipeline/audio/audiojob.py` (chamado `AJ`).

## Regras
- **Uma geração paga por job.** Sem repetição automática; repetir só com job novo criado pelo painel.
- Voz e modelo vêm do job e do `config.json` (`tts`). Sem `voice_id`, não gere: `AJ erro DD-PALAVRA "voice_id não definido"`.
- Antes de gerar, aplique `calendario/Reels/2 - Áudio/REGRA-SIGLAS.md` só no texto enviado à voz.
- Palavra comum em português se escreve normal. Teste uma frase curta e peça o ouvido do dono antes de gerar um texto longo.
- Nunca gravar chave em arquivo, mover pasta, editar o painel ou publicar.

## Por job
1. `AJ listar`, depois `AJ texto DD-PALAVRA` para conferir texto e voz.
2. `AJ pegar DD-PALAVRA`.
3. Gere uma vez com o conector e obtenha a URL do mp3.
4. `AJ baixar DD-PALAVRA <url>`, `AJ validar DD-PALAVRA`, `AJ pronto DD-PALAVRA --msg "<duração>"`.
5. Falhou: `AJ erro DD-PALAVRA "<mensagem curta>"` e pare.

Plantão: `AJ esperar` em segundo plano; quando sair com um job, processe e religue.
