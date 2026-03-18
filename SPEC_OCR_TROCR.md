# SPEC Técnica — OCR de Escrita Infantil com TrOCR
## Projeto: AprendeAI (Backend)
## Versão: 1.0
## Base: PRD OCR TrOCR (2026-03-04)

---

## 1) Objetivo da entrega

Substituir o OCR de imagem no pipeline de processamento de provas (`pytesseract`) por TrOCR (`microsoft/trocr-base-handwritten` por padrão), mantendo compatibilidade com o fluxo atual (classificação + reforço) e fallback configurável para Tesseract durante rollout.

---

## 2) Escopo funcional

### Inclui
- OCR de arquivos de imagem via TrOCR no worker.
- Pré-processamento de imagem com OpenCV (configurável por flags).
- Feature flag para escolher provider de OCR (`trocr`/`tesseract`).
- Trilho de treino/eval offline com CER/WER para dataset próprio.
- Testes automatizados para fluxo de worker com OCR mockado.

### Não inclui
- Alterações no fluxo pedagógico de classificação LLM (prompts/regras de classificação).
- Alterações de schema de domínio sem necessidade direta de OCR.
- Remoção definitiva de Tesseract antes da validação em produção.

---

## 3) Arquitetura técnica

### 3.1 Fluxo de inferência (produção)
1. Upload cria `exam` e dispara `process_exam_task`.
2. `process_exam_task` identifica `file_type=image`.
3. Se `OCR_PROVIDER=trocr`, aplica preprocess (quando habilitado) e chama `TrOCRService.extract_text(...)`.
4. Se falhar e fallback estiver habilitado, usa Tesseract.
5. Texto extraído segue para pipeline atual (classificação e reforço).

### 3.2 Fluxo de treino (offline)
1. Preparar dataset interno em formato `images/ + metadata.csv`.
2. Fine-tuning com `VisionEncoderDecoderModel + TrOCRProcessor`.
3. Avaliar com CER/WER.
4. Publicar checkpoint validado e apontar `TROCR_MODEL_PATH`.

---

## 4) Contratos e componentes

## 4.1 Serviço de OCR

**Arquivo novo:** `backend/app/services/trocr_service.py`

### Interface
```python
class TrOCRService:
    def extract_text(self, image_path: str) -> str: ...
    def extract_text_from_bytes(self, image_bytes: bytes) -> str: ...
```

### Responsabilidades
- Carregamento lazy e cache de:
  - `TrOCRProcessor`
  - `VisionEncoderDecoderModel`
- Seleção de device (`cuda` quando disponível, senão `cpu`).
- Geração com parâmetros configuráveis (`max_new_tokens`, `num_beams`).
- Timeout lógico e erro tipado para retry da task.
- Log estruturado de latência, provider e falhas.

## 4.2 Serviço de pré-processamento

**Arquivo novo:** `backend/app/services/image_preprocess_service.py`

### Interface
```python
def preprocess_for_ocr(image_bytes: bytes) -> bytes: ...
```

### Pipeline
- `BGR2GRAY`
- Denoise (`medianBlur` ou `GaussianBlur`)
- Contraste (`CLAHE`/`equalizeHist`)
- Binarização (`adaptiveThreshold` ou Otsu)
- Resize/padding mantendo proporção

### Observação
- Todas as etapas devem ser controladas por flags de configuração.

---

## 5) Configuração (env/settings)

**Arquivo a modificar:** `backend/app/core/config.py`

Adicionar campos:
- `OCR_PROVIDER: str = "trocr"`  # `trocr` | `tesseract`
- `OCR_FALLBACK_TO_TESSERACT: bool = True`
- `OCR_PREPROCESS_ENABLED: bool = True`
- `OCR_PREPROCESS_DENOISE: bool = True`
- `OCR_PREPROCESS_CLAHE: bool = True`
- `OCR_PREPROCESS_BINARIZE: bool = True`
- `TROCR_MODEL_ID: str = "microsoft/trocr-base-handwritten"`
- `TROCR_MODEL_PATH: str | None = None`
- `TROCR_DEVICE: str = "cuda"`
- `TROCR_MAX_NEW_TOKENS: int = 128`
- `TROCR_NUM_BEAMS: int = 4`
- `TROCR_TIMEOUT_SECONDS: int = 30`

Regra de precedência do modelo:
1. Se `TROCR_MODEL_PATH` definido, usar checkpoint local.
2. Caso contrário, usar `TROCR_MODEL_ID`.

---

## 6) Plano por arquivo (criar/modificar)

## 6.1 Arquivos a MODIFICAR

| Arquivo | Tipo de mudança | O que será modificado |
|---|---|---|
| `backend/requirements.txt` | Dependências | Incluir `torch`, `transformers`, `tokenizers`, `datasets`, `evaluate`, `jiwer`, `opencv-python-headless`, `accelerate` |
| `backend/app/core/config.py` | Configuração | Novas envs de OCR/TrOCR/preprocess/fallback |
| `backend/app/workers/tasks/process_exam.py` | Pipeline OCR | Trocar OCR de imagem por provider selecionável; integrar `TrOCRService`; fallback opcional para Tesseract |
| `backend/app/services/file_service.py` | Upload validation | (Opcional) aceitar MIME adicional de imagem (`image/jpg`, `image/webp`) se necessário |
| `backend/Dockerfile` | Runtime backend/worker | Instalar libs de sistema para OpenCV headless e manter suporte ao fallback legado |
| `docker-compose.yml` | Infra local | Variáveis de ambiente OCR no backend/worker; bloco opcional de GPU para worker |
| `backend/tests/test_workers.py` | Testes worker | Novos cenários de image OCR via mock (sucesso TrOCR, fallback, falha geral) |
| `README.md` | Documentação operacional | Setup de inferência TrOCR, env vars, fallback, treino e avaliação |

## 6.2 Arquivos a CRIAR

| Arquivo | Objetivo | Conteúdo esperado |
|---|---|---|
| `backend/app/services/trocr_service.py` | Cliente de inferência TrOCR | Classe `TrOCRService`, lazy load, device fallback, geração e decode |
| `backend/app/services/image_preprocess_service.py` | Preprocess de OCR | Função `preprocess_for_ocr` com OpenCV e flags |
| `backend/app/workers/tasks/train_trocr.py` | Orquestração assíncrona treino | Task Celery para disparar/acompanhar treino offline |
| `backend/scripts/prepare_trocr_dataset.py` | Preparação de dataset | Conversão para `metadata.csv` + split train/validation/test |
| `backend/scripts/train_trocr.py` | Fine-tuning | CLI com `Seq2SeqTrainer`, checkpoints e best model |
| `backend/scripts/evaluate_trocr.py` | Avaliação OCR | Cálculo e emissão de CER/WER |
| `backend/tests/test_trocr_service.py` | Testes unitários de OCR | Mock de `processor/model`, validação de decode/erro/timeout |
| `backend/tests/fixtures/ocr/` | Regressão local | Imagens mínimas para testes de preprocess/integração |

---

## 7) Alterações detalhadas no `process_exam_task`

**Arquivo:** `backend/app/workers/tasks/process_exam.py`

### Comportamento alvo para `file_type == "image"`
- Resolver provider por `settings.OCR_PROVIDER`.
- Branch `trocr`:
  - ler bytes da imagem;
  - aplicar preprocess quando `OCR_PREPROCESS_ENABLED=True`;
  - chamar `TrOCRService.extract_text_from_bytes(...)`.
- Se branch `trocr` falhar e `OCR_FALLBACK_TO_TESSERACT=True`, executar Tesseract.
- Se ambos falharem, lançar erro para retry da task.

### Requisitos de robustez
- Preservar idempotência existente da task.
- Logar eventos: provider usado, latência, fallback acionado, erro final.
- Não alterar contratos de saída (`{"status": "completed", "results": ...}`).

---

## 8) Dependências e infraestrutura

## 8.1 Python packages
- `torch`
- `transformers`
- `tokenizers`
- `datasets`
- `evaluate`
- `jiwer`
- `opencv-python-headless`
- `accelerate`

## 8.2 Docker
- Atualizar imagem do backend/worker para suportar OpenCV headless.
- Manter bibliotecas necessárias para fallback Tesseract enquanto rollout estiver ativo.

## 8.3 GPU NVIDIA (opcional por ambiente)
- Em `docker-compose.yml`, preparar worker com suporte a GPU (quando runtime NVIDIA existir).
- Em ambientes sem GPU, execução em CPU deve continuar funcional.

---

## 9) Estratégia de testes

## 9.1 Unitários
- `test_trocr_service.py`:
  - load de modelo por `model_id` e `model_path`;
  - seleção de `cuda/cpu`;
  - decode de saída;
  - tratamento de exceções.
- `test_workers.py`:
  - imagem processada com provider `trocr`;
  - fallback para tesseract quando TrOCR falha;
  - erro final quando ambos falham.

## 9.2 Critérios de aprovação dos testes
- Cobrir caminho feliz e erros recuperáveis.
- Sem chamadas reais a HF hub em testes unitários (usar mocks).

---

## 10) Critérios de aceite (MVP desta entrega)

1. `process_exam_task` usa TrOCR para imagens quando `OCR_PROVIDER=trocr`.
2. Fallback para Tesseract funciona por flag sem quebrar pipeline.
3. Scripts de preparo/treino/avaliação existem e executam via CLI.
4. Métricas CER/WER são emitidas no script de avaliação.
5. Testes automatizados cobrindo OCR + worker passam localmente.

---

## 11) Plano de rollout

### Fase 1 — Integração técnica
- Entrar com serviço TrOCR + preprocess + settings + testes mockados.

### Fase 2 — Treino/eval
- Preparar dataset infantil e gerar primeiro checkpoint validado (CER/WER).

### Fase 3 — Produção assistida
- Ativar por feature flag, monitorar OCR vazio, latência e fallback rate.

### Fase 4 — Consolidação
- Tornar TrOCR padrão; manter fallback apenas contingencial.

---

## 12) Riscos e mitigação

- **VRAM insuficiente** → iniciar com `trocr-base`, batch 1 em inferência.
- **Domínio infantil distante do pré-treino** → fine-tuning obrigatório com dataset interno.
- **Latência alta em produção** → cache de modelo no worker + tuning de `num_beams/max_new_tokens`.
- **Instabilidade no Windows para treino** → `num_workers` baixo e cuidado com `spawn`.
