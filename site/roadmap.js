// Contenuto della roadmap, in italiano e in inglese.
// Per aggiornare la pagina modifica solo questo file.
//
// Stato di una fase o di un'attività:
//   "done"   fatto
//   "doing"  in corso
//   "next"   prossima (solo per le fasi)
//   "paused" in pausa (solo per le fasi)
//   "todo"   da fare (si può omettere nelle attività)
// "howto" (facoltativo) contiene le istruzioni pratiche, in un riquadro apribile.
// "guess" contiene le ipotesi da confermare. Il testo può contenere HTML semplice.
// "history" è il diario: quando si unisce una PR, aggiungi una riga in cima.

window.ROADMAP = {
  updated: { it: "Ultimo aggiornamento: 5 dicembre 2026", en: "Last updated: 5 December 2026" },
  repo: "https://github.com/pittalavito/trader-slave-v2",

  ui: {
    title: { it: "Trader Slave · Roadmap", en: "Trader Slave · Roadmap" },
    code: { it: "Vai al codice", en: "Go to the code" },
    lab: { it: "Laboratorio: esperimento di project management", en: "Lab: a project management experiment" },
    labLead: {
      it: "Una prova delle tecniche del PMBOK 7 su questo progetto: charter, scomposizione del lavoro e percorso critico. Nomi, budget, date e durate sono inventati e non cambiano questa roadmap, che resta il piano vero.",
      en: "A trial of PMBOK 7 techniques on this project: charter, work breakdown and critical path. Names, budget, dates and durations are made up and do not change this roadmap, which remains the real plan."
    },
    demo: { it: "Demo dell'interfaccia", en: "Interface demo" },
    lead: {
      it: "Questa è la guida di quello che facciamo, una fase alla volta. Ogni fase ha un obiettivo, un elenco di attività e una condizione precisa per dire che è finita: si passa alla fase dopo solo quando quella condizione è vera. Il principio che regge tutto: <strong>nessuna strategia tocca soldi veri prima di essere stata provata sui dati storici e poi in simulazione</strong>.",
      en: "This is the guide to what we build, one phase at a time. Each phase has a goal, a list of tasks and a clear condition that says when it is finished: we move to the next phase only when that condition is true. The principle behind everything: <strong>no strategy touches real money before it has been tested on historical data and then in simulation</strong>."
    },
    status: {
      done: { it: "Fatto", en: "Done" },
      doing: { it: "In corso", en: "In progress" },
      next: { it: "Prossima", en: "Next" },
      paused: { it: "In pausa", en: "On hold" },
      todo: { it: "Da fare", en: "To do" }
    },
    guessLegend: { it: "proposta da confermare", en: "proposal to be confirmed" },
    guessLabel: { it: "Ipotesi", en: "Assumption" },
    overview: { it: "Panoramica", en: "Overview" },
    nav: {
      now: { it: "Adesso", en: "Now" },
      path: { it: "Percorso", en: "Path" },
      log: { it: "Diario", en: "Log" },
      deferred: { it: "Rimandate", en: "Deferred" },
      outside: { it: "Fuori", en: "Out of scope" },
      lab: { it: "Laboratorio", en: "Lab" }
    },
    statPhases: { it: "fasi finite", en: "phases done" },
    statTasks: { it: "attività fatte", en: "tasks done" },
    statChanges: { it: "modifiche unite", en: "changes merged" },
    nowTitle: { it: "Adesso", en: "Now" },
    nowLead: { it: "Le fasi in corso e la prossima, con quello che resta da fare.", en: "The phases in progress and the next one, with what is left to do." },
    left: { it: "Da fare", en: "Left to do" },
    moreTasks: { it: "altre attività nella fase", en: "more tasks in the phase" },
    allDone: { it: "Tutte le attività sono fatte: manca solo la condizione di uscita.", en: "All tasks are done: only the exit condition is left." },
    openPhase: { it: "Apri la fase", en: "Open the phase" },
    pathTitle: { it: "Il percorso", en: "The path" },
    pathLead: { it: "Tutte le fasi in ordine. Tocca una fase per vedere obiettivo, attività e condizione di uscita.", en: "All phases in order. Tap a phase to see its goal, tasks and exit condition." },
    logTitle: { it: "Diario", en: "Log" },
    logLead: { it: "Ogni modifica unita al codice, dalla più recente. È la storia di come è cresciuto il progetto.", en: "Every change merged into the code, newest first. It is the story of how the project grew." },
    logMore: { it: "Mostra tutto il diario", en: "Show the whole log" },
    phaseShort: { it: "Fase", en: "Phase" },
    labTag: { it: "Laboratorio", en: "Lab" },
    phases: { it: "Le fasi", en: "The phases" },
    hint: { it: "Tocca una tappa per vedere attività e condizione di uscita.", en: "Tap a stop to see its tasks and exit condition." },
    tasks: { it: "Attività", en: "Tasks" },
    exit: { it: "Finita quando", en: "Done when" },
    deferred: { it: "Decisioni rimandate", en: "Deferred decisions" },
    howto: { it: "Come fare", en: "How to" },
    outside: { it: "Fuori da questa roadmap, per ora", en: "Out of scope, for now" },
    footer: {
      it: "Basata sulla <a href=\"https://claude.ai/artifact/QbHTxeAStTcgdfRhqdpwrE\">specifica funzionale</a>. Per modificare questa pagina: <code>site/roadmap.js</code>.",
      en: "Based on the <a href=\"https://claude.ai/artifact/QbHTxeAStTcgdfRhqdpwrE\">functional spec</a> (in Italian). To edit this page: <code>site/roadmap.js</code>."
    }
  },

  phases: [
    {
      status: "done",
      title: { it: "Fondamenta", en: "Foundations" },
      goal: {
        it: "Avere le decisioni scritte, lo scheletro dell'app e i controlli automatici.",
        en: "Have the decisions written down, the app skeleton and automatic checks."
      },
      tasks: [
        { s: "done", it: "Specifica funzionale: requisiti, ruoli, strategie A e B, blocchi di timeframe, regole di rischio", en: "Functional spec: requirements, roles, strategies A and B, timeframe blocks, risk rules" },
        { s: "done", it: "Scheletro dell'app: backend Python con il motore a sei livelli, frontend React, Docker Compose, Caddy", en: "App skeleton: Python backend with the six-layer engine, React frontend, Docker Compose, Caddy" },
        { s: "done", it: "Controlli automatici (test e build) a ogni modifica", en: "Automatic checks (tests and build) on every change" },
        { s: "done", it: "Questa roadmap pubblicata su GitHub Pages", en: "This roadmap published on GitHub Pages" }
      ],
      exit: {
        it: "Il codice si avvia in locale con Docker e i controlli automatici sono verdi.",
        en: "The code starts locally with Docker and the automatic checks are green."
      }
    },
    {
      status: "doing",
      title: { it: "Architettura backend", en: "Backend architecture" },
      goal: {
        it: "Decidere una volta per tutte struttura e librerie del backend, e prepararne lo scheletro, così ogni fase successiva aggiunge pezzi senza rifare le fondamenta.",
        en: "Decide the backend structure and libraries once and for all, and build its skeleton, so every later phase adds pieces without redoing the foundations."
      },
      tasks: [
        { s: "done", it: "Proposta di architettura: struttura delle cartelle, librerie, database, comunicazione tra API e motore", en: "Architecture proposal: folder layout, libraries, database, communication between API and engine" },
        { s: "done", it: "Scelte decise (<a href=\"https://github.com/pittalavito/trader-slave-v2/blob/main/docs/architettura/backend.md\">documento</a>)", en: "Choices made (<a href=\"https://github.com/pittalavito/trader-slave-v2/blob/main/docs/architettura/backend.md\">document</a>, in Italian)" },
        { s: "done", it: "Gestione dipendenze, controlli di stile e di tipo, test con un database vero", en: "Dependency management, lint and type checks, tests against a real database" },
        { s: "done", it: "Database con migrazioni versionate e prime tabelle", en: "Database with versioned migrations and the first tables" },
        { s: "done", it: "Struttura a moduli per area (mercato, strategie, backtest, portafogli, utenti) con il motore a sei livelli", en: "Module layout by area (market, strategies, backtest, portfolios, users) with the six-layer engine" },
        { s: "done", it: "Collegamenti verso Kraken e Solana dietro interfacce comuni, sostituibili da versioni simulate", en: "Kraken and Solana connections behind common interfaces, replaceable by simulated versions" },
        { s: "done", it: "Configurazione, log strutturati e gestione sicura dei segreti", en: "Configuration, structured logs and safe secret handling" },
        { it: "Verifica del refactoring: rileggere insieme lo scheletro e sistemare ciò che non convince", en: "Refactoring review: go through the skeleton together and fix what does not convince us" }
      ],
      exit: {
        it: "Il documento di architettura è approvato e lo scheletro del backend parte in locale con Docker, con test e controlli verdi.",
        en: "The architecture document is approved and the backend skeleton starts locally with Docker, with green tests and checks."
      }
    },
    {
      status: "paused",
      title: { it: "Architettura frontend", en: "Frontend architecture" },
      goal: {
        it: "Decidere struttura e librerie del frontend React e prepararne lo scheletro. In pausa per scelta: per ora si lavora sul backend.",
        en: "Decide the React frontend structure and libraries and build its skeleton. On hold by choice: we focus on the backend for now."
      },
      tasks: [
        { s: "done", it: "Bozze delle 8 pagine admin, decise una alla volta e provabili nella <a href=\"demo/panoramica.html\">demo</a>: panoramica, utenti (ruolo, sospensione, eliminazione), strategie (disponibilità, limiti, andamento, lancio dei backtest), dettaglio backtest (capitale nel tempo, prezzo con le operazioni), portafogli (ferma uno o tutti, scegliendo cosa fare con le posizioni aperte), motore e connessioni (pausa con tre scelte sulle posizioni, riavvio, prova delle connessioni), registro eventi (sistema, persone, trading), impostazioni", en: "Mockups of the 8 admin pages, decided one at a time and clickable in the <a href=\"demo/panoramica.html\">demo</a>: overview, users (role, suspend, delete), strategies (availability, limits, performance, running backtests), backtest detail (capital over time, price with trades), portfolios (stop one or all, choosing what to do with open positions), engine and connections (pause with three choices for positions, restart, connection tests), event log (system, people, trading), settings" },
        { it: "Bozze delle pagine dell'utente e dell'osservatore", en: "Mockups of the user and observer pages" },
        { s: "done", it: "Proposta di architettura: routing, chiamate all'API, gestione dello stato, componenti grafici, grafici delle candele", en: "Architecture proposal: routing, API calls, state management, UI components, candle charts" },
        { s: "done", it: "Librerie scelte (<a href=\"https://github.com/pittalavito/trader-slave-v2/blob/main/docs/architettura/frontend.md\">documento</a>): TanStack Router e Query, Mantine, Lightweight Charts, tipi generati dall'API, react-i18next, Biome e Vitest", en: "Libraries chosen (<a href=\"https://github.com/pittalavito/trader-slave-v2/blob/main/docs/architettura/frontend.md\">document</a>, in Italian): TanStack Router and Query, Mantine, Lightweight Charts, types generated from the API, react-i18next, Biome and Vitest" },
        { s: "done", it: "Menu a sinistra con tutte le pagine finali, nello stesso ordine della demo: quelle non ancora fatte restano grigie con la scritta \"Presto\", ogni ruolo vede solo le sue voci, da telefono si apre con un pulsante", en: "Left menu with all the final pages, in the same order as the demo: the ones not built yet stay greyed out as \"Coming soon\", each role sees only its own entries, on a phone it opens with a button" },
        { it: "Tipi generati automaticamente dall'API del backend", en: "Types generated automatically from the backend API" },
        { it: "Struttura delle pagine, tema chiaro e scuro, italiano e inglese", en: "Page layout, light and dark theme, Italian and English" },
        { it: "Controlli di stile e test", en: "Lint checks and tests" }
      ],
      exit: {
        it: "Il documento di architettura è approvato e lo scheletro del frontend mostra le pagine principali vuote collegate all'API.",
        en: "The architecture document is approved and the frontend skeleton shows the main empty pages connected to the API."
      },
      guess: {
        it: "nota per quando si riapre: il frontend si può sviluppare prima del backend e pubblicare su GitHub Pages, perché l'app React compilata con Vite è fatta solo di file statici. Al posto dell'API si usano dati finti serviti da un finto server nel browser (per esempio MSW), costruiti sul contratto dell'API deciso prima; quando il backend è pronto si spegne il finto server senza riscrivere le pagine. Su Pages servono il percorso base <code>/trader-slave-v2/</code> e un routing che funzioni senza server (indirizzi con <code>#</code> o il trucco della pagina 404). Le bozze della <a href=\"demo/panoramica.html\">demo</a> sono il punto di partenza.",
        en: "note for when this reopens: the frontend can be built before the backend and published on GitHub Pages, because a React app built with Vite is only static files. Instead of the API it uses fake data served by a fake server in the browser (for example MSW), based on an API contract agreed first; once the backend is ready the fake server is switched off without rewriting the pages. Pages needs the base path <code>/trader-slave-v2/</code> and routing that works without a server (<code>#</code> URLs or the 404-page trick). The <a href=\"demo/panoramica.html\">demo</a> drafts are the starting point."
      }
    },
    {
      status: "doing",
      title: { it: "Dati di mercato", en: "Market data" },
      goal: {
        it: "Avere nel database lo storico delle candele dei mercati che useremo, pronto per il backtest su qualsiasi timeframe. Gli aggiornamenti in tempo reale passano alla fase di simulazione.",
        en: "Have the candle history of the markets we will use in the database, ready for backtests on any timeframe. Real-time updates move to the simulation phase."
      },
      tasks: [
        { s: "done", it: "Decisioni e <a href=\"https://claude.ai/artifact/212UtVzsxNiTNaGqhWEhkb\">piano in 9 passi</a>: storico per il backtest, SOL, BTC ed ETH, 5 anni a 1 minuto, Binance spot e perpetui con il funding, ogni dato segnato con la sua fonte", en: "Decisions and a <a href=\"https://claude.ai/artifact/212UtVzsxNiTNaGqhWEhkb\">9-step plan</a> (in Italian): history for backtests, SOL, BTC and ETH, 5 years at 1 minute, Binance spot and perpetuals with funding, every row tagged with its source" },
        { s: "done", it: "Tabelle di mercati, candele a 1 minuto, funding, anomalie dei dati e market cap (vuota per ora)", en: "Tables for markets, 1-minute candles, funding, data anomalies and market cap (empty for now)" },
        { s: "done", it: "Interfaccia comune per le fonti di dati, così se ne aggiungono altre senza toccare il resto", en: "Common interface for data sources, so more can be added without touching the rest" },
        { s: "done", it: "Lettura dell'archivio pubblico mensile di Binance, con verifica del checksum", en: "Reading Binance's monthly public archive, with checksum verification" },
        { s: "done", it: "Lettura dei giorni recenti dalle API di Binance", en: "Reading recent days from the Binance API" },
        { s: "done", it: "Scaricamento mese per mese che riprende da dove si era fermato; una candela cambiata dalla fonte viene sovrascritta e annotata come anomalia", en: "Month-by-month download that resumes where it stopped; a candle changed by the source is overwritten and recorded as an anomaly" },
        { s: "done", it: "Timeframe da 3 minuti a 1 giorno calcolati dal database a partire dalle candele a 1 minuto", en: "Timeframes from 3 minutes to 1 day computed by the database from the 1-minute candles" },
        { s: "done", it: "Controllo qualità: buchi e candele sospette segnalati, decisi uno per uno (riempiti con candele approssimate o lasciati così)", en: "Quality checks: gaps and suspicious candles flagged and decided one by one (filled with approximated candles or kept as they are)" },
        { s: "done", it: "Lettura a blocchi per il backtest, riepilogo per mercato e comandi da terminale (scarica, riepilogo, anomalie, decidi)", en: "Block reading for backtests, per-market summary and terminal commands (import, summary, anomalies, decide)" },
        { s: "done", it: "Pagina Grafico: candele di ogni timeframe caricate a pezzi mentre si scorre, buchi e candele sospette segnati e decisi dalla pagina (riempi o lascia così), funding sotto le candele", en: "Chart page: candles of any timeframe loaded in pieces while scrolling, gaps and suspicious candles marked and decided from the page (fill or keep), funding under the candles" },
        { s: "done", it: "Caricamento sicuro: un caricamento in corso e uno in attesa al massimo, stima con conferma, ogni mercato con uno stato e un solo pulsante (Controlla, Blocca, Aggiorna); lo storico controllato si blocca e non si ricarica più, lo sblocco sta nelle Impostazioni della pagina", en: "Safe import: one import running and one waiting at most, estimate with confirmation, every market with one status and one button (Check, Lock, Update); the checked history is locked and never imported again, unlocking is in the page Settings" },
        { s: "done", it: "Il nome del mercato apre sempre il grafico, in ogni stato; nel modulo di caricamento token e mercati si scelgono da barre a selezione multipla con ricerca, vuote all'apertura", en: "The market name always opens the chart, in every status; in the import form coins and markets are chosen from searchable multi-select bars, empty at the start" },
        { s: "done", it: "Pagina a schede come nella bozza decisa il 3 dicembre 2026: Mercati (con ricerca e filtri per token, tipo e stato), Caricamenti, Grafico (con la scelta del mercato), Impostazioni (storici bloccati, chiusi all'apertura); scheda, filtri e posizione del grafico restano nell'indirizzo", en: "Tabbed page as in the mockup decided on December 3, 2026: Markets (with search and filters by coin, type and status), Imports, Chart (with market choice), Settings (locked histories, collapsed at the start); tab, filters and chart position stay in the address" },
        { it: "Soglie delle candele sospette modificabili dalla scheda Impostazioni (oggi sono nel file di configurazione del backend), con un pulsante che ricontrolla i mercati non bloccati", en: "Suspicious-candle thresholds editable from the Settings tab (today they are in the backend configuration file), with a button that re-checks the markets not locked" },
        { it: "Primo scaricamento vero dei 5 anni sul PC locale (la rete cloud non raggiunge Binance): comandi in \"Come fare\" qui sotto", en: "First real 5-year download on the local PC (the cloud network cannot reach Binance): commands in \"How to\" below" },
        { it: "Velocizzare il caricamento. Misura del 2 dicembre 2026 sul PC locale: SOL spot e perpetui dal 1° luglio 2026, 443.558 candele in circa 4 min 36 s, cioè circa 23 s per mese di un mercato; a questo ritmo 5 anni di 3 token su 2 mercati richiedono circa 2 ore e mezza. Nel cloud, con candele finte, salvare un mese richiede circa 6 s: il resto è probabilmente lo scaricamento dall'archivio o Docker su Windows. Verifica da fare: <code>LOG_LEVEL=DEBUG</code> in <code>backend\\.env</code>, riavviare il processo dei lavori, caricare SOL spot da un mese fa e leggere le righe con <code>duration_ms</code>. Soluzioni probabili: scrivere le candele con COPY di Postgres e scaricare il mese successivo mentre il precedente si salva", en: "Speed up the import. Measured on December 2, 2026 on the local PC: SOL spot and perpetual from July 1, 2026, 443,558 candles in about 4 min 36 s, about 23 s per month of one market; at this pace 5 years of 3 coins on 2 markets take about 2.5 hours. In the cloud, with fake candles, saving one month takes about 6 s: the rest is probably the archive download or Docker on Windows. Check to do: <code>LOG_LEVEL=DEBUG</code> in <code>backend\\.env</code>, restart the jobs process, import SOL spot from one month ago and read the lines with <code>duration_ms</code>. Likely fixes: write candles with Postgres COPY and download the next month while the previous one is being saved" },
        { it: "Regolare le soglie delle candele sospette e decidere i primi buchi dalla pagina Grafico, poi bloccare lo storico", en: "Tune the suspicious-candle thresholds, decide the first gaps from the Chart page, then lock the history" },
        { it: "Verifica del refactoring: rileggere insieme il codice dei dati di mercato e sistemare ciò che non convince", en: "Refactoring review: go through the market data code together and fix what does not convince us" },
        { it: "Aggiornare il documento di architettura con la parte dati di mercato", en: "Update the architecture document with the market data part" }
      ],
      exit: {
        it: "Ci sono 5 anni di candele a 1 minuto e di funding per i 6 mercati Binance (SOL, BTC, ETH spot e perpetui), ogni buco è deciso e il backtest legge qualsiasi timeframe a blocchi.",
        en: "There are 5 years of 1-minute candles and funding for the 6 Binance markets (SOL, BTC, ETH spot and perpetual), every gap is decided and the backtest reads any timeframe in blocks."
      },
      howto: {
        it: "Sul PC locale (Windows, PowerShell), dalla cartella del progetto:\n<pre><code>git checkout main; git pull\ncopy .env.example .env      # solo la prima volta: cambia POSTGRES_PASSWORD\ndocker compose up -d db     # avvia solo il database\ncd backend\nuv sync\n$env:DATABASE_URL = \"postgresql+psycopg://trader:LA_TUA_PASSWORD@127.0.0.1:5432/trader\"\nuv run alembic upgrade head\nuv run python -m app.cli import --since 2021-12-01</code></pre>\nLo scaricamento dura circa un'ora. Se si interrompe basta rilanciare lo stesso comando: riparte dall'ultimo mese salvato. Alla fine il controllo qualità gira da solo. Poi:\n<pre><code>uv run python -m app.cli summary                       # riepilogo per mercato\nuv run python -m app.cli anomalies                     # le anomalie da decidere\nuv run python -m app.cli decide 12 filled \"motivo\"     # riempi il buco 12\nuv run python -m app.cli decide 13 kept \"motivo\"       # lascia l'anomalia 13 così com'è</code></pre>\nUsa <code>127.0.0.1</code> e non <code>localhost</code>: su Windows <code>localhost</code> si blocca. La variabile <code>DATABASE_URL</code> vale solo per la finestra di PowerShell aperta.",
        en: "On the local PC (Windows, PowerShell), from the project folder:\n<pre><code>git checkout main; git pull\ncopy .env.example .env      # first time only: change POSTGRES_PASSWORD\ndocker compose up -d db     # start only the database\ncd backend\nuv sync\n$env:DATABASE_URL = \"postgresql+psycopg://trader:YOUR_PASSWORD@127.0.0.1:5432/trader\"\nuv run alembic upgrade head\nuv run python -m app.cli import --since 2021-12-01</code></pre>\nThe download takes about an hour. If it stops, run the same command again: it resumes from the last stored month. The quality check runs by itself at the end. Then:\n<pre><code>uv run python -m app.cli summary                       # summary per market\nuv run python -m app.cli anomalies                     # anomalies to decide\nuv run python -m app.cli decide 12 filled \"reason\"     # fill gap 12\nuv run python -m app.cli decide 13 kept \"reason\"       # keep anomaly 13 as it is</code></pre>\nUse <code>127.0.0.1</code>, not <code>localhost</code>: on Windows <code>localhost</code> hangs. <code>DATABASE_URL</code> only lasts for the open PowerShell window."
      }
    },
    {
      status: "doing",
      title: { it: "Motore di backtest", en: "Backtest engine" },
      goal: {
        it: "Provare qualsiasi strategia sui dati del passato con costi realistici e leggere risultati di cui ci si può fidare.",
        en: "Test any strategy on past data with realistic costs and get results we can trust."
      },
      tasks: [
        { s: "done", it: "<a href=\"https://claude.ai/artifact/W36SoWwUmQ2nnrxhUYDNad\">Progetto del motore</a> in 10 scelte: un solo motore per backtest, simulazione e soldi veri; unità = strategia in un portafoglio con i suoi mercati; stop sull'exchange o guardato dal motore; ordini a mercato o limite; margine isolato; dimensione in base al rischio; freni che bloccano solo le nuove entrate", en: "<a href=\"https://claude.ai/artifact/W36SoWwUmQ2nnrxhUYDNad\">Engine design</a> (in Italian) in 10 choices: one engine for backtest, simulation and real money; unit = a strategy in a portfolio with its markets; stop on the exchange or watched by the engine; market or limit orders; isolated margin; risk-based sizing; brakes that only block new entries" },
        { s: "done", it: "Parte 1 di 7, tabelle delle corse: corse, strategie e mercati della corsa, profili costi, ordini, posizioni, eventi, saldo nel tempo. Da sapere: cancellare una corsa cancella tutto quello che contiene; <code>portfolio_id</code> non è ancora collegato perché i portafogli non esistono", en: "Part 1 of 7, run tables: runs, run strategies and markets, cost profiles, orders, positions, events, equity over time. Good to know: deleting a run deletes everything in it; <code>portfolio_id</code> is not linked yet because portfolios do not exist" },
        { s: "done", it: "Parte 2 di 7, livelli e giro del motore: la strategia riceve le candele che dichiara e le sue posizioni, dà entrate con lo stop come prezzo, uscite e spostamenti dello stop (solo verso meno rischio); uscite prima delle entrate, una posizione per mercato. Da sapere: un errore della strategia esce dal giro e lo gestisce chi lo fa girare (pausa dal vivo, corsa fallita nel backtest)", en: "Part 2 of 7, engine layers and cycle: the strategy gets the candles it declares and its positions, returns entries with the stop as a price, exits and stop moves (only towards less risk); exits before entries, one position per market. Good to know: a strategy error leaves the cycle and is handled by whoever runs it (pause live, failed run in backtests)" },
        { s: "done", it: "Parte 3 di 7, esecuzione simulata: ordini a mercato all'apertura del minuto dopo, limiti tutto o niente solo se il prezzo va oltre, stop onesti sui salti di prezzo, caso peggiore quando stop e guadagno cadono nello stesso minuto, margine isolato, liquidazione e funding. Da sapere: il libro simulato tiene tutto in memoria, il salvataggio nelle tabelle arriva con il backtest (parte 5). Tutte le scelte e le note nel <a href=\"https://claude.ai/artifact/W36SoWwUmQ2nnrxhUYDNad\">progetto del motore</a>", en: "Part 3 of 7, simulated execution: market orders at the next minute open, limits all or nothing only when the price goes beyond, honest stops on price gaps, worst case when stop and profit fall in the same minute, isolated margin, liquidation and funding. Good to know: the simulated book keeps everything in memory, saving to the tables comes with the backtest (part 5). All choices and notes in the <a href=\"https://claude.ai/artifact/W36SoWwUmQ2nnrxhUYDNad\">engine design</a> (in Italian)" },
        { s: "done", it: "Parte 4 di 7, rischio e dimensionamento: ogni trade rischia l'1% del capitale attuale della strategia se scatta lo stop; leva fissa per strategia scelta dall'amministratore sotto il tetto di 3x (nelle Impostazioni); posizione mai oltre capitale per leva, altrimenti ridotta e segnata nel registro; quantità arrotondata per difetto al passo del mercato, sotto il minimo il trade non parte; stop dopo la liquidazione: il trade non parte. Freni: 3% al giorno per strategia e 5% per portafoglio, contando anche le posizioni aperte, fino a mezzanotte UTC; massimo 5 posizioni aperte per portafoglio, chi arriva prima entra. Da sapere: commissioni e slittamento non sono nel rischio dell'1%; gli ordini di entrata in attesa occupano un posto; le colonne della tabella delle strategie (leva massima, posizione massima) si allineano con il backtest (parte 5); l'avviso Telegram quando scatta un freno arriva con le notifiche", en: "Part 4 of 7, risk and sizing: each trade risks 1% of the current strategy capital if the stop hits; fixed leverage per strategy set by the admin under the 3x cap (in the Settings); a position is never above capital times leverage, otherwise it is reduced and marked in the log; quantity rounded down to the market step, below the minimum the trade does not start; stop beyond liquidation: the trade does not start. Brakes: 3% a day per strategy and 5% per portfolio, open positions included, until midnight UTC; at most 5 open positions per portfolio, first come first served. Good to know: fees and slippage are not part of the 1% risk; waiting entry orders take a place; the strategy table columns (max leverage, max position) are aligned with the backtest (part 5); the Telegram alert when a brake triggers comes with notifications" },
        { s: "done", it: "Parte 5 di 7, backtest: il motore gira minuto per minuto sulle candele salvate, con lo stesso giro della realtà; il backtest si lancia come lavoro lungo (stessa coda degli scaricamenti), mostra l'avanzamento giorno per giorno e si può fermare. Riscaldamento: le candele che servono alla strategia si leggono da prima dell'inizio; se mancano, la strategia parte quando ce ne sono abbastanza. Buchi nei dati: contati per il report; oltre 24 ore la corsa fallisce. Si salva solo una corsa finita bene, tutta insieme: fermata o fallita resta senza risultati parziali, con il motivo. Da sapere: passo e minimo delle quantità stanno nel profilo costi, moneta per moneta; la tabella delle strategie della corsa ora ha la leva fissa; gli ordini del backtest non si salvano (posizioni, eventi e saldo sì); la prima strategia vera arriva con la parte 7; una sola posizione per strategia e mercato conta anche gli ordini di entrata ancora in attesa, così un segnale uguale non manda un secondo ordine. Da provare: ogni strategia nel backtest sia con ordini a mercato sia con ordini limite, per confrontare i risultati", en: "Part 5 of 7, backtest: the engine runs minute by minute on the stored candles, with the same cycle as live; a backtest runs as a long job (same queue as the imports), shows its progress day by day and can be stopped. Warm-up: the candles the strategy needs are read from before the start; if missing, the strategy starts when there are enough. Data gaps: counted for the report; over 24 hours the run fails. Only a run that ends well is saved, all at once: a stopped or failed run keeps no partial results, only the reason. Good to know: quantity step and minimum are in the cost profile, coin by coin; the run strategy table now has the fixed leverage; backtest orders are not saved (positions, events and equity are); the first real strategy comes with part 7; one position per strategy and market also counts entry orders still waiting, so the same signal does not send a second order. To try: every strategy in backtests both with market and with limit orders, to compare the results" },
        { s: "done", it: "Parte 6 di 7, report e pagina Backtest (solo amministratore): scheda Corse con avanzamento, Ferma ed Elimina; scheda Nuovo backtest con periodo, capitale, profilo costi e moltiplicatore dello slittamento (x1 reale, x2 o x3 per provare un caso peggiore, salvato nella corsa), strategie e freni. Report: risultato, compra e tieni, discesa massima e recupero più lungo, profit factor, media vinta e persa, costi divisi, note sui dati, grafico dell'equity, tabella per strategia, operazioni ed eventi. Grafico delle operazioni: candele con frecce alle entrate e pallini alle uscite, linee di entrata e stop dell'operazione scelta e a destra il segnale che l'ha generata con i suoi eventi. Da sapere: i numeri del report si ricalcolano a ogni apertura, così anche le corse vecchie hanno tutte le metriche; compra e tieni divide il capitale in parti uguali tra le monete della corsa; i due profili costi di partenza (Binance perpetui e spot, commissioni base, slittamento 0,05% su BTC ed ETH e 0,08% su SOL) arrivano con una migrazione, passo e minimo da controllare sull'exchange prima dei soldi veri; il tetto di 3x è ancora nel codice e passa alle Impostazioni; la pagina Profili costi arriva subito dopo questa parte; la lista delle strategie resta vuota fino alla parte 7", en: "Part 6 of 7, report and Backtest page (admin only): Runs tab with progress, Stop and Delete; New backtest tab with period, capital, cost profile and slippage multiplier (x1 real, x2 or x3 to try a worse case, saved with the run), strategies and brakes. Report: result, buy and hold, max drawdown and longest recovery, profit factor, average win and loss, split costs, data notes, equity chart, per-strategy table, trades and events. Trades chart: candles with arrows at entries and dots at exits, entry and stop lines of the chosen trade and, on the right, the signal that opened it with its events. Good to know: report numbers are recomputed every time it opens, so old runs also show every metric; buy and hold splits the capital equally among the run coins; the two starting cost profiles (Binance perpetual and spot, base fees, slippage 0.05% on BTC and ETH and 0.08% on SOL) come with a migration, steps and minimums to check on the exchange before real money; the 3x cap is still in the code and moves to the Settings; the Cost profiles page comes right after this part; the strategy list stays empty until part 7" },
        { s: "done", it: "Pagina Impostazioni con la scheda Profili costi (solo amministratore): tabella dei profili, finestra per creare, modificare ed eliminare, commissioni e slittamento scritti in percentuale, una riga per ogni moneta scaricata con slittamento, passo e minimo. Da sapere: ogni backtest tiene la sua copia del profilo, quindi cambiarlo o eliminarlo non tocca le corse già fatte; una moneta senza passo e minimo non si può usare nei backtest con quel profilo; commissioni e slittamento sopra il 10% vengono rifiutati come errore di battitura", en: "Settings page with the Cost profiles tab (admin only): table of profiles, window to create, edit and delete, fees and slippage typed in percent, one row per downloaded coin with slippage, step and minimum. Good to know: every backtest keeps its own copy of the profile, so editing or deleting it does not touch finished runs; a coin without step and minimum cannot be used in backtests with that profile; fees and slippage above 10% are refused as a typing mistake" },
        { s: "doing", it: "Parte 7 di 7, strategia a pattern dal vecchio progetto: a ogni candela da 5 minuti cerca 16 figure (doppio massimo e minimo, testa e spalle, triangoli, cunei, bandiera, rettangolo...) nelle ultime 72 candele, tiene quelle confermate dalla rottura e segue la più recente: rialzista apre long, ribassista short, con lo stop all'1,75% dal prezzo. Al take profit (2,75%) esce solo se il pattern più recente non conferma più; un segnale opposto con la posizione aperta si ignora. I parametri compaiono nel modulo Nuovo backtest già compilati e modificabili, e restano salvati nella corsa e visibili nel report. Da sapere: corretti tre errori del vecchio codice (il pattern \"più recente\" era il più vecchio; cuneo discendente e pennant erano copie di altri controlli; il doppio minimo prendeva il punto sbagliato); il pennant ora chiede un movimento forte prima del triangolo (parametro asta, 2%) e resta neutro; se i pattern più recenti finiscono sulla stessa candela e puntano in versi opposti non c'è segnale; la strategia legge sempre candele da 5 minuti, qualunque timeframe si scelga; la vecchia dimensione (5% del saldo, leva 20) lascia il posto al rischio per operazione e alla leva fissa. Primo backtest da fare sul PC locale: solo SOL perpetui, dicembre 2025 - novembre 2026, 10.000 USDT, profilo Binance perpetui, slittamento x1, rischio 1%, leva 1x; poi lo stesso con slittamento x2", en: "Part 7 of 7, pattern strategy from the old project: at every 5-minute candle it looks for 16 chart patterns (double top and bottom, head and shoulders, triangles, wedges, flag, rectangle...) in the last 72 candles, keeps those confirmed by the breakout and follows the newest: bullish opens a long, bearish a short, with the stop 1.75% from the price. At the take profit (2.75%) it exits only if the newest pattern no longer confirms; an opposite signal while a position is open is ignored. Its parameters appear in the New backtest form prefilled and editable, are saved with the run and shown in the report. Good to know: three bugs of the old code fixed (the \"newest\" pattern was the oldest; falling wedge and pennant were copies of other checks; double bottom took the wrong point); the pennant now needs a strong move before the triangle (pole parameter, 2%) and stays neutral; if the newest patterns end on the same candle and point opposite ways there is no signal; the strategy always reads 5-minute candles, whatever timeframe is chosen; the old sizing (5% of balance, 20x leverage) gives way to risk per trade and fixed leverage. First backtest to run on the local PC: SOL perpetual only, December 2025 - November 2026, 10,000 USDT, Binance perpetual profile, slippage x1, risk 1%, leverage 1x; then the same with slippage x2" },
        { s: "done", it: "Sistemazioni dopo il primo backtest vero: il processo dei lavori carica tutte le tabelle (prima il backtest non partiva); la dimensione massima lascia l'1% di spazio per commissione, slittamento e prezzo che si muove fino al riempimento, e un'entrata che comunque non ci sta è un'entrata bloccata, non un errore; il report ha due tabelle nuove, operazioni per motivo di chiusura (quante, vinte, risultato, movimento medio del prezzo) ed entrate bloccate per motivo; ogni corsa salva il commit del codice, letto dalla cartella .git montata in sola lettura nell'API. Da sapere: la prima corsa (1.000 USDT, rischio 5%, leva 2x, gennaio-dicembre 2026) ha chiuso a -94% con SOL a -52%: 30% di operazioni vinte contro il 38% che servirebbe, costi pari a circa lo 0,26% per operazione; le uscite al take profit sono tutte in guadagno, gli stop sono il problema, soprattutto con il prezzo laterale", en: "Fixes after the first real backtest: the jobs process loads every table (before, the backtest did not start); the largest size leaves 1% of room for fee, slippage and the price moving until the fill, and an entry that still does not fit is a blocked entry, not an error; the report has two new tables, trades by close reason (count, wins, result, average price move) and blocked entries by reason; every run saves the code commit, read from the .git folder mounted read-only in the API. Good to know: the first run (1,000 USDT, 5% risk, 2x leverage, January-December 2026) ended at -94% with SOL at -52%: 30% winning trades against the 38% needed, costs around 0.26% per trade; take-profit exits all won, stops are the problem, above all with a sideways price" },
        { s: "done", it: "Report più ordinato: ogni sezione si chiude e si apre, di partenza aperti solo i numeri principali e la configurazione; operazioni dalla più recente, 25 per pagina (o 50, 100); riquadro con la configurazione vera della corsa (periodo, capitale, copia dei costi, freni, strategie con tutti i parametri, commit) e due pulsanti: Rilancia uguale (stesse impostazioni e stessa copia dei costi, codice di oggi) e Rilancia cambiando (apre Nuovo backtest già compilato). Da sapere: le corse nuove salvano anche quale profilo costi è stato usato; per quelle vecchie il profilo si ritrova dal nome, e se non esiste più Rilancia cambiando chiede di sceglierne uno", en: "Tidier report: every section folds, only the main numbers and the settings start open; trades newest first, 25 per page (or 50, 100); a box with the real settings of the run (period, capital, cost copy, brakes, strategies with every parameter, commit) and two buttons: Run again as is (same settings and same cost copy, today's code) and Run again with changes (opens New backtest already filled in). Good to know: new runs also save which cost profile was used; for old ones the profile is found by name, and if it no longer exists Run again with changes asks to pick one" },
        { s: "done", it: "Strategia a pattern migliorata dopo la prima corsa da 12 mesi: legge le candele del timeframe scelto nel modulo (prima sempre 5m, anche scegliendo 1m o 15m); pausa dopo uno stop (parametro in candele, partenza 12, 0 = spenta) e filtro di tendenza (long solo sopra la media delle chiusure delle ultime ore su 1h, short solo sotto; parametro in ore, partenza 50, 0 = spento). Il motore passa alla strategia anche l'ultima chiusura di ogni mercato. Da sapere: nella corsa da 1.000 USDT su 1m la strategia era quasi in pari prima dei costi (circa +9 USDT, costi 342); 13 delle prime 15 operazioni rientravano subito dopo uno stop e i long perdevano nel mercato in discesa", en: "Pattern strategy improved after the first 12-month run: it reads the candles of the timeframe chosen in the form (before, always 5m, even with 1m or 15m chosen); pause after a stop (parameter in candles, default 12, 0 = off) and trend filter (long only above the average close of the last hourly candles, short only below; parameter in hours, default 50, 0 = off). The engine also gives the strategy the last close on each market. Good to know: in the 1,000 USDT run on 1m the strategy was almost even before costs (about +9 USDT, costs 342); 13 of the first 15 trades re-entered right after a stop and longs lost in the falling market" },
        { s: "done", it: "Solo rotture recenti: la strategia a pattern entra solo se la rottura del pattern è avvenuta nelle ultime candele (parametro, partenza 1 = proprio l'ultima, 0 = come prima). Rilanciando una corsa, i parametri nati dopo prendono il valore di partenza e restano scritti nella configurazione. Da sapere: nella corsa da 1.000 USDT su 5m con i filtri la strategia guadagnava circa +461 USDT prima dei costi (costi 687, risultato -22,6%); all'ora 0 UTC 48 operazioni con 6 vinte e -406 USDT: entrate in ritardo quando ripartiva il freno giornaliero, perché un pattern resta confermato finché il prezzo resta oltre la rottura", en: "Fresh breakouts only: the pattern strategy enters only if the pattern breakout happened in the last candles (parameter, default 1 = the very last one, 0 = as before). When a run is rerun, parameters added later get their default and stay written in the config. Good to know: in the 1,000 USDT run on 5m with the filters the strategy made about +461 USDT before costs (costs 687, result -22.6%); at 0 UTC 48 trades with 6 wins and -406 USDT: late entries when the daily brake reset, because a pattern stays confirmed while the price stays beyond the breakout" },
        { s: "done", it: "Filtro sulla forza della tendenza: la strategia a pattern entra solo se nelle ultime ore il prezzo è andato abbastanza dritto, cioè strada netta divisa per strada totale (parametro in %, partenza 30%, 0 = spento; su 40 ore un prezzo che va a caso sta intorno al 15%), con le ore come parametro a parte (partenza 40) così non dipende dal filtro di tendenza. Da sapere: con stop al 3% e obiettivo all'8% la corsa da 1.000 USDT su 5m ha fatto -20,7% con costi scesi da 537 a 183 USDT, ma prima dei costi era in pari; dal 1° gennaio al 5 febbraio (crollo di SOL da 125 a circa 80) 8 operazioni con 7 vinte e +488 USDT, dal 6 febbraio a fine anno 95 operazioni con 17 vinte e circa -700 USDT: la strategia guadagna nelle fasi di tendenza e perde in laterale. Sugli anni 2023-2026 la stessa configurazione fa -40,5% (SOL +626%): +835 USDT prima dei costi, 1.241 di costi; guadagna nel 2023-2024 e perde nel 2025-2026; i long vincono negli anni di salita e gli short in quelli di discesa; i doppi minimi e massimi da soli sono più di metà delle operazioni e fanno tutta la perdita", en: "Trend strength filter: the pattern strategy enters only if over the last hours the price went straight enough, i.e. net move divided by total path (parameter in %, default 30%, 0 = off; over 40 hours a price moving at random is around 15%), with the hours as a separate parameter (default 40) so it does not depend on the trend filter. Good to know: with a 3% stop and an 8% target the 1,000 USDT run on 5m made -20.7% with costs down from 537 to 183 USDT, but it was even before costs; from 1 January to 5 February (SOL falling from 125 to about 80) 8 trades with 7 wins and +488 USDT, from 6 February to year end 95 trades with 17 wins and about -700 USDT: the strategy earns in trending phases and loses in sideways ones. Over 2023-2026 the same setup makes -40.5% (SOL +626%): +835 USDT before costs, 1,241 of costs; it earns in 2023-2024 and loses in 2025-2026; longs win in rising years and shorts in falling ones; double bottoms and tops alone are more than half of the trades and make the whole loss" },
        { it: "Vedere il backtest in diretta mentre gira: equity che cresce giorno per giorno, contatori e ultime operazioni, aggiornati ogni pochi secondi (idea messa da parte il 9/12, prima le cose più importanti)", en: "Watch the backtest live while it runs: equity growing day by day, counters and latest trades, refreshed every few seconds (idea set aside on 9/12, more important things first)" },
        { it: "Livelli comuni a tutte le strategie: rischio, dimensionamento, esecuzione simulata, portafoglio", en: "Layers shared by all strategies: risk, sizing, simulated execution, portfolio" },
        { it: "Costi veri nel calcolo: commissioni, finanziamento dei perpetui, slittamento del prezzo", en: "Real costs in the calculation: fees, perpetual funding, slippage" },
        { it: "Long e short con leva e prezzo di liquidazione (ripreso dal vecchio progetto), leva massima 2x-3x", en: "Long and short with leverage and liquidation price (from the old project), max leverage 2x-3x" },
        { it: "Metriche per operazione: profitto netto, durata, massimo guadagno e massima perdita non realizzati", en: "Per-trade metrics: net profit, duration, max unrealised gain and loss" },
        { it: "Report: guadagno, calo massimo (drawdown), operazioni vinte, perse e liquidate, grafico del saldo", en: "Report: return, max drawdown, winning, losing and liquidated trades, equity chart" },
        { it: "Registro di ogni decisione con il motivo", en: "Log of every decision with its reason" },
        { it: "Portare la vecchia strategia a pattern come prima strategia di prova", en: "Port the old pattern strategy as the first test strategy" },
        { it: "Ritestare la strategia a pattern con commissioni e leva bassa", en: "Retest the pattern strategy with fees and low leverage" }
      ],
      exit: {
        it: "Lanciamo un backtest della strategia a pattern su 12 mesi, con costi e leva 2x-3x, e otteniamo un report completo. Il risultato può anche essere negativo: conta che sia affidabile.",
        en: "We run a 12-month backtest of the pattern strategy, with costs and 2x-3x leverage, and get a full report. The result may be negative: what matters is that it is reliable."
      }
    },
    {
      status: "doing",
      title: { it: "Utenti, portafogli e ruoli", en: "Users, portfolios and roles" },
      goal: {
        it: "Più utenti, ognuno con i suoi portafogli, completamente separati tra loro.",
        en: "Several users, each with their own portfolios, fully separated from each other."
      },
      tasks: [
        { s: "done", it: "Scelte del login: token in un cookie protetto (httpOnly) valido 8 ore, primo utente creato con un comando da terminale", en: "Login choices: token in a protected (httpOnly) cookie valid for 8 hours, first user created with a terminal command" },
        { s: "doing", it: "Accesso con email e password e tre ruoli (amministratore, utente, osservatore in sola lettura): comando <code>create-user</code>, API di login, uscita, \"chi sono\" e controllo del ruolo", en: "Login with email and password and three roles (administrator, user, read-only observer): <code>create-user</code> command, login, logout, \"who am I\" API and role check" },
        { s: "doing", it: "Login dalla UI: pagina di accesso, area protetta che mostra chi sei e il ruolo, pulsante per uscire, italiano e inglese (comandi in \"Come fare\" qui sotto)", en: "Login from the UI: sign-in page, protected area showing who you are and your role, sign-out button, Italian and English (commands in \"How to\" below)" },
        { it: "Pagina admin per creare, sospendere ed eliminare utenti (per ora si creano dal terminale)", en: "Admin page to create, suspend and delete users (for now they are created from the terminal)" },
        { it: "Portafogli simulati: nome, capitale, una o più strategie con la loro quota di capitale", en: "Simulated portfolios: name, capital, one or more strategies with their share of capital" },
        { it: "Limiti di rischio per portafoglio: perdita massima giornaliera, leva, posizioni aperte", en: "Risk limits per portfolio: max daily loss, leverage, open positions" },
        { it: "Invito di un osservatore su un portafoglio", en: "Invite an observer to a portfolio" },
        { it: "Separazione totale: nessun utente vede i dati di un altro", en: "Full separation: no user sees another user's data" },
        { it: "Risultato netto di ogni operazione salvato per utente (servirà per la percentuale sulle vincite)", en: "Net result of every trade stored per user (needed later for the cut on winning trades)" }
      ],
      exit: {
        it: "Due utenti di prova creano i loro portafogli simulati e nessuno dei due vede quelli dell'altro; un osservatore vede solo il portafoglio a cui è invitato.",
        en: "Two test users create their simulated portfolios and neither sees the other's; an observer sees only the portfolio they were invited to."
      },
      howto: {
        it: "Per provare il login in locale servono due finestre di PowerShell, tutte dalla cartella del progetto. Prima volta: database avviato e migrazioni fatte come in \"Come fare\" della fase Dati di mercato.\n<pre><code># 1. Crea il tuo utente (una volta sola)\ncd backend\n$env:DATABASE_URL = \"postgresql+psycopg://trader:LA_TUA_PASSWORD@127.0.0.1:5432/trader\"\nuv run alembic upgrade head\nuv run python -m app.cli create-user --email tua@email.it --role admin\n\n# 2. Avvia il backend (stessa finestra, lasciala aperta)\nuv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000\n\n# 3. In una seconda finestra avvia il frontend\ncd frontend\nnpm install\nnpm run dev</code></pre>\nPoi apri <code>http://127.0.0.1:5173</code> ed entra con email e password. La password deve avere almeno 12 caratteri. Altri comandi del frontend: <code>npm run lint</code>, <code>npm test</code>, e <code>npm run api:types</code> per rigenerare i tipi quando cambia l'API.",
        en: "To try the login locally you need two PowerShell windows, all from the project folder. First time: database started and migrations applied as in \"How to\" of the Market data phase.\n<pre><code># 1. Create your user (only once)\ncd backend\n$env:DATABASE_URL = \"postgresql+psycopg://trader:YOUR_PASSWORD@127.0.0.1:5432/trader\"\nuv run alembic upgrade head\nuv run python -m app.cli create-user --email your@email.com --role admin\n\n# 2. Start the backend (same window, keep it open)\nuv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000\n\n# 3. In a second window start the frontend\ncd frontend\nnpm install\nnpm run dev</code></pre>\nThen open <code>http://127.0.0.1:5173</code> and sign in with email and password. The password must be at least 12 characters. Other frontend commands: <code>npm run lint</code>, <code>npm test</code>, and <code>npm run api:types</code> to regenerate the types when the API changes."
      }
    },
    {
      title: { it: "Dashboard web", en: "Web dashboard" },
      goal: {
        it: "Vedere e comandare tutto dal browser, senza toccare il codice.",
        en: "See and control everything from the browser, without touching the code."
      },
      tasks: [
        { it: "Mercato: prezzi e grafici delle criptovalute osservate", en: "Market: prices and charts of the watched cryptocurrencies" },
        { it: "Backtest: lanciarne uno scegliendo strategia, mercato e periodo, e leggerne il report", en: "Backtest: run one by choosing strategy, market and period, and read its report" },
        { it: "Portafogli: saldo, posizioni aperte, storico operazioni, andamento, risultati per strategia", en: "Portfolios: balance, open positions, trade history, performance, results per strategy" },
        { it: "Registro delle decisioni e degli ordini", en: "Log of decisions and orders" },
        { it: "Pagine di amministrazione: utenti e strategie disponibili", en: "Admin pages: users and available strategies" }
      ],
      exit: {
        it: "Un utente fa tutto il percorso dal browser: crea un portafoglio, lancia un backtest e ne legge i risultati.",
        en: "A user does the whole journey from the browser: creates a portfolio, runs a backtest and reads its results."
      }
    },
    {
      status: "paused",
      title: { it: "Server online", en: "Server online" },
      goal: {
        it: "Mettere l'app su un server in Europa che si aggiorna da solo a ogni modifica. In pausa per scelta: le fasi da 1 a 6 si sviluppano e si provano in locale con Docker, e il server torna in agenda prima della simulazione 24 ore su 24.",
        en: "Put the app on a server in Europe that updates itself on every change. On hold by choice: phases 1 to 6 are built and tested locally with Docker, and the server comes back before the 24/7 simulation."
      },
      tasks: [
        { s: "done", it: "Primo deploy automatico già nel repo: a ogni merge su <code>main</code> entra nel server, scarica il codice e ricostruisce i container. Si attiva da solo quando il server è configurato", en: "First automatic deploy already in the repo: on every merge to <code>main</code> it logs into the server, pulls the code and rebuilds the containers. It turns on by itself once the server is configured" },
        { it: "Proposta: immagini Docker costruite da GitHub Actions a ogni merge su <code>main</code> e pubblicate su GitHub Container Registry (backend per API, motore e lavori lunghi; web con Caddy e frontend), etichettate con il commit. Oggi la CI controlla solo che si costruiscano", en: "Proposal: Docker images built by GitHub Actions on every merge to <code>main</code> and published to GitHub Container Registry (backend for API, engine and long jobs; web with Caddy and frontend), tagged with the commit. Today CI only checks that they build" },
        { it: "Proposta: sul server solo <code>docker-compose.yml</code> e <code>.env</code>, niente codice, uv o Node; aggiornamento con <code>docker compose pull</code> e <code>up -d</code>, ritorno indietro cambiando l'etichetta dell'immagine", en: "Proposal: only <code>docker-compose.yml</code> and <code>.env</code> on the server, no code, uv or Node; update with <code>docker compose pull</code> and <code>up -d</code>, roll back by changing the image tag" },
        { it: "Proposta: segreti (password del database, chiave dei token, chiave che cifra le chiavi degli exchange) mai nell'immagine né nel repo; all'inizio nel <code>.env</code> del server con permessi 600, poi nei secret di GitHub Actions usati dal workflow di deploy", en: "Proposal: secrets (database password, token key, key that encrypts the exchange keys) never in the image or the repo; at first in the server's <code>.env</code> with 600 permissions, later in GitHub Actions secrets used by the deploy workflow" },
        { it: "Ordinare la VPS-2 su OVH (account già creato) e prepararla seguendo \"Come fare\" qui sotto", en: "Order the VPS-2 on OVH (account already created) and set it up following \"How to\" below" },
        { it: "Aggiungere su GitHub i secret <code>VPS_HOST</code>, <code>VPS_USER</code> e <code>VPS_SSH_KEY</code>", en: "Add the <code>VPS_HOST</code>, <code>VPS_USER</code> and <code>VPS_SSH_KEY</code> secrets on GitHub" },
        { it: "Dominio e HTTPS con Caddy (facoltativo ma consigliato)", en: "Domain and HTTPS with Caddy (optional but recommended)" },
        { it: "Backup automatico giornaliero del database", en: "Automatic daily database backup" }
      ],
      exit: {
        it: "Un merge su <code>main</code> aggiorna il server da solo e la pagina dell'app risponde con lo stato dell'API \"ok\".",
        en: "A merge to <code>main</code> updates the server by itself and the app page shows the API status \"ok\"."
      },
      guess: {
        it: "il deploy con le immagini su GHCR è una proposta su cui siamo d'accordo in linea di principio, non ancora decisa: si decide insieme quando si ordina la VPS. Il file <code>deploy/docker-compose.server.yml</code> e il workflow che pubblica le immagini non esistono ancora.",
        en: "deploying with images on GHCR is a proposal we agree with in principle, not yet decided: we decide together when the VPS is ordered. The <code>deploy/docker-compose.server.yml</code> file and the workflow that publishes the images do not exist yet."
      },
      howto: {
        it: "Proposta, da decidere quando si ordina la VPS. Si fa una volta sola; dopo, ogni merge su <code>main</code> aggiorna il server.<br><br><strong>1. Ordinare il server.</strong> Su OVH ordina la VPS-2 con Ubuntu 24.04 in un data center europeo e aggiungi la tua chiave SSH pubblica. Annota l'IP. Entra con:\n<pre><code>ssh ubuntu@IP_DEL_SERVER</code></pre>\n<strong>2. Preparare il server.</strong>\n<pre><code>sudo apt update && sudo apt upgrade -y\ncurl -fsSL https://get.docker.com | sudo sh\n\n# Firewall: solo SSH, HTTP e HTTPS\nsudo ufw allow OpenSSH && sudo ufw allow 80 && sudo ufw allow 443 && sudo ufw --force enable\n\n# Utente dedicato al deploy, che può usare Docker\nsudo adduser --disabled-password --gecos \"\" deploy\nsudo usermod -aG docker deploy\nsudo mkdir -p /opt/trader-slave && sudo chown deploy:deploy /opt/trader-slave</code></pre>\n<strong>3. Mettere sul server solo due file.</strong> Niente clone del codice, niente uv o Node: servono solo <code>docker-compose.yml</code> (la versione per il server, che usa le immagini <code>ghcr.io/pittalavito/trader-slave-v2/backend</code> e <code>.../web</code> invece di costruirle) e <code>.env</code>. Dal PC locale:\n<pre><code>scp deploy/docker-compose.server.yml deploy@IP_DEL_SERVER:/opt/trader-slave/docker-compose.yml\nscp .env.example deploy@IP_DEL_SERVER:/opt/trader-slave/.env</code></pre>\n<strong>4. Scrivere i segreti.</strong> Sul server, come utente <code>deploy</code>:\n<pre><code>cd /opt/trader-slave\nnano .env        # POSTGRES_PASSWORD, JWT_SECRET, SECRETS_KEY (come generarli è scritto nel file)\nchmod 600 .env   # lo legge solo l'utente deploy</code></pre>\nI segreti non vanno mai nell'immagine né nel repo. Conserva una copia di <code>SECRETS_KEY</code> fuori dal server: se si perde, le chiavi degli exchange salvate non si recuperano.<br><br><strong>5. Avviare.</strong>\n<pre><code>docker compose pull\ndocker compose up -d\ndocker compose ps</code></pre>\nApri <code>http://IP_DEL_SERVER</code>: deve comparire l'app con lo stato dell'API \"ok\". Se le immagini su GHCR sono private, prima serve <code>docker login ghcr.io</code> con un token GitHub che ha solo il permesso <code>read:packages</code>.<br><br><strong>6. Aggiornare e tornare indietro.</strong> Ogni merge su <code>main</code> pubblica immagini nuove con il codice del commit come etichetta. Per aggiornare a mano:\n<pre><code>docker compose pull && docker compose up -d</code></pre>\nSe una versione non va, in <code>.env</code> metti <code>IMAGE_TAG</code> uguale al commit precedente e rilancia lo stesso comando.<br><br><strong>7. Deploy automatico (dopo).</strong> Su GitHub, in <strong>Settings → Secrets and variables → Actions</strong>, si aggiungono <code>VPS_HOST</code>, <code>VPS_USER</code> (<code>deploy</code>), <code>VPS_SSH_KEY</code> (una chiave creata solo per il deploy con <code>ssh-keygen -t ed25519 -f deploy_key -N \"\"</code>, la pubblica va in <code>/home/deploy/.ssh/authorized_keys</code>) e i segreti dell'app. Il workflow Deploy entra nel server, riscrive <code>.env</code> e lancia <code>docker compose pull</code> e <code>up -d</code>. Da quel momento il <code>.env</code> non si modifica più a mano.",
        en: "Proposal, to be decided when the VPS is ordered. It is done once; after that, every merge to <code>main</code> updates the server.<br><br><strong>1. Order the server.</strong> On OVH order the VPS-2 with Ubuntu 24.04 in a European data center and add your public SSH key. Note the IP. Log in with:\n<pre><code>ssh ubuntu@SERVER_IP</code></pre>\n<strong>2. Prepare the server.</strong>\n<pre><code>sudo apt update && sudo apt upgrade -y\ncurl -fsSL https://get.docker.com | sudo sh\n\n# Firewall: only SSH, HTTP and HTTPS\nsudo ufw allow OpenSSH && sudo ufw allow 80 && sudo ufw allow 443 && sudo ufw --force enable\n\n# Dedicated deploy user that can use Docker\nsudo adduser --disabled-password --gecos \"\" deploy\nsudo usermod -aG docker deploy\nsudo mkdir -p /opt/trader-slave && sudo chown deploy:deploy /opt/trader-slave</code></pre>\n<strong>3. Put only two files on the server.</strong> No code clone, no uv or Node: only <code>docker-compose.yml</code> (the server version, which uses the <code>ghcr.io/pittalavito/trader-slave-v2/backend</code> and <code>.../web</code> images instead of building them) and <code>.env</code>. From the local PC:\n<pre><code>scp deploy/docker-compose.server.yml deploy@SERVER_IP:/opt/trader-slave/docker-compose.yml\nscp .env.example deploy@SERVER_IP:/opt/trader-slave/.env</code></pre>\n<strong>4. Write the secrets.</strong> On the server, as the <code>deploy</code> user:\n<pre><code>cd /opt/trader-slave\nnano .env        # POSTGRES_PASSWORD, JWT_SECRET, SECRETS_KEY (how to generate them is in the file)\nchmod 600 .env   # only the deploy user can read it</code></pre>\nSecrets never go into the image or the repo. Keep a copy of <code>SECRETS_KEY</code> off the server: if it is lost, the stored exchange keys cannot be recovered.<br><br><strong>5. Start.</strong>\n<pre><code>docker compose pull\ndocker compose up -d\ndocker compose ps</code></pre>\nOpen <code>http://SERVER_IP</code>: the app should show the API status \"ok\". If the GHCR images are private, first run <code>docker login ghcr.io</code> with a GitHub token that only has <code>read:packages</code>.<br><br><strong>6. Update and roll back.</strong> Every merge to <code>main</code> publishes new images tagged with the commit. To update by hand:\n<pre><code>docker compose pull && docker compose up -d</code></pre>\nIf a version misbehaves, set <code>IMAGE_TAG</code> in <code>.env</code> to the previous commit and run the same command.<br><br><strong>7. Automatic deploy (later).</strong> On GitHub, in <strong>Settings → Secrets and variables → Actions</strong>, add <code>VPS_HOST</code>, <code>VPS_USER</code> (<code>deploy</code>), <code>VPS_SSH_KEY</code> (a key made only for deploys with <code>ssh-keygen -t ed25519 -f deploy_key -N \"\"</code>; the public part goes in <code>/home/deploy/.ssh/authorized_keys</code>) and the app secrets. The Deploy workflow logs into the server, rewrites <code>.env</code> and runs <code>docker compose pull</code> and <code>up -d</code>. From then on <code>.env</code> is no longer edited by hand."
      }
    },
    {
      title: { it: "Simulazione 24 ore su 24 (paper trading)", en: "24/7 simulation (paper trading)" },
      goal: {
        it: "Le strategie girano sui prezzi reali di oggi, sempre accese, senza mandare ordini veri.",
        en: "Strategies run on today's real prices, always on, without sending real orders."
      },
      tasks: [
        { it: "Aggiornamento continuo delle candele: il worker aggiunge le nuove appena si chiudono (spostato qui dalla fase Dati di mercato)", en: "Continuous candle updates: the worker adds new candles as soon as they close (moved here from the Market data phase)" },
        { it: "Il worker esegue ogni strategia attiva alla chiusura di ogni candela del suo blocco (veloce, medio, lento)", en: "The worker runs each active strategy at the close of every candle of its block (fast, medium, slow)" },
        { it: "Più strategie nello stesso portafoglio, ognuna con la sua quota di capitale", en: "Several strategies in the same portfolio, each with its share of capital" },
        { it: "Freni che nessuna strategia può scavalcare: stop loss obbligatorio, perdita massima giornaliera, posizioni massime", en: "Brakes no strategy can override: mandatory stop loss, max daily loss, max positions" },
        { it: "Pulsante di emergenza: chiude tutto e ferma tutte le strategie", en: "Emergency button: closes everything and stops all strategies" },
        { it: "Avvio, pausa, stop e riconfigurazione di ogni strategia dalla dashboard", en: "Start, pause, stop and reconfigure each strategy from the dashboard" },
        { it: "Confronto tra simulazione e backtest sullo stesso periodo", en: "Compare simulation and backtest over the same period" },
        { it: "Accorgersi di connessione persa o dati fermi", en: "Detect lost connections or stale data" }
      ],
      exit: {
        it: "La strategia a pattern gira in simulazione per una settimana intera senza interruzioni e i suoi risultati sono coerenti con il backtest dello stesso periodo.",
        en: "The pattern strategy runs in simulation for a full week without interruptions and its results match the backtest of the same period."
      }
    },
    {
      title: { it: "Notifiche Telegram", en: "Telegram notifications" },
      goal: {
        it: "Sapere cosa succede senza aprire la dashboard.",
        en: "Know what is happening without opening the dashboard."
      },
      tasks: [
        { it: "Bot Telegram collegato a ogni utente", en: "Telegram bot linked to each user" },
        { it: "Avvisi immediati: operazione aperta o chiusa, stop scattato, limite di rischio raggiunto, errore, connessione persa", en: "Instant alerts: trade opened or closed, stop hit, risk limit reached, error, connection lost" },
        { it: "Riepilogo giornaliero per portafoglio", en: "Daily summary per portfolio" }
      ],
      exit: {
        it: "Ogni evento importante della simulazione arriva su Telegram entro pochi secondi, e ogni giorno arriva il riepilogo.",
        en: "Every important simulation event reaches Telegram within seconds, and the summary arrives every day."
      },
      guess: {
        it: "nella specifica le notifiche sono previste per la seconda versione; le metto prima dei soldi veri perché l'avviso di connessione persa serve quando ci sono posizioni aperte.",
        en: "the spec puts notifications in the second version; they come before real money here because the lost-connection alert matters when positions are open."
      }
    },
    {
      title: { it: "Regole delle strategie A e B", en: "Rules for strategies A and B" },
      goal: {
        it: "Definire le regole di entrata e uscita delle due strategie e dimostrare con i dati che funzionano.",
        en: "Define the entry and exit rules of both strategies and prove with data that they work."
      },
      tasks: [
        { it: "Strategia B (futures perpetui Kraken, long e short): regole di entrata, uscita, stop loss e take profit", en: "Strategy B (Kraken perpetual futures, long and short): entry, exit, stop loss and take profit rules" },
        { it: "Strategia A (spot su DEX Solana): regole di entrata, uscita, stop loss e take profit", en: "Strategy A (spot on a Solana DEX): entry, exit, stop loss and take profit rules" },
        { it: "Scegliere i token su cui opera ciascuna", en: "Choose the tokens each one trades" },
        { it: "Backtest su 12 mesi con costi, poi simulazione sui prezzi reali", en: "12-month backtest with costs, then simulation on real prices" }
      ],
      exit: {
        it: "Ogni strategia ha un backtest positivo al netto dei costi e un periodo di simulazione con risultati coerenti, e si decide di passarla ai soldi veri.",
        en: "Each strategy has a positive backtest net of costs and a simulation period with consistent results, and the decision is made to move it to real money."
      },
      guess: {
        it: "le regole sono rimandate a questa fase; si parte dalla strategia a pattern e da strategie note. Durata minima della simulazione proposta: 4 settimane. Questa fase può iniziare in parallelo, appena il backtest è pronto.",
        en: "the rules are deferred to this phase; we start from the pattern strategy and well-known strategies. Proposed minimum simulation length: 4 weeks. This phase can start in parallel as soon as the backtest is ready."
      }
    },
    {
      title: { it: "Rafforzare la sicurezza", en: "Security hardening" },
      goal: {
        it: "Prima di mettere soldi veri, alzare il livello di sicurezza e chiudere i punti deboli raccolti strada facendo.",
        en: "Before real money goes in, raise the security level and close the weak spots collected along the way."
      },
      tasks: [
        { it: "Spostare le chiavi API e dei wallet dal database cifrato a una cassaforte dedicata (per esempio Vault o un KMS)", en: "Move API and wallet keys from the encrypted database to a dedicated vault (for example Vault or a KMS)" },
        { it: "Rotazione periodica delle chiavi e della chiave di cifratura", en: "Periodic rotation of keys and of the encryption key" },
        { it: "Verifica in due passaggi (2FA) per il login", en: "Two-factor authentication (2FA) for login" },
        { it: "Rinnovo automatico della sessione (token corto più token di rinnovo) al posto del token unico da 8 ore, e revoca delle sessioni", en: "Automatic session renewal (short token plus refresh token) instead of the single 8-hour token, and session revocation" },
        { it: "Rivedere la protezione CSRF del cookie di accesso (oggi SameSite=Strict)", en: "Review CSRF protection of the access cookie (today SameSite=Strict)" },
        { it: "Limiti alle richieste e blocco dopo troppi tentativi di accesso", en: "Rate limits and lockout after too many login attempts" },
        { it: "Registro di chi fa cosa (accessi, modifiche, comandi al motore)", en: "Audit log of who does what (logins, changes, engine commands)" },
        { it: "Backup cifrati e prova di ripristino", en: "Encrypted backups and a restore test" },
        { it: "Controllo automatico delle dipendenze con vulnerabilità note", en: "Automatic check for dependencies with known vulnerabilities" },
        { it: "Login a tempo costante: oggi un'email inesistente risponde prima di una password sbagliata, e dal tempo si capisce quali account esistono", en: "Constant-time login: today an unknown email answers faster than a wrong password, so timing reveals which accounts exist" },
        { it: "Il logout invalida davvero il token (per esempio una versione del token sull'utente), anche dopo un cambio password", en: "Logout really invalidates the token (for example a token version on the user), also after a password change" },
        { it: "Uvicorn dietro Caddy: impostare forwarded-allow-ips, così l'API vede l'IP vero del client (serve al limite di tentativi)", en: "Uvicorn behind Caddy: set forwarded-allow-ips so the API sees the real client IP (needed by the login rate limit)" },
        { it: "Accettare x-request-id solo se è un id corto, e togliere l'ambiente dalla risposta pubblica di /health", en: "Accept x-request-id only if it is a short id, and remove the environment from the public /health response" },
        { it: "Tetto della leva (oggi 3x, nelle Impostazioni dell'admin): per alzarlo chiedere di nuovo la password (o la 2FA), scriverlo nel registro e mandare un avviso su Telegram", en: "Leverage cap (3x today, in the admin Settings): raising it asks for the password again (or 2FA), is written to the audit log and sends a Telegram alert" },
        { it: "Chiudere i punti di sicurezza annotati durante lo sviluppo", en: "Close the security items noted during development" }
      ],
      exit: {
        it: "Tutte le attività sono fatte e non restano punti di sicurezza aperti prima del primo euro vero.",
        en: "All tasks are done and no security items remain open before the first real euro."
      },
      guess: {
        it: "per ora le chiavi stanno cifrate nel database (deciso). Ogni punto di sicurezza trovato durante lo sviluppo si aggiunge a questa fase.",
        en: "for now keys are stored encrypted in the database (decided). Every security issue found during development gets added to this phase."
      }
    },
    {
      title: { it: "Soldi veri: strategia B su Kraken", en: "Real money: strategy B on Kraken" },
      goal: {
        it: "La strategia B opera con soldi veri sul conto Kraken, con un capitale piccolo e tutti i freni attivi.",
        en: "Strategy B trades real money on the Kraken account, with small capital and all brakes on."
      },
      tasks: [
        { it: "Verificare i requisiti Kraken per i clienti italiani e i tassi di finanziamento reali", en: "Check Kraken's requirements for Italian clients and the real funding rates" },
        { it: "Collegare il conto Kraken del portafoglio con chiavi API cifrate, senza permesso di prelievo e limitate all'IP del server", en: "Connect the portfolio's Kraken account with encrypted API keys, no withdrawal permission, restricted to the server IP" },
        { it: "Livello di esecuzione reale: ordini, stop sul conto, riconciliazione tra posizioni dell'app e del conto", en: "Real execution layer: orders, stops on the account, reconciliation between app and account positions" },
        { it: "Leva bloccata a 2x-3x nell'app", en: "Leverage capped at 2x-3x in the app" },
        { it: "Passaggio da simulato a reale sempre manuale, con conferma esplicita", en: "Switching from simulated to real is always manual, with explicit confirmation" },
        { it: "Partire con un capitale piccolo e confrontare ogni settimana con la simulazione", en: "Start with small capital and compare weekly against the simulation" }
      ],
      exit: {
        it: "La strategia B gira per un mese con soldi veri, senza differenze inspiegate tra i conti dell'app e quelli di Kraken.",
        en: "Strategy B runs for a month with real money, with no unexplained differences between the app's books and Kraken's."
      },
      guess: {
        it: "metto Kraken prima di Solana perché le chiavi API si possono limitare all'IP del server e gli ordini sono più semplici da gestire. L'ordine si può invertire.",
        en: "Kraken comes before Solana because API keys can be restricted to the server IP and orders are simpler to manage. The order can be swapped."
      }
    },
    {
      title: { it: "Soldi veri: strategia A su Solana", en: "Real money: strategy A on Solana" },
      goal: {
        it: "La strategia A compra e vende spot su un DEX Solana dal wallet dedicato del portafoglio.",
        en: "Strategy A buys and sells spot on a Solana DEX from the portfolio's dedicated wallet."
      },
      tasks: [
        { it: "Wallet Solana dedicato con dentro solo il capitale della strategia", en: "Dedicated Solana wallet holding only the strategy's capital" },
        { it: "Custodia sicura della chiave del wallet sul server", en: "Secure storage of the wallet key on the server" },
        { it: "Livello di esecuzione: scambi sul DEX con limite di slittamento, conferma delle transazioni, gestione dei fallimenti", en: "Execution layer: DEX swaps with slippage limit, transaction confirmation, failure handling" },
        { it: "Riconciliazione tra saldo del wallet e conti dell'app", en: "Reconciliation between wallet balance and the app's books" },
        { it: "Partire con un capitale piccolo", en: "Start with small capital" }
      ],
      exit: {
        it: "La strategia A gira per un mese con soldi veri e il saldo del wallet corrisponde sempre a quello dell'app.",
        en: "Strategy A runs for a month with real money and the wallet balance always matches the app's."
      },
      guess: {
        it: "gli scambi passano da un aggregatore come Jupiter, che trova il prezzo migliore tra i DEX Solana. Da decidere all'inizio della fase.",
        en: "swaps go through an aggregator such as Jupiter, which finds the best price across Solana DEXs. To be decided at the start of the phase."
      }
    },
    {
      title: { it: "Apertura a utenti esterni e abbonamenti", en: "External users and subscriptions" },
      goal: {
        it: "Far usare l'app a utenti paganti, ognuno sui propri conti.",
        en: "Let paying users use the app, each on their own accounts."
      },
      tasks: [
        { it: "Verifica con un consulente: se la percentuale sulle vincite rende l'app un'attività finanziaria regolamentata", en: "Check with an advisor whether the cut on winnings makes the app a regulated financial activity" },
        { it: "Termini di servizio e privacy", en: "Terms of service and privacy policy" },
        { it: "Registrazione e collegamento guidato dei conti per i nuovi utenti", en: "Sign-up and guided account connection for new users" },
        { it: "Abbonamento mensile con pagamento online", en: "Monthly subscription with online payment" },
        { it: "Percentuale sulle operazioni vincenti, quando l'app è completamente automatica (calcolo da definire)", en: "Cut on winning trades, once the app is fully automatic (calculation to be defined)" },
        { it: "Strumenti di assistenza per l'amministratore", en: "Support tools for the administrator" }
      ],
      exit: {
        it: "Un utente esterno si registra, collega i suoi conti, paga l'abbonamento e usa l'app senza il nostro aiuto.",
        en: "An external user signs up, connects their accounts, pays the subscription and uses the app without our help."
      }
    }
  ],

  // Diario: una riga per ogni PR unita, dalla più recente. "phase" è il numero della fase (null = laboratorio).
  history: [
    { date: "2026-12-09", pr: 60, phase: 4, it: "Strategia a pattern: entra solo sulle rotture recenti (niente più entrate in ritardo a mezzanotte) e il rilancio di una corsa vecchia scrive anche i parametri nati dopo", en: "Pattern strategy: enters only on fresh breakouts (no more late entries at midnight) and rerunning an old run also writes the parameters added later" },
    { date: "2026-12-09", pr: 59, phase: 4, it: "Strategia a pattern migliorata: legge le candele del timeframe scelto, pausa dopo uno stop e filtro di tendenza sulla media di 1h, parametri spegnibili", en: "Pattern strategy improved: it reads the candles of the chosen timeframe, pause after a stop and trend filter on the 1h average, switchable parameters" },
    { date: "2026-12-08", pr: 58, phase: 4, it: "Report del backtest più ordinato: sezioni richiudibili, operazioni dalla più recente con pagine da 25, riquadro della configurazione con Rilancia uguale e Rilancia cambiando", en: "Tidier backtest report: folding sections, trades newest first in pages of 25, a settings box with Run again as is and Run again with changes" },
    { date: "2026-12-08", pr: 57, phase: 4, it: "Sistemazioni dopo il primo backtest: spazio dell'1% sulla dimensione massima, entrate che non ci stanno segnate come bloccate, tabelle per motivo di chiusura ed entrate bloccate nel report, commit del codice salvato in ogni corsa", en: "Fixes after the first backtest: 1% room on the largest size, entries that do not fit logged as blocked, tables by close reason and blocked entries in the report, code commit saved with every run" },
    { date: "2026-12-08", pr: 56, phase: 4, it: "Il processo dei lavori carica tutte le tabelle: il primo backtest vero non partiva per la tabella degli utenti mancante; test che avvia ogni processo e controlla i collegamenti tra tabelle", en: "The jobs process loads every table: the first real backtest did not start because the users table was missing; a test starts each process and checks the links between tables" },
    { date: "2026-12-08", pr: 55, phase: 4, it: "Parte 7 del motore: strategia a pattern dal vecchio progetto con tre errori corretti, parametri della strategia nel modulo Nuovo backtest, salvati nella corsa e mostrati nel report", en: "Engine part 7: pattern strategy from the old project with three bugs fixed, strategy parameters in the New backtest form, saved with the run and shown in the report" },
    { date: "2026-12-07", pr: 54, phase: 4, it: "Pagina Impostazioni con la scheda Profili costi: vedere, creare, modificare ed eliminare i profili, commissioni e slittamento in percentuale, passo e minimo per moneta", en: "Settings page with the Cost profiles tab: view, create, edit and delete profiles, fees and slippage in percent, step and minimum per coin" },
    { date: "2026-12-07", pr: 53, phase: 4, it: "Revisione del frontend: ogni area con components, api, models e helpers, tipi con i nomi del backend, cose comuni in shared; nel backend gli enum passano in models/enums.py", en: "Frontend review: every area with components, api, models and helpers, types with the backend names, common pieces in shared; in the backend enums move to models/enums.py" },
    { date: "2026-12-06", pr: 52, phase: 4, it: "Revisione del backend: in ogni cartella logica più models/, enums.py e interfaces.py; motore chiuso in app/engine; enum chiamati ...Type o ...Status con le colonne rinominate; controller, service e repository con nomi fissi in ogni area", en: "Backend review: in every folder logic plus models/, enums.py and interfaces.py; engine closed in app/engine; enums named ...Type or ...Status with columns renamed; controllers, services and repositories with fixed names in every area" },
    { date: "2026-12-05", pr: 51, phase: 4, it: "Report e pagina Backtest per l'amministratore: corse con avanzamento, nuovo backtest con profilo costi e moltiplicatore dello slittamento, report con equity, compra e tieni, operazioni sul grafico ed eventi", en: "Report and Backtest page for the admin: runs with progress, new backtest with cost profile and slippage multiplier, report with equity, buy and hold, trades on the chart and events" },
    { date: "2026-12-04", pr: 49, phase: 4, it: "Backtest del motore: giro minuto per minuto sulle candele salvate come lavoro lungo, riscaldamento, buchi contati, salvataggio solo delle corse finite bene", en: "Engine backtest: minute-by-minute cycle on the stored candles as a long job, warm-up, gaps counted, only runs that end well are saved" },
    { date: "2026-12-04", pr: 50, phase: 4, it: "Cartella del motore ordinata per livello (contract, market_data, risk, execution) con le modalità tutte in modes/ e un README da cui partire", en: "Engine folder ordered by layer (contract, market_data, risk, execution) with all the modes in modes/ and a README to start from" },
    { date: "2026-12-04", pr: 48, phase: 4, it: "Rischio e dimensionamento: 1% di rischio per trade, leva fissa per strategia sotto il tetto di 3x, freni giornalieri al 3% e al 5%, massimo 5 posizioni aperte", en: "Risk and sizing: 1% risk per trade, fixed leverage per strategy under the 3x cap, daily brakes at 3% and 5%, at most 5 open positions" },
    { date: "2026-12-04", pr: 47, phase: 4, it: "Esecuzione simulata del motore: ordini a mercato e limite, stop onesti sui salti di prezzo, margine isolato, liquidazione e funding, tutto in memoria", en: "Simulated engine execution: market and limit orders, honest stops on price gaps, isolated margin, liquidation and funding, all in memory" },
    { date: "2026-12-04", pr: 46, phase: 4, it: "Giro del motore: la strategia dichiara le candele e dà entrate con lo stop come prezzo, uscite e spostamenti dello stop; uscite prima delle entrate, una posizione per mercato", en: "Engine cycle: the strategy declares its candles and returns entries with the stop as a price, exits and stop moves; exits before entries, one position per market" },
    { date: "2026-12-04", pr: 45, phase: 4, it: "Progetto del motore in 10 scelte e tabelle delle corse: corse, strategie e mercati, profili costi, ordini, posizioni, eventi, saldo nel tempo", en: "Engine design in 10 choices and run tables: runs, strategies and markets, cost profiles, orders, positions, events, equity over time" },
    { date: "2026-12-03", pr: 43, phase: 2, it: "Menu a sinistra con tutte le pagine finali e modulo di caricamento con selezione multipla, vuota all'apertura", en: "Left menu with all the final pages and import form with multi-select, empty at the start" },
    { date: "2026-12-03", pr: 42, phase: 3, it: "Il nome del mercato apre sempre il grafico, anche quando è controllato o bloccato", en: "The market name always opens the chart, also once checked or locked" },
    { date: "2026-12-03", pr: 41, phase: 3, it: "Pagina Grafico con le anomalie da decidere e caricamento sicuro: coda corta, stima con conferma, storico bloccato per mercato, pulsante Aggiorna", en: "Chart page with the anomalies to decide and safe import: short queue, estimate with confirmation, history locked per market, Update button" },
    { date: "2026-12-01", pr: 37, phase: 0, it: "README che presenta il progetto; documentazione per lo sviluppo in docs/ (avvio locale, regole di codice, architettura, server)", en: "README that presents the project; development docs in docs/ (local startup, code rules, architecture, server)" },
    { date: "2026-12-01", pr: 35, phase: 3, it: "Pagina admin per caricare i dati di mercato, con code salvate comuni e un processo separato per i lavori lunghi", en: "Admin page to load market data, with shared stored queues and a separate process for long jobs" },
    { date: "2026-12-01", pr: 33, phase: 0, it: "Backend pulito: in ogni modulo repository (tutte le query) e service (solo logica) separati", en: "Clean backend: every module splits repositories (all queries) and services (logic only)" },
    { date: "2026-11-30", pr: 32, phase: 0, it: "Review: tipi espliciti ai bordi (schemi utenti, anomalie, risposte di Binance e Kraken)", en: "Review: explicit types at the edges (user schemas, anomalies, Binance and Kraken responses)" },
    { date: "2026-11-30", pr: 31, phase: 3, it: "Review: il motore vede solo candele chiuse, niente sguardi sul futuro nel backtest", en: "Review: the engine sees only closed candles, no look-ahead in backtests" },
    { date: "2026-11-30", pr: 30, phase: 0, it: "Review: leggibilità del backend e cookie sicuro per predefinito", en: "Review: backend readability and secure cookie by default" },
    { date: "2026-11-30", pr: 29, phase: 3, it: "Review: import che allunga lo storico, controllo dei buchi, limiti del login", en: "Review: import extending the history, gap checks, login limits" },
    { date: "2026-11-30", pr: 28, phase: 0, it: "Nessun nome personale nel repo", en: "No personal names in the repo" },
    { date: "2026-11-30", pr: 27, phase: 0, it: "Roadmap nuova: leggibile da telefono, linea retta e diario", en: "New roadmap: phone-friendly, straight line and log" },
    { date: "2026-11-30", pr: 26, phase: 5, it: "Login dalla UI: pagina di accesso e area protetta", en: "Login from the UI: sign-in page and protected area" },
    { date: "2026-11-30", pr: 25, phase: 5, it: "API di login: comando create-user, accesso, uscita e \"chi sono\" con cookie protetto", en: "Login API: create-user command, login, logout and \"who am I\" with a protected cookie" },
    { date: "2026-11-29", pr: 24, phase: 2, it: "Architettura frontend: librerie scelte", en: "Frontend architecture: libraries chosen" },
    { date: "2026-11-29", pr: 23, phase: 3, it: "Istruzioni per il primo scaricamento dei dati", en: "Instructions for the first data download" },
    { date: "2026-11-29", pr: 22, phase: 3, it: "Roadmap: avanzamento della fase dati di mercato", en: "Roadmap: progress of the market data phase" },
    { date: "2026-11-29", pr: 21, phase: 3, it: "Dati di mercato, passo 8: lettura, riepilogo e comandi da terminale", en: "Market data, step 8: reading, summary and terminal commands" },
    { date: "2026-11-29", pr: 20, phase: 3, it: "Dati di mercato, passo 7: controllo qualità", en: "Market data, step 7: quality checks" },
    { date: "2026-11-29", pr: 19, phase: 3, it: "Dati di mercato, passo 6: timeframe da 3 minuti a 1 giorno dal database", en: "Market data, step 6: 3-minute to 1-day timeframes from the database" },
    { date: "2026-11-29", pr: 18, phase: 3, it: "Dati di mercato, passo 5: importazione mese per mese", en: "Market data, step 5: month-by-month import" },
    { date: "2026-11-29", pr: 17, phase: 3, it: "Dati di mercato, passo 4: client Binance via ccxt", en: "Market data, step 4: Binance client via ccxt" },
    { date: "2026-11-29", pr: 16, phase: 3, it: "Dati di mercato, passo 3: client dell'archivio Binance", en: "Market data, step 3: Binance archive client" },
    { date: "2026-11-29", pr: 15, phase: 3, it: "Dati di mercato, passo 2: tipi e interfaccia delle fonti", en: "Market data, step 2: types and source interface" },
    { date: "2026-11-29", pr: 14, phase: 3, it: "Dati di mercato, passo 1: tabelle", en: "Market data, step 1: tables" },
    { date: "2026-11-29", pr: 13, phase: null, it: "WBS e percorso critico", en: "WBS and critical path" },
    { date: "2026-11-29", pr: 12, phase: 2, it: "Demo admin completa e bozze registrate nella roadmap", en: "Complete admin demo and mockups recorded on the roadmap" },
    { date: "2026-11-29", pr: 11, phase: 2, it: "Nota sul frontend su GitHub Pages con dati finti", en: "Note on the frontend on GitHub Pages with fake data" },
    { date: "2026-11-28", pr: 10, phase: null, it: "Project charter e demo cliccabile", en: "Project charter and clickable demo" },
    { date: "2026-11-27", pr: 9, phase: 1, it: "Nomi leggibili per i container Docker", en: "Readable names for the Docker containers" },
    { date: "2026-11-27", pr: 8, phase: 1, it: "Backend funzionante anche su Windows", en: "Backend working on Windows too" },
    { date: "2026-11-26", pr: 7, phase: 1, it: "Codice in inglese, Alembic spiegato, osservabilità più chiara", en: "Code in English, Alembic explained, clearer observability" },
    { date: "2026-11-26", pr: 6, phase: 1, it: "Punto aperto: verifica del refactoring", en: "Open item: refactoring review" },
    { date: "2026-11-26", pr: 5, phase: 1, it: "Scheletro del backend secondo l'architettura decisa", en: "Backend skeleton following the agreed architecture" },
    { date: "2026-11-26", pr: 4, phase: 1, it: "Architettura del backend e nuove fasi nella roadmap", en: "Backend architecture and new roadmap phases" },
    { date: "2026-11-26", pr: 3, phase: 0, it: "Roadmap a serpentina, italiano e inglese, server in pausa", en: "Snake roadmap, Italian and English, server on hold" },
    { date: "2026-11-26", pr: 2, phase: 0, it: "Roadmap di sviluppo su GitHub Pages", en: "Development roadmap on GitHub Pages" },
    { date: "2026-11-26", pr: 1, phase: 0, it: "Scheletro dell'app: backend Python, frontend React, deploy", en: "App skeleton: Python backend, React frontend, deploy" }
  ],

  deferred: [
    { it: "Regole di entrata e uscita delle strategie: si definiscono nella fase 10.", en: "Strategy entry and exit rules: defined in phase 10." },
    { it: "Come si calcola la percentuale sulle vincite: nella fase 14, dopo la verifica legale.", en: "How the cut on winnings is calculated: in phase 14, after the legal check." },
    { it: "Su quali token opera ogni strategia: dopo i test della fase 10.", en: "Which tokens each strategy trades: after the tests in phase 10." },
    { it: "Dati di mercato da Kraken e dai DEX Solana: si aggiungono come nuove fonti quando serviranno.", en: "Market data from Kraken and Solana DEXs: added as new sources when needed." },
    { it: "Riempire la tabella delle market cap orarie: più avanti, forse con un mese di CoinGecko a pagamento.", en: "Filling the hourly market cap table: later, maybe with one paid month of CoinGecko." }
  ],

  lab: [
    { href: "charter/", t: { it: "Project charter", en: "Project charter" }, d: { it: "Scopo, obiettivi, requisiti, milestone, rischi e stakeholder", en: "Purpose, objectives, requirements, milestones, risks and stakeholders" } },
    { href: "wbs/", t: { it: "WBS", en: "WBS" }, d: { it: "Il lavoro scomposto in 9 deliverable e 42 pacchetti", en: "The work broken into 9 deliverables and 42 packages" } },
    { href: "cpm/", t: { it: "Percorso critico (CPM)", en: "Critical path (CPM)" }, d: { it: "Dipendenze, Gantt e catena critica", en: "Dependencies, Gantt and critical chain" } }
  ],

  outside: [
    { it: "Strategie basate su intelligenza artificiale o notizie.", en: "Strategies based on artificial intelligence or news." },
    { it: "App per smartphone: basta la dashboard da browser.", en: "Smartphone app: the browser dashboard is enough." },
    { it: "Exchange e wallet oltre a Kraken e Solana.", en: "Exchanges and wallets other than Kraken and Solana." },
    { it: "Mercati diversi dalle criptovalute.", en: "Markets other than cryptocurrencies." }
  ]
};
