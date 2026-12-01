# trader-slave-v2

**Roadmap:** https://pittalavito.github.io/trader-slave-v2/

Trader Slave esegue in automatico strategie di trading su criptovalute: la strategia decide quando entrare, l'app applica sempre le stesse regole di rischio, esegue gli ordini e tiene i conti dei portafogli. È pensata per più utenti, ognuno con più portafogli.

## Struttura

| Cartella | Cosa contiene |
| --- | --- |
| `backend/` | API in Python (FastAPI) e motore dei bot |
| `frontend/` | Interfaccia web in React (Vite + TypeScript) |
| `deploy/` | Caddy: serve il frontend, fa da proxy verso l'API e gestisce HTTPS |
| `docs/` | [Architettura del backend](docs/architettura-backend.md) e guide, come [mettere l'app su un server](docs/server.md) |
| `site/` | La [roadmap di sviluppo](https://pittalavito.github.io/trader-slave-v2/), pubblicata su GitHub Pages |

Struttura, librerie e regole del backend sono in [docs/architettura-backend.md](docs/architettura-backend.md). Il motore è diviso in sei livelli (`backend/app/engine/layers.py`): 
- dati di mercato,
- segnale,
- rischio,
- dimensionamento,
- esecuzione
- portafoglio.

Ogni strategia implementa solo il livello del segnale; gli altri sono comuni a tutte.
In produzione girano cinque servizi Docker: `db` (PostgreSQL), `api`, `worker` (il motore, sempre acceso), `jobs` (i lavori lunghi, come il caricamento dei dati di mercato) e `web` (Caddy con il frontend).

## Sviluppo in locale

Backend (serve [uv](https://docs.astral.sh/uv/) e Docker per il database):

```bash
docker compose up -d db          # PostgreSQL con TimescaleDB
cd backend
uv sync                          # installa le dipendenze bloccate in uv.lock
export DATABASE_URL=postgresql+psycopg://trader:<POSTGRES_PASSWORD>@127.0.0.1:5432/trader
uv run alembic upgrade head      # crea le tabelle
uv run uvicorn app.main:app --reload
```

Controlli prima di una PR (gli stessi della CI):

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest                    # usa TEST_DATABASE_URL, di default il database di test in locale
```

Il database di test si crea una volta con `docker compose exec db createdb -U trader trader_test`; se la password non è `trader`, imposta `TEST_DATABASE_URL`.

Per i caricamenti dei dati di mercato avviati dalla pagina admin serve anche il processo dei lavori, in un altro terminale (stesso `DATABASE_URL`):

```bash
cd backend
uv run python -m app.jobs_worker # esegue i caricamenti uno alla volta e salva l'avanzamento
```

Sul PC locale il cookie di accesso funziona su `http://127.0.0.1` e `http://localhost`. Il primo amministratore si crea con `uv run python -m app.cli create-user --email admin@example.com --role admin`; poi la pagina "Dati di mercato" è nel menu in alto.

Frontend, in un altro terminale (le chiamate a `/api` vanno al backend locale):

```bash
cd frontend
npm install
npm run dev
```

Tutto insieme con Docker, come sul server:

```bash
cp .env.example .env
docker compose up --build
```

L'app risponde su http://localhost.

## Deploy

Vedi [docs/server.md](docs/server.md). Una volta configurato il server, ogni push su `main` lo aggiorna in automatico.
