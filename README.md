# Motorsport Performance Lab

Ferramenta de análise de performance e telemetria da Fórmula 1, feita em Python com a biblioteca [FastF1](https://docs.fastf1.dev/).

## Estrutura

```
motorsport-performance-lab/
├── src/motorsport_lab/     # pacote principal
│   ├── config.py           # caminhos do projeto e cache do FastF1
│   ├── data.py             # calendário, disponibilidade dos dados e carregamento de sessões
│   ├── telemetry.py        # velocidade, frenagem, acelerador, marchas, curvas e delta de tempo
│   ├── laps.py             # setores, consistência, stints, classificação × corrida (FastF1, com login)
│   ├── jolpica.py          # voltas, pit stops, classificação e resultados pela Jolpica (sem login)
│   ├── pace.py             # consistência, tendência por stint, classificação × corrida (qualquer fonte)
│   └── plotting.py         # gráficos Matplotlib (estáticos) e Plotly (interativos)
├── notebooks/              # análises (uma por tema)
├── scripts/                # utilitários (ex.: check_environment.py)
├── tests/                  # testes dos cálculos
├── data/cache/             # cache do FastF1 (fora do Git)
└── outputs/                # figuras e tabelas geradas (fora do Git; base para o Power BI)
```

## Quais análises cada módulo cobre

| # | Análise | Onde está |
|---|---|---|
| 1 | Comparação de telemetria entre pilotos | `telemetry.delta_time`, `plotting.telemetry_comparison_*` |
| 2 | Velocidade ao longo da volta | `telemetry.lap_telemetry`, `resample_on_distance` |
| 3 | Pontos de frenagem | `telemetry.braking_zones` |
| 4 | Aplicação do acelerador | `telemetry.throttle_summary` |
| 5 | Utilização das marchas | `telemetry.gear_usage` |
| 6 | Velocidade mínima nas curvas | `telemetry.corner_min_speeds` |
| 7 | Comparação de setores | `laps.sector_comparison` |
| 8 | Ganhos e perdas por curva | `telemetry.time_delta_by_corner` |
| 9 | Consistência dos pilotos | `pace.consistency_table`, `pace.stint_trend` (sem login) · `laps.consistency` (FastF1) |
| 10 | Classificação × corrida | `pace.quali_vs_race` (sem login) · `laps.quali_vs_race` (FastF1) |

### Notebooks

| Notebook | Fonte | Login F1TV |
|---|---|---|
| `01_comparacao_telemetria.ipynb` | F1 Live Timing | **Sim** |
| `02_ritmo_consistencia_jolpica.ipynb` | Jolpica-F1 | Não |
| `03_projeto01_hadjar_verstappen.ipynb` | F1 Live Timing | **Sim**: estudo completo (Projeto 01) |

## Instalação

Requer Python 3.10 ou mais recente (testado com o 3.13).

**Windows (PowerShell):**
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
```

**Linux/macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

No VS Code, selecione o interpretador `.venv` com *Python: Select Interpreter* e use o mesmo `.venv` como kernel dos notebooks.

## Acesso aos dados: login F1TV obrigatório

Desde o **FastF1 3.9**, a maior parte dos dados (tempos de volta, setores, telemetria, posição) exige uma **assinatura F1TV Access ou superior**. O calendário é público e funciona sem login.

```bash
python -m fastf1 auth f1tv --status
python -m fastf1 auth f1tv --authenticate --method browser
```

- **`browser`** (recomendado no PC): exige a extensão indicada em <https://f1login.fastf1.dev>.
- **`password`**: lê as variáveis de ambiente `F1_USERNAME` e `F1_PASSWORD`. Se elas não existirem, o FastF1 pede os dados no terminal. Veja o `.env.example`. **Nunca versione credenciais.**
- O token fica na pasta de dados do usuário, fora do projeto, e vale **cerca de 4 dias**.

**Sem login, o FastF1 não para com erro.** Ele avisa e continua sem os dados. A função `data.load_session` detecta isso e mostra uma mensagem clara.

## Cache

`config.setup_cache()` ativa o cache do FastF1 em `data/cache/`. Depois do primeiro download, as sessões carregam do disco. Para liberar espaço, basta apagar a pasta.

## Disponibilidade das temporadas

- Os dados de uma sessão só são publicados depois que ela termina. `data.session_status()` estima se já devem estar disponíveis, usando uma margem conservadora do projeto, que **não é oficial**.
- A cobertura e a qualidade dos dados variam por temporada e por sessão. Confirme sempre o que de fato foi carregado.

## Princípios de análise

1. **Dados observados × hipóteses:** canais e métricas calculadas são observações. Explicações sobre a causa (aerodinâmica, motor, pneus, estilo) são hipóteses e devem aparecer como tal.
2. **Limites dos dados:** `Brake` é on/off, não pressão. A amostragem é de poucos Hz. `Distance` é calculada integrando a velocidade.
3. **Reprodutibilidade:** os filtros de voltas estão documentados em `laps.clean_laps`.

## Testes

```bash
pytest
```

Os testes usam telemetria **sintética**, com resultado conhecido, só para validar a matemática.

## LIMITLINE · Projeto 01 (Hadjar × Verstappen)

Identidade visual em `brand/` (veja `brand/README.md`). Entregáveis em `deliverables/projeto01/`:

```bash
python scripts/projeto01_figuras.py      # gráficos no estilo LIMITLINE (tema escuro e claro)
python scripts/projeto01_instagram.py    # carrossel de 6 slides 1080×1350 (precisa de Node + Playwright)
python scripts/projeto01_relatorio.py    # relatório técnico em HTML
```

Todos os números saem das tabelas geradas pelo notebook 03; nenhum é digitado à mão.
