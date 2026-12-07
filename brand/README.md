# LIMITLINE · identidade visual

**Performance, Explained by Data.**

## Símbolo: A · Apex Line

Um "L" (o limite da pista, a zebra interna) e uma curva que toca o canto, como a trajetória toca o ápice.
Para regenerar todos os arquivos: `python brand/build_logos.py`.

| Arquivo | Uso |
|---|---|
| `logo/avatar-escuro.svg` | foto de perfil (Instagram, LinkedIn) |
| `logo/logo-horizontal-escuro.svg` / `-claro.svg` | cabeçalho de site, relatório, posts |
| `logo/logo-vertical-escuro.svg` / `-claro.svg` | capa, apresentação |
| `logo/simbolo-*.svg` | o símbolo sozinho (com fundo, transparente ou em uma cor) |
| `logo/logo-horizontal-mono-*.svg` | uma cor só: marca-d'água, gravação |

O texto dos logos é convertido em contorno, então o SVG fica igual em qualquer computador.

## Cores

| Nome | Hex | Uso |
|---|---|---|
| Graphite | `#101418` | fundo principal |
| White | `#F4F5F6` | texto principal, fundo do relatório |
| Limit Lime | `#B7F34A` | destaque: número principal, setor em foco, curva do símbolo |
| Telemetry Gray | `#687583` | barras e elementos neutros (não usar em texto pequeno) |

Ajustes de acessibilidade (contraste WCAG):

| Hex | Por quê |
|---|---|
| `#8A96A3` | cinza para **texto pequeno** sobre o grafite (6,14:1). O Telemetry Gray dá só 3,93:1 |
| `#4F5A66` | cinza para texto pequeno sobre o branco |
| `#5E8C12` | verde do símbolo e dos destaques sobre fundo **claro** (o Limit Lime some no branco) |

Cores dos pilotos nos gráficos (par validado para daltonismo, mesmo peso visual, nenhum piloto "destacado"):
fundo escuro `#7AAD22` × `#3F95EC`; fundo claro `#5E8C12` × `#1F6FC9`.
O tema do Matplotlib está em `src/motorsport_lab/brand.py`.

## Tipografia

- **Space Grotesk** (700): títulos e o nome LIMITLINE.
- **Inter**: texto corrido.
- **IBM Plex Mono**: números, tempos, rótulos de dados.

Os arquivos de fonte estão em `fonts/` (licença SIL Open Font License).
