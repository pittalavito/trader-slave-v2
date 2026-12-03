# Avviare Trader Slave sul PC locale

Questa guida porta l'app a girare sul proprio computer, da zero. Ogni passo ha i comandi per **PowerShell (Windows)** e per **bash (Linux e Mac)**; quando i comandi sono identici c'è un solo blocco, valido per tutti.

Alla fine servono tre terminali aperti: API, processo dei lavori e frontend. Il database gira in Docker.

## 0. Programmi da avere (una volta sola)

Devono rispondere tutti con un numero di versione:

```bash
git --version
docker --version        # Docker Desktop (o il servizio Docker) deve essere acceso
uv --version
node --version          # serve Node 20 o più recente
```

Se manca qualcosa:

- Git: https://git-scm.com/downloads
- Docker Desktop: https://www.docker.com/products/docker-desktop/ (su Linux basta Docker Engine con il plugin compose)
- uv: https://docs.astral.sh/uv/getting-started/installation/ (poi riaprire il terminale)
  - PowerShell: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
  - bash: `curl -LsSf https://astral.sh/uv/install.sh | sh`
- Node.js: versione LTS da https://nodejs.org/

## 1. Codice aggiornato

```bash
git clone https://github.com/pittalavito/trader-slave-v2.git   # solo la prima volta
cd trader-slave-v2
git checkout main
git pull
```

Tutti i comandi seguenti partono dalla cartella principale del repository.

## 2. File di configurazione (una volta sola)

Serve un solo file, `backend/.env`, già escluso da git: non va mai su GitHub. Lo leggono sia docker compose (database, API, motore, lavori, web) sia i comandi lanciati a mano dalla cartella `backend`.

PowerShell:

```powershell
Copy-Item backend\.env.example backend\.env
notepad backend\.env
```

bash:

```bash
cp backend/.env.example backend/.env
nano backend/.env
```

Cambiare solo queste righe e salvare:

```
APP_ENV=development
POSTGRES_PASSWORD=una-password-a-scelta
```

L'indirizzo del database si costruisce da `POSTGRES_*`: per i comandi a mano vale `127.0.0.1` (non `localhost`, che su Windows blocca la connessione), dentro docker compose vale `db`. Non serve scrivere `DATABASE_URL`.

## 3. Database

```bash
docker compose up -d db
docker compose ps        # aspettare che "db" risulti "healthy" (10-20 secondi)
```

Il database dei test si crea una volta sola (serve solo per lanciare i test, vedi [regole-codice.md](regole-codice.md)):

```bash
docker compose exec db createdb -U trader trader_test
```

## 4. Backend: dipendenze, tabelle, primo utente (una volta sola)

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run python -m app.cli create-user --email admin@example.com --role admin
cd ..
```

L'ultimo comando chiede la password due volte (almeno 12 caratteri, non si vede mentre si scrive): è quella per entrare nella pagina.

Dopo ogni `git pull` rifare solo `uv sync` e `uv run alembic upgrade head`.

## 5. Avvio, ogni volta

**Terminale 1, API:**

```bash
cd backend
uv run uvicorn app.main:app --reload
```

Controllo: http://127.0.0.1:8000/health deve rispondere `"status":"ok"`.

**Terminale 2, processo dei lavori** (esegue i caricamenti dei dati di mercato avviati dalla pagina admin, uno alla volta):

```bash
cd backend
uv run python -m app.jobs_worker
```

Deve scrivere `jobs.started` e `queue.listening`.

**Terminale 3, frontend** (le chiamate a `/api` vanno al backend locale):

```bash
cd frontend
npm install              # solo la prima volta e dopo un git pull
npm run dev
```

Aprire http://localhost:5173. Il cookie di accesso funziona su `http://localhost` e `http://127.0.0.1`.

Il motore (`uv run python -m app.worker`) per ora non serve: riceve comandi ma non fa ancora nulla.

## 6. Primo caricamento dei dati di mercato

1. Entrare con `admin@example.com` e la password del passo 4.
2. In alto cliccare **Dati di mercato**.
3. Per la prima prova conviene un caricamento piccolo: solo **BTC** e **spot**, inizio 2-3 mesi fa, poi **Avvia caricamento**.
4. L'avanzamento si vede mese per mese; nel terminale 2 scorrono i log. Alla fine il caricamento compare in "Dati salvati" e in "Ultimi caricamenti", con candele e anomalie trovate.
5. Se va bene, si lancia quello completo. Si può chiudere la pagina, il lavoro continua; **Ferma** lo interrompe a fine mese e rilanciandolo riparte da lì.

Prima di partire la pagina mostra la stima (circa 6 s per mese di un mercato) e chiede conferma. Si accetta un solo caricamento in attesa oltre a quello in corso, e lo stesso caricamento non si mette in coda due volte.

Se un mese fallisce (rete), il lavoro riprova da solo dopo 30 s e poi 60 s; dopo il terzo errore resta "errore" con il messaggio e si rilancia dalla pagina.

### Controllare e bloccare

La pagina Dati di mercato ha quattro schede: **Mercati** (stato di ogni mercato, con ricerca e filtri), **Caricamenti** (nuovo caricamento, quelli in corso e gli ultimi), **Grafico** e **Impostazioni**. Nella scheda Mercati ogni mercato ha uno stato e un solo pulsante:

| Stato | Pulsante | Cosa fa |
| --- | --- | --- |
| In caricamento | (Ferma, nella scheda Caricamenti) | |
| Da controllare | Controlla | Apre la scheda Grafico: buchi e candele sospette sono segnati, a destra si decide ognuno (Riempi o Lascia così) |
| Controllato | Blocca | Blocca lo storico fino all'ultima candela: non si ricarica più |
| Bloccato fino al … | Aggiorna | Carica solo i giorni dopo il blocco |

Per ricaricare un periodo bloccato serve **Sblocca storico** nella scheda Impostazioni, sezione "Storici bloccati".

Gli stessi caricamenti si possono fare da terminale, nella cartella `backend`:

```bash
uv run python -m app.cli import --since 2021-12-01 --symbol BTC/USDT --type spot
uv run python -m app.cli summary          # periodo, candele e anomalie per mercato
uv run python -m app.cli anomalies        # anomalie da rivedere
```

## 7. Spegnere

- Nei terminali 1, 2 e 3: `Ctrl+C`.
- Database: `docker compose stop db` (i dati restano salvati).

La volta dopo: Docker acceso, `docker compose up -d db`, poi solo il passo 5.

## Tutto insieme con Docker, come sul server

Per provare l'app completa senza terminali separati:

```bash
docker compose up --build
```

Serve il `backend/.env` del passo 2. L'app risponde su http://localhost: Caddy serve il frontend e fa da proxy verso l'API. I servizi sono `db`, `api`, `worker` (motore), `jobs` (lavori lunghi) e `web`.

## Problemi comuni

- **`password authentication failed`**: la password del database è cambiata dopo il suo primo avvio: il volume ha ancora quella vecchia: usare quella vecchia, oppure cancellare tutti i dati con `docker compose down -v` e ripartire dal passo 3.
- **La pagina resta sul login dopo "Entra"**: usare http://localhost:5173 (non un altro indirizzo) e controllare che il terminale 1 sia acceso.
- **Il caricamento resta "in coda"**: il terminale 2 (processo dei lavori) non è acceso.
- **Porta 5432 già usata**: c'è un altro Postgres sul computer; fermarlo o cambiare porta.
