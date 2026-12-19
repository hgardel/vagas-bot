# Vagas Bot - Alerta de Vagas de Cibersegurança via Telegram

Bot que busca vagas de cibersegurança júnior em LinkedIn e InfoJobs, filtra pelas suas regras (localização e senioridade) e avisa no Telegram quando achar algo novo.

## Ordem de prioridade das vagas

1. Home office (qualquer lugar do Brasil)
2. Híbrido em Ponta Grossa
3. Presencial em Ponta Grossa
4. Híbrido em São Paulo
5. Presencial em São Paulo
6. Híbrido em Curitiba ou Londrina
7. Presencial em Curitiba ou Londrina

Vagas sem modalidade identificada chegam com o aviso "Modalidade não identificada, confira no link". Vagas de suporte de TI e desenvolvedor júnior só entram se forem em Ponta Grossa.

## Testar localmente

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
nano .env   # cola seu TELEGRAM_TOKEN e TELEGRAM_CHAT_ID
python main.py --debug
```
## Rodar no GitHub Actions

O workflow `.github/workflows/vagas.yml` roda o bot 6 vezes por dia.

1. Crie um bot no Telegram com o @BotFather e guarde o token.
2. Mande uma mensagem ao bot e abra `https://api.telegram.org/bot<TOKEN>/getUpdates` para achar o seu chat id.
3. No repositório, vá em Settings > Secrets and variables > Actions > New repository secret.
4. Crie `TELEGRAM_TOKEN` e `TELEGRAM_CHAT_ID`.
5. Rode o workflow uma vez em Actions > Alerta de Vagas > Run workflow.

Token e chat id nunca vão para o código. Localmente ficam no `.env`, ignorado pelo `.gitignore`.

## Estado das vagas já enviadas

O bot guarda as vagas já notificadas em `seen_jobs.json`, na branch `data`. A `main` fica só com código.

## Filtro opcional com IA (custo zero)

O bot funciona normalmente apenas com `matcher.py`. Se quiser uma segunda camada de avaliação (com **Gemini** como principal e **Groq** como fallback), configure nos Secrets do GitHub Actions (ou no `.env` local):

- `GEMINI_API_KEY`: chave gratuita do Google AI Studio (`gemini-3.5-flash-lite` por padrão).
- `GROQ_API_KEY`: chave gratuita do Groq Console (`openai/gpt-oss-20b` por padrão).
- `LLM_PROVIDER_ORDER`: ordem de tentativa (padrão `gemini,groq`; deixe vazio para desativar).
- `LLM_MAX_CALLS_PER_RUN`: limite de vagas analisadas pela IA por execução (padrão `10`).

Se um provedor falhar ou atingir limite, o bot tenta o próximo automaticamente; se todos falharem, envia a vaga usando apenas o filtro local.

## Referências

- Arquitetura inspirada em [career-ops](https://github.com/career-ops-hq/career-ops) (licença MIT, Santiago Fernández de Valderrama).

## Limitações

- Busca páginas públicas do LinkedIn e do InfoJobs, sem login. Se o HTML mudar ou o site limitar acessos, a coleta pode falhar.
- O InfoJobs não entrega empresa nem local. Essas vagas chegam sem esses campos.
- O filtro usa palavras-chave no título. Títulos fora do padrão podem passar ou ser perdidos.
- O GitHub pode atrasar execuções agendadas em horários de pico.
- Uso pessoal. Confira os termos de cada site antes de reutilizar.
