"""Prompt template for cognitive report generation."""

import json


def build_report_prompt(analyzed_results: list[dict]) -> str:
    """Build the cognitive report prompt for Ollama."""
    results_json = json.dumps(analyzed_results, ensure_ascii=False, indent=2)
    return f"""Você é um assistente pedagógico. Recebeu os resultados das provas/trabalhos da turma:

{results_json}

Gere um relatório resumido contendo:
1. Pontos fortes da turma
2. Pontos fracos da turma
3. Sugestões de reforço pedagógico
4. Destaques individuais (se algum aluno se sobressaiu ou teve muitas dificuldades)

O relatório deve ser claro, conciso e de fácil leitura. Retorne em JSON:
{{
  "pontos_fortes": "...",
  "pontos_fracos": "...",
  "sugestoes_reforco": "...",
  "destaques_alunos": ["...", "..."]
}}"""
