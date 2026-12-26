import html
import json
import os
import re
import time
import unicodedata
from datetime import datetime, timedelta, timezone

from config import (
    GUPY_MAX_PAGES,
    GUPY_PAGE_SIZE,
    GUPY_SEARCH_TERMS,
    GUPY_SKIP_TALENT_POOL,
    MAX_JOB_AGE_DAYS,
)
from scrapers.http_utils import DEBUG_DIR, fetch

ENDPOINT = "https://portal.gupy.io/api/job-search/jobs"
PAUSA_ENTRE_REQUISICOES = 2

WORKPLACE_MAP = {
    "remote": "remoto",
    "hybrid": "híbrido",
    "on-site": "presencial",
}

JOB_TYPE_LABELS = {
    "vacancy_type_effective": "Efetivo",
    "vacancy_type_internship": "Estágio",
    "vacancy_type_apprentice": "Aprendiz",
    "vacancy_type_temporary": "Temporário",
    "vacancy_type_talent_pool": "Banco de Talentos",
    "vacancy_type_outsource": "Terceirizado",
    "vacancy_type_associate": "Associado",
    "vacancy_type_summer": "Summer",
}

_ESTADO_PARA_UF = {
    "acre": "AC",
    "alagoas": "AL",
    "amapa": "AP",
    "amazonas": "AM",
    "bahia": "BA",
    "ceara": "CE",
    "distrito federal": "DF",
    "espirito santo": "ES",
    "goias": "GO",
    "maranhao": "MA",
    "mato grosso": "MT",
    "mato grosso do sul": "MS",
    "minas gerais": "MG",
    "para": "PA",
    "paraiba": "PB",
    "parana": "PR",
    "pernambuco": "PE",
    "piaui": "PI",
    "rio de janeiro": "RJ",
    "rio grande do norte": "RN",
    "rio grande do sul": "RS",
    "rondonia": "RO",
    "roraima": "RR",
    "santa catarina": "SC",
    "sao paulo": "SP",
    "sergipe": "SE",
    "tocantins": "TO",
}


def _norm(text: str) -> str:
    if not text:
        return ""
    return (
        unicodedata.normalize("NFKD", str(text).lower())
        .encode("ascii", "ignore")
        .decode()
        .strip()
    )


def _formatar_local(city: str, state: str, modality: str) -> str:
    city = (city or "").strip()
    state = (state or "").strip()
    uf = _ESTADO_PARA_UF.get(_norm(state))

    if city and uf:
        return f"{city}, {uf}"
    if uf:
        return f"{state}, {uf}"
    if city and state:
        return f"{city}, {state}"
    if city:
        return city
    if state:
        return state
    if modality == "remoto":
        return "Brasil"
    return ""


def _parse_data_iso(raw: str) -> datetime | None:
    if not raw or str(raw).startswith("1970-01-01"):
        return None
    try:
        dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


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

        title = (item.get("name") or "").strip()
        url = (item.get("jobUrl") or "").strip()
        if not title or not url:
            continue

        job_type_raw = (item.get("type") or "").strip()
        if GUPY_SKIP_TALENT_POOL and job_type_raw == "vacancy_type_talent_pool":
            continue

        publicada = ""
        dt_pub = _parse_data_iso(item.get("publishedDate") or "")
        if dt_pub is not None:
            com_data += 1
            if dt_pub < limite:
                continue
            recentes += 1
            publicada = dt_pub.date().isoformat()

        deadline_raw = item.get("applicationDeadline") or ""
        dt_deadline = _parse_data_iso(deadline_raw)
        deadline = str(deadline_raw)[:10] if dt_deadline is not None else ""

        workplace_raw = (item.get("workplaceType") or "").strip().lower()
        modality = WORKPLACE_MAP.get(workplace_raw, "")
        location = _formatar_local(item.get("city"), item.get("state"), modality)
        company = (item.get("careerPageName") or "").strip()
        description = html.unescape(item.get("description") or "").strip()[:6000]

        jobs.append({
            "id": str(item["id"]) if item.get("id") is not None else "",
            "title": title,
            "url": url,
            "location": location,
            "company": company,
            "modality": modality,
            "source": "Gupy",
            "posted": publicada,
            "deadline": deadline,
            "job_type": JOB_TYPE_LABELS.get(job_type_raw, job_type_raw),
            "description": description,
        })

    return jobs, com_data, recentes


def scrape(debug: bool = False) -> list[dict]:
    unicas: dict[str, dict] = {}
    limite = datetime.now(timezone.utc) - timedelta(days=MAX_JOB_AGE_DAYS)
    primeira_req = True

    for term in GUPY_SEARCH_TERMS:
        offset = 0
        for page in range(GUPY_MAX_PAGES):
            if not primeira_req:
                time.sleep(PAUSA_ENTRE_REQUISICOES)
            primeira_req = False

            raw = fetch(
                ENDPOINT,
                params={
                    "jobName": term,
                    "limit": GUPY_PAGE_SIZE,
                    "offset": offset,
                },
                extra_headers={"Accept": "application/json"},
            )
            if not raw:
                print(f"  [AVISO] Gupy não respondeu para '{term}' (offset={offset})")
                break

            if debug:
                _salvar_debug_json(f"gupy_{term[:20]}_p{page}", raw)

            try:
                payload = json.loads(raw)
            except ValueError:
                print(f"  [AVISO] Gupy retornou JSON inválido para '{term}'")
                break

            items = payload.get("data") if isinstance(payload, dict) else None
            if not isinstance(items, list) or not items:
                break

            page_jobs, com_data, recentes = _parse_items(items, limite)
            for job in page_jobs:
                chave = job["id"] or job["url"].split("?")[0]
                if chave not in unicas:
                    unicas[chave] = job

            if com_data > 0 and recentes == 0:
                break

            if len(items) < GUPY_PAGE_SIZE:
                break
            offset += len(items)

    return list(unicas.values())


def _extract_details_from_html(page_html: str) -> tuple[str, str]:
    if not page_html:
        return "", ""
    match = re.search(
        r'<script[^>]+id="__NEXT_DATA__"[^>]*>([\s\S]*?)</script>',
        page_html,
    )
    if not match:
        return "", ""
    try:
        payload = json.loads(match.group(1))
    except ValueError:
        return "", ""

    if not isinstance(payload, dict):
        return "", ""

    job = payload.get("props", {}).get("pageProps", {}).get("job", {})
    if not isinstance(job, dict):
        return "", ""

    def _limpar(bruto) -> str:
        if not bruto:
            return ""
        limpo = re.sub(r"<[^>]+>", " ", html.unescape(str(bruto)))
        return re.sub(r"\s+", " ", limpo).strip()

    campos = {
        campo: _limpar(job.get(campo))
        for campo in ("description", "responsibilities", "prerequisites", "relevantExperiences")
    }

    ordem_llm = [
        ("Requisitos", "prerequisites"),
        ("Experiencias relevantes", "relevantExperiences"),
        ("Responsabilidades", "responsibilities"),
        ("Descricao", "description"),
    ]
    texto = " | ".join(
        f"{rotulo}: {campos[chave]}" for rotulo, chave in ordem_llm if campos[chave]
    )

    texto_salario = " ".join(
        campos[chave]
        for chave in ("description", "responsibilities", "prerequisites", "relevantExperiences")
        if campos[chave]
    )
    valores = re.findall(r"R\$\s?\d{1,3}(?:\.\d{3})*(?:,\d{2})?", texto_salario)
    unicos = []
    for valor in valores:
        normalizado = re.sub(r"^R\$\s?", "R$ ", valor)
        if normalizado not in unicos:
            unicos.append(normalizado)
        if len(unicos) == 2:
            break

    salario = " - ".join(unicos)
    return texto[:6000], salario


def _extract_salary_from_html(page_html: str) -> str:
    return _extract_details_from_html(page_html)[1]


def fetch_details(url: str) -> tuple[str, str]:
    if not url:
        return "", ""
    page_html = fetch(url, retries=1, timeout=15)
    return _extract_details_from_html(page_html)


def fetch_salary(url: str) -> str:
    return fetch_details(url)[1]
