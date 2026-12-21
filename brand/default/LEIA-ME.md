# Marca padrão (neutra)

Pasta de marca que acompanha o repositório público. Contém só valores genéricos: grafite frio, um destaque verde-água, Inter (OFL) e um símbolo de traço. Serve de modelo e de ponto de partida.

## Arquivos

| Arquivo | Função |
|---|---|
| `tokens.json` | Contrato visual lido pelo painel e pelas peças (cores, tipografia, espaço, raio, sombra, traço, movimento). |
| `simbolo.svg` | Símbolo de traço (24x24, `currentColor`, traço 1.75). Troque pelo seu. |
| `LICENSE-FONTES.md` | Licença da fonte. Atualize se mudar a fonte. |

## Contrato do `tokens.json`

Os nomes das chaves são o contrato: troque os valores, nunca os nomes.

- `name`, `version`, `meta`: identificação da marca.
- `color.themes`: temas `light` e `dark`.
- `color.tokens`: cada item tem `name`, `value` e `usage`. O valor é uma cor, um par `{light, dark}`, ou referência `{outro-token}`.
  - Rampa de destaque `brand-50` a `brand-900`: a única cor de marca. Os nomes da rampa são livres; o que o painel lê são os tokens semânticos abaixo.
  - Neutros `carbon-*`, `steel-*`, `concrete-*`, `white`: base das superfícies e textos.
  - `surface-0/1/2/inverse/scrim`: fundo da página, cards, áreas internas, blocos invertidos, fundo de modal.
  - `ink`, `ink-2`, `ink-3`, `ink-disabled`, `ink-inverse*`, `ink-on-accent`, `ink-on-brand*`: textos por nível e sobre destaque.
  - `border`, `border-strong`, `border-control`, `border-inverse`: fios de 1px.
  - `accent`, `accent-hover`, `accent-soft`, `accent-ink`, `focus`, `brand-deep`, `surface-brand`: ação primária, hover, tinta, links, anel de foco.
  - `success`, `warning`, `danger`, `info` e as versões `-soft`: estados.
  - `card-*`, `cat-*`: cartões de estatística e taxonomia de categorias.
  - `selection-*`, `viz-1..6`, `viz-grid`, `viz-track`: seleção de texto e gráficos.
- `type.fonts`: arquivo e licença da fonte. `type.families`: `display`, `sans`, `mono`. `type.groups[].styles[]`: `fontSize`, `lineHeight`, `fontWeight`, `letterSpacing`, `family`. O painel usa body, label, title, headline, data e kicker.
- `spacing.tokens` (`space-*`), `radius.tokens` (`radius-*`), `shadow.tokens`, `stroke.tokens`, `motion.tokens`: escalas.

Regras de contraste a manter ao trocar a paleta: texto sobre `accent` e `surface-brand` com razão mínima 4.5:1 (WCAG AA); `accent-ink` e `focus` com 4.5:1 sobre o fundo do tema; uma só cor de destaque por tela.

## Como usar a sua marca

1. Copie a pasta: `cp -r brand/default brand/<sua-marca>`.
2. Edite os valores de `brand/<sua-marca>/tokens.json` (mantendo os nomes), troque `simbolo.svg` e a fonte, e atualize `LICENSE-FONTES.md`.
3. Aponte no `config.yaml`: `caminhos: { brand: ./brand/<sua-marca> }`.
4. Reinicie o painel. O `.gitignore` do repositório exclui `brand/*` exceto `brand/default`, então a sua marca não é publicada por engano.

Sem logo de terceiros, fotos ou emojis nesta pasta.
