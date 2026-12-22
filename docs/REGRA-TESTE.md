# Regra do teste de gancho (configurável)

Em `config.json`, chave `teste_gancho`. O painel não impõe a cadência: quem cumpre é a sessão que agenda, lendo este arquivo.

**Teste:**
- Vídeos **diferentes**, de 1 a 3 reels de teste por dia.
- Um por vez, espaçado ao longo do dia.
- **Nunca** o mesmo miolo com o gancho trocado.

**Promoção:** vai para o feed **todo** Reel com views acima da linha de corte. Não há teto de promovidos por dia.

| chave | padrão | o que faz |
|---|---|---|
| `videos_diferentes` | `true` | cada teste é um vídeo diferente |
| `testes_por_dia_max` | `3` | teto de testes no dia (mínimo 1) |
| `um_teste_por_vez` | `true` | espaçados, um de cada vez |
| `linha_corte_views` | `1000` | linha de corte, editável; abaixo de 500 views não é recomendado |

Leitura, 2 a 4 h depois: anote views, skip, tempo assistido e save. Skip, tempo e save são diagnóstico do gancho.

**No painel:** com `linha_corte_views` no config, o veredicto vem das views: acima da linha, **Promover** é aceito mesmo com skip alto; abaixo, pede confirmação; nada vai para Reprovados pelo skip. Sem a chave, vale a regra antiga por skip.

O painel ainda lê pastas `<card>/variacoes/` de cards antigos; isso não faz parte do método de teste.
