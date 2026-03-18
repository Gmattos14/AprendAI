"""Prompt template for reinforcement task generation."""


def build_reinforcement_prompt(error_category: str) -> str:
    """Build the reinforcement exercises prompt for Ollama."""
    return f"""Você é um professor virtual. O aluno apresentou o seguinte tipo de dificuldade:

{error_category}

Com base nessa dificuldade, gere 3 exercícios de reforço. Cada exercício deve conter:
- Enunciado claro
- Dica de resolução (opcional)
- Tipo: múltipla escolha ou resposta aberta

Retorne em JSON no formato:
{{
  "exercicios": [
    {{ "enunciado": "...", "dica": "...", "tipo": "..." }},
    {{ "enunciado": "...", "dica": "...", "tipo": "..." }},
    {{ "enunciado": "...", "dica": "...", "tipo": "..." }}
  ]
}}"""
