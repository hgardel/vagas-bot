import requests

import notifier

TOKEN = "TOKEN_SECRETO_123"


class RespostaFalsa:
    status_code = 401

    def json(self):
        return {"ok": False, "error_code": 401, "description": "Unauthorized"}

    def raise_for_status(self):
        raise requests.HTTPError(
            f"401 Client Error: Unauthorized for url: "
            f"https://api.telegram.org/bot{TOKEN}/sendMessage"
        )


def configurar(monkeypatch):
    monkeypatch.setattr(notifier, "TELEGRAM_TOKEN", TOKEN)
    monkeypatch.setattr(notifier, "TELEGRAM_CHAT_ID", "123")


def test_falha_401_nao_vaza_token(monkeypatch, capsys):
    configurar(monkeypatch)
    monkeypatch.setattr(notifier.requests, "post", lambda *a, **k: RespostaFalsa())

    resultado = notifier.send_telegram("oi")

    saida = capsys.readouterr().out
    assert resultado is False
    assert TOKEN not in saida
    assert "401" in saida
    assert "Unauthorized" in saida


def test_falha_de_rede_nao_vaza_token(monkeypatch, capsys):
    configurar(monkeypatch)

    def post_com_timeout(*args, **kwargs):
        raise requests.ConnectionError(f"timeout em https://api.telegram.org/bot{TOKEN}/sendMessage")

    monkeypatch.setattr(notifier.requests, "post", post_com_timeout)

    resultado = notifier.send_telegram("oi")

    assert resultado is False
    assert TOKEN not in capsys.readouterr().out


def test_sem_credenciais_retorna_false(monkeypatch):
    monkeypatch.setattr(notifier, "TELEGRAM_TOKEN", "")
    monkeypatch.setattr(notifier, "TELEGRAM_CHAT_ID", "")

    assert notifier.send_telegram("oi") is False


def test_formato_minimalista_sem_emoji_nem_html():
    job = {"title": "Analista SOC", "company": "", "location": "Curitiba, PR",
           "source": "InfoJobs", "url": "https://exemplo.com/1"}
    msg = notifier.format_job_message(job, "modalidade_desconhecida")
    assert msg.splitlines()[0] == "Vaga: Analista SOC"
    assert "Empresa: não informada" in msg
    assert "<" not in msg
    assert not any(ord(c) > 0x2000 for c in msg)


def test_envio_desativa_preview_do_link(monkeypatch):
    configurar(monkeypatch)
    enviados = []

    class Ok:
        def raise_for_status(self):
            pass

    monkeypatch.setattr(notifier.requests, "post", lambda url, **k: enviados.append(k) or Ok())
    assert notifier.send_telegram("oi") is True
    assert enviados[0]["json"]["link_preview_options"] == {"is_disabled": True}
    assert "parse_mode" not in enviados[0]["json"]


def test_inclui_salario_sem_caractere_fora_do_limite():
    job = {
        "title": "Analista SOC",
        "company": "Empresa X",
        "location": "Curitiba, PR",
        "salary": "R$ 3.500 - R$ 4.500/mês",
        "source": "Gupy",
        "url": "https://exemplo.com/2",
    }
    msg = notifier.format_job_message(job, "prioridade_6_hibrido_curitiba_londrina")
    assert "Salário: R$ 3.500 - R$ 4.500/mês" in msg
    assert not any(ord(c) > 0x2000 for c in msg)
