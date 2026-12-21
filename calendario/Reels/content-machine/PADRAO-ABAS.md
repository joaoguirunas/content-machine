# Padrão de abas do Content Machine

Regra única para as abas Processo e Planejamento, e para qualquer aba nova. Visual: `docs/design-system/` (carbono, Montserrat, cards planos com fio de 1px, ícones de traço, sem emoji, Azul Elétrico uma vez por tela).

## Onde mora cada coisa
| O quê | Arquivo |
|---|---|
| Kit (CSS `.ab-*`, ícones, componentes, ilustrações), aba Processo | `processo.js` (carrega primeiro, expõe `window.CMABAS`) |
| Aba Planejamento (Semana, Mês, Ideias) e o texto da Estratégia | `estrategia.js` |
| Todo texto específico: fichas, gates, pendências, histórico, formatos e ideias do Planejamento | `processo-dados.json` (GET `/processo-dados`, relido a cada 30 s) |
| Nome e handle | `window.CM_CONFIG` (`cm-config.js`); no JSON use `{nome}` e `{handle}` |
| Números ao vivo | `D`, o `/api` que o `index.html` já relê a cada 3 s |

Motivo do kit estar em `processo.js`: o servidor só entrega os arquivos da lista `ESTATICOS` (`servidor.py`); um `abas.css` novo cairia no `index.html`. Se a lista ganhar `abas.css` e `abas.js`, o kit pode sair daqui sem mudar nada no resto.

## Estrutura de página (sempre nesta ordem)
1. **Cabeçalho** (`K.cabecalho`): kicker `handle · área`, `h1`, lead de até 2 linhas, linha de meta com seletor (`K.seg`) e selo ao vivo (`K.vivo`).
2. **Atalhos**: índice lateral `.ab-indice` (só em tela larga) e a mesma lista em faixa `.ab-chips` abaixo de 1100 px.
3. **Faixa de números** (`.ab-kpis`): 4 a 6 contadores, rótulo em caixa alta, zero em cinza.
4. **Seções** `.ab-sec`: `h2` + `.ab-sub` de uma frase + conteúdo. Etiqueta `.ab-tag` ao lado do título diz a origem (ao vivo, editável em ...).
5. Material antigo vai em `<details class="ab-det">` recolhido, nunca na vista principal.

## Componentes
Cartão `.ab-card` (fio 1px, raio 8, sem sombra) · ficha de etapa `.ab-ficha` · nó do fluxo `.ab-no` (borda grossa = você aprova, fina = segue sozinho, tracejada = sem aprovação ou fim) · selo `.ab-selo` · chip `.ab-chip` (abre o card) · botão `.ab-btn` · tabela `.ab-tabela` (rolagem própria) · lista `.ab-lista` · estados `K.estado('vazio'|'erro'|'carregando')`.

## Ficha de etapa (idêntica em todos os formatos)
Ilustração SVG própria + campos, sempre estes rótulos e esta ordem: Objetivo · O que entra · O que sai · Quem faz · Ferramenta · Critério de passagem · Quem aprova · Tempo típico · Custo e risco · Se voltar. Rodapé com os cards da etapa (ao vivo). Campo sem sentido recebe "Não se aplica", nunca some.

Ilustração: molde 640 x 360, três zonas (ENTRA, centro com a ferramenta, SAI em acento), traço 2, um motivo central por etapa (`MOTIVO` em `processo.js`), `role="img"` com `<title>` e `<desc>`. Cada etapa descreve a sua em `ilu` no JSON: `{i, il, core, o, ol, centro}`.

## Tipografia e espaçamento
Montserrat; h1 32/40 Medium (26/34 abaixo de 700 px); h2 22/28; h3 15/22; corpo 14/22; kicker e rótulos 10 a 11 px, 500, caixa alta, tracking .08 a .10em; números com `tabular-nums`. Grade de 8: seções separadas por 56, blocos por 24, interno de cartão 24 (16 no celular).

## Estados
- **Carregando**: linhas `.ab-skel` com `role="status"`.
- **Vazio**: ícone de traço, frase do que falta e como preencher (borda tracejada).
- **Erro**: borda de aviso, o que falhou, botão "Tentar de novo". A parte escrita continua visível quando só o `/api` falha.

## Responsivo
- Acima de 1100 px: índice lateral (208) + conteúdo (até 1080; 1240 no Planejamento).
- Até 1100: uma coluna, índice vira faixa de chips.
- Até 900: ilustração sobre os campos. Até 700: campos em 1 coluna, fluxo em coluna com setas para baixo, mês vira agenda.
- Teste obrigatório: 943 px, 1440 px e 375 px, sem rolagem horizontal na página.

## Acessibilidade
Landmarks (`main role=tabpanel`, `nav` com `aria-label`); seletor de formato é `nav` com `aria-current`; foco visível 2px; alvo mínimo 36px; nada só por cor (formato do post = rótulo + estilo da linha; aprovação = rótulo + borda); `prefers-reduced-motion` desliga rolagem suave e animações.

## Rotas
`#processo[/reels|carrosseis|linkedin[/etapa]]` · `#plano[/semana|mes|ideias|estrategia]`. O antigo `#estrategia` abre a Estratégia; o antigo `#planejamento` segue sendo o calendário dentro de Produção. A aba ativa sempre segue o hash (`abaAtual` lê só o primeiro segmento).

## Atualização ao vivo
Montar a página uma vez; depois só atualizar contadores e listas pelos `data-cont`, `data-chips`, `data-vivo` com comparação de HTML (`setHtml`), para não perder rolagem nem `<details>` aberto.
