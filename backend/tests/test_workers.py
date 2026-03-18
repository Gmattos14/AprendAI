"""Tests for Celery tasks and worker utilities."""

import json
from unittest.mock import MagicMock, patch

import pytest

from app.services.ollama_client import parse_llm_json, prompt_hash
from app.workers.prompts.classification import build_classification_prompt
from app.workers.prompts.reinforcement import build_reinforcement_prompt
from app.workers.prompts.report import build_report_prompt


# ===========================================================================
# Unit tests — prompt builders
# ===========================================================================

class TestPromptBuilders:
    """Tests for prompt template functions."""

    def test_classification_prompt_contains_subject(self):
        prompt = build_classification_prompt("Matemática", "2+2=5")
        assert "Matemática" in prompt
        assert "2+2=5" in prompt
        assert "Classifique" in prompt
        assert "JSON" in prompt

    def test_reinforcement_prompt_contains_category(self):
        prompt = build_reinforcement_prompt("conceitual")
        assert "conceitual" in prompt
        assert "3 exercícios" in prompt
        assert "JSON" in prompt

    def test_report_prompt_contains_results(self):
        results = [{"aluno": "João", "nota": 7.0, "erros": []}]
        prompt = build_report_prompt(results)
        assert "João" in prompt
        assert "relatório" in prompt
        assert "JSON" in prompt

    def test_classification_prompt_escapes_brackets(self):
        """Ensure the prompt contains literal JSON template braces."""
        prompt = build_classification_prompt("Português", "resposta teste")
        assert '"categoria"' in prompt
        assert '"explicacao"' in prompt


# ===========================================================================
# Unit tests — LLM response parsing
# ===========================================================================

class TestParseLLMJson:
    """Tests for parse_llm_json utility."""

    def test_parse_clean_json(self):
        raw = '{"categoria": "conceitual", "explicacao": "Erro de conceito"}'
        result = parse_llm_json(raw)
        assert result["categoria"] == "conceitual"
        assert result["explicacao"] == "Erro de conceito"

    def test_parse_json_with_surrounding_text(self):
        raw = 'Aqui está a análise:\n{"categoria": "correto", "explicacao": "Sem erros"}\nFim.'
        result = parse_llm_json(raw)
        assert result["categoria"] == "correto"

    def test_parse_json_multiline(self):
        raw = """Resultado:
{
  "categoria": "desatencao",
  "explicacao": "O aluno esqueceu de somar"
}"""
        result = parse_llm_json(raw)
        assert result["categoria"] == "desatencao"

    def test_parse_invalid_json_raises(self):
        with pytest.raises(ValueError, match="JSON válido"):
            parse_llm_json("Sem JSON aqui")

    def test_parse_empty_string_raises(self):
        with pytest.raises(ValueError):
            parse_llm_json("")

    def test_parse_json_with_nested_structure(self):
        raw = '{"exercicios": [{"enunciado": "Teste", "dica": "Dica", "tipo": "aberta"}]}'
        result = parse_llm_json(raw)
        assert len(result["exercicios"]) == 1
        assert result["exercicios"][0]["enunciado"] == "Teste"


class TestPromptHash:
    """Tests for prompt hashing."""

    def test_same_prompt_same_hash(self):
        h1 = prompt_hash("Test prompt")
        h2 = prompt_hash("Test prompt")
        assert h1 == h2

    def test_different_prompts_different_hash(self):
        h1 = prompt_hash("Prompt A")
        h2 = prompt_hash("Prompt B")
        assert h1 != h2

    def test_hash_length(self):
        h = prompt_hash("Test")
        assert len(h) == 16


# ===========================================================================
# Unit tests — Category mapping
# ===========================================================================

class TestCategoryMapping:
    """Tests for the category normalization in classify_error task."""

    def test_category_map_covers_all_portuguese_variants(self):
        from app.workers.tasks.classify_error import CATEGORY_MAP

        # All expected input variants should map to valid values
        assert CATEGORY_MAP["conceitual"] == "conceitual"
        assert CATEGORY_MAP["cálculo/operacional"] == "calculo_operacional"
        assert CATEGORY_MAP["calculo_operacional"] == "calculo_operacional"
        assert CATEGORY_MAP["interpretação/leitura"] == "interpretacao_leitura"
        assert CATEGORY_MAP["desatenção"] == "desatencao"
        assert CATEGORY_MAP["correto"] == "correto"


# ===========================================================================
# Integration tests — task execution with mocked Ollama
# ===========================================================================

class TestClassifyErrorTask:
    """Tests for the classify_error Celery task."""

    def test_classify_error_mocked(self, mock_ollama):
        from app.workers.tasks.classify_error import classify_error_task

        # Mock Ollama response
        mock_ollama.generate.return_value = {
            "response": '{"categoria": "conceitual", "explicacao": "Confusão de conceito"}'
        }

        result = classify_error_task("test-result-id", "Matemática", "2+2=5")
        assert result["categoria"] == "conceitual"
        assert "explicacao" in result


class TestGenerateReinforcementTask:
    """Tests for the generate_reinforcement Celery task."""

    def test_generate_reinforcement_mocked(self, mock_ollama):
        from app.workers.tasks.generate_reinforcement import generate_reinforcement_task

        mock_ollama.generate.return_value = {
            "response": '{"exercicios": [{"enunciado": "Q1", "dica": "D1", "tipo": "aberta"}]}'
        }

        result = generate_reinforcement_task("test-result-id", "conceitual")
        assert "exercicios" in result
        assert len(result["exercicios"]) >= 1


# ===========================================================================
# Unit tests — file service
# ===========================================================================

class TestFileService:
    """Tests for file validation and handling."""

    def test_validate_pdf(self):
        from app.services.file_service import validate_file

        result = validate_file("application/pdf", 1024)
        assert result == "pdf"

    def test_validate_csv(self):
        from app.services.file_service import validate_file

        result = validate_file("text/csv", 512)
        assert result == "csv"

    def test_validate_image_png(self):
        from app.services.file_service import validate_file

        result = validate_file("image/png", 2048)
        assert result == "image"

    def test_validate_image_jpeg(self):
        from app.services.file_service import validate_file

        result = validate_file("image/jpeg", 2048)
        assert result == "image"

    def test_validate_invalid_type(self):
        from app.core.exceptions import InvalidFileTypeError
        from app.services.file_service import validate_file

        with pytest.raises(InvalidFileTypeError):
            validate_file("application/octet-stream", 1024)

    def test_validate_file_too_large(self):
        from app.core.exceptions import FileTooLargeError
        from app.services.file_service import validate_file

        with pytest.raises(FileTooLargeError):
            validate_file("application/pdf", 100 * 1024 * 1024)  # 100MB

    def test_sanitize_filename(self):
        from app.services.file_service import _sanitize_filename

        assert _sanitize_filename("prova final.pdf") == "prova_final.pdf"
        assert _sanitize_filename("../etc/passwd") == "passwd"
        assert _sanitize_filename("file<>name.csv") == "file__name.csv"
