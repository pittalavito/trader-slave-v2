# Regole di codice

Le regole che valgono per ogni modifica e i controlli da fare prima di una PR. Le scelte di struttura e librerie sono in [architettura/backend.md](../architettura/backend.md) e [architettura/frontend.md](../architettura/frontend.md).

## Lingua e stile

- **Codice in inglese**: nomi, docstring, commenti, messaggi di errore e di log.
- **Documenti `.md` in italiano**, come questo.
- Righe fino a **140 caratteri** (ruff, `line-length = 140`).
- Nessun nome di persona reale nei testi del repository (documenti, demo, test, dati d'esempio): si usano `admin@example.com` e l'utente demo "Andrea".

## Leggibilità del backend (Python)

| Regola | Limite |
| --- | --- |
| Lunghezza di un file | meno di 300 righe; oltre si divide |
| Lunghezza di una funzione | 25-30 righe al massimo |
| Parametri di una funzione | 3-4 al massimo; oltre si raggruppano in una dataclass (ruff `PLR0913`, `max-args = 4`) |
| Complessità | ruff `C901`, `max-complexity = 8` |
| Annidamento | 2 livelli al massimo: si usano le guard clause (uscire subito dai casi particolari) |

- **Niente `dict[str, Any]` per dati strutturati**: si usano dataclass, modelli Pydantic o `TypedDict` (vedi "Modelli tipizzati" nell'architettura).
- **Nomi espliciti**: booleani con `is_` / `has_`, collezioni al plurale, costanti in `UPPER_CASE`.
- **Niente `except Exception`**: si catturano solo le eccezioni previste, o quelle della gerarchia in `app/core/errors.py`.
- **Docstring in stile Google** per le funzioni e le classi pubbliche.
- **mypy strict** su tutto: il codice non passa se un tipo non torna.
- Soldi sempre in `Decimal`, date sempre in UTC, ora corrente solo da `Clock` (mai `datetime.now()`).

## Struttura di un modulo

Ogni area in `backend/app/modules/<area>/` ha la stessa forma:

```
modules/<area>/
├── schemas.py                 dati in entrata e uscita da API e service
├── services/*_service.py      solo logica, nessuna query
└── repositories/
    ├── *_repository.py        tutte le query, un repository per tabella
    └── models/                creati solo se servono, sempre con questi nomi
        ├── tables.py          tabelle (e TypedDict delle colonne JSON)
        ├── query_params.py    parametri delle query
        └── query_results.py   risultati che non sono una tabella
```

- Gli endpoint in `app/api/` e i comandi della CLI chiamano **solo i service**.
- I service usano i repository e decidono dove inizia e finisce la transazione.
- I repository **non usano mai** i service né `schemas.py`; ereditano `Repository[Modello]` da `app/db/repository.py`.

I dettagli sono in [architettura/backend.md](../architettura/backend.md#struttura-delle-cartelle).

## Frontend

- Stile e formattazione con **Biome** (`biome.json`), test con **Vitest**.
- I tipi dell'API si generano dallo schema del backend, non si scrivono a mano: dopo una modifica all'API lanciare `npm run api:types` nella cartella `frontend` e committare `openapi.json` e `src/api/schema.d.ts`.

## Controlli prima di una PR

Sono gli stessi della CI (`.github/workflows/ci.yml`): se passano in locale, passano anche lì.

Backend, nella cartella `backend`:

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest
```

I test usano un Postgres vero: il database `trader_test` (si crea una volta, vedi [avvio-locale.md](avvio-locale.md#3-database)). Se la password del database non è `trader`, impostare `TEST_DATABASE_URL`, per esempio:

- PowerShell: `$env:TEST_DATABASE_URL="postgresql+psycopg://trader:PASSWORD@127.0.0.1:5432/trader_test"`
- bash: `export TEST_DATABASE_URL=postgresql+psycopg://trader:PASSWORD@127.0.0.1:5432/trader_test`

Per sistemare da soli stile e formattazione: `uv run ruff check --fix . && uv run ruff format .`

Frontend, nella cartella `frontend`:

```bash
npm run lint             # Biome; npm run format sistema da solo
npm test                 # Vitest
npm run build            # controllo dei tipi TypeScript e build
```
