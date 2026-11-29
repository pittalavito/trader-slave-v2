// Contenuto del project charter, in italiano e in inglese.
// Per aggiornare la pagina modifica solo questo file.
//
// Struttura: la classica del project charter (scopo, obiettivi misurabili, criteri di successo,
// requisiti di alto livello, milestone, budget, rischi, stakeholder, vincoli e assunzioni),
// adattata al progetto come chiede il PMBOK 7 (tailoring).
// "fict: true" segna le sezioni con dati di fantasia (nomi, date, budget, target), da sostituire.
// Il testo può contenere HTML semplice.

window.CHARTER = {
  updated: { it: "Versione 0.9 · 28 novembre 2026", en: "Version 0.9 · 28 November 2026" },

  ui: {
    lab: {
      it: "Questa pagina è una prova delle tecniche di project management (PMBOK 7) applicate a Trader Slave, per vedere come funzionano su un progetto vero. Nomi, budget, date e durate sono inventati e non sono impegni. Il piano che seguiamo davvero è la <a href=\"../\">roadmap</a>.",
      en: "This page is a trial of project management techniques (PMBOK 7) applied to Trader Slave, to see how they work on a real project. Names, budget, dates and durations are made up and are not commitments. The plan we actually follow is the <a href=\"../\">roadmap</a>."
    },
    labTag: { it: "Esperimento", en: "Experiment" },
    title: { it: "Trader Slave · Project charter", en: "Trader Slave · Project charter" },
    kicker: { it: "Esperimento · Project charter", en: "Experiment · Project charter" },
    name: { it: "Trader Slave", en: "Trader Slave" },
    tagline: {
      it: "L'app che esegue al posto tuo le regole di trading che decidi tu, sulle criptovalute, senza mai custodire i tuoi soldi.",
      en: "The app that runs the trading rules you decide on your behalf, on crypto, without ever holding your money."
    },
    roadmap: { it: "Roadmap", en: "Roadmap" },
    demo: { it: "Apri la demo", en: "Open the demo" },
    fict: { it: "Dati di fantasia", en: "Made-up data" },
    fictLegend: {
      it: "nomi, date, budget e target inventati per l'esperimento",
      en: "names, dates, budget and targets made up for the experiment"
    },
    open: { it: "Da definire", en: "To be defined" },
    contents: { it: "Indice", en: "Contents" },
    total: { it: "Totale", en: "Total" },
    footer: {
      it: "Redatto con la struttura classica del project charter, adattata al progetto secondo i principi del PMBOK® Guide, settima edizione (valore, stakeholder, rischio, tailoring). Il dettaglio funzionale è nella <a href=\"https://claude.ai/artifact/QbHTxeAStTcgdfRhqdpwrE\">specifica funzionale</a>. Per modificare questa pagina: <code>site/charter/charter.js</code>.",
      en: "Written with the classic project charter structure, tailored to the project following the principles of the PMBOK® Guide, seventh edition (value, stakeholders, risk, tailoring). The functional detail is in the <a href=\"https://claude.ai/artifact/QbHTxeAStTcgdfRhqdpwrE\">functional spec</a> (in Italian). To edit this page: <code>site/charter/charter.js</code>."
    }
  },

  // Riquadro in testa: i dati di identità del progetto.
  meta: [
    { k: { it: "Sponsor", en: "Sponsor" }, v: { it: "Elena Marchetti", en: "Elena Marchetti" }, fict: true },
    { k: { it: "Project manager", en: "Project manager" }, v: { it: "Davide Rinaldi", en: "Davide Rinaldi" }, fict: true },
    { k: { it: "Product owner", en: "Product owner" }, v: { it: "Vito, fondatore", en: "Vito, founder" } },
    { k: { it: "Budget approvato", en: "Approved budget" }, v: { it: "38.000 € in 16 mesi", en: "€38,000 over 16 months" }, fict: true },
    { k: { it: "Periodo", en: "Timeline" }, v: { it: "dicembre 2026 – marzo 2028", en: "December 2026 – March 2028" }, fict: true },
    { k: { it: "Stato del documento", en: "Document status" }, v: { it: "In approvazione", en: "Awaiting approval" } }
  ],

  sections: [
    {
      id: "scopo",
      title: { it: "Scopo e giustificazione", en: "Purpose and justification" },
      blocks: [
        { p: {
          it: "Chi fa trading sulle criptovalute deve seguire un mercato che non chiude mai e decidere in fretta, spesso sotto emozione. Trader Slave esegue in automatico regole decise dall'utente: osserva il mercato, apre e chiude le operazioni, applica i limiti di rischio e avvisa su Telegram. La decisione resta all'utente, l'app è lo \"schiavo\" che esegue.",
          en: "Crypto traders have to follow a market that never closes and decide quickly, often under emotion. Trader Slave runs rules the user decides, automatically: it watches the market, opens and closes trades, applies risk limits and sends Telegram alerts. The decision stays with the user; the app is the \"slave\" that executes."
        } },
        { h: { it: "Valore atteso", en: "Expected value" } },
        { list: [
          { it: "<strong>Per l'utente:</strong> niente più ore davanti ai grafici, regole applicate sempre allo stesso modo, ogni decisione registrata con il suo motivo.", en: "<strong>For the user:</strong> no more hours in front of charts, rules applied the same way every time, every decision logged with its reason." },
          { it: "<strong>Per il progetto:</strong> un prodotto che si può aprire a clienti paganti, con abbonamento mensile e, più avanti, una percentuale sulle vincite.", en: "<strong>For the project:</strong> a product that can open to paying customers, with a monthly subscription and, later, a share of winnings." },
          { it: "<strong>Principio guida:</strong> nessuna strategia tocca soldi veri prima di essere stata provata sui dati storici e poi in simulazione.", en: "<strong>Guiding principle:</strong> no strategy touches real money before it has been tested on historical data and then in simulation." }
        ] }
      ]
    },
    {
      id: "ambito",
      title: { it: "Descrizione e confini del progetto", en: "Project description and boundaries" },
      blocks: [
        { p: {
          it: "Un'app web multi utente e multi portafoglio che fa girare strategie di trading automatiche su due conti: un wallet Solana dedicato (strategia A, spot su DEX) e un conto Kraken (strategia B, futures perpetui long e short con leva bassa). Ogni strategia è solo il livello del segnale; dati di mercato, rischio, dimensionamento, esecuzione e portafoglio sono comuni a tutte.",
          en: "A multi-user, multi-portfolio web app that runs automated trading strategies on two accounts: a dedicated Solana wallet (strategy A, spot on a DEX) and a Kraken account (strategy B, long and short perpetual futures with low leverage). Each strategy is only the signal layer; market data, risk, sizing, execution and portfolio are shared by all."
        } },
        { cols: [
          { h: { it: "Dentro il progetto", en: "In scope" }, list: [
            { it: "Dati di mercato con storico a 1 minuto", en: "Market data with 1-minute history" },
            { it: "Backtest con commissioni, finanziamento e slittamento", en: "Backtest with fees, funding and slippage" },
            { it: "Simulazione 24 ore su 24 sui prezzi reali (paper trading)", en: "24/7 simulation on real prices (paper trading)" },
            { it: "Utenti, portafogli, tre ruoli e limiti di rischio", en: "Users, portfolios, three roles and risk limits" },
            { it: "Dashboard web e pagine di amministrazione", en: "Web dashboard and admin pages" },
            { it: "Notifiche Telegram", en: "Telegram notifications" },
            { it: "Soldi veri: prima B su Kraken, poi A su Solana", en: "Real money: first B on Kraken, then A on Solana" },
            { it: "Apertura a utenti esterni con abbonamento", en: "Opening to external users with a subscription" }
          ] },
          { h: { it: "Fuori dal progetto", en: "Out of scope" }, list: [
            { it: "Mercati diversi dalle criptovalute", en: "Markets other than crypto" },
            { it: "Strategie basate su intelligenza artificiale o notizie", en: "Strategies based on AI or news" },
            { it: "App per smartphone (basta il browser)", en: "Smartphone app (the browser is enough)" },
            { it: "Exchange e wallet oltre a Kraken e Solana", en: "Exchanges and wallets other than Kraken and Solana" },
            { it: "Opzioni e altri derivati, salvo i perpetui Kraken", en: "Options and other derivatives, except Kraken perpetuals" },
            { it: "Custodia dei fondi degli utenti", en: "Holding users' funds" }
          ] }
        ] }
      ]
    },
    {
      id: "obiettivi",
      fict: true,
      title: { it: "Obiettivi misurabili", en: "Measurable objectives" },
      blocks: [
        { p: { it: "Ogni obiettivo ha una misura, un valore da raggiungere e una data, così si può dire senza discussioni se è stato raggiunto.", en: "Each objective has a measure, a target value and a date, so it is clear whether it was met." } },
        { table: {
          head: [{ it: "Obiettivo", en: "Objective" }, { it: "Misura", en: "Measure" }, { it: "Target", en: "Target" }, { it: "Entro", en: "By" }],
          rows: [
            [{ it: "Backtest affidabile", en: "Reliable backtest" }, { it: "Scarto tra backtest e simulazione sullo stesso periodo", en: "Gap between backtest and simulation over the same period" }, { it: "≤ 1 punto %", en: "≤ 1 percentage point" }, { it: "giu 2027", en: "Jun 2027" }],
            [{ it: "Backtest veloce", en: "Fast backtest" }, { it: "Tempo per 12 mesi di candele a 1 minuto", en: "Time for 12 months of 1-minute candles" }, { it: "< 5 minuti", en: "< 5 minutes" }, { it: "mar 2027", en: "Mar 2027" }],
            [{ it: "Motore sempre acceso", en: "Engine always on" }, { it: "Disponibilità nel mese di simulazione", en: "Uptime during the simulation month" }, { it: "≥ 99,5 %", en: "≥ 99.5%" }, { it: "giu 2027", en: "Jun 2027" }],
            [{ it: "Reazione rapida", en: "Fast reaction" }, { it: "Tempo dalla chiusura della candela alla decisione", en: "Time from candle close to decision" }, { it: "≤ 5 secondi", en: "≤ 5 seconds" }, { it: "giu 2027", en: "Jun 2027" }],
            [{ it: "Avvisi puntuali", en: "Timely alerts" }, { it: "Notifiche Telegram consegnate in tempo", en: "Telegram alerts delivered on time" }, { it: "95 % entro 10 s", en: "95% within 10 s" }, { it: "giu 2027", en: "Jun 2027" }],
            [{ it: "Freni rispettati", en: "Brakes respected" }, { it: "Violazioni di stop loss, perdita giornaliera e leva 3x", en: "Breaches of stop loss, daily loss and 3x leverage" }, { it: "0", en: "0" }, { it: "sempre", en: "always" }],
            [{ it: "Conti allineati", en: "Books in line" }, { it: "Differenze inspiegate tra app e Kraken o wallet", en: "Unexplained differences between app and Kraken or wallet" }, { it: "0 nel mese reale", en: "0 in the real-money month" }, { it: "nov 2027", en: "Nov 2027" }],
            [{ it: "Strategie solide", en: "Sound strategies" }, { it: "Backtest su 12 mesi al netto dei costi", en: "12-month backtest net of costs" }, { it: "positivo, calo massimo ≤ 15 %", en: "positive, max drawdown ≤ 15%" }, { it: "set 2027", en: "Sep 2027" }],
            [{ it: "Primi clienti", en: "First customers" }, { it: "Utenti esterni paganti", en: "Paying external users" }, { it: "1 entro marzo 2028, 5 entro sei mesi dopo", en: "1 by March 2028, 5 within six months after" }, { it: "mar 2028", en: "Mar 2028" }]
          ]
        } }
      ]
    },
    {
      id: "successo",
      fict: true,
      title: { it: "Criteri di successo", en: "Success criteria" },
      blocks: [
        { p: { it: "Il progetto è considerato riuscito quando lo sponsor firma l'accettazione finale e sono vere tutte queste condizioni:", en: "The project is considered successful when the sponsor signs the final acceptance and all these conditions are true:" } },
        { list: [
          { it: "Le due strategie girano con soldi veri per almeno un mese ciascuna, senza violazioni dei limiti di rischio e con i conti allineati.", en: "Both strategies run with real money for at least one month each, with no risk limit breaches and the books in line." },
          { it: "Almeno un utente esterno si registra, collega i propri conti, paga l'abbonamento e usa l'app senza aiuto.", en: "At least one external user signs up, connects their own accounts, pays the subscription and uses the app without help." },
          { it: "Il costo finale resta entro il budget più il 10 %.", en: "The final cost stays within the budget plus 10%." },
          { it: "Il traguardo \"soldi veri su Kraken\" arriva con al massimo un mese di ritardo.", en: "The \"real money on Kraken\" milestone arrives at most one month late." },
          { it: "Non restano punti di sicurezza aperti e la verifica legale sulla percentuale sulle vincite è chiusa.", en: "No security items remain open and the legal check on the share of winnings is closed." }
        ] },
        { note: { it: "Il risultato economico delle strategie non è un criterio di successo del progetto: un backtest negativo ma affidabile è un buon risultato, perché evita di perdere soldi veri.", en: "The strategies' financial result is not a project success criterion: a negative but reliable backtest is a good outcome, because it avoids losing real money." } }
      ]
    },
    {
      id: "requisiti",
      title: { it: "Requisiti di alto livello", en: "High-level requirements" },
      blocks: [
        { h: { it: "Prodotto", en: "Product" } },
        { list: [
          { it: "Più strategie disponibili; si parte con due: <strong>A</strong> spot su DEX Solana da un wallet dedicato, <strong>B</strong> futures perpetui Kraken long e short con leva 2x-3x all'inizio.", en: "Several strategies available; starting with two: <strong>A</strong> spot on a Solana DEX from a dedicated wallet, <strong>B</strong> Kraken perpetual futures, long and short, with 2x-3x leverage at first." },
          { it: "Solo criptovalute; ogni strategia può operare su più token insieme.", en: "Crypto only; each strategy can trade several tokens at once." },
          { it: "Tre blocchi di timeframe: veloce (1-3 minuti), medio (5-30 minuti, il caso tipico di oggi), lento (da 1 ora a 1 giorno).", en: "Three timeframe blocks: fast (1-3 minutes), medium (5-30 minutes, today's typical case), slow (1 hour to 1 day)." },
          { it: "Ogni strategia segue lo stesso percorso: bozza, backtest, simulazione, soldi veri. L'ultimo passo è sempre manuale.", en: "Every strategy follows the same path: draft, backtest, simulation, real money. The last step is always manual." },
          { it: "Multi utente e multi portafoglio; più strategie per portafoglio, ognuna con la sua quota di capitale; un conto per portafoglio, mai condiviso.", en: "Multi-user and multi-portfolio; several strategies per portfolio, each with its share of capital; one account per portfolio, never shared." },
          { it: "Tre ruoli: amministratore, utente, osservatore in sola lettura. Nessun utente vede i dati di un altro.", en: "Three roles: administrator, user, read-only observer. No user sees another user's data." },
          { it: "Notifiche solo su Telegram: eventi importanti subito, riepilogo ogni giorno.", en: "Notifications on Telegram only: important events at once, a summary every day." }
        ] },
        { h: { it: "Rischio e sicurezza", en: "Risk and security" } },
        { list: [
          { it: "Freni che nessuna strategia può scavalcare: stop loss obbligatorio, perdita massima giornaliera, capitale massimo per strategia, numero massimo di posizioni.", en: "Brakes no strategy can override: mandatory stop loss, max daily loss, max capital per strategy, max number of positions." },
          { it: "Pulsante di emergenza che ferma tutto, con la scelta se lasciare aperte o chiudere le posizioni.", en: "Emergency button that stops everything, with the choice to leave positions open or close them." },
          { it: "L'app non custodisce mai i fondi: opera sui conti degli utenti con chiavi cifrate e senza permesso di prelievo.", en: "The app never holds funds: it trades on users' accounts with encrypted keys and no withdrawal permission." },
          { it: "Registro completo di ogni ordine e decisione, con il motivo.", en: "Full log of every order and decision, with its reason." }
        ] },
        { h: { it: "Qualità", en: "Quality" } },
        { list: [
          { it: "Gira 24 ore su 24 e si accorge subito di connessioni perse o dati fermi.", en: "Runs 24/7 and notices lost connections or stale data at once." },
          { it: "Commissioni, finanziamento e slittamento sempre inclusi in backtest e simulazione.", en: "Fees, funding and slippage always included in backtest and simulation." },
          { it: "Risultato netto di ogni operazione calcolato per utente fin dall'inizio, perché servirà per la percentuale sulle vincite.", en: "Net result of every trade calculated per user from day one, because it will be needed for the share of winnings." },
          { it: "Interfaccia in italiano e in inglese, tema chiaro e scuro.", en: "Interface in Italian and English, light and dark theme." }
        ] }
      ]
    },
    {
      id: "milestone",
      fict: true,
      title: { it: "Milestone", en: "Milestones" },
      blocks: [
        { p: { it: "Ogni milestone si chiude solo quando la sua condizione è vera. Le fasi complete sono nella <a href=\"../\">roadmap</a>.", en: "Each milestone closes only when its condition is true. The full phases are in the <a href=\"../\">roadmap</a>." } },
        { milestones: [
          { s: "done", date: { it: "26 nov 2026", en: "26 Nov 2026" }, t: { it: "Fondamenta", en: "Foundations" }, x: { it: "Specifica, scheletro dell'app e controlli automatici verdi", en: "Spec, app skeleton and green automatic checks" } },
          { s: "doing", date: { it: "4 dic 2026", en: "4 Dec 2026" }, t: { it: "Charter approvato", en: "Charter approved" }, x: { it: "Firma di sponsor e product owner", en: "Signed by sponsor and product owner" } },
          { date: { it: "18 dic 2026", en: "18 Dec 2026" }, t: { it: "Architettura backend approvata", en: "Backend architecture approved" }, x: { it: "Scheletro del backend verificato insieme", en: "Backend skeleton reviewed together" } },
          { date: { it: "29 gen 2027", en: "29 Jan 2027" }, t: { it: "Dati di mercato pronti", en: "Market data ready" }, x: { it: "12 mesi di candele a 1 minuto senza buchi, aggiornate da sole", en: "12 months of 1-minute candles with no gaps, self-updating" } },
          { date: { it: "12 mar 2027", en: "12 Mar 2027" }, t: { it: "Backtest affidabile", en: "Reliable backtest" }, x: { it: "Report completo della strategia a pattern con costi e leva 2x-3x", en: "Full report of the pattern strategy with costs and 2x-3x leverage" } },
          { date: { it: "30 apr 2027", en: "30 Apr 2027" }, t: { it: "Utenti e dashboard", en: "Users and dashboard" }, x: { it: "Un utente fa tutto il percorso dal browser", en: "A user completes the whole journey from the browser" } },
          { date: { it: "4 giu 2027", en: "4 Jun 2027" }, t: { it: "Simulazione 24 ore su 24", en: "24/7 simulation" }, x: { it: "Una settimana senza interruzioni, coerente con il backtest", en: "One week without interruptions, consistent with the backtest" } },
          { date: { it: "18 giu 2027", en: "18 Jun 2027" }, t: { it: "Notifiche Telegram", en: "Telegram notifications" }, x: { it: "Ogni evento arriva entro pochi secondi", en: "Every event arrives within seconds" } },
          { date: { it: "3 set 2027", en: "3 Sep 2027" }, t: { it: "Strategie A e B validate", en: "Strategies A and B validated" }, x: { it: "Backtest positivo e 4 settimane di simulazione coerenti", en: "Positive backtest and 4 consistent weeks of simulation" } },
          { gate: true, date: { it: "1 ott 2027", en: "1 Oct 2027" }, t: { it: "Sicurezza rafforzata: via libera ai soldi veri", en: "Security hardened: go for real money" }, x: { it: "Nessun punto di sicurezza aperto; decisione dello sponsor", en: "No open security items; sponsor's decision" } },
          { date: { it: "12 nov 2027", en: "12 Nov 2027" }, t: { it: "Strategia B su Kraken con soldi veri", en: "Strategy B on Kraken with real money" }, x: { it: "Un mese con conti allineati", en: "One month with the books in line" } },
          { date: { it: "21 gen 2028", en: "21 Jan 2028" }, t: { it: "Strategia A su Solana con soldi veri", en: "Strategy A on Solana with real money" }, x: { it: "Un mese con il saldo del wallet sempre allineato", en: "One month with the wallet balance always in line" } },
          { date: { it: "31 mar 2028", en: "31 Mar 2028" }, t: { it: "Primo cliente pagante", en: "First paying customer" }, x: { it: "Registrazione, conti collegati e abbonamento senza aiuto", en: "Sign-up, connected accounts and subscription without help" } }
        ] }
      ]
    },
    {
      id: "budget",
      fict: true,
      title: { it: "Budget riassuntivo", en: "Summary budget" },
      blocks: [
        { table: {
          money: true,
          head: [{ it: "Voce", en: "Item" }, { it: "Importo", en: "Amount" }, { it: "Note", en: "Notes" }],
          rows: [
            [{ it: "Sviluppo e test", en: "Development and testing" }, { it: "24.000 €", en: "€24,000" }, { it: "Lavoro interno, tutte le fasi", en: "Internal work, all phases" }],
            [{ it: "Server e servizi", en: "Server and services" }, { it: "1.800 €", en: "€1,800" }, { it: "VPS in Europa, backup e dominio per 12 mesi", en: "EU VPS, backups and domain for 12 months" }],
            [{ it: "Dati di mercato storici", en: "Historical market data" }, { it: "1.200 €", en: "€1,200" }, { it: "Solo se le fonti gratuite non bastano", en: "Only if free sources are not enough" }],
            [{ it: "Consulenza legale e fiscale", en: "Legal and tax advice" }, { it: "4.000 €", en: "€4,000" }, { it: "Percentuale sulle vincite, termini di servizio, privacy", en: "Share of winnings, terms of service, privacy" }],
            [{ it: "Verifica di sicurezza esterna", en: "External security review" }, { it: "3.500 €", en: "€3,500" }, { it: "Prima dei soldi veri", en: "Before real money" }],
            [{ it: "Riserva per imprevisti", en: "Contingency reserve" }, { it: "3.500 €", en: "€3,500" }, { it: "Gestita dal project manager", en: "Managed by the project manager" }]
          ],
          total: { it: "38.000 €", en: "€38,000" }
        } },
        { note: { it: "Il capitale di trading non è un costo del progetto: si parte con 3.000 € a rischio (1.500 € su Kraken, 1.500 € sul wallet Solana), messi dallo sponsor solo dopo il via libera di sicurezza.", en: "Trading capital is not a project cost: we start with €3,000 at risk (€1,500 on Kraken, €1,500 on the Solana wallet), provided by the sponsor only after the security go-ahead." } }
      ]
    },
    {
      id: "rischi",
      title: { it: "Rischi principali", en: "Key risks" },
      blocks: [
        { table: {
          risk: true,
          head: [{ it: "Rischio", en: "Risk" }, { it: "Probabilità", en: "Likelihood" }, { it: "Impatto", en: "Impact" }, { it: "Risposta", en: "Response" }],
          rows: [
            [{ it: "Le strategie non guadagnano al netto dei costi", en: "Strategies do not make money net of costs" }, "H", "H", { it: "Backtest con tutti i costi, 4 settimane di simulazione, passaggio ai soldi veri deciso a mano", en: "Backtest with all costs, 4 weeks of simulation, manual decision to go live" }],
            [{ it: "Un errore nel codice apre ordini sbagliati", en: "A code bug opens wrong orders" }, "M", "H", { it: "Capitale piccolo, freni non scavalcabili, riconciliazione continua con il conto, pulsante di emergenza", en: "Small capital, brakes that cannot be overridden, continuous reconciliation with the account, emergency button" }],
            [{ it: "Furto delle chiavi o del wallet", en: "Theft of keys or wallet" }, "L", "H", { it: "Wallet dedicato con solo il capitale della strategia, chiavi Kraken senza prelievo e legate all'IP, fase di sicurezza prima dei soldi veri", en: "Dedicated wallet with only the strategy's capital, Kraken keys with no withdrawal and IP-bound, security phase before real money" }],
            [{ it: "Kraken o la rete Solana non rispondono con posizioni aperte", en: "Kraken or the Solana network stops responding with open positions" }, "M", "M", { it: "Stop già piazzati sul conto, rilevamento in pochi secondi, avviso Telegram", en: "Stops already placed on the account, detection within seconds, Telegram alert" }],
            [{ it: "La percentuale sulle vincite rende l'app un'attività regolamentata", en: "The share of winnings makes the app a regulated activity" }, "M", "H", { it: "Consulenza legale prima di aprire a clienti; abbonamento come modello di base", en: "Legal advice before opening to customers; subscription as the base model" }],
            [{ it: "Requisiti Kraken per i clienti italiani più stretti del previsto", en: "Kraken requirements for Italian clients stricter than expected" }, "M", "M", { it: "Verifica prima della fase dei soldi veri; ordine tra Kraken e Solana invertibile", en: "Check before the real-money phase; Kraken and Solana order can be swapped" }],
            [{ it: "Dati storici Solana incompleti o di qualità scarsa", en: "Solana historical data incomplete or poor quality" }, "M", "M", { it: "Controlli di qualità automatici; voce di budget per una fonte a pagamento", en: "Automatic quality checks; budget line for a paid source" }],
            [{ it: "Tempo disponibile limitato: il lavoro dipende da poche persone", en: "Limited time: the work depends on a few people" }, "H", "M", { it: "Roadmap a fasi con condizioni di uscita chiare; frontend e server in pausa finché servono", en: "Phased roadmap with clear exit conditions; frontend and server on hold until needed" }]
          ]
        } },
        { p: { it: "<span class=\"lvl lvl-H\">Alta</span> <span class=\"lvl lvl-M\">Media</span> <span class=\"lvl lvl-L\">Bassa</span> · Il registro completo dei rischi si aggiorna a ogni milestone.", en: "<span class=\"lvl lvl-H\">High</span> <span class=\"lvl lvl-M\">Medium</span> <span class=\"lvl lvl-L\">Low</span> · The full risk register is updated at every milestone." } }
      ]
    },
    {
      id: "stakeholder",
      title: { it: "Stakeholder", en: "Stakeholders" },
      blocks: [
        { table: {
          head: [{ it: "Chi", en: "Who" }, { it: "Ruolo nel progetto", en: "Role in the project" }, { it: "Cosa si aspetta", en: "What they expect" }, { it: "Coinvolgimento", en: "Engagement" }],
          rows: [
            [{ it: "Elena Marchetti <span class=\"badge b-fict\">fittizio</span>", en: "Elena Marchetti <span class=\"badge b-fict\">made up</span>" }, { it: "Sponsor: finanzia, approva charter e cambi importanti, decide il via ai soldi veri", en: "Sponsor: funds, approves the charter and major changes, decides the go for real money" }, { it: "Valore del prodotto, rischio sotto controllo", en: "Product value, risk under control" }, { it: "Revisione a ogni milestone", en: "Review at every milestone" }],
            [{ it: "Davide Rinaldi <span class=\"badge b-fict\">fittizio</span>", en: "Davide Rinaldi <span class=\"badge b-fict\">made up</span>" }, { it: "Project manager: pianifica, coordina, gestisce rischi e budget", en: "Project manager: plans, coordinates, manages risks and budget" }, { it: "Decisioni rapide, ambito stabile", en: "Quick decisions, stable scope" }, { it: "Ogni giorno", en: "Daily" }],
            [{ it: "Vito", en: "Vito" }, { it: "Fondatore e product owner: decide strategie, priorità e architettura", en: "Founder and product owner: decides strategies, priorities and architecture" }, { it: "Un'app che esegue fedelmente le sue regole", en: "An app that faithfully runs his rules" }, { it: "Decide insieme, una scelta alla volta", en: "Decides together, one choice at a time" }],
            [{ it: "Utenti di fiducia", en: "Trusted users" }, { it: "Primi utenti e tester", en: "First users and testers" }, { it: "Semplicità, avvisi chiari, nessuna sorpresa", en: "Simplicity, clear alerts, no surprises" }, { it: "Prove della dashboard e della simulazione", en: "Dashboard and simulation trials" }],
            [{ it: "Osservatori", en: "Observers" }, { it: "Soci o commercialisti in sola lettura", en: "Partners or accountants, read-only" }, { it: "Risultati e operazioni leggibili", en: "Readable results and trades" }, { it: "Accesso su invito", en: "Access by invitation" }],
            [{ it: "Futuri clienti paganti", en: "Future paying customers" }, { it: "Mercato di riferimento", en: "Target market" }, { it: "Fiducia: i soldi restano sui loro conti", en: "Trust: the money stays on their accounts" }, { it: "Dalla fase di apertura", en: "From the opening phase" }],
            [{ it: "Kraken, rete Solana, Telegram", en: "Kraken, Solana network, Telegram" }, { it: "Fornitori di servizi esterni", en: "External service providers" }, { it: "Uso corretto delle loro API", en: "Proper use of their APIs" }, { it: "Monitoraggio delle connessioni", en: "Connection monitoring" }],
            [{ it: "Consulente legale e fiscale", en: "Legal and tax advisor" }, { it: "Verifica del modello di ricavo", en: "Checks the revenue model" }, { it: "Informazioni complete sul modello", en: "Complete information on the model" }, { it: "Prima dell'apertura a clienti", en: "Before opening to customers" }]
          ]
        } }
      ]
    },
    {
      id: "autorita",
      fict: true,
      title: { it: "Autorità del project manager", en: "Project manager authority" },
      blocks: [
        { list: [
          { it: "<strong>Decide da solo:</strong> pianificazione delle attività, uso della riserva per imprevisti, ordine del lavoro dentro una fase.", en: "<strong>Decides alone:</strong> task planning, use of the contingency reserve, order of work within a phase." },
          { it: "<strong>Porta allo sponsor:</strong> cambi di ambito, ritardi oltre un mese su una milestone, costi oltre il budget più il 10 %.", en: "<strong>Escalates to the sponsor:</strong> scope changes, delays over one month on a milestone, costs above budget plus 10%." },
          { it: "<strong>Decide il product owner:</strong> regole delle strategie, priorità delle funzioni, scelte di architettura, passaggio di una strategia ai soldi veri (con il via libera dello sponsor).", en: "<strong>Product owner decides:</strong> strategy rules, feature priorities, architecture choices, moving a strategy to real money (with the sponsor's go-ahead)." }
        ] }
      ]
    },
    {
      id: "vincoli",
      title: { it: "Vincoli e assunzioni", en: "Constraints and assumptions" },
      blocks: [
        { cols: [
          { h: { it: "Vincoli", en: "Constraints" }, list: [
            { it: "Solo criptovalute, solo Kraken e Solana.", en: "Crypto only, Kraken and Solana only." },
            { it: "Leva massima 3x all'inizio, anche se Kraken arriva a 10x.", en: "Max leverage 3x at first, even though Kraken goes up to 10x." },
            { it: "Passaggio ai soldi veri sempre manuale; stop loss obbligatorio.", en: "Moving to real money is always manual; stop loss is mandatory." },
            { it: "L'app non custodisce mai fondi degli utenti.", en: "The app never holds users' funds." },
            { it: "Tecnologie: Python e FastAPI, React, PostgreSQL; server in Europa.", en: "Technology: Python and FastAPI, React, PostgreSQL; server in Europe." },
            { it: "Notifiche solo su Telegram.", en: "Notifications on Telegram only." },
            { it: "Per ora si sviluppa in locale: frontend e server sono in pausa per scelta.", en: "For now development is local: frontend and server are on hold by choice." },
            { it: "Budget e date delle milestone di questo charter.", en: "Budget and milestone dates in this charter." }
          ] },
          { h: { it: "Assunzioni", en: "Assumptions" }, list: [
            { it: "I futures perpetui Kraken restano accessibili ai clienti italiani tramite la società europea regolamentata.", en: "Kraken perpetual futures remain available to Italian clients through the regulated EU entity." },
            { it: "Si trovano almeno 12 mesi di candele a 1 minuto per i mercati di partenza (SOL, BTC, ETH).", en: "At least 12 months of 1-minute candles can be found for the starting markets (SOL, BTC, ETH)." },
            { it: "La vecchia strategia a pattern è una base utile, da ritestare con costi e leva bassa.", en: "The old pattern strategy is a useful base, to be retested with costs and low leverage." },
            { it: "Gli utenti di fiducia sono disponibili a provare l'app durante la simulazione.", en: "Trusted users are available to try the app during the simulation." },
            { it: "Il modello in abbonamento è compatibile con le regole italiane ed europee.", en: "The subscription model complies with Italian and EU rules." }
          ] }
        ] }
      ]
    },
    {
      id: "aperti",
      title: { it: "Domande aperte e decisioni rimandate", en: "Open questions and deferred decisions" },
      blocks: [
        { list: [
          { it: "<span class=\"badge b-open\">Da definire</span> Cosa fare con le posizioni aperte quando il motore è in pausa. Da decidere prima della simulazione 24 ore su 24.", en: "<span class=\"badge b-open\">To be defined</span> What to do with open positions while the engine is paused. To decide before the 24/7 simulation." },
          { it: "Regole di entrata e uscita delle strategie A e B: nella fase delle regole, dopo il backtest.", en: "Entry and exit rules for strategies A and B: in the rules phase, after the backtest." },
          { it: "Su quali token opera ciascuna strategia: dopo i test.", en: "Which tokens each strategy trades: after testing." },
          { it: "Come si calcola la percentuale sulle vincite: dopo la verifica legale.", en: "How the share of winnings is calculated: after the legal check." }
        ] }
      ]
    },
    {
      id: "demo",
      title: { it: "Bozze dell'interfaccia", en: "Interface drafts" },
      blocks: [
        { p: { it: "Le bozze delle pagine di amministrazione, con dati finti. Nella demo i menu sono collegati e i pulsanti principali rispondono: prova a fermare un portafoglio o a mettere in pausa il motore.", en: "Drafts of the admin pages, with fake data. In the demo the menus are linked and the main buttons respond: try stopping a portfolio or pausing the engine." } },
        { gallery: [
          { f: "panoramica", t: { it: "Panoramica", en: "Overview" }, d: { it: "Lo stato di tutta l'app a colpo d'occhio", en: "The state of the whole app at a glance" } },
          { f: "utenti", t: { it: "Utenti", en: "Users" }, d: { it: "Ruoli, stato e azioni sugli utenti", en: "Roles, status and user actions" } },
          { f: "strategie", t: { it: "Strategie", en: "Strategies" }, d: { it: "Disponibilità, limiti e backtest", en: "Availability, limits and backtests" } },
          { f: "backtest", t: { it: "Report di backtest", en: "Backtest report" }, d: { it: "Risultato, calo massimo e operazioni", en: "Result, drawdown and trades" } },
          { f: "portafogli", t: { it: "Portafogli", en: "Portfolios" }, d: { it: "Stato dei portafogli e arresto di emergenza", en: "Portfolio status and emergency stop" } },
          { f: "motore", t: { it: "Motore e connessioni", en: "Engine and connections" }, d: { it: "Motore, servizi esterni e dati di mercato", en: "Engine, external services and market data" } }
        ] }
      ]
    },
    {
      id: "approvazione",
      fict: true,
      title: { it: "Approvazione", en: "Approval" },
      blocks: [
        { p: { it: "Con la firma, lo sponsor autorizza il progetto e assegna al project manager l'autorità di usare le risorse descritte in questo charter.", en: "By signing, the sponsor authorises the project and gives the project manager the authority to use the resources described in this charter." } },
        { signs: [
          { who: "Elena Marchetti", role: { it: "Sponsor", en: "Sponsor" } },
          { who: "Davide Rinaldi", role: { it: "Project manager", en: "Project manager" } },
          { who: "Vito", role: { it: "Product owner", en: "Product owner" } }
        ] }
      ]
    }
  ],

  signPending: { it: "In attesa di firma", en: "Awaiting signature" },
  galleryOpen: { it: "Apri nella demo", en: "Open in the demo" },
  levels: { H: { it: "Alta", en: "High" }, M: { it: "Media", en: "Medium" }, L: { it: "Bassa", en: "Low" } }
};
