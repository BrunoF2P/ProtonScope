# Relatorios JSON

## Formato padrao das respostas

Cada item do arquivo JSON segue, em geral, esta estrutura:

```json
{
  "app": {
    "steam": {
      "appId": "string"
    },
    "title": "string"
  },
  "responses": {
    "answerToWhatGame": "string",
    "appSelectionMethod": "string",
    "installs": "yes|no",
    "protonVersion": "string",
    "type": "string",
    "verdict": "yes|no",
    "notes": {
      "extra": "string",
      "verdict": "string"
    }
  },
  "timestamp": 0,
  "systemInfo": {
    "cpu": "string",
    "gpu": "string",
    "gpuDriver": "string",
    "kernel": "string",
    "os": "string",
    "ram": "string",
    "steamRuntimeVersion": "string",
    "xWindowManager": "string"
  }
}
```

Observacoes:
- Campos podem variar entre registros.
- Alguns subcampos em `responses` podem nao existir em todos os itens.
- `timestamp` e um Unix timestamp (segundos).

## Notas de compatibilidade historica

Essas notas sao uteis e importantes para analise de series historicas.

### Mudanca de estrutura em fevereiro de 2022

A partir da exportacao de marco/2022 (mudanca aplicada em 18/02/2022):

- `responses.variant` passou a ser formalizado como um destes valores:
  - `experimental` | `ge` | `native` | `notListed` | `official` | `older`
- `responses.protonVersion` passou a aparecer somente quando `variant = older`.
- `responses.type` deixou de ser exportado (antes podia ser `steamPlay` ou `tinker`).
- O campo `flow` foi removido da exportacao.
- Novos campos possiveis em `responses`:
  - `customProtonVersion?`
  - `launchOptions?`
  - `triedOob?`
  - `tinkerOverride?`
  - `verdictOob?`

Implicacoes praticas:
- Nao assumir que `protonVersion` existe em todos os registros.
- Nao depender de `type` para consultas novas; use `variant` e outros campos de `responses`.
- Em consultas multi-ano, trate campos opcionais com fallback.

### Mudanca de questionario em outubro de 2019

O fluxo de contribuicao mudou em 28/10/2019 e alterou a estrutura dos exports a partir de 02/12/2019.

Implicacao pratica:
- Para montar historico completo, combine os dados com a ultima exportacao anterior a essa mudanca.

## Fluxo de trabalho do projeto

Objetivo: transformar o JSON bruto em dados publicos, rapidos e faceis de consumir no frontend.

Prioridade de ingestao:
- Sempre usar o snapshot mais recente publicado em `BrunoF2P/protondb-data`, pois ele ja contem o historico acumulado atualizado.
- O ETL baixa automaticamente o ultimo `reports_*.tar.gz`, extrai o JSON e materializa em `data/raw/latest/reports_piiremoved.json`.

### Quando usar Polars vs DuckDB

Use Polars quando:
- Precisar limpar e normalizar JSON aninhado.
- Precisar fazer flatten de campos e tratar dados faltantes.
- O pipeline principal estiver em Python.

Use DuckDB quando:
- Precisar rodar consultas analiticas pesadas em SQL.
- Precisar fazer agregacoes grandes com bom desempenho.
- Quiser gerar tabelas resumidas de forma rapida.

Regra pratica:
- Polars = ETL e preparacao de dados.
- DuckDB = analytics SQL em lote.
- Postgres = banco final para API publica.

### Fluxo proposto (fim a fim)

1. Ingestao
- Ler o arquivo JSON bruto.
- Validar schema minimo esperado (`app`, `responses`, `systemInfo`, `timestamp`).

2. Normalizacao com Polars
- Extrair campos principais (`appId`, `title`, `verdict`, `variant`, `os`, `gpu`, `timestamp`).
- Criar colunas derivadas (`month`, `year`, `success_flag`).
- Tratar campos opcionais com fallback (`missing`).

3. Agregacoes com DuckDB
- Gerar tabelas de resumo por mes, app, OS e GPU.
- Calcular metricas como volume, taxa de sucesso e tendencias.

4. Persistencia no Postgres
- Carregar tabelas normalizadas e agregadas.
- Criar indices para leitura rapida da API.

5. API publica (Python/FastAPI)
- Expor apenas endpoints de leitura.
- Servir dados agregados para evitar consultas pesadas no frontend.

6. Frontend (Next.js)
- Consumir endpoints da API.
- Mostrar dashboard com filtros e visualizacoes de tendencia/ranking.

7. Atualizacao recorrente
- Reprocessar dados em job agendado.
- Recalcular agregados e atualizar cache.

### Entregaveis da primeira versao

- Resumo geral do dataset.
- Evolucao mensal de reports e verdict.
- Top apps por volume.
- Taxa de sucesso por app (com minimo de amostra).
- Distribuicao por OS e GPU.

## Implementacao inicial (MVP)

### Criacao oficial de projetos Next com Bun

Para novos frontends Next, usar o fluxo oficial:

```bash
bun create next-app@latest my-app --yes
cd my-app
bun dev
```

No repositorio atual, o frontend ja foi adaptado para Bun em `web/`.

Estrutura criada no repositorio:

- `api/`: API publica em Python/FastAPI (somente leitura).
- `etl/`: pipeline de dados com Polars + DuckDB + carga para Postgres.
- `infra/postgres/init/`: schema inicial do banco.
- `web/`: frontend Next.js para visualizacao dos relatorios.
- `docker-compose.yml`: orquestracao local de todos os servicos.

### Como subir localmente

### Modo nativo (sem Docker, recomendado para desenvolvimento rapido)

1. Subir somente o Postgres via container:

```bash
docker compose up -d postgres
```

2. Rodar API localmente:

```bash
cd api
uv sync
DATABASE_URL=postgresql+psycopg://reports:reports@localhost:5432/reports ./.venv/bin/fastapi dev app/main.py --host 0.0.0.0 --port 8000
```

3. Em outro terminal, rodar frontend localmente:

```bash
cd web
bun install
API_BASE_URL=http://localhost:8000 NEXT_PUBLIC_API_BASE_URL=http://localhost:8000 bun dev -- --port 3000
```

4. Em outro terminal, rodar ETL localmente:

```bash
cd etl
uv sync
PROTONDB_REPO=BrunoF2P/protondb-data \
PROTONDB_BRANCH=master \
NORMALIZED_PARQUET_PATH=/home/bruno/Documentos/Teste/data/reports_normalized.parquet \
AGGREGATED_PARQUET_PATH=/home/bruno/Documentos/Teste/data/reports_aggregated.parquet \
DATABASE_URL=postgresql://reports:reports@localhost:5432/reports \
./.venv/bin/python src/fetch_latest_snapshot.py && \
./.venv/bin/python src/normalize_to_parquet.py && \
./.venv/bin/python src/aggregate_with_duckdb.py && \
./.venv/bin/python src/load_to_postgres.py
```

Opcional para fixar um pacote especifico:

```bash
REPORT_ARCHIVE_NAME=reports_mar1_2026.tar.gz ./.venv/bin/python src/fetch_latest_snapshot.py
```

5. Acessar:

- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- Dashboard: http://localhost:3000

### Modo Docker completo

1. Subir banco + API + frontend:

```bash
docker compose up -d --build postgres api web
```

2. Rodar o ETL para gerar Parquet normalizado e carregar agregados no Postgres:

```bash
docker compose run --rm etl
```

O servico `etl` ja executa automaticamente:
1) `src/fetch_latest_snapshot.py`
2) `src/normalize_to_parquet.py`
3) `src/aggregate_with_duckdb.py`
4) `src/load_to_postgres.py`

Para desenvolvimento local do ETL com uv:

```bash
cd etl
uv sync
uv run python src/normalize_to_parquet.py
uv run python src/aggregate_with_duckdb.py
uv run python src/load_to_postgres.py
```

Quando alterar dependencias em `etl/pyproject.toml`:

```bash
cd etl
uv lock
uv sync
```

3. Acessar os servicos:

- API health: http://localhost:8000/health
- API summary: http://localhost:8000/api/v1/stats/summary
- Dashboard web: http://localhost:3000

### Endpoints iniciais da API

- `GET /api/v1/stats/summary`
- `GET /api/v1/stats/monthly?limit=120&offset=0`
- `GET /api/v1/stats/monthly?limit=120&offset=0&from_month=2024-01&to_month=2026-03`
- `GET /api/v1/stats/apps/top?limit=20&offset=0&sort_by=total_reports&sort_dir=desc`
- `GET /api/v1/stats/apps/best?limit=20&offset=0&min_reports=50&sort_by=success_rate&sort_dir=desc`
- `GET /api/v1/stats/os/top?limit=20&offset=0&sort_by=total_reports&sort_dir=desc`
- `GET /api/v1/stats/os/best?limit=20&offset=0&min_reports=200&sort_by=success_rate&sort_dir=desc`
- `GET /api/v1/stats/os/compare?left_os=Arch%20Linux&right_os=SteamOS%20Holo`
- `GET /api/v1/stats/gpu/top?limit=20&offset=0&sort_by=total_reports&sort_dir=desc`
- `GET /api/v1/stats/benchmark?os_name=Arch%20Linux&gpu_name=NVIDIA%20GeForce%20RTX%203060`
- `GET /api/v1/stats/recommendation?profile=balanced&min_reports=500`
- `GET /api/v1/stats/insights?min_reports=500`

Para endpoints paginados (`/monthly`, `/apps/top`, `/apps/best`, `/os/top`, `/os/best`, `/gpu/top`), o retorno agora usa envelope com metadados:

```json
{
  "items": [ ... ],
  "pagination": {
    "total": 1234,
    "limit": 20,
    "offset": 40,
    "next_offset": 60
  }
}
```

### Testes da API

No diretorio `api/`:

```bash
uv sync --extra dev
./.venv/bin/python -m pytest -q
```

### FastAPI docs

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Desenvolvimento local da API (guia oficial FastAPI)

No diretorio `api/`, os comandos recomendados sao:

```bash
fastapi dev app.main:app
```

Com uv (gerenciamento Python recomendado neste projeto):

```bash
uv sync
./.venv/bin/fastapi dev app/main.py
```

Quando alterar dependencias no `api/pyproject.toml`, atualize o lockfile:

```bash
uv lock
uv sync
```

Para execucao de producao:

```bash
fastapi run app.main:app
```

Com uv:

```bash
./.venv/bin/fastapi run app/main.py
```

Nota sobre `fastapi[standard]`:
- O trecho `[standard]` instala dependencias opcionais oficiais do FastAPI.
- Isso inclui componentes necessarios para comandos como `fastapi run` e `fastapi dev` funcionarem de forma completa.

### API com hot-reload via Docker Compose

Para desenvolvimento com reload automatico da API:

```bash
docker compose --profile dev up -d --build postgres api-dev
```

Neste modo, a API dev fica em:

- http://localhost:8001/health
- http://localhost:8001/docs

Como a pasta `api/` e montada no container, qualquer alteracao no codigo recarrega automaticamente.

### Stack dev completo (API + Web com hot-reload)

Para subir backend e frontend em modo desenvolvimento:

```bash
docker compose --profile dev up -d --build postgres api-dev web-dev
```

URLs em modo dev:

- API dev: http://localhost:8001
- Docs API dev: http://localhost:8001/docs
- Web dev (Next/Bun): http://localhost:3001

Nesse modo, alteracoes em `api/` e `web/` sao recarregadas automaticamente.

### Estrutura da API (organizada)

- `api/app/main.py`: inicializacao da aplicacao, CORS e registro de rotas.
- `api/app/api/router.py`: agregador de routers.
- `api/app/api/routes/`: endpoints por dominio (`health`, `stats`).
- `api/app/schemas/`: modelos Pydantic de request/response.
- `api/app/services/`: camada de consultas ao banco.
- `api/app/core/config.py`: configuracoes via variaveis de ambiente.

### Fluxo de dados em execucao

1. JSON bruto em `reports_mar1_2026/reports_piiremoved.json`.
2. Polars gera `data/reports_normalized.parquet`.
3. DuckDB gera `data/reports_aggregated.parquet`.
4. ETL carrega tabelas de leitura rapida no Postgres.
5. API serve os agregados e o Next renderiza os dashboards.
