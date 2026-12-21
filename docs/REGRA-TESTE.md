# Regra do teste de gancho (configurável)

Em `config.json`, chave `teste_gancho.modo`. O painel não impõe a cadência: quem cumpre é a sessão que agenda, lendo este arquivo.

| modo | como funciona |
|---|---|
| `um_por_vez` (padrão) | um reel de teste por vez, espaçado; no máximo `max_vencedores_dia` (1) promovido ao feed por dia |
| `videos_diferentes` (alternativa) | de 1 a 3 reels de teste por dia, sempre vídeos diferentes; nunca 3 variações do mesmo vídeo |

Leitura do teste, 2 a 4 h depois: skip abaixo de 60% promove; 60 a 70% segue vivo (decida pelo save); acima de 75% está morto; 70 a 75% fica a critério do dono.

Variações dentro do card (`<card>/variacoes/G1..G5/`) são opcionais e só ativam se a pasta existir.
