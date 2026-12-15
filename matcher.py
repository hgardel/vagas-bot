"""
Lógica de decisão: essa vaga interessa ou não, e qual a prioridade dela?

Ordem de prioridade:
1. Home office (qualquer lugar do Brasil)
2. Híbrido em Ponta Grossa
3. Presencial em Ponta Grossa
4. Híbrido em São Paulo
5. Presencial em São Paulo
6. Híbrido em Curitiba ou Londrina
7. Presencial em Curitiba ou Londrina
"""
import unicodedata
import re
from config import ALL_CYBER_KEYWORDS, KEYWORDS_ADS, EXCLUDE_KEYWORDS, CIDADE_BASE_PRESENCIAL, CIDADES_ALVO_PR


def _normalize(text: str) -> str:
    if not text:
        return ""
    text = text.lower()
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return text


def _contains_any(text: str, keywords: list) -> bool:
    text_norm = _normalize(text)
    return any(_normalize(kw) in text_norm for kw in keywords)


def _contains_any_word(text: str, keywords: list) -> bool:
    text_norm = _normalize(text)
    for kw in keywords:
        kw_norm = _normalize(kw).strip()
        pattern = r"\b" + re.escape(kw_norm) + r"\b"
        if re.search(pattern, text_norm):
            return True
    return False


REMOTE_HINTS = ["remoto", "remote", "home office", "anywhere", "trabalho remoto"]
ONSITE_HINTS = ["presencial", "on-site", "onsite", "no local"]
HYBRID_HINTS = ["hibrido", "hybrid"]

_UF_BRASIL = [
    "ac", "al", "ap", "am", "ba", "ce", "df", "es", "go", "ma", "mt", "ms",
    "mg", "pa", "pb", "pr", "pe", "pi", "rj", "rn", "rs", "ro", "rr", "sc",
    "sp", "se", "to",
]


def _has_word(location_norm: str, word: str) -> bool:
    return re.search(r"\b" + re.escape(word) + r"\b", location_norm) is not None


def _looks_brazilian(location: str) -> bool:
    loc_norm = _normalize(location)
    if "brasil" in loc_norm or "brazil" in loc_norm:
        return True
    return any(_has_word(loc_norm, uf) for uf in _UF_BRASIL)


def _detect_modality(title: str, location: str, modality: str) -> str:
    combined = _normalize(f"{title} {location} {modality}")
    if any(h in combined for h in REMOTE_HINTS):
        return "remoto"
    if any(h in combined for h in HYBRID_HINTS):
        return "hibrido"
    if any(h in combined for h in ONSITE_HINTS):
        return "presencial"
    return "desconhecido"


def is_relevant(title: str, location: str, modality: str = "") -> tuple[bool, str]:
    location_norm = _normalize(location)

    if _contains_any_word(title, EXCLUDE_KEYWORDS):
        return False, "excluido_por_senioridade"

    is_cyber = _contains_any(title, ALL_CYBER_KEYWORDS)
    is_ads = _contains_any(title, KEYWORDS_ADS)

    if not (is_cyber or is_ads):
        return False, "titulo_nao_bate"

    modalidade_detectada = _detect_modality(title, location, modality)
    esta_em_pg = "ponta grossa" in location_norm
    esta_em_sp = _has_word(location_norm, "sp") or "sao paulo" in location_norm
    esta_em_cidade_alvo = any(cidade in location_norm for cidade in CIDADES_ALVO_PR)
    eh_brasil = _looks_brazilian(location)

    if location.strip() and not eh_brasil:
        return False, "fora_do_brasil"

    if modalidade_detectada == "remoto" and is_cyber:
        return True, "prioridade_1_remoto"

    if modalidade_detectada == "hibrido":
        if esta_em_pg:
            return True, "prioridade_2_hibrido_pg"
        if esta_em_sp and is_cyber:
            return True, "prioridade_4_hibrido_sp"
        if esta_em_cidade_alvo and is_cyber:
            return True, "prioridade_6_hibrido_curitiba_londrina"
        return False, "hibrido_fora_de_pg_sp"

    if modalidade_detectada == "presencial":
        if esta_em_pg:
            return True, "prioridade_3_presencial_pg"
        if esta_em_sp and is_cyber:
            return True, "prioridade_5_presencial_sp"
        if esta_em_cidade_alvo and is_cyber:
            return True, "prioridade_7_presencial_curitiba_londrina"
        return False, "presencial_fora_de_pg_sp"

    if modalidade_detectada == "desconhecido":
        local_ok = (not location.strip()) or esta_em_pg or esta_em_sp or esta_em_cidade_alvo
        if local_ok and (is_cyber or (is_ads and esta_em_pg)):
            return True, "modalidade_desconhecida"

    return False, "nao_bateu_nenhuma_regra"
