import os
import re
from dotenv import load_dotenv

load_dotenv()

_SENSITIVE_PATTERNS = [
    re.compile(r"sk-[a-zA-Z0-9]{32,}"),
    re.compile(r"APP_USR-[a-zA-Z0-9-]+"),
    re.compile(r"Bearer [a-zA-Z0-9_-]{20,}"),
]


def get_secret(key: str, default: str = "") -> str:
    try:
        import streamlit as st
        value = st.secrets.get(key, "")
        if value:
            return value
    except Exception:
        pass

    return os.getenv(key, default)


def sanitize_error(error: str) -> str:
    sanitized = str(error)
    for pattern in _SENSITIVE_PATTERNS:
        sanitized = pattern.sub("[REDACTED]", sanitized)
    return sanitized
