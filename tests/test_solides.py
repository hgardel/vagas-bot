import json
from datetime import datetime, timedelta, timezone

from matcher import is_relevant
from scrapers import solides


def _iso_dias_atras(dias: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=dias)).isoformat().replace("+00:00", "Z")


def test_parse_solides_modalidade_salario_e_idade():
    items = [
        {
            "id": 501,
            "slug": "empresaa",
            "title": "Analista SOC Júnior",
            "companyName": "Empresa A",
            "jobType": "hibrido",
            "city": {"name": "Curitiba"},
            "state": {"code": "PR"},
            "salary": {"initialRange": 3500, "finalRange": 5000},
            "createdAt": _iso_dias_atras(2),
            "description": "<p>SIEM &amp; Linux</p>",
        },
        {
            "id": 502,
            "slug": "empresab",
            "title": "Analista de Cibersegurança",
            "companyName": "Empresa B",
            "jobType": "remoto",
            "city": None,
            "state": None,
            "salary": {"initialRange": 4000, "finalRange": 4000},
            "createdAt": _iso_dias_atras(1),
        },
        {
            "id": 503,
            "slug": "antiga",
            "title": "Analista SOC",
            "companyName": "Antiga",
            "jobType": "remoto",
            "createdAt": _iso_dias_atras(30),
        },
    ]
    limite = datetime.now(timezone.utc) - timedelta(days=14)
    jobs, com_data, recentes = solides._parse_items(items, limite)

    assert len(jobs) == 2
    assert (com_data, recentes) == (3, 2)
    assert jobs[0]["url"] == "https://empresaa.vagas.solides.com.br/vaga/501"
    assert jobs[0]["salary"] == "R$ 3.500 - R$ 5.000/mês"
    assert jobs[0]["description"] == "SIEM & Linux"
    assert is_relevant(jobs[0]["title"], jobs[0]["location"], jobs[0]["modality"]) == (
        True,
        "prioridade_6_hibrido_curitiba_londrina",
    )
    assert jobs[1]["location"] == "Brasil"
    assert jobs[1]["salary"] == "R$ 4.000/mês"


def test_scrape_solides_deduplica_por_id(monkeypatch):
    monkeypatch.setattr(solides, "SOLIDES_SEARCH_TERMS", ["soc"])
    monkeypatch.setattr(solides, "SOLIDES_QUERIES", [("remoto", ""), ("hibrido", "PR")])
    monkeypatch.setattr(solides, "SOLIDES_MAX_PAGES", 1)
    monkeypatch.setattr(solides.time, "sleep", lambda s: None)

    recente = _iso_dias_atras(1)
    payload = json.dumps({
        "data": [
            {
                "id": 10,
                "slug": "acme",
                "title": "Analista SOC",
                "companyName": "Acme",
                "jobType": "remoto",
                "createdAt": recente,
            }
        ]
    })
    monkeypatch.setattr(solides, "fetch", lambda *a, **k: payload)

    jobs = solides.scrape()
    assert [j["id"] for j in jobs] == ["10"]


def test_parse_solides_extrai_senioridade_estruturada():
    items = [
        {
            "id": 967678,
            "slug": "sga",
            "title": "ANALISTA DE CIBERSEGURANÇA",
            "companyName": "SGA",
            "jobType": "remoto",
            "seniority": [{"id": 6, "name": "Sênior", "level": None}],
            "createdAt": _iso_dias_atras(1),
        }
    ]
    limite = datetime.now(timezone.utc) - timedelta(days=14)
    jobs, _, _ = solides._parse_items(items, limite)
    assert jobs[0]["seniority"] == "Sênior"
