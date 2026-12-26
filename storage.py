import json
import os
import re
import unicodedata
from config import SEEN_JOBS_FILE

_GENERIC_COMPANY_WORDS = {
    "pessoa",
    "empresa",
    "grupo",
    "group",
    "the",
    "com",
    "ltda",
    "sa",
    "oficial",
    "vagas",
    "tech",
    "conecte",
    "banco",
}


def _normalize(text: str) -> str:
    if not text:
        return ""
    norm = unicodedata.normalize("NFKD", str(text).lower())
    return norm.encode("ascii", "ignore").decode()


def job_signature(title: str, company: str) -> str | None:
    empresa_norm = re.sub(r"[^a-z0-9]+", " ", _normalize(company)).strip()
    if not empresa_norm:
        return None

    titulo_limpo = re.sub(r"^\s*\d{4,}\s*[-|\u2013]\s*", "", str(title or "")).split("|")[0]
    titulo_norm = re.sub(r"[^a-z0-9]+", " ", _normalize(titulo_limpo)).strip()
    if not titulo_norm:
        return None

    tokens = empresa_norm.split()
    nucleo = next((w for w in tokens if len(w) >= 3 and w not in _GENERIC_COMPANY_WORDS), "")
    chave_empresa = nucleo or empresa_norm
    return f"sig:{titulo_norm}|{chave_empresa}"


def is_duplicate_signature(sig: str, seen: set[str]) -> bool:
    if not sig:
        return False
    if sig in seen:
        return True

    titulo_a, sep_a, empresa_a = sig.removeprefix("sig:").partition("|")
    if not sep_a or not empresa_a:
        return False

    for item in seen:
        if not item.startswith("sig:"):
            continue
        titulo_b, sep_b, empresa_b = item.removeprefix("sig:").partition("|")
        if not sep_b or empresa_a != empresa_b:
            continue
        if len(titulo_a) > 15 and len(titulo_b) > 15:
            if titulo_a.startswith(titulo_b) or titulo_b.startswith(titulo_a):
                return True

    return False


def load_seen() -> set:
    if not os.path.exists(SEEN_JOBS_FILE):
        return set()
    with open(SEEN_JOBS_FILE, "r", encoding="utf-8") as f:
        try:
            return set(json.load(f))
        except json.JSONDecodeError:
            return set()


def save_seen(seen: set):
    with open(SEEN_JOBS_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(seen), f, ensure_ascii=False, indent=2)
