// WBS (Work Breakdown Structure) di Trader Slave, in italiano e in inglese.
// Ricavata dal project charter (site/charter/charter.js): ogni ramo è un deliverable,
// ogni foglia è un pacchetto di lavoro. Regola del 100%: tutto il lavoro del progetto sta qui dentro,
// e niente che sia fuori dal charter.
// Budget: stessi 38.000 € del charter (34.500 € nei rami + 3.500 € di riserva). Importi e milestone sono di fantasia.
// Stato: "done" fatto, "doing" in corso, "paused" in pausa, "deferred" rimandato, assente = da fare.

window.WBS = {
  updated: { it: "Versione 0.9 · 29 novembre 2026", en: "Version 0.9 · 29 November 2026" },

  ui: {
    lab: {
      it: "Questa pagina è una prova delle tecniche di project management (PMBOK 7) applicate a Trader Slave, per vedere come funzionano su un progetto vero. Nomi, budget, date e durate sono inventati e non sono impegni. Il piano che seguiamo davvero è la <a href=\"../\">roadmap</a>.",
      en: "This page is a trial of project management techniques (PMBOK 7) applied to Trader Slave, to see how they work on a real project. Names, budget, dates and durations are made up and are not commitments. The plan we actually follow is the <a href=\"../\">roadmap</a>."
    },
    labTag: { it: "Esperimento", en: "Experiment" },
    title: { it: "Trader Slave · WBS", en: "Trader Slave · WBS" },
    kicker: { it: "Esperimento · Work Breakdown Structure", en: "Experiment · Work Breakdown Structure" },
    name: { it: "Trader Slave", en: "Trader Slave" },
    lead: {
      it: "Tutto il lavoro del progetto, scomposto in deliverable e pacchetti di lavoro. Ogni ramo ha un risultato verificabile, una milestone del charter e la sua quota di budget. Clicca su un pacchetto per vedere cosa contiene e quando è finito.",
      en: "All the project work, broken down into deliverables and work packages. Each branch has a verifiable outcome, a charter milestone and its share of the budget. Click a package to see what it contains and when it is done."
    },
    charter: { it: "Project charter", en: "Project charter" },
    roadmap: { it: "Roadmap", en: "Roadmap" },
    cpm: { it: "Percorso critico", en: "Critical path" },
    fict: { it: "Dati di fantasia", en: "Made-up data" },
    fictLegend: { it: "budget e date di fantasia, come nel charter", en: "made-up budget and dates, as in the charter" },
    tree: { it: "La struttura", en: "The structure" },
    budget: { it: "Budget per ramo", en: "Budget by branch" },
    reserve: { it: "Riserva per imprevisti (fuori dai rami, gestita dal PM)", en: "Contingency reserve (outside the branches, managed by the PM)" },
    total: { it: "Totale charter", en: "Charter total" },
    outcome: { it: "Risultato", en: "Outcome" },
    milestone: { it: "Milestone", en: "Milestone" },
    done: { it: "Finito quando", en: "Done when" },
    packages: { it: "pacchetti", en: "packages" },
    rules: { it: "Come è costruita", en: "How it is built" },
    rulesList: [
      { it: "<strong>Orientata ai deliverable:</strong> i rami sono cose da consegnare, non fasi o reparti.", en: "<strong>Deliverable-oriented:</strong> branches are things to deliver, not phases or departments." },
      { it: "<strong>Regola del 100%:</strong> la somma dei pacchetti è tutto l'ambito del charter, e niente di quello che il charter lascia fuori.", en: "<strong>100% rule:</strong> the packages add up to the whole charter scope, and nothing the charter leaves out." },
      { it: "<strong>Pacchetti di lavoro:</strong> abbastanza piccoli da stimare e assegnare, ognuno con una condizione di fine verificabile.", en: "<strong>Work packages:</strong> small enough to estimate and assign, each with a verifiable done condition." },
      { it: "<strong>Codici stabili:</strong> il codice (per esempio 4.3) non cambia, così si può usare in attività, costi e rischi.", en: "<strong>Stable codes:</strong> the code (for example 4.3) does not change, so it can be used in tasks, costs and risks." }
    ],
    status: {
      done: { it: "Fatto", en: "Done" },
      doing: { it: "In corso", en: "In progress" },
      paused: { it: "In pausa", en: "On hold" },
      deferred: { it: "Rimandato", en: "Deferred" },
      todo: { it: "Da fare", en: "To do" }
    },
    footer: {
      it: "Ricavata dal <a href=\"../charter/\">project charter</a>; l'ordine nel tempo è nella <a href=\"../\">roadmap</a>. Per modificare questa pagina: <code>site/wbs/wbs.js</code>.",
      en: "Derived from the <a href=\"../charter/\">project charter</a>; the order in time is in the <a href=\"../\">roadmap</a>. To edit this page: <code>site/wbs/wbs.js</code>."
    }
  },

  reserve: 3500,

  branches: [
    {
      code: "1", budget: 2000, status: "doing",
      t: { it: "Gestione del progetto", en: "Project management" },
      o: { it: "Il progetto è avviato, pianificato, controllato e chiuso con l'accettazione dello sponsor.", en: "The project is started, planned, controlled and closed with the sponsor's acceptance." },
      m: { it: "Charter approvato · 4 dic 2026", en: "Charter approved · 4 Dec 2026" },
      p: [
        { code: "1.1", s: "doing", t: { it: "Avvio", en: "Initiation" }, d: { it: "Project charter, registro degli stakeholder, firma di sponsor e product owner.", en: "Project charter, stakeholder register, sign-off by sponsor and product owner." }, x: { it: "Charter firmato.", en: "Charter signed." } },
        { code: "1.2", s: "doing", t: { it: "Pianificazione", en: "Planning" }, d: { it: "Questa WBS, cronoprogramma, registro dei rischi, piano di comunicazione.", en: "This WBS, schedule, risk register, communication plan." }, x: { it: "Piano approvato dallo sponsor.", en: "Plan approved by the sponsor." } },
        { code: "1.3", t: { it: "Monitoraggio e controllo", en: "Monitoring and control" }, d: { it: "Revisione a ogni milestone, aggiornamento di rischi e budget, gestione delle richieste di modifica e della riserva.", en: "Review at every milestone, risk and budget updates, change requests and reserve management." }, x: { it: "Ogni milestone ha il suo verbale di revisione.", en: "Every milestone has its review record." } },
        { code: "1.4", t: { it: "Chiusura", en: "Closing" }, d: { it: "Accettazione finale, lezioni apprese, passaggio alla gestione ordinaria.", en: "Final acceptance, lessons learned, handover to normal operations." }, x: { it: "Lo sponsor firma l'accettazione finale.", en: "The sponsor signs the final acceptance." } }
      ]
    },
    {
      code: "2", budget: 2000, status: "doing",
      t: { it: "Fondamenta tecniche", en: "Technical foundations" },
      o: { it: "Lo scheletro dell'app parte in locale con Docker e i controlli automatici sono verdi.", en: "The app skeleton starts locally with Docker and the automatic checks are green." },
      m: { it: "Architettura backend approvata · 18 dic 2026", en: "Backend architecture approved · 18 Dec 2026" },
      p: [
        { code: "2.1", s: "done", t: { it: "Specifica funzionale", en: "Functional spec" }, d: { it: "Requisiti, ruoli, strategie A e B, blocchi di timeframe, regole di rischio.", en: "Requirements, roles, strategies A and B, timeframe blocks, risk rules." }, x: { it: "Nessuna domanda aperta sulla parte funzionale.", en: "No open questions on the functional side." } },
        { code: "2.2", s: "doing", t: { it: "Architettura backend", en: "Backend architecture" }, d: { it: "Documento di architettura, moduli per area, core condiviso, collegamenti esterni in clients/.", en: "Architecture document, modules by area, shared core, external connections in clients/." }, x: { it: "Documento approvato e scheletro rivisto insieme.", en: "Document approved and skeleton reviewed together." } },
        { code: "2.3", s: "done", t: { it: "Database e migrazioni", en: "Database and migrations" }, d: { it: "PostgreSQL con TimescaleDB, migrazioni versionate, prime tabelle.", en: "PostgreSQL with TimescaleDB, versioned migrations, first tables." }, x: { it: "Le migrazioni partono da zero senza errori.", en: "Migrations run from scratch without errors." } },
        { code: "2.4", s: "done", t: { it: "Controlli automatici", en: "Automatic checks" }, d: { it: "Stile, tipi e test su un database vero a ogni modifica.", en: "Lint, types and tests on a real database on every change." }, x: { it: "CI verde sul ramo principale.", en: "Green CI on the main branch." } },
        { code: "2.5", s: "paused", t: { it: "Architettura frontend", en: "Frontend architecture" }, d: { it: "Routing, chiamate all'API, stato, componenti. In pausa per scelta; si potrà partire su GitHub Pages con dati finti.", en: "Routing, API calls, state, components. On hold by choice; it can start on GitHub Pages with fake data." }, x: { it: "Documento approvato e scheletro con le pagine principali.", en: "Document approved and skeleton with the main pages." } }
      ]
    },
    {
      code: "3", budget: 3700,
      t: { it: "Dati di mercato", en: "Market data" },
      o: { it: "Almeno 12 mesi di candele a 1 minuto per i mercati di partenza, senza buchi, aggiornate da sole.", en: "At least 12 months of 1-minute candles for the starting markets, with no gaps, self-updating." },
      m: { it: "Dati di mercato pronti · 29 gen 2027", en: "Market data ready · 29 Jan 2027" },
      p: [
        { code: "3.1", t: { it: "Storico Kraken", en: "Kraken history" }, d: { it: "Candele storiche dei futures perpetui per la strategia B.", en: "Historical perpetual futures candles for strategy B." }, x: { it: "12 mesi a 1 minuto per BTC, ETH, SOL.", en: "12 months at 1 minute for BTC, ETH, SOL." } },
        { code: "3.2", t: { it: "Storico DEX Solana", en: "Solana DEX history" }, d: { it: "Prezzi storici dei token sui DEX Solana per la strategia A; scelta della fonte.", en: "Historical token prices on Solana DEXs for strategy A; source chosen." }, x: { it: "12 mesi a 1 minuto per SOL/USDC.", en: "12 months at 1 minute for SOL/USDC." } },
        { code: "3.3", t: { it: "Archivio delle candele", en: "Candle store" }, d: { it: "Salvataggio a 1 minuto e aggregazioni a 5m, 15m, 30m, 1h, 4h, 1g.", en: "Storage at 1 minute and aggregates at 5m, 15m, 30m, 1h, 4h, 1d." }, x: { it: "Le aggregazioni coincidono con quelle dell'exchange.", en: "Aggregates match the exchange's." } },
        { code: "3.4", t: { it: "Aggiornamento continuo", en: "Continuous updates" }, d: { it: "Il worker aggiunge le nuove candele appena si chiudono.", en: "The worker adds new candles as soon as they close." }, x: { it: "Ritardo sotto i 5 secondi per una settimana.", en: "Delay under 5 seconds for a week." } },
        { code: "3.5", t: { it: "Controllo qualità", en: "Quality checks" }, d: { it: "Buchi, duplicati e candele sospette segnalati in automatico.", en: "Gaps, duplicates and suspicious candles flagged automatically." }, x: { it: "Rapporto di qualità pulito sui 12 mesi.", en: "Clean quality report over 12 months." } }
      ]
    },
    {
      code: "4", budget: 6000,
      t: { it: "Motore di trading", en: "Trading engine" },
      o: { it: "Il motore a sei livelli fa backtest affidabili e gira in simulazione 24 ore su 24 con freni non scavalcabili.", en: "The six-layer engine runs reliable backtests and a 24/7 simulation with brakes that cannot be overridden." },
      m: { it: "Backtest affidabile · 12 mar 2027 · Simulazione 24/7 · 4 giu 2027", en: "Reliable backtest · 12 Mar 2027 · 24/7 simulation · 4 Jun 2027" },
      p: [
        { code: "4.1", t: { it: "Livelli comuni", en: "Shared layers" }, d: { it: "Rischio, dimensionamento e portafoglio, uguali per tutte le strategie.", en: "Risk, sizing and portfolio, the same for every strategy." }, x: { it: "Test che coprono ogni livello.", en: "Tests covering every layer." } },
        { code: "4.2", t: { it: "Modello dei costi", en: "Cost model" }, d: { it: "Commissioni, finanziamento dei perpetui, slittamento; leva e prezzo di liquidazione.", en: "Fees, perpetual funding, slippage; leverage and liquidation price." }, x: { it: "Costi simulati confrontati con quelli reali di Kraken.", en: "Simulated costs checked against Kraken's real ones." } },
        { code: "4.3", t: { it: "Backtest e report", en: "Backtest and report" }, d: { it: "Esecuzione sui dati storici, metriche per operazione, report con calo massimo e grafico del capitale.", en: "Run on historical data, per-trade metrics, report with max drawdown and equity chart." }, x: { it: "12 mesi a 1 minuto in meno di 5 minuti.", en: "12 months at 1 minute in under 5 minutes." } },
        { code: "4.4", t: { it: "Simulazione 24 ore su 24", en: "24/7 simulation" }, d: { it: "Esecuzione sui prezzi reali alla chiusura di ogni candela, senza ordini veri.", en: "Runs on real prices at every candle close, without real orders." }, x: { it: "Una settimana senza interruzioni, coerente con il backtest.", en: "One week without interruptions, consistent with the backtest." } },
        { code: "4.5", t: { it: "Freni ed emergenza", en: "Brakes and emergency" }, d: { it: "Stop loss obbligatorio, perdita giornaliera, posizioni massime, pulsante di emergenza, regola per la pausa del motore (da definire).", en: "Mandatory stop loss, daily loss, max positions, emergency button, rule for engine pause (to be defined)." }, x: { it: "Zero violazioni nei test di stress.", en: "Zero breaches in stress tests." } },
        { code: "4.6", t: { it: "Registro delle decisioni", en: "Decision log" }, d: { it: "Ogni ordine e ogni decisione salvati con il motivo.", en: "Every order and decision stored with its reason." }, x: { it: "Ogni operazione ricostruibile dal registro.", en: "Every trade can be rebuilt from the log." } }
      ]
    },
    {
      code: "5", budget: 3000,
      t: { it: "Strategie", en: "Strategies" },
      o: { it: "Le strategie A e B hanno regole definite e validate con i dati.", en: "Strategies A and B have defined rules validated with data." },
      m: { it: "Strategie A e B validate · 3 set 2027", en: "Strategies A and B validated · 3 Sep 2027" },
      p: [
        { code: "5.1", t: { it: "Strategia a pattern", en: "Pattern strategy" }, d: { it: "Portata dal vecchio progetto e ritestata con costi e leva 2x-3x.", en: "Ported from the old project and retested with costs and 2x-3x leverage." }, x: { it: "Report di backtest completo, anche se negativo.", en: "Full backtest report, even if negative." } },
        { code: "5.2", t: { it: "Regole della strategia B", en: "Strategy B rules" }, d: { it: "Entrata, uscita, stop loss e take profit sui perpetui Kraken, long e short.", en: "Entry, exit, stop loss and take profit on Kraken perpetuals, long and short." }, x: { it: "Regole scritte e approvate da Vito.", en: "Rules written and approved by Vito." } },
        { code: "5.3", t: { it: "Regole della strategia A", en: "Strategy A rules" }, d: { it: "Entrata, uscita, stop loss e take profit spot su DEX Solana.", en: "Entry, exit, stop loss and take profit, spot on a Solana DEX." }, x: { it: "Regole scritte e approvate da Vito.", en: "Rules written and approved by Vito." } },
        { code: "5.4", t: { it: "Validazione", en: "Validation" }, d: { it: "Backtest su 12 mesi al netto dei costi, poi 4 settimane di simulazione; scelta dei token.", en: "12-month backtest net of costs, then 4 weeks of simulation; token choice." }, x: { it: "Backtest positivo con calo massimo ≤ 15 % e simulazione coerente.", en: "Positive backtest with max drawdown ≤ 15% and consistent simulation." } }
      ]
    },
    {
      code: "6", budget: 5000,
      t: { it: "Piattaforma utenti e interfaccia", en: "User platform and interface" },
      o: { it: "Più utenti, separati tra loro, usano e controllano l'app dal browser e ricevono gli avvisi su Telegram.", en: "Several users, separated from each other, use and control the app from the browser and get Telegram alerts." },
      m: { it: "Utenti e dashboard · 30 apr 2027 · Telegram · 18 giu 2027", en: "Users and dashboard · 30 Apr 2027 · Telegram · 18 Jun 2027" },
      p: [
        { code: "6.1", t: { it: "Accesso e ruoli", en: "Login and roles" }, d: { it: "Credenziali, amministratore, utente, osservatore; separazione totale dei dati.", en: "Credentials, administrator, user, observer; full data separation." }, x: { it: "Due utenti di prova non vedono i dati l'uno dell'altro.", en: "Two test users cannot see each other's data." } },
        { code: "6.2", t: { it: "Portafogli e limiti", en: "Portfolios and limits" }, d: { it: "Portafogli con capitale, strategie e quote; limiti di rischio per portafoglio; inviti agli osservatori.", en: "Portfolios with capital, strategies and shares; per-portfolio risk limits; observer invitations." }, x: { it: "Un portafoglio in difficoltà non blocca gli altri.", en: "A struggling portfolio does not block the others." } },
        { code: "6.3", t: { it: "API", en: "API" }, d: { it: "Contratto dell'API per la dashboard, con i tipi generati per il frontend.", en: "API contract for the dashboard, with generated types for the frontend." }, x: { it: "Contratto pubblicato e coperto da test.", en: "Contract published and covered by tests." } },
        { code: "6.4", t: { it: "Dashboard utente", en: "User dashboard" }, d: { it: "Mercato, backtest, portafogli, operazioni e registro dal browser.", en: "Market, backtests, portfolios, trades and log from the browser." }, x: { it: "Un utente fa tutto il percorso senza aiuto.", en: "A user completes the whole journey without help." } },
        { code: "6.5", t: { it: "Pagine di amministrazione", en: "Admin pages" }, d: { it: "Panoramica, utenti, strategie, portafogli, motore: dalle bozze della demo.", en: "Overview, users, strategies, portfolios, engine: from the demo drafts." }, x: { it: "Tutte le azioni della demo funzionano davvero.", en: "Every demo action really works." } },
        { code: "6.6", t: { it: "Notifiche Telegram", en: "Telegram notifications" }, d: { it: "Bot collegato a ogni utente, avvisi immediati e riepilogo giornaliero.", en: "Bot linked to each user, instant alerts and daily summary." }, x: { it: "95 % degli avvisi entro 10 secondi.", en: "95% of alerts within 10 seconds." } }
      ]
    },
    {
      code: "7", budget: 6800,
      t: { it: "Infrastruttura e sicurezza", en: "Infrastructure and security" },
      o: { it: "L'app gira su un server in Europa, con backup, e non restano punti di sicurezza aperti prima dei soldi veri.", en: "The app runs on a server in Europe, with backups, and no security items remain open before real money." },
      m: { it: "Via libera ai soldi veri · 1 ott 2027", en: "Go for real money · 1 Oct 2027" },
      p: [
        { code: "7.1", s: "paused", t: { it: "Server e deploy", en: "Server and deploy" }, d: { it: "VPS in Europa, dominio e HTTPS, deploy automatico a ogni merge (già pronto).", en: "EU VPS, domain and HTTPS, automatic deploy on every merge (already in place)." }, x: { it: "Un merge aggiorna il server da solo.", en: "A merge updates the server by itself." } },
        { code: "7.2", t: { it: "Backup e monitoraggio", en: "Backups and monitoring" }, d: { it: "Backup giornalieri cifrati, prova di ripristino, controllo di connessioni e dati.", en: "Daily encrypted backups, restore test, connection and data monitoring." }, x: { it: "Ripristino completo provato con successo.", en: "Full restore tested successfully." } },
        { code: "7.3", t: { it: "Rafforzamento della sicurezza", en: "Security hardening" }, d: { it: "Chiavi in una cassaforte dedicata, rotazione, 2FA, limiti di accesso, registro di chi fa cosa, controllo delle dipendenze.", en: "Keys in a dedicated vault, rotation, 2FA, login limits, audit log, dependency checks." }, x: { it: "Nessun punto di sicurezza aperto.", en: "No open security items." } },
        { code: "7.4", t: { it: "Verifica esterna", en: "External review" }, d: { it: "Revisione di sicurezza da parte di terzi prima dei soldi veri.", en: "Third-party security review before real money." }, x: { it: "Tutti i problemi gravi risolti.", en: "All serious findings fixed." } }
      ]
    },
    {
      code: "8", budget: 1500,
      t: { it: "Operatività con soldi veri", en: "Real-money operations" },
      o: { it: "Le due strategie operano con soldi veri per un mese ciascuna, con i conti sempre allineati.", en: "Both strategies trade real money for a month each, with the books always in line." },
      m: { it: "B su Kraken · 12 nov 2027 · A su Solana · 21 gen 2028", en: "B on Kraken · 12 Nov 2027 · A on Solana · 21 Jan 2028" },
      p: [
        { code: "8.1", t: { it: "Esecuzione reale su Kraken", en: "Real execution on Kraken" }, d: { it: "Verifica dei requisiti per i clienti italiani, chiavi senza prelievo legate all'IP, ordini e stop sul conto, riconciliazione.", en: "Check requirements for Italian clients, IP-bound keys with no withdrawal, orders and stops on the account, reconciliation." }, x: { it: "Un mese senza differenze inspiegate.", en: "One month with no unexplained differences." } },
        { code: "8.2", t: { it: "Esecuzione reale su Solana", en: "Real execution on Solana" }, d: { it: "Wallet dedicato, custodia della chiave, scambi con limite di slittamento, riconciliazione.", en: "Dedicated wallet, key custody, swaps with a slippage limit, reconciliation." }, x: { it: "Un mese con il saldo del wallet sempre allineato.", en: "One month with the wallet balance always in line." } },
        { code: "8.3", t: { it: "Avvio controllato", en: "Controlled start" }, d: { it: "Capitale piccolo, passaggio manuale con conferma, confronto settimanale con la simulazione.", en: "Small capital, manual switch with confirmation, weekly comparison with the simulation." }, x: { it: "Report settimanali approvati dallo sponsor.", en: "Weekly reports approved by the sponsor." } }
      ]
    },
    {
      code: "9", budget: 4500,
      t: { it: "Apertura commerciale", en: "Commercial launch" },
      o: { it: "Un utente esterno si registra, collega i suoi conti e paga l'abbonamento senza aiuto.", en: "An external user signs up, connects their accounts and pays the subscription without help." },
      m: { it: "Primo cliente pagante · 31 mar 2028", en: "First paying customer · 31 Mar 2028" },
      p: [
        { code: "9.1", t: { it: "Verifica legale e fiscale", en: "Legal and tax check" }, d: { it: "Se la percentuale sulle vincite rende l'app un'attività regolamentata.", en: "Whether the share of winnings makes the app a regulated activity." }, x: { it: "Parere scritto del consulente.", en: "Written opinion from the advisor." } },
        { code: "9.2", t: { it: "Termini e privacy", en: "Terms and privacy" }, d: { it: "Termini di servizio e informativa privacy.", en: "Terms of service and privacy policy." }, x: { it: "Documenti approvati dal consulente.", en: "Documents approved by the advisor." } },
        { code: "9.3", t: { it: "Registrazione guidata", en: "Guided sign-up" }, d: { it: "Registrazione e collegamento guidato dei conti, strumenti di assistenza per l'amministratore.", en: "Sign-up and guided account connection, support tools for the administrator." }, x: { it: "Un utente esterno finisce la registrazione da solo.", en: "An external user completes sign-up alone." } },
        { code: "9.4", t: { it: "Abbonamenti", en: "Subscriptions" }, d: { it: "Abbonamento mensile con pagamento online.", en: "Monthly subscription with online payment." }, x: { it: "Primo pagamento ricevuto.", en: "First payment received." } },
        { code: "9.5", s: "deferred", t: { it: "Percentuale sulle vincite", en: "Share of winnings" }, d: { it: "Calcolo della percentuale sulle operazioni vincenti, quando l'app è completamente automatica.", en: "Calculation of the share on winning trades, once the app is fully automatic." }, x: { it: "Regola di calcolo approvata dopo la verifica legale.", en: "Calculation rule approved after the legal check." } }
      ]
    }
  ]
};
