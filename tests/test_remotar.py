import json
from datetime import datetime, timedelta, timezone

from matcher import is_relevant
from scrapers import remotar


def _iso_dias_atras(dias: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=dias)).isoformat().replace("+00:00", "Z")


def test_parse_remotar_converte_centavos_empresa_e_estado():
    items = [
        {
            "id": 901,
            "title": "Analista SOC Júnior",
            "companyDisplayName": "Acme Sec",
            "company": {"name": "Acme LTDA"},
            "type": "remote",
            "city": None,
            "state": None,
            "jobSalary": {"from": 450000, "to": 650000, "currency": "BRL"},
            "createdAt": _iso_dias_atras(1),
            "subtitle": "Blue Team",
            "description": "<p>Wazuh</p>",
        },
        {
            "id": 902,
            "title": "Security Analyst",
            "company": {"name": "Beta Corp"},
            "type": "hybrid",
            "city": "São Paulo",
            "state": "São Paulo",
            "jobSalary": {"from": 200000, "to": 0, "currency": "USD"},
            "createdAt": _iso_dias_atras(2),
        },
        {
            "id": 903,
            "title": "Analista SOC Antiga",
            "companyDisplayName": "Old",
            "type": "remote",
            "createdAt": _iso_dias_atras(30),
        },
    ]
    limite = datetime.now(timezone.utc) - timedelta(days=14)
    jobs = remotar._parse_items(items, limite)

    assert len(jobs) == 2
    assert jobs[0]["company"] == "Acme Sec"
    assert jobs[0]["salary"] == "R$ 4.500 - R$ 6.500/mês"
    assert jobs[0]["location"] == "Brasil"
    assert jobs[0]["url"] == "https://remotar.com.br/job/901"
    assert is_relevant(jobs[0]["title"], jobs[0]["location"], jobs[0]["modality"]) == (
        True,
        "prioridade_1_remoto",
    )
    assert jobs[1]["company"] == "Beta Corp"
    assert jobs[1]["location"] == "São Paulo, SP"
    assert jobs[1]["salary"] == "US$ 2.000/mês"


def test_scrape_remotar_deduplica_por_id(monkeypatch):
    monkeypatch.setattr(remotar, "REMOTAR_SEARCH_TERMS", ["soc", "blue team"])
    monkeypatch.setattr(remotar.time, "sleep", lambda s: None)

    recente = _iso_dias_atras(1)
    payload = json.dumps({
        "data": [
            {"id": 77, "title": "Analista SOC", "companyDisplayName": "Acme", "type": "remote", "createdAt": recente}
        ]
    })
    monkeypatch.setattr(remotar, "fetch", lambda *a, **k: payload)

    jobs = remotar.scrape()
    assert [j["id"] for j in jobs] == ["77"]
