import requests
from config import TELEGRAM_TOKEN, TELEGRAM_CHAT_ID

PRIORIDADES = {
    "prioridade_1_remoto": "1. Home office (Brasil)",
    "prioridade_2_hibrido_pg": "2. Híbrido em Ponta Grossa",
    "prioridade_3_presencial_pg": "3. Presencial em Ponta Grossa",
    "prioridade_4_hibrido_sp": "4. Híbrido em São Paulo",
    "prioridade_5_presencial_sp": "5. Presencial em São Paulo",
    "prioridade_6_hibrido_curitiba_londrina": "6. Híbrido em Curitiba ou Londrina",
    "prioridade_7_presencial_curitiba_londrina": "7. Presencial em Curitiba ou Londrina",
    "modalidade_desconhecida": "Modalidade não identificada, confira no link",
}


def _descricao_erro(resp) -> str:
    try:
        return resp.json().get("description", "sem descrição")
    except ValueError:
        return "sem descrição"


def send_telegram(text: str) -> bool:
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print("[AVISO] TELEGRAM_TOKEN ou TELEGRAM_CHAT_ID não configurados. Pulando envio.")
        print(text)
        return False

    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "link_preview_options": {"is_disabled": True},
    }
    try:
        resp = requests.post(url, json=payload, timeout=15)
        resp.raise_for_status()
        return True
    except requests.HTTPError:
        print(f"[ERRO] Telegram recusou o envio: HTTP {resp.status_code}, {_descricao_erro(resp)}")
        return False
    except requests.RequestException as e:
        print(f"[ERRO] Falha de rede ao enviar mensagem no Telegram: {type(e).__name__}")
        return False


def format_job_message(job: dict, motivo: str, analise_llm: str = "") -> str:
    linhas = [
        f"Vaga: {job['title']}",
        f"Empresa: {job.get('company') or 'não informada'}",
        f"Local: {job.get('location') or 'não informado'}",
        f"Prioridade: {PRIORIDADES.get(motivo, motivo)}",
    ]
    if job.get("salary"):
        linhas.append(f"Salário: {job['salary']}")
    if job.get("posted"):
        linhas.append(f"Data: {job['posted']}")
    if analise_llm:
        linhas.append(f"Nota IA: {analise_llm}")
    linhas.append(f"Origem: {job.get('source') or 'não informada'}")
    linhas.append(f"Link: {job['url']}")
    return "\n".join(linhas)
