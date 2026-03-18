# Ollama local + Qwen para o EducAI

Guia rápido para criar um modelo especializado (sem fine-tuning completo) e conectar no backend.

## 1) Subir o serviço Ollama

Com Docker Compose:

```bash
docker compose up -d ollama
```

## 2) Baixar o modelo base

Tente primeiro Qwen 3.5:

```bash
docker compose exec ollama ollama pull qwen3.5:8b
```

Se a tag não existir no seu registry local, use fallback:

```bash
docker compose exec ollama ollama pull qwen2.5:7b
```

## 3) Criar o modelo EducAI

Arquivo já pronto neste repositório:

- `docs/implementation/ollama/Modelfile.educai-qwen`

Criação do modelo dentro do container:

```bash
docker compose exec ollama ollama create educai-qwen -f /tmp/Modelfile.educai-qwen
```

Como o arquivo está no host, copie antes para o container:

```bash
docker cp ./docs/implementation/ollama/Modelfile.educai-qwen $(docker compose ps -q ollama):/tmp/Modelfile.educai-qwen
```

## 4) Testar o modelo

```bash
docker compose exec ollama ollama run educai-qwen "Classifique: aluno confundiu numerador e denominador. Retorne JSON."
```

## 5) Conectar no backend

No arquivo `.env` da raiz (ou variáveis do serviço backend/worker):

```bash
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_MODEL=educai-qwen
OLLAMA_TIMEOUT=120
OLLAMA_TEMPERATURE=0.2
```

Depois reinicie backend + worker:

```bash
docker compose up -d --build backend worker
```

## 6) O que é “treinar” no Ollama

No Ollama, esse fluxo é especialização por **instrução de sistema + parâmetros**.
Isso melhora consistência do JSON e do domínio pedagógico, mas não altera pesos do modelo base.

Para treino real (LoRA/fine-tuning):
- Treine fora do Ollama (Unsloth/PEFT)
- Exporte adapter/modelo
- Carregue no Ollama como novo modelo

## 7) Próximo passo recomendado (EducAI)

Para melhor resultado com seus dados reais, implemente RAG:
1. Indexar conteúdos pedagógicos (BNCC, planos, gabaritos, históricos)
2. Recuperar contexto antes de chamar o Ollama
3. Enviar contexto + prompt para reduzir alucinação

## 8) Boas práticas de implementação (MVP)

### 8.1 Estratégia de modelo

- Prefira começar com especialização por `Modelfile` (SYSTEM + parâmetros) antes de fine-tuning.
- Mantenha 1 modelo base estável por ambiente (`dev`, `staging`, `prod`) para reduzir variabilidade.
- Versione os modelos com tags claras (ex.: `educai-qwen:v1`, `educai-qwen:v2`).
- Não troque versão de modelo em produção sem benchmark mínimo comparável.

### 8.2 Contrato de saída JSON

- Defina contrato rígido por tarefa (`classificação`, `reforço`, `relatório`).
- Exija sempre “APENAS JSON válido”, sem markdown e sem texto extra.
- Valide resposta com schema antes de persistir no banco.
- Em caso de parse inválido, aplique fallback (retry com prompt de correção).

Exemplo de abordagem robusta:

1. Chamada principal ao modelo
2. Tentativa de parse JSON
3. Se falhar, segunda chamada curta: “corrija para JSON válido neste schema”
4. Se falhar novamente, registrar erro + `status=error` + payload bruto em log/auditoria

### 8.3 Engenharia de prompt

- Separe prompts por objetivo (já feito em `classification.py`, `reinforcement.py`, `report.py`).
- Mantenha instruções curtas, explícitas e em formato orientado a saída.
- Inclua exemplos mínimos de saída esperada no próprio prompt.
- Evite prompts excessivamente longos para não desperdiçar contexto e latência.
- Para classificação, use temperatura baixa (`0.0–0.3`); para reforço, moderada (`0.5–0.7`).

### 8.4 RAG e contexto

- Use RAG para reduzir alucinação em conteúdo pedagógico específico da escola.
- Limite contexto recuperado por relevância (top-k) e tamanho máximo de tokens.
- Remova conteúdo redundante antes da chamada ao modelo.
- Inclua metadados no contexto (fonte, disciplina, série, data).

### 8.5 Confiabilidade operacional

- Defina timeout por chamada (já previsto: `OLLAMA_TIMEOUT=120`).
- Implemente retries com backoff exponencial em falhas transitórias.
- Trate o Ollama como recurso limitado (fila `ai` dedicada e baixa concorrência).
- Use circuit breaker simples quando houver sequência de erros para evitar cascata.

### 8.6 Performance e custo

- Cacheie respostas por hash de prompt + versão do modelo.
- Reaproveite resultados idênticos para entradas repetidas.
- Faça batch apenas quando não degradar qualidade da saída.
- Monitore latência p50/p95 por tipo de tarefa (`classificação`, `reforço`, `relatório`).

### 8.7 Segurança e privacidade

- Não envie PII desnecessária ao modelo (minimize dados pessoais no prompt).
- Aplique isolamento por tenant (`school_id`) em todas as consultas e relatórios.
- Registre somente dados necessários em `raw_llm_response`.
- Defina política de retenção e expurgo para logs e payloads de IA.

### 8.8 Qualidade e validação

- Valide qualidade em conjunto de teste fixo antes de promover versão de modelo.
- Acompanhe métricas por subgrupo (série, disciplina, tipo de resposta).
- Crie testes automáticos para:
	- parse JSON tolerante
	- schema de cada saída
	- falha de timeout/retry
	- fallback de erro
- Faça regressão de prompts quando alterar texto ou parâmetros.

### 8.9 Observabilidade

- Logue por chamada: `model`, `task_type`, `duration_ms`, `status`, `retry_count`.
- Exponha métricas mínimas:
	- `ollama_call_duration`
	- `ollama_call_errors`
	- `exam_processing_duration`
	- `active_celery_tasks`
- Inclua `correlation_id` por requisição para rastrear API -> Worker -> Ollama.

### 8.10 Versionamento e rollout

- Versione `Modelfile`, prompts e parâmetros juntos.
- Use rollout gradual (canário) quando trocar versão do modelo.
- Defina critério de rollback objetivo (ex.: aumento >20% em erro de parse).
- Documente changelog por versão com impacto esperado.

## 9) Checklist rápido de produção

- Modelo criado e tag versionada
- `.env` apontando para `OLLAMA_MODEL` correto
- Timeout/retry/circuit breaker configurados
- Validação de schema habilitada
- Cache por hash de prompt ativo
- Logs e métricas visíveis
- Teste de regressão executado
- Plano de rollback definido
