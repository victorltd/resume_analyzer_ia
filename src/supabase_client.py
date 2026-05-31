import os
import uuid
from supabase import create_client
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY")
FREE_QUOTA_LIMIT = int(os.getenv("FREE_QUOTA_LIMIT", 3))

_client = None


def get_client():
    global _client
    if _client is None and SUPABASE_URL and SUPABASE_ANON_KEY:
        _client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    return _client


def get_or_create_device_id() -> str:
    import streamlit as st
    import json

    if "device_id" not in st.session_state:
        st.session_state.device_id = str(uuid.uuid4())

    return st.session_state.device_id


def get_quota(device_id: str) -> dict:
    client = get_client()
    if client is None:
        return {"analyses_used": 0, "analyses_limit": FREE_QUOTA_LIMIT}

    try:
        result = (
            client.table("quotas")
            .select("*")
            .eq("device_id", device_id)
            .execute()
        )
        if result.data:
            return result.data[0]
        else:
            client.table("quotas").insert({
                "device_id": device_id,
                "analyses_used": 0,
                "analyses_limit": FREE_QUOTA_LIMIT,
            }).execute()
            return {"analyses_used": 0, "analyses_limit": FREE_QUOTA_LIMIT}
    except Exception:
        return {"analyses_used": 0, "analyses_limit": FREE_QUOTA_LIMIT}


def increment_quota(device_id: str) -> bool:
    client = get_client()
    if client is None:
        return True

    try:
        quota = get_quota(device_id)
        client.table("quotas").update({
            "analyses_used": quota["analyses_used"] + 1,
        }).eq("device_id", device_id).execute()
        return True
    except Exception:
        return False


def add_quota(device_id: str, amount: int) -> bool:
    client = get_client()
    if client is None:
        return False

    try:
        quota = get_quota(device_id)
        client.table("quotas").update({
            "analyses_limit": quota["analyses_limit"] + amount,
        }).eq("device_id", device_id).execute()
        return True
    except Exception:
        return False


def has_quota(device_id: str) -> bool:
    quota = get_quota(device_id)
    return quota["analyses_used"] < quota["analyses_limit"]


def remaining_analyses(device_id: str) -> int:
    quota = get_quota(device_id)
    return max(0, quota["analyses_limit"] - quota["analyses_used"])


def save_analysis(
    device_id: str,
    filename: str,
    file_size: int,
    result: dict,
    resume_text: str,
    job_description: str,
    mode: str,
) -> str | None:
    client = get_client()
    if client is None:
        return None

    try:
        data = {
            "device_id": device_id,
            "filename": filename,
            "file_size": file_size,
            "cargo_detectado": result.get("cargo_detectado"),
            "overall_score": result.get("overall_score"),
            "breakdown": result.get("breakdown", {}),
            "formatting_issues": result.get("formatting_issues", []),
            "matching_keywords": result.get("matching_keywords", []),
            "missing_keywords": result.get("missing_keywords", []),
            "suggestions": result.get("suggestions", []),
            "proximas_acoes": result.get("proximas_acoes", []),
            "optimized_resume": result.get("optimized_resume", ""),
            "mode": mode,
            "job_description": job_description[:5000] if job_description else "",
        }
        response = client.table("analyses").insert(data).execute()
        if response.data:
            return response.data[0]["id"]
    except Exception:
        pass
    return None


def get_history(device_id: str, limit: int = 20) -> list:
    client = get_client()
    if client is None:
        return []

    try:
        result = (
            client.table("analyses")
            .select("id, filename, overall_score, cargo_detectado, mode, created_at")
            .eq("device_id", device_id)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return result.data
    except Exception:
        return []


def get_analysis_by_id(analysis_id: str) -> dict | None:
    client = get_client()
    if client is None:
        return None

    try:
        result = (
            client.table("analyses")
            .select("*")
            .eq("id", analysis_id)
            .execute()
        )
        if result.data:
            return result.data[0]
    except Exception:
        pass
    return None
