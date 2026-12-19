import pytest

from matcher import is_relevant

PG = "Ponta Grossa, PR"
SP = "São Paulo, SP"
CWB = "Curitiba, PR"
LDB = "Londrina, PR"

CASOS = [
    # prioridades
    ("Analista SOC", PG, "remoto", (True, "prioridade_1_remoto")),
    ("Analista SOC", "Curitiba, PR", "remoto", (True, "prioridade_1_remoto")),
    ("Analista SOC", SP, "remoto", (True, "prioridade_1_remoto")),
    ("Security Analyst", "Brasil", "remoto", (True, "prioridade_1_remoto")),
    ("Analista SOC", PG, "híbrido", (True, "prioridade_2_hibrido_pg")),
    ("Analista SOC", PG, "presencial", (True, "prioridade_3_presencial_pg")),
    ("Analista SOC", SP, "híbrido", (True, "prioridade_4_hibrido_sp")),
    ("Analista SOC", SP, "presencial", (True, "prioridade_5_presencial_sp")),
    ("Analista SOC", CWB, "híbrido", (True, "prioridade_6_hibrido_curitiba_londrina")),
    ("Analista SOC", LDB, "híbrido", (True, "prioridade_6_hibrido_curitiba_londrina")),
    ("Analista SOC", CWB, "presencial", (True, "prioridade_7_presencial_curitiba_londrina")),
    ("Analista SOC", LDB, "presencial", (True, "prioridade_7_presencial_curitiba_londrina")),
    ("Analista SOC", SP, "", (True, "modalidade_desconhecida")),
    ("Suporte de TI", PG, "", (True, "modalidade_desconhecida")),
    # rejeições
    ("Analista SOC Sênior", PG, "presencial", (False, "excluido_por_senioridade")),
    ("Motorista", PG, "presencial", (False, "titulo_nao_bate")),
    ("SOC Analyst", "Lisbon, Portugal", "remoto", (False, "fora_do_brasil")),
    ("Analista SOC", "Maringá, PR", "presencial", (False, "presencial_fora_de_pg_sp")),
    ("Analista SOC", "Maringá, PR", "híbrido", (False, "hibrido_fora_de_pg_sp")),
    ("Suporte de TI", CWB, "presencial", (False, "presencial_fora_de_pg_sp")),
    ("Suporte de TI", LDB, "híbrido", (False, "hibrido_fora_de_pg_sp")),
    ("Suporte de TI", SP, "presencial", (False, "presencial_fora_de_pg_sp")),
    ("Suporte de TI", SP, "", (False, "nao_bateu_nenhuma_regra")),
    ("Suporte de TI", PG, "remoto", (False, "nao_bateu_nenhuma_regra")),
    ("Analista de Segurança Júnior - Red Team", SP, "híbrido", (False, "excluido_por_senioridade")),
    # ordem das regras e bordas
    ("Analista SOC", PG, "remoto ou híbrido", (True, "prioridade_1_remoto")),
    ("Analista SOC", PG, "presencial ou híbrido", (True, "prioridade_2_hibrido_pg")),
    ("Analista SOC", "", "remoto", (True, "prioridade_1_remoto")),
    ("Analista SOC", "Ponta Grossa, PR (Remoto)", "", (True, "prioridade_1_remoto")),
    ("Técnico de Segurança do Trabalho", PG, "presencial", (False, "excluido_por_senioridade")),
    ("Analista de Segurança Cibernética - PL", SP, "remoto", (False, "excluido_por_senioridade")),
    ("Analista de TI", PG, "", (True, "modalidade_desconhecida")),
    ("Analista de TI", SP, "", (False, "nao_bateu_nenhuma_regra")),
    ("Analista SOC", "Manaus, AM", "", (False, "nao_bateu_nenhuma_regra")),
    ("Analista SOC", "", "", (True, "modalidade_desconhecida")),
]


@pytest.mark.parametrize("titulo, local, modalidade, esperado", CASOS)
def test_is_relevant(titulo, local, modalidade, esperado):
    assert is_relevant(titulo, local, modalidade) == esperado
