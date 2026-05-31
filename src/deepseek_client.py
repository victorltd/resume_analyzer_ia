import json
import os
from openai import OpenAI
from dotenv import load_dotenv
from src.prompt import SYSTEM_PROMPT, SYSTEM_PROMPT_CV_ONLY

load_dotenv()

ANALYSIS_SEED = 42


def _get_client() -> OpenAI:
    return OpenAI(
        api_key=os.getenv("DEEPSEEK_API_KEY"),
        base_url="https://api.deepseek.com",
        timeout=180.0,
        max_retries=1,
    )


def call_llm(
    system_prompt: str,
    user_message: str,
    response_format: str = "json_object",
):
    client = _get_client()
    kwargs = dict(
        model="deepseek-v4-pro",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        temperature=0,
        seed=ANALYSIS_SEED,
    )
    if response_format == "json_object":
        kwargs["response_format"] = {"type": "json_object"}

    response = client.chat.completions.create(**kwargs)
    raw = response.choices[0].message.content
    if response_format == "json_object":
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            preview = raw[:500] if raw else "(vazio)"
            raise ValueError(
                f"Modelo retornou JSON invalido. "
                f"Resposta truncada ou malformada. "
                f"Preview: {preview}"
            )
    return raw


def analyze_resume(resume_text: str, job_description: str) -> dict:
    user_message = f"""Curriculo:
---
{resume_text}
---

Descricao da Vaga:
---
{job_description}
---"""
    return call_llm(SYSTEM_PROMPT, user_message)


def analyze_resume_only(resume_text: str) -> dict:
    user_message = f"""Curriculo:
---
{resume_text}
---"""
    return call_llm(SYSTEM_PROMPT_CV_ONLY, user_message)
