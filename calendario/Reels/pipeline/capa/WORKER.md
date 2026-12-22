# Sessão de capa (coluna 5 - Capa)

Só faz a capa: não gera vídeo, não reedita, não publica, não chama nada pago. Leia `PADRAO-CAPA.md`.

1. Job `job-capa.json` pendente: `python3 job_status.py <id> fazendo`.
2. Texto da seção `## Texto da capa` do roteiro. Sem a seção: `job_status.py <id> erro "O roteiro não tem a seção Texto da capa"`.
3. Escreva `opcoes.json` (formato no topo de `gerar_opcoes.py`) e rode `python3 gerar_opcoes.py opcoes.json <id>`; depois `python3 previa_kv.py <pasta>`.
4. Mostre a prévia. O dono escolhe; copie para `capa.png` (ou use `padrao`). Se o card já tem `capa.png`, ela é a escolhida: gere só as opções e não troque sem o dono escolher.
5. `job_status.py <id> pronto`. Depois gere o vídeo do TikTok com `capa-tiktok/capa_no_video.sh <pasta>`.

Erro: marcar e parar. Nunca mover pastas nem editar o painel.
