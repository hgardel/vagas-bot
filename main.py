import sys
import time
from config import LLM_MAX_CALLS_PER_RUN
from matcher import is_relevant
from llm_filter import avaliar_vaga, llm_esta_ativo, seniority_bloqueada
from storage import is_duplicate_signature, job_signature, load_seen, save_seen
from notifier import send_telegram, format_job_message

from scrapers import linkedin, infojobs, gupy, solides, remotar

SCRAPERS = [linkedin, infojobs, gupy, solides, remotar]


def main():
    debug = "--debug" in sys.argv

    seen = load_seen()
    novas_encontradas = 0
    falhas_envio = 0
    llm_chamadas = 0

    for scraper_module in SCRAPERS:
        nome = scraper_module.__name__.split(".")[-1]
        print(f"--- Buscando em: {nome} ---")
        try:
            jobs = scraper_module.scrape(debug=debug)
        except Exception as e:
            print(f"[ERRO] Scraper {nome} falhou: {e}")
            continue

        print(f"  {len(jobs)} vagas brutas encontradas em {nome}")

        for job in jobs:
            if job["url"] in seen:
                continue

            sig = job_signature(job.get("title", ""), job.get("company", ""))
            if sig and is_duplicate_signature(sig, seen):
                print(f"  [DUPLICADA] {job['title']} ({job.get('company')}) -> {nome}")
                seen.add(job["url"])
                continue

            relevante, motivo = is_relevant(
                job["title"], job.get("location", ""), job.get("modality", "")
            )

            if relevante:
                if seniority_bloqueada(job.get("seniority", "")):
                    print(f"  [DESCARTADA SENIORIDADE] {job['title']} ({job.get('seniority')})")
                    seen.add(job["url"])
                    if sig:
                        seen.add(sig)
                    continue

                source = job.get("source")
                if source == "Gupy":
                    full_desc, salary = gupy.fetch_details(job["url"])
                    if full_desc or salary:
                        job = dict(job)
                        if full_desc and len(full_desc) > len(job.get("description") or ""):
                            job["description"] = full_desc
                        if salary and not job.get("salary"):
                            job["salary"] = salary
                elif source in ("LinkedIn", "InfoJobs"):
                    fetcher = linkedin.fetch_details if source == "LinkedIn" else infojobs.fetch_details
                    full_desc, seniority = fetcher(job["url"])
                    if full_desc or seniority:
                        job = dict(job)
                        if full_desc and len(full_desc) > len(job.get("description") or ""):
                            job["description"] = full_desc
                        if seniority and not job.get("seniority"):
                            job["seniority"] = seniority
                    if seniority_bloqueada(job.get("seniority", "")):
                        print(f"  [DESCARTADA SENIORIDADE] {job['title']} ({job.get('seniority')})")
                        seen.add(job["url"])
                        if sig:
                            seen.add(sig)
                        continue

                enviar_vaga = True
                nota_ia = ""
                if llm_esta_ativo() and llm_chamadas < LLM_MAX_CALLS_PER_RUN:
                    llm_chamadas += 1
                    enviar_vaga, nota_ia = avaliar_vaga(job, motivo)

                if not enviar_vaga:
                    print(f"  [DESCARTADA IA] {job['title']} -> {nota_ia or 'sem nota'}")
                    seen.add(job["url"])
                    if sig:
                        seen.add(sig)
                    continue

                msg = format_job_message(job, motivo, analise_llm=nota_ia)
                enviado = send_telegram(msg)
                if enviado:
                    novas_encontradas += 1
                    print(f"  [NOVA] {job['title']} -> {motivo}")
                    seen.add(job["url"])
                    if sig:
                        seen.add(sig)
                else:
                    falhas_envio += 1
                    print(f"  [FALHOU ENVIO] {job['title']} -> vai tentar de novo na próxima rodada")
            else:
                seen.add(job["url"])

        time.sleep(2)

    save_seen(seen)
    print(f"\nConcluído. {novas_encontradas} vaga(s) nova(s) notificada(s).")

    if falhas_envio and novas_encontradas == 0:
        print(f"[ERRO] {falhas_envio} envio(s) ao Telegram falharam e nenhuma vaga foi entregue.")
        sys.exit(1)


if __name__ == "__main__":
    main()
