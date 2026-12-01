# Trader Slave

Trader Slave esegue in automatico strategie di trading su criptovalute. La strategia decide quando entrare e uscire; l'app applica sempre le stesse regole di rischio, esegue gli ordini e tiene i conti dei portafogli.

**Roadmap e avanzamento:** https://pittalavito.github.io/trader-slave-v2/

## Cosa fa

- **Più strategie**, anche sullo stesso portafoglio, ognuna con la sua parte di capitale e su più token.
- **Più utenti e più portafogli.** Ogni portafoglio ha il suo conto: un wallet Solana dedicato oppure un conto Kraken. L'app non custodisce fondi: opera sui conti dell'utente.
- **Tre ruoli**: amministratore, utente e osservatore in sola lettura.
- **Backtest sullo stesso motore** che gira con i soldi veri, con commissioni e costi di ogni exchange.
- **Notifiche su Telegram.**

Per ora solo criptovalute. Le prime due strategie previste sono spot su un exchange decentralizzato dal wallet Solana e futures perpetui su Kraken, long e short con leva bassa.

## Come funziona

Il motore lavora sulle candele chiuse e divide ogni decisione in sei livelli:

1. **dati di mercato**: candele e altri dati, dallo storico o in tempo reale;
2. **segnale**: la strategia dice se entrare o uscire;
3. **rischio**: limiti del portafoglio e della singola operazione;
4. **dimensionamento**: quanto capitale usare;
5. **esecuzione**: l'ordine, simulato o reale;
6. **portafoglio**: posizioni, saldi e risultati.

Ogni strategia implementa solo il livello del segnale; gli altri sono comuni a tutte. Backtest, simulazione e soldi veri usano lo stesso codice: cambiano solo la sorgente dei dati e l'esecuzione.

## Stato

Il progetto è in sviluppo e non opera ancora con soldi veri. Le fasi, cosa è fatto e cosa manca sono nella [roadmap](https://pittalavito.github.io/trader-slave-v2/).

## Tecnologie

| Parte | Tecnologie |
| --- | --- |
| Backend | Python 3.12, FastAPI, SQLAlchemy, Alembic |
| Database | PostgreSQL con TimescaleDB |
| Frontend | React 19, TypeScript, Vite, Mantine, TanStack Router e Query |
| Exchange | ccxt (Kraken, Binance per lo storico) |
| Esecuzione | Docker Compose, Caddy per HTTPS |

## Cartelle

| Cartella | Cosa contiene |
| --- | --- |
| `backend/` | API, motore dei bot e processo dei lavori lunghi |
| `frontend/` | Interfaccia web |
| `deploy/` | Caddy: serve il frontend, fa da proxy verso l'API e gestisce HTTPS |
| `docs/` | Documentazione per lo sviluppo |
| `site/` | La roadmap, pubblicata su GitHub Pages |

## Documentazione

**Sviluppo**

- [Avviare l'app sul PC locale](docs/sviluppo/avvio-locale.md): Windows, Linux e Mac, da zero.
- [Regole di codice](docs/sviluppo/regole-codice.md): stile, struttura dei moduli e controlli prima di una PR.

**Architettura**

- [Backend](docs/architettura/backend.md): principi, librerie, cartelle, code ed eventi.
- [Frontend](docs/architettura/frontend.md): principi e librerie.

**Server**

- [Mettere l'app su un server](docs/server/server.md) (da rivedere quando si decide il deploy sulla VPS).
