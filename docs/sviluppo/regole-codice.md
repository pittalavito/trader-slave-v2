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

## Struttura e nomi

Una regola sola per tutto il backend (aree, motore, clients, core): **in ogni cartella i file di logica, accanto `models/` per i dati e `interfaces.py` per le interfacce**. Gli enum sono dati: stanno in `enums.py` dentro i dati della cartella che li possiede, mai sparsi. Nessuna classe di dati dentro un file di logica.

**Una sottocartella si crea solo da 3 file in su** (senza contare `__init__.py`). Con meno file, i file stanno nella cartella sopra: `clients/kraken.py` e non `clients/kraken/client.py`; `risk/risk_models.py` e non `risk/models/risk_models.py`. Quando una parte cresce oltre i 2 file, si crea la cartella. Niente cartelle vuote "per dopo": si creano quando arriva il codice (la roadmap fa da promemoria).

### Un'area

Un'area ha **una sola** cartella `models/` con tutti i suoi dati, qualunque livello li usi. La forma completa, per un'area grande come `market`:

```
modules/<area>/
├── models/                          tutti i dati dell'area, sempre con questi nomi, creati solo se servono
│   ├── enums.py                     enum dell'area, usati da tutti i livelli (tabelle comprese)
│   ├── requests.py                  cosa riceve l'API: classi `...Request`
│   ├── responses.py                 cosa restituisce l'API: classi `...Response`
│   ├── <nome>_models.py             dati di un service; i lavori in coda finiscono in `...Job`
│   ├── tables.py                    solo tabelle
│   ├── columns.py                   forma delle colonne: TypedDict dei JSON e simili
│   ├── query_params.py              parametri delle query
│   └── query_results.py             risultati che non sono una tabella
├── controllers/                     le due porte d'ingresso dell'area
│   ├── <argomento>_controller.py    endpoint dell'API (uno o più per area, uno per argomento)
│   └── <area>_job_controller.py     lavori in coda: quale service esegue ogni lavoro
├── services/
│   ├── <nome>_service.py            solo logica, una classe `<Nome>Service`; nessuna query
│   └── helpers/                     pezzi usati dai service, col nome del service davanti (con meno di 3 file, accanto ai service)
└── repositories/
    └── *_repository.py              tutte le query, un repository per tabella
```

Un'area piccola segue la regola dei 3 file: se ha un solo controller, un solo service o un solo repository, il file sta direttamente in `modules/<area>/` (per esempio `cost_profiles/cost_profile_service.py`); se ha meno di 3 file di dati, anche quelli stanno lì (`jobs/tables.py`).

- Chi entra nell'area (API, processo dei lavori, CLI) chiama **solo i service**.
- I service usano i repository e decidono dove inizia e finisce la transazione. Possono usare i dati di `models/` (ricevono una `...Request`, restituiscono una `...Response`), **mai** i file controller.
- I repository **non usano mai** service, controller né i dati dell'API (`requests.py`, `responses.py`); ereditano `Repository[Modello]` da `app/db/repository.py` (controllato da `tests/test_architecture.py`).
- **Ogni tabella** sta nel `tables.py` della sua area, anche quelle delle code (`jobs`, `engine_commands`); il motore non ha tabelle.
- `app/api/` tiene solo i pezzi comuni: dipendenze, errori, salute dell'app, login. `jobs_worker.py` raccoglie i `*_job_controller.py` delle aree.

### Il motore

`app/engine/` è **chiuso**: importa solo se stesso e valori, id ed enum di `app/core/models/` (`value_models.py`, `id_models.py`, `enums.py`), errori e log di `app/core` (controllato da `tests/test_architecture.py`). Stessa forma: `interfaces.py` (i livelli), `models/` per i dati comuni con `models/enums.py`, e in ogni sottocartella `<nome>_models.py` e, se serve, `interfaces.py`.

### Nomi

| Cosa | Nome |
| --- | --- |
| Enum | finisce in `...Type` (che cos'è) o `...Status` (a che punto è): `RunType`, `DirectionType`, `OrderStatus` |
| Colonna con un enum "tipo" | nome completo, mai solo `type` o `kind`: `run_type`, `event_type`, `message_type` |
| Long/short | `DirectionType`, colonna `direction`; buy/sell resta `OrderSideType`, colonna `side`, come negli exchange |
| Dati dell'API | `...Request` in `requests.py`, `...Response` in `responses.py` |
| Lavoro in coda | `...Job`, nel `<nome>_models.py` del service che lo esegue |
| Service | la classe ha il nome del file: `launch_service.py` → `LaunchService` |

I dettagli sono in [architettura/backend.md](../architettura/backend.md#struttura-delle-cartelle).

## Frontend

- Stile e formattazione con **Biome** (`biome.json`), test con **Vitest**.
- Ogni area ha le cartelle fisse `components/`, `api/`, `models/`, `helpers/` (dettagli in [architettura/frontend.md](../architettura/frontend.md#struttura-delle-cartelle)). Gli helper hanno il nome di quello che fanno; quello che serve a più aree va in `src/shared/`, mai copiato. I tipi hanno lo stesso nome del backend e le chiavi delle traduzioni per i valori di un enum hanno il nome dell'enum (`backtest.directionType.long`).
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
