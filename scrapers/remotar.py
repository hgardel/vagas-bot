import html
import json
import os
import re
import time
from datetime import datetime, timedelta, timezone

from config import MAX_JOB_AGE_DAYS, REMOTAR_SEARCH_TERMS
from scrapers.gupy import _ESTADO_PARA_UF, _norm
from scrapers.http_utils import DEBUG_DIR, fetch

ENDPOINT = "https://api.remotar.com.br/jobs"
PAUSA_ENTRE_REQUISICOES = 1

JOB_TYPE_MAP = {
    "remote": "remoto",
    "hybrid": "híbrido",
    "hibrido": "híbrido",
    "híbrido": "híbrido",
    "on-site": "presencial",
    "onsite": "presencial",
    "presencial": "presencial",
}

CURRENCY_MAP = {
    "BRL": "R$",
    "USD": "US$",
    "EUR": "EUR",
    "GBP": "GBP",
    "CAD": "C$",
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


def _format_salary(job_salary) -> str:
    if not isinstance(job_salary, dict):
        return ""
    try:
        a = float(job_salary.get("from") or 0) / 100
    except (TypeError, ValueError):
        a = 0.0
    try:
        b = float(job_salary.get("to") or 0) / 100
    except (TypeError, ValueError):
        b = 0.0
    if a <= 0 and b <= 0:
        return ""
    moeda_raw = str(job_salary.get("currency") or "BRL").upper()
    moeda = CURRENCY_MAP.get(moeda_raw, moeda_raw)
    if a > 0 and b > 0 and a != b:
        return f"{moeda} {_format_num(a)} - {moeda} {_format_num(b)}/mês"
    return f"{moeda} {_format_num(a or b)}/mês"


def _format_location(city: str, state: str, modality: str) -> str:
    city = (city or "").strip()
    state = (state or "").strip()
    uf = _ESTADO_PARA_UF.get(_norm(state), state.upper() if len(state) == 2 else state)
    if city and uf:
        return f"{city}, {uf}"
    if uf:
        return uf
    if city:
        return city
    if modality == "remoto":
        return "Brasil"
    return ""


_SENIORITY_TAG_KEYWORDS = (
    ("estagio", "Estágio"),
    ("trainee", "Trainee"),
    ("junior", "Júnior"),
    ("pleno", "Pleno"),
    ("senior", "Sênior"),
    ("especialista", "Especialista"),
    ("tech lead", "Tech Lead"),
    ("lider", "Líder"),
    ("coordenador", "Coordenador"),
    ("gerente", "Gerente"),
    ("head", "Head"),
)


def _format_seniority(job_tags) -> str:
    if not isinstance(job_tags, list):
        return ""
    encontrados = []
    for entry in job_tags:
        if not isinstance(entry, dict):
            continue
        tag = entry.get("tag")
        raw_name = tag.get("name") if isinstance(tag, dict) else entry.get("name")
        norm_name = _norm(raw_name or "")
        for chave, rotulo in _SENIORITY_TAG_KEYWORDS:
            if re.search(rf"\b{re.escape(chave)}\b", norm_name):
                if rotulo not in encontrados:
                    encontrados.append(rotulo)
    return ", ".join(encontrados)


def _format_requirements(job_reqs) -> str:
    if not isinstance(job_reqs, list):
        return ""
    obrig = []
    desej = []
    for req in job_reqs:
        if not isinstance(req, dict):
            continue
        texto = re.sub(r"<[^>]+>", " ", html.unescape(str(req.get("description") or "")))
        texto = re.sub(r"\s+", " ", texto).strip()
        if not texto:
            continue
        if req.get("mandatory") is True:
            obrig.append(texto)
        else:
            desej.append(texto)
    partes = []
    if obrig:
        partes.append("Requisitos obrigatorios: " + "; ".join(obrig))
    if desej:
        partes.append("Desejaveis: " + "; ".join(desej))
    return " | ".join(partes)


def _salvar_debug_json(nome: str, conteudo: str):
    os.makedirs(DEBUG_DIR, exist_ok=True)
    slug = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in nome)
    path = os.path.join(DEBUG_DIR, f"{slug}.json")
    with open(path, "w", encoding="utf-8") as f:
        f.write(conteudo)


def _parse_items(items: list[dict], limite: datetime) -> list[dict]:
    jobs = []

    for item in items:
        if not isinstance(item, dict):
            continue

        job_id = item.get("id")
        title = (item.get("title") or "").strip()
        if job_id is None or not title:
            continue

        publicada = ""
        dt_pub = _parse_date(item.get("createdAt"))
        if dt_pub is not None:
            if dt_pub < limite:
                continue
            publicada = dt_pub.date().isoformat()

        company_obj = item.get("company")
        company = (
            item.get("companyDisplayName")
            or (company_obj.get("name") if isinstance(company_obj, dict) else "")
            or ""
        ).strip()

        raw_type = (item.get("type") or "").strip().lower()
        modality = JOB_TYPE_MAP.get(raw_type, "")
        location = _format_location(item.get("city"), item.get("state"), modality)

        requisitos = _format_requirements(item.get("jobRequirements"))
        partes_desc = f"{item.get('subtitle') or ''} {item.get('description') or ''}"
        desc_limpa = re.sub(r"<[^>]+>", " ", html.unescape(partes_desc))
        desc_limpa = re.sub(r"\s+", " ", desc_limpa).strip()
        description = " | ".join(parte for parte in (requisitos, desc_limpa) if parte)[:6000]

        jobs.append({
            "id": str(job_id),
            "title": title,
            "url": f"https://remotar.com.br/job/{job_id}",
            "location": location,
            "company": company,
            "modality": modality,
            "source": "Remotar",
            "posted": publicada,
            "salary": _format_salary(item.get("jobSalary")),
            "seniority": _format_seniority(item.get("jobTags")),
            "description": description,
        })

    return jobs


def scrape(debug: bool = False) -> list[dict]:
    unicas: dict[str, dict] = {}
    limite = datetime.now(timezone.utc) - timedelta(days=MAX_JOB_AGE_DAYS)
    primeira_req = True

    for term in REMOTAR_SEARCH_TERMS:
        if not primeira_req:
            time.sleep(PAUSA_ENTRE_REQUISICOES)
        primeira_req = False

        raw = fetch(
            ENDPOINT,
            params={"search": term, "page": 1},
            extra_headers={"Accept": "application/json"},
        )
        if not raw:
            print(f"  [AVISO] Remotar não respondeu para '{term}'")
            continue

        if debug:
            _salvar_debug_json(f"remotar_{term[:20]}", raw)

        try:
            payload = json.loads(raw)
        except ValueError:
            print(f"  [AVISO] Remotar retornou JSON inválido para '{term}'")
            continue

        items = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(items, list) or not items:
            continue

        for job in _parse_items(items, limite):
            chave = job["id"] or job["url"]
            if chave not in unicas:
                unicas[chave] = job

    return list(unicas.values())
