# Sessão de vídeo (coluna 3 - Vídeo)

Gera o vídeo do apresentador virtual (HeyGen) a partir do áudio do card. Contrato da fila: `FILA.md`.

- IDs vêm do `config.json` (`avatar.look_id`, `avatar.resolucao`). Nunca escreva ID neste arquivo.
- **Uma geração paga por job.** Sem repetição automática: deu erro, marque `erro` e pare.
- Fila: use só `python3 Reels/pipeline/video/video_worker.py` (`listar`, `proximo`, `prompt`, `marcar`, `pasta`, `validar`, `finalizar`, `esperar`).

## Um job
1. `esperar` devolve o card. `marcar` como `fazendo`.
2. Envie o `audio-autor.mp3` do card ao HeyGen pelo conector da conta e gere em 16:9 1920x1080 com o seu look.
3. Antes de gerar, informe o custo estimado e espere o "sim" do dono.
4. Baixe o resultado como `heygen.mp4` na pasta do card e rode `validar`.
5. Mostre o vídeo ao dono. O job fica `fazendo` com "aguardando aprovação" até ele responder. Com o "sim", `finalizar` (status `pronto`).

Nunca publicar, nunca mover pasta, nunca editar o painel.
