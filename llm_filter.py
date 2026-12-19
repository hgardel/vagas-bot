import json
import re
import requests
from config import (
    LLM_PROVIDER_ORDER,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GROQ_API_KEY,
    GROQ_MODEL,
)


def _provedores_ativos() -> list[str]:
    ativos = []
    for p in LLM_PROVIDER_ORDER:
        if p == "gemini" and GEMINI_API_KEY and p not in ativos:
            ativos.append(p)
        elif p == "groq" and GROQ_API_KEY and p not in ativos:
            ativos.append(p)
    return ativos


def llm_esta_ativo() -> bool:
    return bool(_provedores_ativos())


def _sanitizar_nota(texto, limite: int = 160) -> str:
    if not texto:
        return ""
    limpo = "".join(ch if ord(ch) <= 0x2000 and ch not in "<>" else " " for ch in str(texto))
    limpo = re.sub(r"(https?://|www\.)\S+", "", limpo, flags=re.IGNORECASE)
    return " ".join(limpo.split())[:limite]


def _interpretar_bool(valor, padrao: bool = True) -> bool:
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, str):
        v = valor.strip().lower()
        if v in ("false", "0", "nao", "não", "no"):
            return False
        if v in ("true", "1", "sim", "yes"):
            return True
    return padrao


def _montar_prompt(job: dict, motivo: str) -> str:
    return (
        "Avalie esta vaga para um candidato de nivel junior/estagio em ciberseguranca "
        "(SOC Tier 1, Blue Team, seguranca da informacao) ou TI geral somente em Ponta Grossa, PR.\n"
        f"Titulo: {job.get('title', '')}\n"
        f"Empresa: {job.get('company') or 'nao informada'}\n"
        f"Local: {job.get('location') or 'nao informado'}\n"
        f"Origem: {job.get('source') or 'nao informada'}\n"
        f"Regra do filtro local: {motivo}\n\n"
        "Responda SOMENTE com um objeto JSON no formato:\n"
        '{"enviar": true, "nota": "frase curta em portugues sem emoji e sem HTML"}\n\n'
        "Regras:\n"
        "- Marque enviar como false apenas se for claramente senior/pleno/especialista/lider/gerente "
        "ou fora da area (ex.: seguranca do trabalho, vigilancia, patrimonio).\n"
        "- Na duvida, marque enviar como true.\n"
        "- Na nota, diga em ate 15 palavras se parece aderente ou o que conferir no link."
    )


def _chamar_gemini(prompt: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": GEMINI_API_KEY,
    }
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
        },
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=20)
    resp.raise_for_status()
    data = resp.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]


def _chamar_groq(prompt: str) -> str:
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {GROQ_API_KEY}",
    }
    payload = {
        "model": GROQ_MODEL,
        "temperature": 0.1,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "Responda apenas em JSON valido."},
            {"role": "user", "content": prompt},
        ],
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=20)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


def avaliar_vaga(job: dict, motivo: str) -> tuple[bool, str]:
    provedores = _provedores_ativos()
    if not provedores:
        return True, ""

    prompt = _montar_prompt(job, motivo)
    for provedor in provedores:
        try:
            if provedor == "gemini":
                bruto = _chamar_gemini(prompt)
            else:
                bruto = _chamar_groq(prompt)

            resultado = json.loads(bruto)
            if not isinstance(resultado, dict):
                raise ValueError("resposta nao eh objeto JSON")

            enviar = _interpretar_bool(resultado.get("enviar"), padrao=True)
            nota = _sanitizar_nota(resultado.get("nota", ""))
            return enviar, nota
        except requests.HTTPError as e:
            status = e.response.status_code if e.response is not None else "sem status"
            print(f"  [AVISO] LLM ({provedor}) retornou HTTP {status}. Tentando proximo fallback.")
        except (requests.RequestException, KeyError, IndexError, ValueError, TypeError) as e:
            print(f"  [AVISO] LLM ({provedor}) falhou ({type(e).__name__}). Tentando proximo fallback.")

    return True, ""
