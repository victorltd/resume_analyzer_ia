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
    )


def _call_llm(system_prompt: str, user_message: str) -> dict:
    client = _get_client()
    response = client.chat.completions.create(
        model="deepseek-v4-pro",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        temperature=0,
        seed=ANALYSIS_SEED,
        response_format={"type": "json_object"},
    )
    raw = response.choices[0].message.content
    return json.loads(raw)


def analyze_resume(resume_text: str, job_description: str) -> dict:
    user_message = f"""Curriculo:
---
{resume_text}
---

Descricao da Vaga:
---
{job_description}
---"""
    return _call_llm(SYSTEM_PROMPT, user_message)


def analyze_resume_only(resume_text: str) -> dict:
    user_message = f"""Curriculo:
---
{resume_text}
---"""
    return _call_llm(SYSTEM_PROMPT_CV_ONLY, user_message)
