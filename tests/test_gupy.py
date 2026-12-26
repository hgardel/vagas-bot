import json
from datetime import datetime, timedelta, timezone

from matcher import is_relevant
from scrapers import gupy


def _iso_dias_atras(dias: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=dias)).isoformat().replace("+00:00", "Z")


def test_parse_converte_estado_remoto_deadline_1970_e_entidades():
    items = [
        {
            "id": 101,
            "name": "Analista SOC Júnior",
            "careerPageName": "Empresa A",
            "city": "Curitiba",
            "state": "Paraná",
            "workplaceType": "hybrid",
            "publishedDate": _iso_dias_atras(2),
            "applicationDeadline": "1970-01-01T00:00:00.000Z",
            "type": "vacancy_type_effective",
            "jobUrl": "https://empresaa.gupy.io/job/101?jobBoardSource=gupy_portal",
            "description": "Linux &amp; SIEM",
        },
        {
            "id": 102,
            "name": "Analista de Cibersegurança",
            "careerPageName": "Empresa B",
            "city": None,
            "state": None,
            "workplaceType": "remote",
            "publishedDate": _iso_dias_atras(1),
            "applicationDeadline": "2027-01-15T00:00:00.000Z",
            "type": "vacancy_type_internship",
            "jobUrl": "https://empresab.gupy.io/job/102?jobBoardSource=gupy_portal",
            "description": "Blue Team",
        },
        {
            "id": 103,
            "name": "Analista SOC Banco",
            "careerPageName": "Empresa C",
            "city": "São Paulo",
            "state": "São Paulo",
            "workplaceType": "on-site",
            "publishedDate": _iso_dias_atras(1),
            "type": "vacancy_type_talent_pool",
            "jobUrl": "https://empresac.gupy.io/job/103",
        },
        {
            "id": 104,
            "name": "Analista SOC Antiga",
            "careerPageName": "Empresa D",
            "city": "Ponta Grossa",
            "state": "Paraná",
            "workplaceType": "on-site",
            "publishedDate": _iso_dias_atras(30),
            "type": "vacancy_type_effective",
            "jobUrl": "https://empresad.gupy.io/job/104",
        },
    ]
    limite = datetime.now(timezone.utc) - timedelta(days=14)
    jobs, com_data, recentes = gupy._parse_items(items, limite)

    assert len(jobs) == 2
    assert (com_data, recentes) == (3, 2)

    j1, j2 = jobs
    assert j1["location"] == "Curitiba, PR"
    assert j1["modality"] == "híbrido"
    assert j1["deadline"] == ""
    assert j1["description"] == "Linux & SIEM"
    assert is_relevant(j1["title"], j1["location"], j1["modality"]) == (
        True,
        "prioridade_6_hibrido_curitiba_londrina",
    )

    assert j2["location"] == "Brasil"
    assert j2["modality"] == "remoto"
    assert j2["deadline"] == "2027-01-15"
    assert j2["job_type"] == "Estágio"


def test_scrape_deduplica_por_id_e_ignora_total_travado(monkeypatch):
    monkeypatch.setattr(gupy, "GUPY_SEARCH_TERMS", ["soc", "blue team"])
    monkeypatch.setattr(gupy, "GUPY_PAGE_SIZE", 2)
    monkeypatch.setattr(gupy, "GUPY_MAX_PAGES", 2)
    monkeypatch.setattr(gupy.time, "sleep", lambda s: None)

    recente = _iso_dias_atras(1)
    paginas = {
        ("soc", 0): {
            "data": [
                {"id": 1, "name": "Analista SOC", "jobUrl": "https://a.gupy.io/job/1", "publishedDate": recente},
                {"id": 2, "name": "SOC Analyst", "jobUrl": "https://b.gupy.io/job/2", "publishedDate": recente},
            ],
            "pagination": {"total": 2},
        },
        ("soc", 2): {
            "data": [
                {"id": 3, "name": "Blue Team Jr", "jobUrl": "https://c.gupy.io/job/3", "publishedDate": recente},
            ],
            "pagination": {"total": 2},
        },
        ("blue team", 0): {
            "data": [
                {"id": 3, "name": "Blue Team Jr", "jobUrl": "https://c.gupy.io/job/3?jobBoardSource=gupy_portal", "publishedDate": recente},
            ],
            "pagination": {"total": 1},
        },
    }

    def fake_fetch(url, params=None, extra_headers=None):
        chave = (params["jobName"], params["offset"])
        return json.dumps(paginas.get(chave, {"data": []}))

    monkeypatch.setattr(gupy, "fetch", fake_fetch)

    jobs = gupy.scrape()
    assert [j["id"] for j in jobs] == ["1", "2", "3"]


def test_extract_salary_from_html_extrai_faixa_unica():
    page = (
        '<html><script id="__NEXT_DATA__" type="application/json">'
        '{"props":{"pageProps":{"job":{"description":"Remuneracao R$3.500,00 a R$ 4.500,00",'
        '"prerequisites":"R$3.500,00 e bonus R$ 9.000"}}}}'
        '</script></html>'
    )
    assert gupy._extract_salary_from_html(page) == "R$ 3.500,00 - R$ 4.500,00"


def test_extract_salary_from_html_sem_valor_ou_json():
    assert gupy._extract_salary_from_html("<html>sem dados</html>") == ""
    assert (
        gupy._extract_salary_from_html(
            '<script id="__NEXT_DATA__">{"props":{"pageProps":{"job":{"description":"a combinar"}}}}</script>'
        )
        == ""
    )
