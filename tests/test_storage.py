from storage import is_duplicate_signature, job_signature


def test_assinatura_ignora_empresa_vazia():
    assert job_signature("Analista SOC", "") is None
    assert job_signature("Analista SOC", "   ") is None


def test_assinatura_normaliza_codigo_pipe_e_empresa_generica():
    s1 = job_signature("12728266 - Analista SOC | Time Blue", "Grupo Acme Oficial")
    s2 = job_signature("Analista SOC", "Acme Tecnologia Ltda")
    assert s1 == s2 == "sig:analista soc|acme"


def test_assinatura_ignora_banco_como_nucleo():
    s1 = job_signature("Analista de Segurança da Informação", "Banco Exemplo")
    s2 = job_signature("Analista de Segurança da Informação", "Exemplo Unibanco")
    assert s1 == s2


def test_duplicata_por_prefixo_quando_titulo_longo():
    seen = {job_signature("Analista de Segurança da Informação", "Acme Oficial")}
    s2 = job_signature("Analista de Segurança da Informação Júnior", "Acme Tech")
    s_outra = job_signature("Analista de Segurança da Informação Júnior", "Beta Tech")
    assert is_duplicate_signature(s2, seen) is True
    assert is_duplicate_signature(s_outra, seen) is False
