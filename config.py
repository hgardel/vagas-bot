"""
Configurações do bot de vagas.
Edite as listas abaixo pra ajustar o que ele procura.
"""
import os
from dotenv import load_dotenv
load_dotenv()

KEYWORDS_CYBER_PT = [
    "analista de segurança",
    "analista de cibersegurança",
    "analista de segurança da informação",
    "segurança da informação",
    "analista soc",
    "blue team",
    "secops",
    "security operations center",
    "resposta a incidentes",
]

KEYWORDS_CYBER_EN = [
    "cybersecurity analyst",
    "security analyst",
    "information security analyst",
    "soc analyst",
    "blue team analyst",
    "secops analyst",
    "incident response analyst",
    "threat detection analyst",
    "cyber security analyst",
    "it security analyst",
    "junior cybersecurity",
]

ALL_CYBER_KEYWORDS = KEYWORDS_CYBER_PT + KEYWORDS_CYBER_EN

# Termos de ADS (só valem pra vaga presencial em PG)
KEYWORDS_ADS = [
    "desenvolvedor jr",
    "desenvolvedor junior",
    "programador jr",
    "programador junior",
    "analista de sistemas jr",
    "suporte de ti",
    "suporte tecnico",
    "estagio de ti",
    "estagiario de ti",
    "analista de ti",
]

EXCLUDE_KEYWORDS = [
    "senior", "sênior", "sr.", "sr ", "sr",
    "pleno", "lead", "especialista", "mid-level", "mid level", "midlevel",
    "coordenador", "gerente", "gestor", "head", "pl",
    "seguranca do trabalho", "segurança do trabalho",
    "tecnico de seguranca do trabalho", "técnico de segurança do trabalho",
    "engenheiro de seguranca do trabalho", "engenheiro de segurança do trabalho",
    "safety analyst", "safety officer", "occupational safety",
    "seguranca patrimonial", "segurança patrimonial",
    "vigilante", "porteiro", "red team", "pentest", "pentester", 
]


CIDADE_BASE_PRESENCIAL = "ponta grossa"
CIDADES_REMOTO_PRIORITARIAS = ["curitiba"]
CIDADES_ALVO_PR = [
    "curitiba",
    "londrina",
    "araucaria",
    "pinhais",
    "sao jose dos pinhais",
    "colombo",
]

UF_ESTADOS_VIZINHOS = ["sc", "sp", "rs"]

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

MAX_JOB_AGE_DAYS = 14

SEEN_JOBS_FILE = os.environ.get("SEEN_JOBS_FILE", "seen_jobs.json")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
}

LINKEDIN_MAX_PAGES = 2

INFOJOBS_PROVINCIA_PARANA = 179

INFOJOBS_SEARCH_TERMS = [
    "cybersecurity",
    "seguranca da informacao",
    "blue team",
    "soc analyst",
    "analista de ciberseguranca",
]

LLM_PROVIDER_ORDER = [
    p.strip().lower()
    for p in os.environ.get("LLM_PROVIDER_ORDER", "gemini,groq").split(",")
    if p.strip()
]
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "").strip() or "gemini-3.5-flash-lite"
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.environ.get("GROQ_MODEL", "").strip() or "openai/gpt-oss-20b"
LLM_MAX_CALLS_PER_RUN = int(os.environ.get("LLM_MAX_CALLS_PER_RUN") or "10")

GUPY_SEARCH_TERMS = [
    "cibersegurança",
    "cybersecurity",
    "segurança da informação",
    "analista soc",
    "soc analyst",
    "blue team",
    "secops",
    "segurança cibernética",
]

GUPY_PAGE_SIZE = 100
GUPY_MAX_PAGES = 2
GUPY_SKIP_TALENT_POOL = True

SOLIDES_SEARCH_TERMS = [
    "cibersegurança",
    "cybersecurity",
    "segurança da informação",
    "analista soc",
    "blue team",
]

SOLIDES_QUERIES = [
    ("remoto", ""),
    ("hibrido", "PR"),
    ("presencial", "PR"),
    ("hibrido", "SP"),
    ("presencial", "SP"),
]

SOLIDES_PAGE_SIZE = 20
SOLIDES_MAX_PAGES = 2

REMOTAR_SEARCH_TERMS = [
    "cibersegurança",
    "cybersecurity",
    "segurança da informação",
    "analista soc",
    "soc analyst",
    "blue team",
]
