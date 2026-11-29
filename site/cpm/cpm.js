// Percorso critico (CPM, Critical Path Method) di Trader Slave, in italiano e in inglese.
// Le attività vengono dai pacchetti di lavoro della WBS (site/wbs/wbs.js); l'id è il codice WBS,
// con a/b quando un pacchetto è diviso in due attività. Durate in settimane (stime di fantasia,
// squadra piccola a tempo parziale). Il calcolo (passaggio in avanti, all'indietro, slack) lo fa la pagina.
// Esclusi: 1.3 Monitoraggio e controllo (dura quanto il progetto) e 9.5 Percentuale sulle vincite (rimandato).

window.CPM = {
  updated: { it: "Versione 0.9 · 29 novembre 2026", en: "Version 0.9 · 29 November 2026" },
  start: "2026-11-30",      // lunedì della settimana 1
  deadline: "2028-03-31",   // data di fine del charter

  ui: {
    lab: {
      it: "Questa pagina è una prova delle tecniche di project management (PMBOK 7) applicate a Trader Slave, per vedere come funzionano su un progetto vero. Nomi, budget, date e durate sono inventati e non sono impegni. Il piano che seguiamo davvero è la <a href=\"../\">roadmap</a>.",
      en: "This page is a trial of project management techniques (PMBOK 7) applied to Trader Slave, to see how they work on a real project. Names, budget, dates and durations are made up and are not commitments. The plan we actually follow is the <a href=\"../\">roadmap</a>."
    },
    labTag: { it: "Esperimento", en: "Experiment" },
    title: { it: "Trader Slave · Percorso critico", en: "Trader Slave · Critical path" },
    kicker: { it: "Esperimento · Critical Path Method", en: "Experiment · Critical Path Method" },
    name: { it: "Percorso critico", en: "Critical path" },
    lead: {
      it: "Le attività della WBS messe in fila con le loro dipendenze. Il percorso critico è la catena più lunga: ogni settimana di ritardo su una sua attività sposta la fine del progetto. Le altre attività hanno uno slack, cioè settimane di margine che possono perdere senza conseguenze sulla fine.",
      en: "The WBS activities laid out with their dependencies. The critical path is the longest chain: every week of delay on one of its activities moves the project end. The other activities have slack, weeks they can lose without affecting the end."
    },
    roadmap: { it: "Roadmap", en: "Roadmap" },
    charter: { it: "Project charter", en: "Project charter" },
    wbs: { it: "WBS", en: "WBS" },
    fict: { it: "Dati di fantasia", en: "Made-up data" },
    fictLegend: { it: "durate inventate per l'esperimento, come budget e date del charter", en: "durations made up for the experiment, like the charter's budget and dates" },
    duration: { it: "Durata del progetto", en: "Project duration" },
    weeks: { it: "settimane", en: "weeks" },
    wk: { it: "sett.", en: "wk" },
    finish: { it: "Fine calcolata", en: "Calculated finish" },
    deadline: { it: "Scadenza del charter", en: "Charter deadline" },
    buffer: { it: "Margine sulla scadenza", en: "Buffer to deadline" },
    path: { it: "La catena critica", en: "The critical chain" },
    pathNote: {
      it: "Il percorso critico non passa dalla dashboard né dal server: passa dai dati, dal backtest e soprattutto dalle <strong>regole delle strategie</strong>, che sono il collo di bottiglia. Accelerare lì accorcia il progetto; accelerare altrove no.",
      en: "The critical path does not go through the dashboard or the server: it goes through data, backtest and above all the <strong>strategy rules</strong>, which are the bottleneck. Speeding up there shortens the project; speeding up elsewhere does not."
    },
    gantt: { it: "Diagramma di Gantt", en: "Gantt chart" },
    ganttNote: { it: "Barre rosse: attività critiche. Barre blu: attività con slack, la parte chiara è il margine. Rombo: milestone.", en: "Red bars: critical activities. Blue bars: activities with slack; the light part is the margin. Diamond: milestone." },
    network: { it: "Diagramma reticolare", en: "Network diagram" },
    networkNote: {
      it: "Ogni riquadro è un'attività (metodo AON). In alto inizio e fine al più presto, in basso inizio e fine al più tardi, al centro durata e slack, tutto in settimane. Le frecce rosse sono il percorso critico.",
      en: "Each box is an activity (AON method). Top: early start and finish; bottom: late start and finish; middle: duration and slack, all in weeks. Red arrows are the critical path."
    },
    table: { it: "Tabella del calcolo", en: "Calculation table" },
    cols: {
      id: { it: "ID", en: "ID" }, act: { it: "Attività", en: "Activity" }, d: { it: "Durata", en: "Duration" }, pred: { it: "Dipende da", en: "Depends on" },
      es: { it: "Inizio presto", en: "Early start" }, ef: { it: "Fine presto", en: "Early finish" }, ls: { it: "Inizio tardi", en: "Late start" }, lf: { it: "Fine tardi", en: "Late finish" }, f: { it: "Slack", en: "Slack" }
    },
    milestones: { it: "Milestone del charter a confronto", en: "Charter milestones compared" },
    msCols: { m: { it: "Milestone", en: "Milestone" }, cpm: { it: "Data CPM al più presto", en: "Earliest CPM date" }, ch: { it: "Data nel charter", en: "Charter date" }, gap: { it: "Margine", en: "Margin" } },
    msNote: {
      it: "Tutte le date del charter cadono nello stesso giorno o dopo quelle calcolate: il piano è fattibile. Il margine cresce verso la fine, dove ci sono soldi veri e più rischi.",
      en: "Every charter date falls on or after the calculated one: the plan is feasible. The margin grows towards the end, where real money and more risk come in."
    },
    method: { it: "Come è calcolato", en: "How it is calculated" },
    methodList: [
      { it: "<strong>Passaggio in avanti:</strong> ogni attività inizia appena finiscono tutte quelle da cui dipende (inizio presto = la fine presto più alta tra i predecessori).", en: "<strong>Forward pass:</strong> each activity starts as soon as all those it depends on finish (early start = highest early finish among predecessors)." },
      { it: "<strong>Passaggio all'indietro:</strong> partendo dalla fine del progetto, ogni attività deve finire prima che inizi la successiva più urgente (fine tardi = l'inizio tardi più basso tra i successori).", en: "<strong>Backward pass:</strong> starting from the project end, each activity must finish before the most urgent successor starts (late finish = lowest late start among successors)." },
      { it: "<strong>Slack:</strong> inizio tardi meno inizio presto. Slack zero = attività critica.", en: "<strong>Slack:</strong> late start minus early start. Zero slack = critical activity." },
      { it: "<strong>Limiti:</strong> il CPM non tiene conto delle persone disponibili. Con una squadra piccola le attività parallele si contendono le stesse persone: per questo il charter tiene un margine di alcune settimane.", en: "<strong>Limits:</strong> CPM does not account for available people. With a small team, parallel activities compete for the same people: that is why the charter keeps a margin of several weeks." }
    ],
    footer: {
      it: "Attività ricavate dalla <a href=\"../wbs/\">WBS</a>, a sua volta ricavata dal <a href=\"../charter/\">project charter</a>. Per modificare questa pagina: <code>site/cpm/cpm.js</code>.",
      en: "Activities derived from the <a href=\"../wbs/\">WBS</a>, itself derived from the <a href=\"../charter/\">project charter</a>. To edit this page: <code>site/cpm/cpm.js</code>."
    }
  },

  activities: [
    { id: "1.1", d: 1, p: [], t: { it: "Avvio e charter firmato", en: "Initiation and signed charter" } },
    { id: "2.2", d: 2, p: ["1.1"], t: { it: "Revisione dell'architettura backend", en: "Backend architecture review" } },
    { id: "1.2", d: 2, p: ["1.1"], t: { it: "Pianificazione", en: "Planning" } },
    { id: "3.1", d: 3, p: ["2.2"], t: { it: "Storico Kraken", en: "Kraken history" } },
    { id: "3.2", d: 4, p: ["2.2"], t: { it: "Storico DEX Solana", en: "Solana DEX history" } },
    { id: "3.3", d: 2, p: ["3.1"], t: { it: "Archivio delle candele", en: "Candle store" } },
    { id: "3.4", d: 2, p: ["3.3"], t: { it: "Aggiornamento continuo", en: "Continuous updates" } },
    { id: "3.5", d: 1, p: ["3.3", "3.2"], t: { it: "Controllo qualità dei dati", en: "Data quality checks" } },
    { id: "4.1", d: 3, p: ["2.2"], t: { it: "Livelli comuni del motore", en: "Shared engine layers" } },
    { id: "4.2", d: 2, p: ["4.1"], t: { it: "Modello dei costi", en: "Cost model" } },
    { id: "4.3", d: 4, p: ["3.5", "4.2"], t: { it: "Backtest e report", en: "Backtest and report" } },
    { id: "5.1", d: 2, p: ["4.3"], t: { it: "Strategia a pattern ritestata", en: "Pattern strategy retested" } },
    { id: "6.1", d: 3, p: ["2.2"], t: { it: "Accesso e ruoli", en: "Login and roles" } },
    { id: "6.2", d: 3, p: ["6.1", "4.1"], t: { it: "Portafogli e limiti", en: "Portfolios and limits" } },
    { id: "6.3", d: 2, p: ["6.2"], t: { it: "API", en: "API" } },
    { id: "2.5", d: 3, p: ["1.2"], t: { it: "Architettura frontend", en: "Frontend architecture" } },
    { id: "6.4", d: 5, p: ["6.3", "2.5", "4.3"], t: { it: "Dashboard utente", en: "User dashboard" } },
    { id: "6.5", d: 3, p: ["6.4"], t: { it: "Pagine di amministrazione", en: "Admin pages" } },
    { id: "7.1", d: 2, p: ["3.4"], t: { it: "Server e deploy", en: "Server and deploy" } },
    { id: "4.5", d: 2, p: ["4.2", "6.2"], t: { it: "Freni ed emergenza", en: "Brakes and emergency" } },
    { id: "4.6", d: 1, p: ["4.3"], t: { it: "Registro delle decisioni", en: "Decision log" } },
    { id: "4.4", d: 5, p: ["7.1", "4.5", "4.6", "5.1", "6.5"], t: { it: "Simulazione 24 ore su 24", en: "24/7 simulation" } },
    { id: "6.6", d: 2, p: ["4.4"], t: { it: "Notifiche Telegram", en: "Telegram notifications" } },
    { id: "5.2", d: 8, p: ["5.1"], t: { it: "Regole della strategia B", en: "Strategy B rules" } },
    { id: "5.3", d: 6, p: ["5.2"], t: { it: "Regole della strategia A", en: "Strategy A rules" } },
    { id: "5.4a", d: 3, p: ["5.2", "5.3"], t: { it: "Backtest delle regole su 12 mesi", en: "12-month backtest of the rules" } },
    { id: "5.4b", d: 6, p: ["5.4a", "6.6"], t: { it: "Simulazione di 4 settimane e analisi", en: "4-week simulation and analysis" } },
    { id: "7.2", d: 2, p: ["7.1"], t: { it: "Backup e monitoraggio", en: "Backups and monitoring" } },
    { id: "7.3", d: 6, p: ["7.2", "6.5", "6.6"], t: { it: "Rafforzamento della sicurezza", en: "Security hardening" } },
    { id: "7.4", d: 3, p: ["7.3"], t: { it: "Verifica di sicurezza esterna", en: "External security review" } },
    { id: "GO", d: 0, p: ["5.4b", "7.4"], t: { it: "Via libera ai soldi veri", en: "Go for real money" } },
    { id: "8.1a", d: 4, p: ["4.4"], t: { it: "Integrazione reale con Kraken", en: "Real Kraken integration" } },
    { id: "8.1b", d: 6, p: ["GO", "8.1a"], t: { it: "Strategia B con soldi veri (avvio e un mese)", en: "Strategy B with real money (start-up and one month)" } },
    { id: "8.2a", d: 5, p: ["8.1a"], t: { it: "Integrazione reale con Solana", en: "Real Solana integration" } },
    { id: "8.2b", d: 6, p: ["8.1b", "8.2a"], t: { it: "Strategia A con soldi veri (avvio e un mese)", en: "Strategy A with real money (start-up and one month)" } },
    { id: "9.1", d: 4, p: ["1.2"], t: { it: "Verifica legale e fiscale", en: "Legal and tax check" } },
    { id: "9.2", d: 2, p: ["9.1"], t: { it: "Termini e privacy", en: "Terms and privacy" } },
    { id: "9.3", d: 4, p: ["6.5", "9.2"], t: { it: "Registrazione guidata", en: "Guided sign-up" } },
    { id: "9.4", d: 3, p: ["9.3"], t: { it: "Abbonamenti", en: "Subscriptions" } },
    { id: "9.6", d: 4, p: ["8.2b", "9.4"], t: { it: "Apertura e primo cliente pagante", en: "Launch and first paying customer" } },
    { id: "1.4", d: 1, p: ["9.6"], t: { it: "Chiusura del progetto", en: "Project closing" } }
  ],

  // Milestone del charter: id dell'attività che la chiude e data scritta nel charter.
  milestones: [
    { a: "2.2", date: "2026-12-18", t: { it: "Architettura backend approvata", en: "Backend architecture approved" } },
    { a: "3.5", date: "2027-01-29", t: { it: "Dati di mercato pronti", en: "Market data ready" } },
    { a: "5.1", date: "2027-03-12", t: { it: "Backtest affidabile", en: "Reliable backtest" } },
    { a: "6.5", date: "2027-04-30", t: { it: "Utenti e dashboard", en: "Users and dashboard" } },
    { a: "4.4", date: "2027-06-04", t: { it: "Simulazione 24 ore su 24", en: "24/7 simulation" } },
    { a: "6.6", date: "2027-06-18", t: { it: "Notifiche Telegram", en: "Telegram notifications" } },
    { a: "5.4b", date: "2027-09-03", t: { it: "Strategie A e B validate", en: "Strategies A and B validated" } },
    { a: "GO", date: "2027-10-01", t: { it: "Via libera ai soldi veri", en: "Go for real money" } },
    { a: "8.1b", date: "2027-11-12", t: { it: "Strategia B su Kraken", en: "Strategy B on Kraken" } },
    { a: "8.2b", date: "2028-01-21", t: { it: "Strategia A su Solana", en: "Strategy A on Solana" } },
    { a: "9.6", date: "2028-03-31", t: { it: "Primo cliente pagante", en: "First paying customer" } }
  ]
};
