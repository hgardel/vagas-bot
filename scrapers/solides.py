import html
import json
import os
import re
import time
from datetime import datetime, timedelta, timezone

from config import (
    MAX_JOB_AGE_DAYS,
    SOLIDES_MAX_PAGES,
    SOLIDES_PAGE_SIZE,
    SOLIDES_QUERIES,
    SOLIDES_SEARCH_TERMS,
)
from scrapers.http_utils import DEBUG_DIR, fetch

ENDPOINT = "https://vagas.solides.com.br/api/vacancies"
PAUSA_ENTRE_REQUISICOES = 1

JOB_TYPE_MAP = {
    "remoto": "remoto",
    "hibrido": "híbrido",
    "presencial": "presencial",
}


def _parse_date(raw) -> datetime | None:
    if raw is None or raw == "" or str(raw).startswith("1970-01-01"):
        return None
    try:
        if isinstance(raw, (int, float)):
            ts = raw / 1000 if raw >= 1e12 else raw
            return datetime.fromtimestamp(ts, tz=timezone.utc)
        dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, OSError):
        return None


def _format_num(val: float) -> str:
    if val == int(val):
        return f"{int(val):,}".replace(",", ".")
    return f"{val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _format_salary(salary_obj) -> str:
    if not isinstance(salary_obj, dict):
        return ""
    try:
        a = float(salary_obj.get("initialRange") or 0)
    except (TypeError, ValueError):
        a = 0.0
    try:
        b = float(salary_obj.get("finalRange") or 0)
    except (TypeError, ValueError):
        b = 0.0
    if a <= 0 and b <= 0:
        return ""
    if a > 0 and b > 0 and a != b:
        return f"R$ {_format_num(a)} - R$ {_format_num(b)}/mês"
    return f"R$ {_format_num(a or b)}/mês"


def _format_location(city_obj, state_obj, modality: str) -> str:
    city = (city_obj.get("name") or "").strip() if isinstance(city_obj, dict) else ""
    uf = (state_obj.get("code") or "").strip().upper() if isinstance(state_obj, dict) else ""
    if city and uf:
        return f"{city}, {uf}"
    if uf:
        return uf
    if city:
        return city
    if modality == "remoto":
        return "Brasil"
    return ""


def _format_seniority(seniority_obj) -> str:
    if not isinstance(seniority_obj, list):
        return ""
    nomes = []
    for entry in seniority_obj:
        if isinstance(entry, dict):
            nome = (entry.get("name") or "").strip()
            if nome and nome not in nomes:
                nomes.append(nome)
    return ", ".join(nomes)


def _salvar_debug_json(nome: str, conteudo: str):
    os.makedirs(DEBUG_DIR, exist_ok=True)
    slug = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in nome)
    path = os.path.join(DEBUG_DIR, f"{slug}.json")
    with open(path, "w", encoding="utf-8") as f:
        f.write(conteudo)


def _parse_items(items: list[dict], limite: datetime) -> tuple[list[dict], int, int]:
    jobs = []
    com_data = 0
    recentes = 0

    for item in items:
        if not isinstance(item, dict):
            continue

        title = (item.get("title") or "").strip()
        job_id = item.get("id")
        slug = (item.get("slug") or "").strip()
        if not title or job_id is None or not slug:
            continue

        publicada = ""
        dt_pub = _parse_date(item.get("createdAt"))
        if dt_pub is not None:
            com_data += 1
            if dt_pub < limite:
                continue
            recentes += 1
            publicada = dt_pub.date().isoformat()

        job_type_raw = (item.get("jobType") or "").strip().lower()
        modality = JOB_TYPE_MAP.get(job_type_raw, "")
        location = _format_location(item.get("city"), item.get("state"), modality)
        company = (item.get("companyName") or "").strip()
        description = re.sub(r"<[^>]+>", " ", html.unescape(item.get("description") or ""))
        description = re.sub(r"\s+", " ", description).strip()[:6000]

        jobs.append({
            "id": str(job_id),
            "title": title,
            "url": f"https://{slug}.vagas.solides.com.br/vaga/{job_id}",
            "location": location,
            "company": company,
            "modality": modality,
            "source": "Sólides",
            "posted": publicada,
            "salary": _format_salary(item.get("salary")),
            "seniority": _format_seniority(item.get("seniority")),
            "description": description,
        })

    return jobs, com_data, recentes


def scrape(debug: bool = False) -> list[dict]:
    unicas: dict[str, dict] = {}
    limite = datetime.now(timezone.utc) - timedelta(days=MAX_JOB_AGE_DAYS)
    primeira_req = True

    for term in SOLIDES_SEARCH_TERMS:
        for jobs_type, local in SOLIDES_QUERIES:
            for page in range(1, SOLIDES_MAX_PAGES + 1):
                if not primeira_req:
                    time.sleep(PAUSA_ENTRE_REQUISICOES)
                primeira_req = False

                raw = fetch(
                    ENDPOINT,
                    params={
                        "page": str(page),
                        "take": str(SOLIDES_PAGE_SIZE),
                        "title": term,
                        "locations": local,
                        "jobsType": jobs_type,
                    },
                    extra_headers={"Accept": "application/json"},
                )
                if not raw:
                    print(f"  [AVISO] Sólides não respondeu para '{term}' ({jobs_type}/{local or 'BR'} p{page})")
                    break

                if debug:
                    _salvar_debug_json(f"solides_{term[:15]}_{jobs_type}_{local or 'BR'}_p{page}", raw)

                try:
                    payload = json.loads(raw)
                except ValueError:
                    print(f"  [AVISO] Sólides retornou JSON inválido para '{term}'")
                    break

                items = payload.get("data") if isinstance(payload, dict) else None
                if not isinstance(items, list) or not items:
                    break

                page_jobs, com_data, recentes = _parse_items(items, limite)
                for job in page_jobs:
                    chave = job["id"] or job["url"]
                    if chave not in unicas:
                        unicas[chave] = job

                if com_data > 0 and recentes == 0:
                    break
                if len(items) < SOLIDES_PAGE_SIZE:
                    break

    return list(unicas.values())
