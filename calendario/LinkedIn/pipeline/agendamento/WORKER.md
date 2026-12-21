# LinkedIn 4 - Agendamento (mLabs)

Só card com `revisao.json` ok. Nada é agendado sem o "sim" do dono no chat.

1. Confira o canal com `list_channels` e use só o seu LinkedIn (nunca página de terceiro).
2. Mídia: `prepare_media_upload`, envie o arquivo, `get_media_upload` até ficar pronto.
3. `create_post` como RASCUNHO, texto idêntico ao `texto.md`, data e hora combinadas.
4. `get_post` para conferir canal, texto, mídia e horário.
5. Com o "sim", `update_post` para agendado. Grave `agendamento.json`:
```json
{"quando": "2026-01-15T11:00:00-03:00", "plataforma": "mlabs", "id": "<ID_DO_POST>", "status": "agendado"}
```
Nunca publicar na hora, nunca apagar post. Sem chave em arquivo.
