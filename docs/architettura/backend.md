# Architettura del backend

Stato: **decisa** il 26 novembre 2026. Le righe segnate *proposta* non sono ancora state discusse.

Questo documento fissa struttura e librerie del backend. Ogni fase della [roadmap](https://pittalavito.github.io/trader-slave-v2/) aggiunge pezzi dentro questa struttura, senza cambiarla.

## Principi

1. **Un solo codice, due processi.** L'API risponde al frontend; il motore (worker) fa girare le strategie. Usano gli stessi moduli e lo stesso database.
2. **La strategia è solo il segnale.** Rischio, dimensionamento, esecuzione e portafoglio sono comuni a tutte (i sei livelli già presenti in `app/engine`).
3. **Lo stesso motore per backtest, simulazione e soldi veri.** Cambia solo il livello di esecuzione (simulato o reale) e la sorgente dei dati (storico o in tempo reale). Così il backtest prova esattamente il codice che andrà in produzione.
4. **Exchange e wallet dietro interfacce.** Kraken e Solana stanno nella cartella `clients/` con un'interfaccia comune; nei test e nel backtest si usa il client simulato.
5. **Soldi sempre in `Decimal`**, mai in numeri a virgola mobile.
6. **Tutto in UTC** nel backend; il fuso orario si applica solo nel frontend.

## Librerie

| Area | Scelta | Perché | Alternativa scartata |
| --- | --- | --- | --- |
| Linguaggio | Python 3.12 | Già deciso; ecosistema migliore per dati e trading | |
| Database | **PostgreSQL 16 con TimescaleDB** ✅ | Postgres normale più tabelle ottimizzate per serie temporali: le candele a 1 minuto diventano milioni di righe, e 5m, 15m, 1h, 1g si calcolano da sole (aggregati continui) | Postgres semplice; file Parquet |
| Accesso al database | **SQLAlchemy 2** (asincrono) + **psycopg 3** | Standard di fatto, già nello scheletro | SQLModel, Tortoise |
| Migrazioni | **Alembic** | Ogni modifica alle tabelle è un file versionato | |
| API | **FastAPI** + **Pydantic v2** + pydantic-settings | Già nello scheletro; asincrona, documentazione automatica dell'API | Django |
| Comandi API → motore e lavori lunghi | **Code salvate su Postgres: una tabella per coda + LISTEN/NOTIFY** ✅ | Il messaggio arriva in meno di un secondo e resta salvato anche se chi lo esegue si riavvia; nessun servizio in più. Base comune in `app/core/queue/` (vedi "Code ed eventi") | Redis; API HTTP nel motore; tabella unica per tutti gli eventi |
| Kraken | **ccxt** (`krakenfutures`) ✅ | Dati, ordini e WebSocket già pronti; firme, limiti e riconnessioni gestiti dalla libreria | Client scritto da noi; python-kraken-sdk |
| Solana | **Da decidere** ⏸ | Si sceglie all'inizio della fase "Soldi veri: strategia A". Per ora c'è solo l'interfaccia in `clients/interfaces.py` | Jupiter + solders; DEX diretto; servizio esterno |
| Login e ruoli | **JWT nostro** (pyjwt) + password **argon2** (pwdlib) ✅ | Poco codice, nessun servizio esterno; i ruoli stanno nel database | fastapi-users; Auth0/Keycloak |
| Segreti degli utenti | **Cifrati nel database** con cryptography (Fernet) ✅ | La chiave per decifrarli sta solo nel `.env` del server. Miglioramenti nella fase "Rafforzare la sicurezza" della roadmap | Cassaforte esterna (per ora); solo `.env` |
| Dipendenze | **uv** con `uv.lock` ✅ | Versioni identiche in locale, CI e server | Poetry; pip |
| Qualità e test | **ruff** + **mypy** + **pytest** su Postgres vero in Docker ✅ | Stile, tipi e test a ogni PR | |
| Chiamate HTTP | **httpx** *(proposta)* | Asincrono, usato anche nei test | requests |
| Calcoli e indicatori | **pandas** + **numpy** *(proposta)* | Standard per backtest e indicatori; la libreria di indicatori si sceglie con le strategie | polars |
| Ciclo del motore | **asyncio** allineato alla chiusura delle candele *(proposta)* | Ogni strategia decide alla chiusura della candela del suo blocco | APScheduler, Celery |
| Osservabilità | **structlog** in JSON + **OpenTelemetry** ✅ | Vedi "Regole di programmazione": un decoratore comune dà log e tracce uniformi | Solo log; log scritti a mano |
| Notifiche | **httpx** verso l'API di Telegram *(proposta)* | Bastano poche chiamate | python-telegram-bot |

✅ deciso · ⏸ rimandato

## Struttura delle cartelle

```
backend/
├── pyproject.toml, uv.lock
├── alembic/                  migrazioni del database
├── app/
│   ├── main.py               avvio dell'API
│   ├── worker.py             avvio del motore
│   ├── jobs_worker.py        avvio del processo dei lavori lunghi (caricamenti, poi backtest)
│   ├── core/                 la parte comune a tutto il resto (vedi sotto)
│   │   ├── config.py         configurazione da .env (Pydantic)
│   │   ├── observability.py  decoratore @observed, log e tracce
│   │   ├── errors.py         gerarchia delle eccezioni
│   │   ├── models/           dati comuni: enums.py (MarketType, RoleType, Timeframe), value_models.py (Money, Symbol, MarketRef, Period),
│   │   │                     id_models.py (UserId, PortfolioId...), contenuto del token
│   │   ├── clock.py          orologio vero e orologio del backtest
│   │   ├── security.py       JWT, password, cifratura dei segreti
│   │   ├── queue/            base comune delle code salvate (sender, listener; interfaces, models con enums)
│   │   └── container.py      assemblaggio dei componenti per API e motore
│   ├── db/                   connessione e classe base dei modelli
│   ├── api/                  solo i pezzi comuni dell'API: dipendenze, errori, salute, login
│   ├── modules/              la logica, divisa per area
│   │   ├── users/            utenti, ruoli, inviti degli osservatori
│   │   ├── market/           candele, simboli, aggiornamento dei dati
│   │   ├── jobs/             coda dei lavori lunghi: invio, elenco, stop
│   │   ├── strategies/       le strategie (livello segnale), una cartella ciascuna (pattern/), e registry.py con i parametri dichiarati
│   │   ├── backtest/         esecuzione e report dei backtest
│   │   ├── cost_profiles/    profili costi: commissioni, slittamento e regole delle quantità per exchange
│   │   ├── engine_runs/      corse del motore: strategie, ordini, posizioni, eventi, capitale
│   │   └── engine_commands/  comandi dall'API al motore (tabella in coda)
│   ├── engine/               i sei livelli e il ciclo del motore, chiuso (vedi engine/README.md)
│   └── clients/              collegamenti al mondo esterno: interfaces.py, ccxt_models.py, un file per client
│       ├── binance_api.py    candele e funding recenti di Binance (ccxt)
│       ├── binance_archive.py archivio storico di Binance (file mensili)
│       ├── kraken.py         dati e ordini sui futures perpetui (ccxt)
│       └── simulated.py      candele finte per i test (l'esecuzione simulata è nel motore)
└── tests/
```

Ogni modulo in `modules/` ha la stessa forma, con le responsabilità separate (le regole complete e i nomi sono in [regole-codice.md](../sviluppo/regole-codice.md#struttura-e-nomi)):

```
modules/market/
├── models/                        tutti i dati dell'area, di ogni livello
│   ├── enums.py                   enum dell'area, usati da tutti i livelli (tabelle comprese)
│   ├── requests.py                ...Request: cosa riceve l'API
│   ├── responses.py               ...Response: cosa restituisce l'API
│   ├── import_models.py           dati dei service, compresi i lavori in coda (...Job)
│   ├── tables.py                  solo le tabelle
│   ├── columns.py                 la forma delle colonne (TypedDict dei JSON, prezzi delle candele)
│   ├── query_params.py            parametri delle query che non sono semplici valori
│   └── query_results.py           risultati delle query che non sono una tabella
├── controllers/                   le porte d'ingresso: API e lavori in coda
│   ├── market_controller.py       endpoint dei mercati e dei caricamenti
│   ├── chart_controller.py        endpoint del grafico
│   └── market_job_controller.py   il lavoro "market_import" → ImportRunService
├── services/
│   └── *_service.py               solo logica, nessuna query; classe col nome del file
└── repositories/                  tutto quello che tocca il database
    └── *_repository.py            tutte le query, un repository per tabella
```

Le dipendenze vanno in un verso solo: controller → service → repository. I service possono usare i dati di `models/`, mai i file controller; i repository non usano mai service, controller né i dati dell'API. `tests/test_architecture.py` controlla le regole che si possono controllare in automatico.

Una sottocartella si crea solo da 3 file in su: un'area piccola tiene i suoi file direttamente in `modules/<area>/` (per esempio `cost_profiles/` ha `cost_profile_controller.py`, `cost_profile_service.py`, `cost_profile_repository.py` e `models/`). Le parti che arriveranno (portafogli, notifiche, Solana, simulazione 24/7, soldi veri) avranno la loro cartella quando arriva il codice.

I file di `models/` hanno sempre questi nomi in ogni modulo e si creano solo quando servono.

Ogni repository eredita `Repository[Modello]` (`app/db/repository.py`), che dà già `get`, `get_one`, `find_one`, `find_all` (filtri per uguaglianza, ordine, limite), `count`, `add` e `add_all`, senza scrivere SQL. Il repository aggiunge solo le query sue; quelle complesse (finestre su milioni di candele) restano SQL scritto a mano dentro il repository. Il repository lavora nella sessione che riceve: è il service a decidere dove inizia e finisce la transazione, così più repository scrivono nella stessa.

## Regole di programmazione e core

Decise il 26 novembre 2026. `app/core/` contiene solo ciò che serve a tutti i moduli e non dipende da nessun modulo.

### Modelli tipizzati ✅
- **Ai bordi Pydantic in modalità strict**: dati che entrano o escono dall'API, configurazione, risposte di Kraken e degli altri servizi. Un dato sbagliato si ferma lì.
- **Dentro dataclass immutabili** (`frozen=True, slots=True`): candele, segnali, ordini, posizioni nel motore. Veloci nel backtest su milioni di candele.
- **mypy in modalità strict** su tutto il backend: la PR non passa se un tipo non torna.

### Osservabilità ✅
- Un decoratore **`@observed`** in `core/observability.py` da mettere sui metodi importanti (servizi, livelli del motore, client). Registra inizio, durata, esito ed eventuale errore.
- **Log JSON con structlog** e **tracce OpenTelemetry**. Ogni richiesta API e ogni ciclo del motore ha un id che lega tutti i passi, così si ricostruisce perché una strategia ha aperto o chiuso.
- In locale le tracce si leggono nei log; più avanti si possono mandare a Grafana o simili senza cambiare il codice.
- `@observed(fields=[...])` scrive nel log solo gli argomenti scelti a mano (per esempio simbolo e timeframe), così chiavi e password non finiscono mai nei log per sbaglio.
- Livelli: gli errori escono sempre (WARNING se previsti, ERROR con stack trace se inattesi). La riga di successo è in DEBUG, tranne per le operazioni scelte con `@observed(level="info")`, che si vedono sempre: lavori e comandi in coda (`queue.run_message`, con lo stato finale), import (`market.run_import`, `market.import_month`), ricalcolo dei timeframe, controlli qualità, azioni dell'admin e login riusciti. Le chiamate a Binance e Kraken restano in DEBUG.
- Dentro una funzione osservata, `add_result(candles=..., save_ms=...)` aggiunge i risultati alla stessa riga di successo: una riga per operazione, con argomenti, risultati, durata ed esito.
- Per ora gli span si vedono nel terminale con `OTEL_CONSOLE=true`; un viewer grafico (Grafana, Jaeger) arriva più avanti.

### Errori ✅
Una gerarchia di eccezioni in `core/errors.py`, ognuna con un codice stabile e un messaggio:

| Eccezione | Quando | Risposta API |
| --- | --- | --- |
| `AppError` | base di tutte | 500 |
| `ValidationError` | dato in ingresso non valido | 422 |
| `AuthenticationError` | token mancante, scaduto o sbagliato | 401 |
| `NotFoundError` | risorsa inesistente | 404 |
| `PermissionDeniedError` | ruolo o proprietario sbagliato | 403 |
| `DomainError` | regola violata (es. limite di rischio, leva oltre il tetto) | 409 |
| `ExternalServiceError` | Kraken, Solana, Telegram non rispondono o rifiutano | 502 |

Un solo gestore nell'API le traduce in risposte; il decoratore `@observed` le registra con il loro codice. Nel motore un errore di una strategia non ferma le altre.

### Tipi comuni e orologio ✅
- `Money`: importo `Decimal` più valuta; sommare valute diverse è un errore.
- `Symbol` e `Timeframe`: tipi dedicati, non stringhe libere.
- Id distinti per entità (`UserId`, `PortfolioId`, `StrategyId`…): mypy impedisce di passare l'id sbagliato.
- `Clock`: interfaccia con `now()`. In produzione l'orologio vero (UTC), nel backtest l'orologio del motore che avanza candela per candela. Nessun modulo chiama `datetime.now()` direttamente.

### Dipendenze tra componenti ✅
- Ogni classe riceve ciò che le serve **nel costruttore**, tipizzato con un `Protocol` (es. `ExchangeClient`, `Clock`, `CandleRepository`).
- Un unico punto, `core/container.py`, assembla i componenti veri per API e motore; il backtest e i test assemblano quelli simulati.
- `Depends` di FastAPI si usa solo negli endpoint, per prendere i servizi dal container e l'utente autenticato.

### Code ed eventi ✅

Decise il 1° dicembre 2026, un punto alla volta.

- **Una coda salvata per tipo**, ognuna con la sua tabella e il suo canale NOTIFY (con lo stesso nome della tabella): `engine_commands` per i comandi al motore, `jobs` per i lavori lunghi, altre più avanti.
- **Base comune in `app/core/queue/`**:
  - `queue_table.py`: le colonne di ogni coda (`QueueMessage`: tipo, dati, stato, tentativi, attesa, date, errore) e due aggiunte opzionali, `HasProgress` (fatti/totale, etichetta, contatori) e `Stoppable` (stop richiesto). Ogni coda include solo quelle che le servono.
  - `sender.py`: `QueueSender` salva il messaggio e manda NOTIFY nella transazione di chi scrive; chi ascolta lo vede solo dopo il commit.
  - `listener.py`: `QueueListener` ascolta, prende un messaggio alla volta (`SKIP LOCKED`), lo esegue fuori da transazioni lunghe, lo chiude come fatto, fermato, da riprovare o fallito. All'avvio rimette in coda i messaggi rimasti "in corso" per un riavvio.
  - `context.py`: il `MessageContext` che riceve chi esegue, con `report_progress` e `check_stop`.
- **Ogni tipo di messaggio ha un modello Pydantic** (`MessageKind("market_import", MarketImportRequest)`), controllato all'invio e alla lettura; il listener riceve la lista tipo → funzione (`KindHandler`). Niente dizionari liberi.
- **Tentativi scelti coda per coda** (`RetryPolicy`): comandi al motore 1 tentativo, lavori 3 con attesa che raddoppia (30 s, 60 s). Dopo l'ultimo il messaggio resta "fallito" con l'errore e si rilancia a mano.
- Stati: `pending`, `running`, `done`, `failed`, `stopped`.

## Come gira

- **API** (`uvicorn app.main:app`): autenticazione, gestione di portafogli e strategie, lancio dei backtest, lettura di risultati e registro.
- **Motore** (`python -m app.worker`): un unico processo asincrono che
  1. aggiorna le candele appena si chiudono;
  2. per ogni strategia attiva, alla chiusura della candela del suo blocco, esegue un ciclo dei sei livelli;
  3. ascolta i comandi dall'API (avvia, ferma, emergenza);
  4. controlla le connessioni e segnala dati fermi.
- **Lavori lunghi** (`python -m app.jobs_worker`): processo a parte, uno alla volta, sulla coda `jobs`. Oggi fa il caricamento dei dati di mercato avviato dalla pagina admin (avanzamento mese per mese, stop a fine mese, verifiche di qualità alla fine); più avanti farà i backtest. Così l'API e il motore restano veloci.

## Da decidere più avanti

- Libreria di indicatori tecnici: con le regole delle strategie.
- Fonte dei dati Solana definitiva: all'inizio della fase "Dati di mercato".
- Libreria per gli scambi su Solana: all'inizio della fase "Soldi veri: strategia A".
- Se i backtest diventano pesanti, un processo separato solo per loro.
