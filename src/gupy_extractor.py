from src.deepseek_client import call_llm
from src.gupy_prompt import GUPY_EXTRACTOR_PROMPT


def extract_fields(resume_text: str) -> dict:
    user_message = f"""Curriculo bruto:
---
{resume_text}
---"""
    return call_llm(GUPY_EXTRACTOR_PROMPT, user_message)
