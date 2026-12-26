import requests
import llm_filter


VAGA = {
    "title": "Analista SOC",
    "company": "Empresa X",
    "location": "Brasil",
    "source": "LinkedIn",
}


def test_desligado_retorna_true_sem_chamar_api(monkeypatch):
    monkeypatch.setattr(llm_filter, "LLM_PROVIDER_ORDER", ["gemini", "groq"])
    monkeypatch.setattr(llm_filter, "GEMINI_API_KEY", "")
    monkeypatch.setattr(llm_filter, "GROQ_API_KEY", "")

    def nao_deve_chamar(*args, **kwargs):
        raise AssertionError("Nao deveria chamar HTTP sem chave")

    monkeypatch.setattr(llm_filter.requests, "post", nao_deve_chamar)
    assert llm_filter.avaliar_vaga(VAGA, "prioridade_1_remoto") == (True, "")


def test_sanitiza_emoji_html_e_none():
    limpo = llm_filter._sanitizar_nota("Boa vaga <br> 🚀 — conferir requisitos")
    assert "<" not in limpo and ">" not in limpo
    assert not any(ord(c) > 0x2000 for c in limpo)
    assert "Boa vaga" in limpo
    assert llm_filter._sanitizar_nota(None) == ""


def test_fallback_gemini_para_groq_sem_vazar_chaves(monkeypatch, capsys):
    chave_gemini = "CHAVE_GEMINI_SECRETA"
    chave_groq = "gsk_CHAVE_GROQ_SECRETA"
    monkeypatch.setattr(llm_filter, "LLM_PROVIDER_ORDER", ["gemini", "groq"])
    monkeypatch.setattr(llm_filter, "GEMINI_API_KEY", chave_gemini)
    monkeypatch.setattr(llm_filter, "GROQ_API_KEY", chave_groq)
    monkeypatch.setattr(llm_filter, "GEMINI_MODEL", "gemini-3.5-flash-lite")
    monkeypatch.setattr(llm_filter, "GROQ_MODEL", "openai/gpt-oss-20b")

    chamadas = []

    class RespostaGeminiErro:
        status_code = 503

        def raise_for_status(self):
            raise requests.HTTPError(f"503 em {chave_gemini}", response=self)

    class RespostaGroqOk:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "choices": [
                    {
                        "message": {
                            "content": '{"enviar": true, "nota": "Aderente a SOC junior, conferir requisitos"}'
                        }
                    }
                ]
            }

    def fake_post(url, headers=None, json=None, timeout=None):
        chamadas.append(url)
        if "generativelanguage.googleapis.com" in url:
            assert headers["x-goog-api-key"] == chave_gemini
            assert "temperature" not in json["generationConfig"]
            return RespostaGeminiErro()
        assert "api.groq.com" in url
        assert headers["Authorization"] == f"Bearer {chave_groq}"
        return RespostaGroqOk()

    monkeypatch.setattr(llm_filter.requests, "post", fake_post)

    enviar, nota = llm_filter.avaliar_vaga(VAGA, "prioridade_1_remoto")
    saida = capsys.readouterr().out
    assert enviar is True
    assert "Aderente a SOC junior" in nota
    assert len(chamadas) == 2
    assert chave_gemini not in saida
    assert chave_groq not in saida
    assert "503" in saida


def test_falha_nos_dois_provedores_faz_fail_open_sem_vazar_chaves(monkeypatch, capsys):
    chave_gemini = "CHAVE_GEMINI_SECRETA"
    chave_groq = "gsk_CHAVE_GROQ_SECRETA"
    monkeypatch.setattr(llm_filter, "LLM_PROVIDER_ORDER", ["gemini", "groq"])
    monkeypatch.setattr(llm_filter, "GEMINI_API_KEY", chave_gemini)
    monkeypatch.setattr(llm_filter, "GROQ_API_KEY", chave_groq)

    def fake_post_erro(*args, **kwargs):
        raise requests.Timeout(f"timeout {chave_gemini} {chave_groq}")

    monkeypatch.setattr(llm_filter.requests, "post", fake_post_erro)

    enviar, nota = llm_filter.avaliar_vaga(VAGA, "prioridade_1_remoto")
    saida = capsys.readouterr().out
    assert (enviar, nota) == (True, "")
    assert chave_gemini not in saida
    assert chave_groq not in saida

def test_remove_links_da_nota():
    assert "http" not in llm_filter._sanitizar_nota("confira https://golpe.com agora")


def test_senioridade_prompt_inclui_modalidade_e_descricao():
    import llm_filter as lf

    job = {
        "title": "Analista de Ciberseguranca",
        "company": "SGA",
        "location": "Belo Horizonte, MG",
        "modality": "remoto",
        "source": "Solides",
        "description": "Experiencia minima de cinco anos em Seguranca da Informacao.",
    }
    prompt = lf._montar_prompt(job, "prioridade_1_remoto")
    assert "Modalidade (campo estruturado do portal): remoto" in prompt
    assert "Experiencia minima de cinco anos" in prompt


def test_senioridade_nivel_pleno_ou_senior_forca_descarte(monkeypatch):
    import json
    import llm_filter as lf

    monkeypatch.setattr(lf, "_provedores_ativos", lambda: ["gemini"])
    monkeypatch.setattr(
        lf,
        "_chamar_gemini",
        lambda prompt: json.dumps({
            "enviar": True,
            "nivel": "Sênior",
            "experiencia": "5+ anos",
            "nota": "Exige cinco anos em SOC/CSIRT.",
        }),
    )
    enviar, nota = lf.avaliar_vaga({"title": "Analista", "description": "5 anos"}, "prioridade_1_remoto")
    assert enviar is False
    assert "cinco anos" in nota


def test_seniority_bloqueada_respeita_niveis_de_entrada():
    import llm_filter as lf

    assert lf.seniority_bloqueada("Sênior") is True
    assert lf.seniority_bloqueada("Pleno") is True
    assert lf.seniority_bloqueada("Mid-Senior level") is True
    assert lf.seniority_bloqueada("Júnior, Pleno") is False
    assert lf.seniority_bloqueada("Estágio") is False
    assert lf.seniority_bloqueada("Entry level") is False
    assert lf.seniority_bloqueada("") is False
