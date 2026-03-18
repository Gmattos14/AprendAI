# EducAI-MVP

Plataforma SaaS de assistente educacional com IA para análise de provas, classificação de erros cognitivos e geração de exercícios de reforço personalizados.

## Arquitetura

```
┌──────────┐     ┌──────────┐     ┌─────────┐     ┌────────┐
│ Frontend │────▶│ Backend  │────▶│  Redis  │────▶│ Worker │
│ Next.js  │     │ FastAPI  │     │ Broker  │     │ Celery │
└──────────┘     └────┬─────┘     └─────────┘     └───┬────┘
                      │                                │
                 ┌────▼─────┐                    ┌─────▼────┐
                 │PostgreSQL│                    │  Ollama  │
                 │   16     │                    │ qwen3.5  │
                 └──────────┘                    └──────────┘
```

## Pré-requisitos

- Docker & Docker Compose v2
- (Opcional) Python 3.11+ e Node.js 20+ para desenvolvimento local
- 4GB+ RAM livre para Ollama

## Quick Start

```bash
# 1. Clone e configure
cp .env.example .env

# 2. Suba os serviços
make up

# 3. Baixe o modelo Ollama
make pull-model

# 4. Execute as migrações
make migrate

# 5. Acesse
# Frontend: http://localhost:3000
# Backend:  http://localhost:8000/docs
```

## Comandos Disponíveis

| Comando | Descrição |
|---------|-----------|
| `make up` | Sobe todos os serviços |
| `make down` | Para todos os serviços |
| `make build` | Build principal: lint+build frontend e build dos containers |
| `make logs` | Ver logs (follow) |
| `make migrate` | Executar migrações |
| `make migrate-gen msg="..."` | Gerar migração |
| `make test` | Rodar testes backend |
| `make test-cov` | Testes com cobertura |
| `make lint` | Lint do código |
| `make pull-model` | Baixar modelo Ollama |

## Desenvolvimento Local

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # ou .venv\Scripts\activate no Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Worker

```bash
cd backend
celery -A app.workers.celery_app worker --loglevel=info --queues=default,ai
```

## Testes

```bash
cd backend
python -m pytest -v
```

Os testes utilizam SQLite in-memory e mocks para Ollama, sem necessidade de serviços externos.

## Guia Ollama + Qwen

Para especializar o modelo local no contexto do EducAI, consulte:

- `docs/implementation/ollama/README.md`
- `docs/implementation/ollama/Modelfile.educai-qwen`

## AI System (SPEC.md)

Executa o ciclo autonomo de melhoria de codigo com sociedade de agentes,
busca em arvore e validacao em sandbox.

### 1. Suba o Ollama e baixe o modelo

```bash
ollama pull qwen3.5:latest
```

### 2. Rode o sistema autonomo

```bash
cd backend
python scripts/run_ai_system.py "melhorar performance do backend"
```

### 3. Exemplo com modelo explicito

```bash
cd backend
python scripts/run_ai_system.py "reduzir complexidade do servico de relatarios" --model qwen3.5:latest
```

### 4. Rodar sem Ollama (fallback)

```bash
cd backend
python scripts/run_ai_system.py "melhorar performance do backend" --no-ollama
```

Os experimentos sao gravados em `.ai_system/experiments.jsonl` por padrao.

### 5. Gerar output em formato PRD (handoff para outro agente)

Para produzir um PRD com a melhor sugestao, boas praticas e plano seguro de execucao:

```bash
cd backend
python scripts/run_ai_system.py "melhorar performance do backend" --export-prd
```

Saida padrao:
- `.ai_system/handoffs/<task_id>.prd.md`

Para caminho customizado:

```bash
cd backend
python scripts/run_ai_system.py "melhorar performance do backend" --export-prd --prd-path .ai_system/handoffs/meu_handoff.prd.md
```

### 5. Como adicionar mais objetivos

O planner usa um catalogo de objetivos em `backend/ai_system/objectives_catalog.py`.

Para adicionar um novo objetivo:

1. Adicione um novo `ObjectiveProfile` em `OBJECTIVE_PROFILES`.
2. Defina:
   - `keywords`: termos que disparam esse perfil
   - `core_title`: titulo da subtask principal
   - `core_success_criteria`: criterio de sucesso da subtask principal

Exemplo:

```python
ObjectiveProfile(
     keywords=("cost", "custo", "cloud"),
     core_title="Reduce infrastructure cost for critical workloads",
     core_success_criteria="Runtime cost per run decreases without regressions",
)
```

## Estrutura do Projeto

```
├── backend/
│   ├── app/
│   │   ├── api/          # Endpoints REST
│   │   ├── core/         # Config, segurança, exceções
│   │   ├── db/           # Modelos e sessão do banco
│   │   ├── schemas/      # Pydantic schemas
│   │   ├── services/     # Lógica de negócio
│   │   └── workers/      # Celery tasks e prompts
│   ├── alembic/          # Migrações
│   └── tests/            # Testes pytest
├── frontend/
│   └── src/
│       ├── app/          # Páginas (Next.js App Router)
│       ├── components/   # Componentes React
│       ├── hooks/        # Custom hooks (SWR)
│       ├── lib/          # Utilitários
│       └── types/        # TypeScript interfaces
├── docker-compose.yml
├── Makefile
└── .env.example
```

## Fluxo Principal

1. **Professor** faz cadastro/login
2. **Cria turma** e cadastra alunos
3. **Envia prova** (PDF, imagem ou CSV)
4. **Worker** processa: extrai texto → classifica erros → gera reforço
5. **IA (Ollama)** analisa cada erro e gera exercícios personalizados
6. **Relatórios**: por prova, por aluno (mapa cognitivo) e por turma

## Categorias de Erro

| Categoria | Descrição |
|-----------|-----------|
| Conceitual | Erro de conceito matemático/lógico |
| Cálculo/Operacional | Erro em operações numéricas |
| Interpretação/Leitura | Erro de compreensão do enunciado |
| Desatenção | Erro por descuido |
| Correto | Resposta correta |

## Licença

MIT
