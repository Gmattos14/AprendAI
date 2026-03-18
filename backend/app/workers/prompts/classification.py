"""Prompt template for error classification."""


def build_classification_prompt(subject: str, student_answer: str) -> str:
    """Build the error classification prompt for Ollama."""
    return f"""Você é um assistente pedagógico especialista em {subject}.
O aluno respondeu a seguinte questão:

{student_answer}

Classifique o erro do aluno em uma das categorias abaixo:

1. Conceitual (entendeu errado o conceito)
2. Cálculo/Operacional (erro de conta ou execução)
3. Interpretação/Leitura (entendeu mal a questão)
4. Desatenção (erro por distração)
5. Correto (sem erro)

Explique brevemente o motivo da classificação. Retorne em JSON:
{{
  "categoria": "<uma das 5 categorias: conceitual, calculo_operacional, interpretacao_leitura, desatencao, correto>",
  "explicacao": "<explicação breve>"
}}"""
