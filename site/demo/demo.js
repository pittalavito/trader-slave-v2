// Demo cliccabile delle bozze admin di Trader Slave.
// Le pagine HTML sono le bozze originali in italiano; questo file aggiunge:
//   - la barra della demo (link a charter e roadmap, scelta della lingua),
//   - la traduzione in inglese (dizionario qui sotto, chiave = testo italiano),
//   - qualche interazione finta, così i pulsanti principali rispondono.
// La lingua è condivisa con roadmap e charter (localStorage "roadmap-lang").
(function () {
  'use strict';

  var EN = {
    // Menu e struttura
    'Amministratore · Andrea': 'Administrator · Andrea',
    'Panoramica': 'Overview',
    'Utenti': 'Users',
    'Strategie': 'Strategies',
    'Portafogli': 'Portfolios',
    'Motore e connessioni': 'Engine and connections',
    'Registro eventi': 'Event log',
    'Impostazioni': 'Settings',
    'Demo cliccabile: dati finti, nessun ordine vero.': 'Clickable demo: fake data, no real orders.',

    // Panoramica
    "Lo stato di tutta l'app a colpo d'occhio": 'The state of the whole app at a glance',
    'Motore attivo': 'Engine running',
    'Modalità: paper trading': 'Mode: paper trading',
    '3 utenti · 1 osservatore': '3 users · 1 observer',
    'Portafogli attivi': 'Active portfolios',
    '1 in pausa': '1 paused',
    'Strategie in esecuzione': 'Strategies running',
    'su 2 strategie disponibili': 'out of 2 available strategies',
    'Operazioni oggi': 'Trades today',
    '31 chiuse · 6 aperte': '31 closed · 6 open',
    'Da guardare': 'Needs attention',
    'Registro eventi →': 'Event log →',
    'Errore': 'Error',
    'Portafoglio': 'Portfolio',
    ': chiave API rifiutata, strategia ferma': ': API key rejected, strategy stopped',
    '12 min fa': '12 min ago',
    'Avviso': 'Warning',
    'Strategia B su': 'Strategy B on',
    'ha toccato il limite di perdita giornaliera': 'hit the daily loss limit',
    '1 h fa': '1 h ago',
    'Candele SOL/USDC 1m in ritardo di 40 secondi': 'SOL/USDC 1m candles 40 seconds late',
    '2 h fa': '2 h ago',
    'Nuovo utente': 'New user',
    "ha accettato l'invito": 'accepted the invitation',
    'ieri': 'yesterday',
    'Dettagli →': 'Details →',
    'Motore di esecuzione': 'Execution engine',
    'attivo da 3 g': 'running for 3 d',
    'Kraken (dati e ordini)': 'Kraken (data and orders)',
    'Solana (rete e DEX)': 'Solana (network and DEX)',
    'lento · 900 ms': 'slow · 900 ms',
    'Tutti i portafogli →': 'All portfolios →',
    'Utente': 'User',
    'Conto': 'Account',
    'Capitale': 'Capital',
    'Risultato oggi': 'Result today',
    'Stato': 'Status',
    'Futures principale': 'Main futures',
    'B veloce, B medio': 'B fast, B medium',
    'limite perdita': 'loss limit',
    'Wallet Solana': 'Solana wallet',
    'A medio': 'A medium',
    'attivo': 'active',
    'Test leva 2x': '2x leverage test',
    'B lento': 'B slow',
    'fermo': 'stopped',
    'A veloce, A lento': 'A fast, A slow',

    // Utenti
    "Chi usa l'app, con quale ruolo e in che stato": 'Who uses the app, with which role and status',
    'Cerca per nome o email': 'Search by name or email',
    'Tutti i ruoli': 'All roles',
    'Amministratore': 'Administrator',
    'Osservatore': 'Observer',
    'Tutti gli stati': 'All statuses',
    'Attivo': 'Active',
    'Sospeso': 'Suspended',
    'Nome': 'Name',
    'Ruolo': 'Role',
    'Ultimo accesso': 'Last login',
    'adesso': 'now',
    '2 g fa': '2 d ago',
    '5 g fa': '5 d ago',
    'sospeso': 'suspended',
    '3 sett fa': '3 wk ago',
    'Iscritto il': 'Joined on',
    '3 nov 2026': '3 Nov 2026',
    '2 giorni fa': '2 days ago',
    'Portafogli di Marco': "Marco's portfolios",
    'Kraken · B lento': 'Kraken · B slow',
    'Azioni': 'Actions',
    'Sospendi': 'Suspend',
    'Riattiva': 'Reactivate',
    'Elimina utente': 'Delete user',
    "Sospendere ferma le sue strategie e blocca l'accesso. Eliminare chiede conferma e non si può annullare.":
      'Suspending stops their strategies and blocks login. Deleting asks for confirmation and cannot be undone.',

    // Strategie
    'Quali strategie possono usare gli utenti, con quali limiti, e come stanno andando': 'Which strategies users can use, with which limits, and how they are doing',
    'A · Spot su DEX Solana': 'A · Spot on Solana DEX',
    'disponibile': 'available',
    'non disponibile': 'unavailable',
    "Compra e vende token dal wallet Solana dell'utente": "Buys and sells tokens from the user's Solana wallet",
    'Risultato 30 g': 'Result 30 d',
    'Operazioni 30 g': 'Trades 30 d',
    'B · Futures perpetui Kraken': 'B · Kraken perpetual futures',
    "Long e short con leva bassa sul conto Kraken dell'utente": "Long and short with low leverage on the user's Kraken account",
    'B · Andamento sui portafogli': 'B · Performance across portfolios',
    'Blocco': 'Block',
    'Vincenti': 'Winners',
    'veloce': 'fast',
    'medio': 'medium',
    'lento': 'slow',
    'B · Limiti per gli utenti': 'B · Limits for users',
    'Leva massima': 'Max leverage',
    'Blocchi di tempo permessi': 'Allowed time blocks',
    'veloce (1-3 min)': 'fast (1-3 min)',
    'medio (5-30 min)': 'medium (5-30 min)',
    'lento (1h-1g)': 'slow (1h-1d)',
    'Token permessi': 'Allowed tokens',
    'altri…': 'others…',
    'Perdita massima al giorno': 'Max loss per day',
    '3 % del capitale': '3% of capital',
    'Salva limiti': 'Save limits',
    'B · Nuovo backtest': 'B · New backtest',
    'Blocco di tempo': 'Time block',
    'Leva': 'Leverage',
    'Dal': 'From',
    'Al': 'To',
    'Capitale iniziale': 'Starting capital',
    'Commissioni e slittamento sono sempre inclusi.': 'Fees and slippage are always included.',
    'Lancia backtest': 'Run backtest',
    'B · Backtest lanciati': 'B · Backtests run',
    'Lanciato': 'Started',
    'Periodo': 'Period',
    'Operazioni': 'Trades',
    'Risultato': 'Result',
    'Calo massimo': 'Max drawdown',
    'oggi 01:12': 'today 01:12',
    '12 mesi': '12 months',
    'in corso 64 %': 'running 64%',
    'ieri 18:40': 'yesterday 18:40',
    'finito': 'finished',
    'ieri 17:05': 'yesterday 17:05',
    '6 mesi': '6 months',

    // Portafogli
    'Tutti i portafogli di tutti gli utenti': 'All portfolios of all users',
    'Ferma tutti i portafogli': 'Stop all portfolios',
    'Emergenza: ferma i 6 portafogli attivi di tutti gli utenti.': 'Emergency: stops the 6 active portfolios of all users.',
    'Stessa conferma con le due scelte sulle posizioni aperte.': 'Same confirmation with the two choices on open positions.',
    'Cerca per portafoglio o utente': 'Search by portfolio or user',
    'Tutti i conti': 'All accounts',
    'Fermo': 'Stopped',
    'In errore': 'In error',
    'Oggi': 'Today',
    '30 g': '30 d',
    'in errore': 'in error',
    'Prove': 'Trials',
    'Kraken · futures perpetui': 'Kraken · perpetual futures',
    'Modalità': 'Mode',
    'Osservatori': 'Observers',
    'B veloce': 'B fast',
    'BTC, ETH · leva 2x': 'BTC, ETH · 2x leverage',
    'B medio': 'B medium',
    'SOL · leva 3x': 'SOL · 3x leverage',
    'attiva': 'active',
    'ferma': 'stopped',
    'Posizioni aperte': 'Open positions',
    'aperta 40 min fa': 'opened 40 min ago',
    'aperta 2 h fa': 'opened 2 h ago',
    'chiusa adesso': 'closed now',
    'Ferma tutto il portafoglio': 'Stop the whole portfolio',
    'Fermare "Futures principale" di Andrea?': 'Stop Andrea\'s "Main futures"?',
    'Le strategie smettono di aprire nuove operazioni. Cosa fare con le 2 posizioni aperte?': 'Strategies stop opening new trades. What should happen to the 2 open positions?',
    'Fermare tutti i 6 portafogli attivi?': 'Stop all 6 active portfolios?',
    'Le strategie di tutti gli utenti smettono di aprire nuove operazioni. Cosa fare con le 6 posizioni aperte?': "All users' strategies stop opening new trades. What should happen to the 6 open positions?",
    'Lasciarle aperte: si chiuderanno da sole con le loro regole di uscita': 'Leave them open: they will close on their own with their exit rules',
    'Chiuderle subito al prezzo di mercato': 'Close them now at market price',
    'Ferma': 'Stop',
    'Annulla': 'Cancel',
    "L'utente riceve un avviso su Telegram con la scelta fatta.": 'The user gets a Telegram alert with the choice made.',

    // Motore
    'Il motore che esegue le strategie e i servizi esterni da cui dipende': 'The engine that runs the strategies and the external services it depends on',
    'Acceso da': 'Up for',
    '3 giorni, 4 ore': '3 days, 4 hours',
    'Ultimo segnale di vita': 'Last heartbeat',
    '2 secondi fa': '2 seconds ago',
    'Versione': 'Version',
    'Metti in pausa': 'Pause',
    'Riprendi': 'Resume',
    'in pausa': 'paused',
    'Riavvia': 'Restart',
    'Pausa: il motore resta acceso ma nessuna strategia apre nuove operazioni finché non lo riprendi. Riavvia: spegne e riaccende il motore, le strategie ripartono da sole. Entrambi chiedono conferma.':
      'Pause: the engine stays on but no strategy opens new trades until you resume it. Restart: turns the engine off and on again, strategies restart on their own. Both ask for confirmation.',
    'Da definire': 'To be defined',
    'Cosa fare con le 6 posizioni aperte mentre il motore è in pausa? Per ora restano aperte con i loro stop sul conto. La regola va decisa prima della simulazione 24 ore su 24.':
      'What should happen to the 6 open positions while the engine is paused? For now they stay open with their stops on the account. The rule must be decided before the 24/7 simulation.',
    'Ultimi eventi del motore': 'Latest engine events',
    'Avviato dopo un riavvio di Andrea': 'Started after a restart by Andrea',
    '3 g fa': '3 d ago',
    'Pausa ripresa da Andrea': 'Resumed by Andrea',
    'Messo in pausa da Andrea': 'Paused by Andrea',
    'Riconnesso a Solana dopo 40 s': 'Reconnected to Solana after 40 s',
    'Connessioni': 'Connections',
    'Servizio': 'Service',
    'Risposta': 'Response',
    'Ultimo controllo': 'Last check',
    'Errori 24 h': 'Errors 24 h',
    '5 s fa': '5 s ago',
    'Prova': 'Test',
    'Kraken · dati di mercato': 'Kraken · market data',
    'Kraken · ordini': 'Kraken · orders',
    'Solana · rete': 'Solana · network',
    '1 min fa': '1 min ago',
    'Dati di mercato': 'Market data',
    'Fonte': 'Source',
    'Candele': 'Candles',
    'Ultima candela': 'Last candle',
    '8 s fa': '8 s ago',
    'aggiornato': 'up to date',
    '9 s fa': '9 s ago',
    '40 s fa': '40 s ago',
    'in ritardo': 'late',
    'DEX Solana': 'Solana DEX',

    // Backtest
    '/ B · Futures perpetui Kraken / Backtest': '/ B · Kraken perpetual futures / Backtest',
    'Backtest BTC · medio · 2x': 'Backtest BTC · medium · 2x',
    'Lanciato ieri alle 18:40 · periodo 01/11/2025 – 31/10/2026 · capitale iniziale 1.000 € · commissioni e slittamento inclusi':
      'Started yesterday at 18:40 · period 01/11/2025 – 31/10/2026 · starting capital €1,000 · fees and slippage included',
    'Compra e tieni': 'Buy and hold',
    'Commissioni pagate': 'Fees paid',
    'Capitale nel tempo': 'Capital over time',
    'capitale': 'capital',
    'capitale iniziale': 'starting capital',
    'Prezzo BTC con le operazioni': 'BTC price with trades',
    'Prezzo BTC con operazioni': 'BTC price with trades',
    'entrata long': 'long entry',
    'entrata short': 'short entry',
    'uscita': 'exit',
    'operazione in guadagno': 'winning trade',
    'in perdita': 'losing',
    'Ultime operazioni': 'Latest trades',
    'Tutte le 14 →': 'All 14 →',
    'Direzione': 'Direction',
    'Entrata': 'Entry',
    'Uscita': 'Exit',
    'Durata': 'Duration',
    'gen': 'Jan', 'mar': 'Mar', 'mag': 'May', 'lug': 'Jul', 'set': 'Sep', 'ott': 'Oct', 'nov': 'Nov',

    // Motore: conferma della pausa
    'Pausa: nessuna strategia apre nuove operazioni finché non lo riprendi, e scegli cosa fare con le posizioni aperte. Riavvia: spegne e riaccende il motore, le strategie ripartono da sole. Entrambi chiedono conferma.':
      'Pause: no strategy opens new trades until you resume it, and you choose what to do with open positions. Restart: turns the engine off and on, strategies restart by themselves. Both ask for confirmation.',
    'Mettere in pausa il motore?': 'Pause the engine?',
    'Nessuna strategia apre nuove operazioni finché non lo riprendi. Cosa fare con le 6 posizioni aperte?': 'No strategy opens new trades until you resume it. What should happen to the 6 open positions?',
    'Il motore continua a gestire le uscite: si chiudono con le loro regole': 'The engine keeps managing exits: they close with their own rules',
    'Lasciarle aperte senza toccarle: restano sul conto finché il motore non riparte': 'Leave them untouched: they stay on the account until the engine restarts',
    'Conferma pausa': 'Confirm pause',
    'Tutti gli utenti con posizioni aperte ricevono un avviso su Telegram.': 'All users with open positions get a Telegram alert.',
    'in pausa': 'paused',
    'Riprendi': 'Resume',
    'Motore in pausa: le uscite delle posizioni aperte restano gestite.': 'Engine paused: exits of open positions are still managed.',
    'Motore in pausa: posizioni chiuse al prezzo di mercato.': 'Engine paused: positions closed at market price.',
    'Motore in pausa: posizioni lasciate aperte senza toccarle.': 'Engine paused: positions left untouched.',

    // Registro eventi
    "Tutto quello che succede nell'app: sistema, azioni delle persone, operazioni di trading": 'Everything that happens in the app: system, people\'s actions, trades',
    'Esporta CSV': 'Export CSV',
    'Tutti': 'All', 'Sistema': 'System', 'Persone': 'People', 'Trading': 'Trading', 'Persona': 'Person',
    'Cerca nel testo': 'Search the text',
    'Tutti i livelli': 'All levels', 'Info': 'Info',
    'Tutti gli utenti': 'All users', 'Tutti i portafogli': 'All portfolios',
    'Ultimi 7 giorni': 'Last 7 days', 'Oggi': 'Today', 'Ultimi 30 giorni': 'Last 30 days', 'Scegli date…': 'Pick dates…',
    'Ora': 'Time', 'Tipo': 'Type', 'Livello': 'Level', 'Chi / dove': 'Who / where', 'Cosa è successo': 'What happened',
    'Oggi, 29 novembre': 'Today, 29 November', 'Ieri, 28 novembre': 'Yesterday, 28 November',
    'info': 'info', 'avviso': 'warning', 'errore': 'error',
    'Futures principale (Andrea)': 'Main futures (Andrea)', 'Test leva 2x (Marco)': '2x leverage test (Marco)', 'DEX (Giulia)': 'DEX (Giulia)',
    'Motore': 'Engine',
    'Chiusa BTC long 2x a 77.123:': 'Closed BTC long 2x at 77,123:',
    'Kraken ha rifiutato la chiave API, strategia B lento fermata': 'Kraken rejected the API key, strategy B slow stopped',
    'Lanciato backtest B · SOL · medio · 2x': 'Launched backtest B · SOL · medium · 2x',
    'Aperta SOL/USDC spot, 120 €': 'Opened SOL/USDC spot, €120',
    'Strategia B veloce ha toccato il limite di perdita giornaliera (−3 %)': 'Strategy B fast hit the daily loss limit (−3%)',
    'Fermato portafoglio "Prove" di Giulia, posizioni lasciate aperte': 'Stopped Giulia\'s "Tests" portfolio, positions left open',
    'Cambiato ruolo di Luca: utente → osservatore': 'Changed Luca\'s role: user → observer',
    'Accesso da nuovo dispositivo': 'Login from a new device',
    'Riavviato da Andrea, ripartito in 6 secondi': 'Restarted by Andrea, back up in 6 seconds',
    'Modificati i limiti di B: leva massima 3x': 'Changed B limits: max leverage 3x',
    'Carica altri': 'Load more',
    'Nella versione vera scarica gli eventi filtrati in CSV.': 'The real version downloads the filtered events as CSV.',
    'Nella demo ci sono solo gli eventi di oggi e di ieri.': 'The demo only has today\'s and yesterday\'s events.',

    // Impostazioni
    "Regole che valgono per tutta l'app": 'Rules that apply to the whole app',
    'Salva': 'Save', 'Generale': 'General',
    "Modalità dell'app": 'App mode', 'Solo paper trading': 'Paper trading only', 'Soldi veri permessi': 'Real money allowed',
    'Fuso orario': 'Time zone', 'Valuta di riferimento': 'Reference currency',
    'Nuovi utenti': 'New users', "Solo su invito dell'admin": 'Admin invitation only', 'Registrazione libera con approvazione': 'Open sign-up with approval',
    'Finché la modalità è "solo paper trading", nessun portafoglio può usare soldi veri.': 'While the mode is "paper trading only", no portfolio can use real money.',
    'Limiti di rischio globali': 'Global risk limits',
    "Leva massima in tutta l'app": 'Max leverage across the app',
    'Perdita massima al giorno per portafoglio': 'Max daily loss per portfolio',
    'Capitale massimo per portafoglio': 'Max capital per portfolio',
    'Posizioni aperte massime per portafoglio': 'Max open positions per portfolio',
    'Valgono sopra i limiti delle singole strategie: vince sempre il più stretto.': 'They apply on top of each strategy\'s limits: the strictest always wins.',
    'Bot': 'Bot', 'collegato': 'connected', "Chat dell'admin": 'Admin chat', 'Invia prova': 'Send test',
    "Avvisa l'admin quando:": 'Alert the admin when:',
    'Il motore si ferma o va in pausa': 'The engine stops or pauses',
    'Una connessione cade per più di 1 minuto': 'A connection drops for more than 1 minute',
    'Un portafoglio tocca il limite di perdita': 'A portfolio hits its loss limit',
    'Una chiave API viene rifiutata': 'An API key is rejected',
    'Ogni operazione aperta o chiusa': 'Every trade opened or closed',
    'Sicurezza': 'Security',
    'Verifica in due passaggi per gli admin': 'Two-step verification for admins',
    'Verifica in due passaggi per gli utenti': 'Two-step verification for users',
    'Obbligatoria': 'Required', 'Facoltativa': 'Optional',
    'Uscita automatica dopo': 'Automatic sign-out after', '30 minuti': '30 minutes', '8 ore': '8 hours', '7 giorni': '7 days',
    'Conferma con password per azioni critiche': 'Password confirmation for critical actions',
    'Azioni critiche: fermare portafogli, mettere in pausa o riavviare il motore, eliminare utenti, passare ai soldi veri.': 'Critical actions: stopping portfolios, pausing or restarting the engine, deleting users, switching to real money.',
    'Impostazioni salvate (solo nella demo).': 'Settings saved (demo only).',
    'Messaggio di prova inviato su Telegram.': 'Test message sent on Telegram.',

    // Barra e messaggi della demo
    'Demo cliccabile': 'Clickable demo',
    'dati finti, nessun ordine vero': 'fake data, no real orders',
    'Charter': 'Charter',
    'Roadmap': 'Roadmap',
    'Pagina non inclusa nella demo.': 'Page not included in the demo.',
    'Nella versione vera chiede conferma; nella demo non elimina nulla.': 'The real version asks for confirmation; the demo deletes nothing.',
    'Limiti salvati (solo nella demo).': 'Limits saved (demo only).',
    'Backtest avviato: ecco un report già finito.': 'Backtest started: here is a finished report.',
    'Marco sospeso: strategie ferme, accesso bloccato.': 'Marco suspended: strategies stopped, login blocked.',
    'Marco riattivato.': 'Marco reactivated.',
    'Portafoglio fermato, posizioni lasciate aperte. Avviso Telegram inviato.': 'Portfolio stopped, positions left open. Telegram alert sent.',
    'Portafoglio fermato, posizioni chiuse al prezzo di mercato. Avviso Telegram inviato.': 'Portfolio stopped, positions closed at market price. Telegram alert sent.',
    'Tutti i portafogli fermati. Avvisi Telegram inviati agli utenti.': 'All portfolios stopped. Telegram alerts sent to users.',
    'Motore in pausa: nessuna nuova operazione.': 'Engine paused: no new trades.',
    'Motore ripreso.': 'Engine resumed.',
    'Nella versione vera chiede conferma, poi spegne e riaccende il motore.': 'The real version asks for confirmation, then turns the engine off and on.',
    'Connessione provata: risponde.': 'Connection tested: it responds.',
    'Il dettaglio della strategia A non è ancora disegnato: la demo mostra la B.': 'Strategy A detail is not designed yet: the demo shows B.',
    'Strategia non più disponibile per i nuovi portafogli.': 'Strategy no longer available for new portfolios.',
    'Strategia di nuovo disponibile.': 'Strategy available again.',
    'Nella demo si vede solo il dettaglio di Marco.': 'The demo only shows the detail for Marco.',
    'Nella demo si vede solo il dettaglio di "Futures principale".': 'The demo only shows the detail for "Main futures".',
    'Nella demo si vede solo il report di ieri alle 18:40.': 'The demo only shows the report from yesterday at 18:40.'
  };

  var page = document.documentElement.getAttribute('data-page') || '';
  var lang = pickLang();

  function pickLang() {
    var q = new URLSearchParams(location.search).get('lang');
    if (q === 'it' || q === 'en') return q;
    try { var s = localStorage.getItem('roadmap-lang'); if (s === 'it' || s === 'en') return s; } catch (e) {}
    return (navigator.language || 'it').toLowerCase().indexOf('it') === 0 ? 'it' : 'en';
  }

  // Numeri all'inglese: "1.234,5 %" -> "1,234.5%", "2.000 €" -> "€2,000".
  var NUM = /^([−+]?)([\d.]+(?:,\d+)?)(\s?%|\s?€|k)?$/;
  function num(it) {
    var m = it.match(NUM);
    if (!m) return null;
    var n = m[2].replace(/\./g, '#').replace(',', '.').replace(/#/g, ',');
    var unit = (m[3] || '').trim();
    if (unit === '€') return m[1] + '€' + n;
    return m[1] + n + unit;
  }
  function tr(it) {
    if (lang !== 'en') return it;
    var k = it.trim();
    if (!k) return it;
    var en = EN[k] || num(k);
    if (en == null) return it;
    return it.replace(k, en);
  }

  // Traduzione di tutti i nodi di testo e di alcuni attributi; l'originale resta su __it.
  function translateTree(root) {
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) {
        var p = n.parentNode && n.parentNode.nodeName;
        return p === 'SCRIPT' || p === 'STYLE' ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
      }
    });
    var n;
    while ((n = walker.nextNode())) {
      if (n.__it === undefined) n.__it = n.nodeValue;
      n.nodeValue = tr(n.__it);
    }
    root.querySelectorAll('[placeholder],[aria-label]').forEach(function (el) {
      ['placeholder', 'aria-label'].forEach(function (a) {
        if (!el.hasAttribute(a)) return;
        var key = '__it_' + a;
        if (el[key] === undefined) el[key] = el.getAttribute(a);
        el.setAttribute(a, tr(el[key]));
      });
    });
    root.querySelectorAll('input[value]').forEach(function (el) {
      if (el.__itv === undefined) el.__itv = el.value;
      el.value = tr(el.__itv);
    });
  }

  // Cambia il testo di un elemento partendo dall'italiano, poi lo traduce.
  function setText(el, it) {
    el.textContent = '';
    var t = document.createTextNode(it);
    t.__it = it;
    t.nodeValue = tr(it);
    el.appendChild(t);
  }
  function itOf(el) {
    var out = '';
    el.childNodes.forEach(function (c) { out += c.nodeType === 3 ? (c.__it !== undefined ? c.__it : c.nodeValue) : itOf(c); });
    return out.trim();
  }

  // Barra della demo
  var css = document.createElement('style');
  css.textContent =
    '#demo-bar{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px}' +
    '#demo-bar .grow{flex:1 1 auto}' +
    '#demo-bar a.dl{color:inherit;font-weight:600;text-decoration:none;border:1px solid currentColor;border-radius:999px;padding:2px 10px;opacity:.9}' +
    '#demo-bar a.dl:hover{opacity:1}' +
    '#demo-bar .lang{display:inline-flex;border:1px solid currentColor;border-radius:999px;overflow:hidden}' +
    '#demo-bar .lang button{border:0;background:transparent;color:inherit;font:inherit;font-size:.8rem;font-weight:700;padding:2px 10px;cursor:pointer}' +
    '#demo-bar .lang button[aria-pressed="true"]{background:var(--draft);color:var(--card)}' +
    '.demo-toast{position:fixed;left:50%;bottom:24px;transform:translateX(-50%) translateY(20px);opacity:0;max-width:calc(100% - 32px);' +
    'background:var(--text);color:var(--bg);padding:10px 16px;border-radius:10px;font-size:.9rem;box-shadow:0 8px 24px rgba(0,0,0,.2);' +
    'transition:opacity .2s,transform .2s;z-index:50;pointer-events:none}' +
    '.demo-toast.on{opacity:1;transform:translateX(-50%) translateY(0)}' +
    'tr[data-go]{cursor:pointer} tr[data-go]:hover td{background:var(--draft-bg)}' +
    '.card[data-go]{cursor:pointer} .card[data-go]:hover{border-color:var(--accent)}' +
    '.toggle{cursor:pointer;user-select:none}' +
    '.alert .pill{flex:none;align-self:flex-start}.app>main{min-width:0}.card{min-width:0;overflow-x:auto}' +
    '@media (max-width:900px){.app{grid-template-columns:minmax(0,1fr)}aside,nav{min-width:0}}' +
    '@media (prefers-reduced-motion:reduce){.demo-toast{transition:none}}';
  document.head.appendChild(css);

  var bar = document.getElementById('demo-bar');
  if (bar) {
    bar.innerHTML =
      '<span class="grow"><b>Demo cliccabile</b> · <span>dati finti, nessun ordine vero</span></span>' +
      '<a class="dl" href="../charter/">Charter</a>' +
      '<a class="dl" href="../">Roadmap</a>' +
      '<span class="lang" role="group" aria-label="Lingua / Language"><button type="button" data-lang="it">IT</button><button type="button" data-lang="en">EN</button></span>';
    bar.querySelectorAll('.lang button').forEach(function (b) {
      b.addEventListener('click', function () {
        lang = b.getAttribute('data-lang');
        try { localStorage.setItem('roadmap-lang', lang); } catch (e) {}
        apply();
      });
    });
  }

  var toastEl, toastTimer;
  function toast(it) {
    if (!toastEl) {
      toastEl = document.createElement('div');
      toastEl.className = 'demo-toast';
      toastEl.setAttribute('role', 'status');
      document.body.appendChild(toastEl);
    }
    setText(toastEl, it);
    toastEl.classList.add('on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove('on'); }, 2800);
  }

  function setPill(pill, cls, it) {
    pill.className = 'pill ' + cls;
    pill.removeAttribute('style');
    var dot = pill.querySelector('.dot');
    pill.textContent = '';
    if (dot) pill.appendChild(dot);
    var s = document.createElement('span');
    setText(s, it);
    pill.appendChild(s);
  }

  function go(el, href) { el.setAttribute('data-go', href); }
  document.addEventListener('click', function (e) {
    var g = e.target.closest('[data-go]');
    if (g && !e.target.closest('a,button,select,input,label')) {
      var to = g.getAttribute('data-go');
      if (to.charAt(0) === '!') toast(to.slice(1)); else location.href = to;
    }
  });

  // Link non ancora disegnati
  document.querySelectorAll('a[href="#"]').forEach(function (a) {
    a.addEventListener('click', function (e) { e.preventDefault(); if (!a.hasAttribute('data-custom')) toast('Pagina non inclusa nella demo.'); });
  });

  function buttons(it) {
    return Array.prototype.filter.call(document.querySelectorAll('button.btn'), function (b) { return itOf(b) === it; });
  }
  function on(it, fn) { buttons(it).forEach(function (b) { b.addEventListener('click', function () { fn(b); }); }); }

  // Interazioni per pagina
  if (page === 'panoramica') {
    var kpis = document.querySelectorAll('.grid4 .card');
    if (kpis[0]) go(kpis[0], 'utenti.html');
    if (kpis[1]) go(kpis[1], 'portafogli.html');
    if (kpis[2]) go(kpis[2], 'strategie.html');
    var cards = document.querySelectorAll('main > .card');
    var last = cards[cards.length - 1];
    if (last) last.querySelectorAll('tbody tr').forEach(function (tr) { go(tr, 'portafogli.html'); });
  }

  if (page === 'utenti') {
    document.querySelectorAll('.split > .card:first-child tbody tr').forEach(function (tr) {
      if (!tr.classList.contains('sel')) go(tr, '!Nella demo si vede solo il dettaglio di Marco.');
    });
    on('Sospendi', function (b) {
      var detail = b.closest('.card');
      var pill = detail.querySelector('.field .pill');
      var row = document.querySelector('tr.sel .pill');
      var suspended = itOf(b) === 'Sospendi';
      [pill, row].forEach(function (p) { if (p) setPill(p, suspended ? 'bad' : 'ok', suspended ? 'sospeso' : 'attivo'); });
      setText(b, suspended ? 'Riattiva' : 'Sospendi');
      toast(suspended ? 'Marco sospeso: strategie ferme, accesso bloccato.' : 'Marco riattivato.');
    });
    on('Elimina utente', function () { toast('Nella versione vera chiede conferma; nella demo non elimina nulla.'); });
  }

  if (page === 'strategie') {
    var strats = document.querySelectorAll('.strat');
    if (strats[0]) go(strats[0], '!Il dettaglio della strategia A non è ancora disegnato: la demo mostra la B.');
    document.querySelectorAll('.toggle').forEach(function (t) {
      t.addEventListener('click', function (e) {
        e.stopPropagation();
        var sw = t.querySelector('.sw');
        var off = !sw.classList.contains('off');
        sw.classList.toggle('off', off);
        var label = Array.prototype.filter.call(t.childNodes, function (c) { return c.nodeType === 3; })[0];
        if (label) { label.__it = off ? 'non disponibile' : 'disponibile'; label.nodeValue = tr(label.__it); }
        toast(off ? 'Strategia non più disponibile per i nuovi portafogli.' : 'Strategia di nuovo disponibile.');
      });
    });
    var perf = document.querySelector('.split .card tbody');
    if (perf) perf.querySelectorAll('tr').forEach(function (tr) { go(tr, 'portafogli.html'); });
    document.querySelectorAll('a[href="#"]').forEach(function (a) {
      a.setAttribute('data-custom', '');
      a.addEventListener('click', function () { toast('Nella demo si vede solo il report di ieri alle 18:40.'); setTimeout(function () { location.href = 'backtest.html'; }, 1200); });
    });
    on('Salva limiti', function () { toast('Limiti salvati (solo nella demo).'); });
    on('Lancia backtest', function () {
      toast('Backtest avviato: ecco un report già finito.');
      setTimeout(function () { location.href = 'backtest.html'; }, 1400);
    });
  }

  if (page === 'portafogli') {
    var box = document.getElementById('stop-confirm');
    var title = document.getElementById('stop-title');
    var text = document.getElementById('stop-text');
    var all = false;
    document.querySelectorAll('.split > .card:first-child tbody tr').forEach(function (tr) {
      if (!tr.classList.contains('sel')) go(tr, '!Nella demo si vede solo il dettaglio di "Futures principale".');
    });
    function openBox(isAll) {
      all = isAll;
      setText(title, isAll ? 'Fermare tutti i 6 portafogli attivi?' : 'Fermare "Futures principale" di Andrea?');
      setText(text, isAll ? 'Le strategie di tutti gli utenti smettono di aprire nuove operazioni. Cosa fare con le 6 posizioni aperte?'
        : 'Le strategie smettono di aprire nuove operazioni. Cosa fare con le 2 posizioni aperte?');
      box.hidden = false;
      box.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
    on('Ferma tutto il portafoglio', function () { openBox(false); });
    on('Ferma tutti i portafogli', function () { openBox(true); });
    on('Annulla', function () { box.hidden = true; });
    on('Ferma', function () {
      var close = box.querySelectorAll('input[type=radio]')[1].checked;
      box.hidden = true;
      var rows = all ? document.querySelectorAll('.split > .card:first-child tbody tr') : document.querySelectorAll('tr.sel');
      rows.forEach(function (tr) { var p = tr.querySelector('.pill'); if (p) setPill(p, 'bad', 'fermo'); });
      var detail = box.closest('.card');
      var tables = detail.querySelectorAll('table');
      if (tables[0]) tables[0].querySelectorAll('.pill').forEach(function (p) { setPill(p, 'bad', 'ferma'); });
      if (close && tables[1]) tables[1].querySelectorAll('tr').forEach(function (tr) { var c = tr.querySelectorAll('td')[1]; if (c) setText(c, 'chiusa adesso'); });
      toast(all ? 'Tutti i portafogli fermati. Avvisi Telegram inviati agli utenti.'
        : close ? 'Portafoglio fermato, posizioni chiuse al prezzo di mercato. Avviso Telegram inviato.'
        : 'Portafoglio fermato, posizioni lasciate aperte. Avviso Telegram inviato.');
    });
  }

  if (page === 'motore') {
    var pill = document.getElementById('engine-pill');
    var state = document.getElementById('engine-state');
    var pbox = document.getElementById('pause-confirm');
    var pauseBtn = buttons('Metti in pausa')[0];
    var paused = false;
    on('Metti in pausa', function (b) {
      if (paused) {
        paused = false;
        pill.className = 'pill ok';
        setText(state, 'attivo');
        setText(b, 'Metti in pausa');
        toast('Motore ripreso.');
        return;
      }
      pbox.hidden = false;
      pbox.scrollIntoView({ behavior: 'smooth', block: 'center' });
    });
    on('Annulla', function () { pbox.hidden = true; });
    on('Conferma pausa', function () {
      var r = pbox.querySelectorAll('input[type=radio]');
      var choice = r[1].checked ? 1 : r[2].checked ? 2 : 0;
      pbox.hidden = true;
      paused = true;
      pill.className = 'pill warn';
      setText(state, 'in pausa');
      if (pauseBtn) setText(pauseBtn, 'Riprendi');
      toast(['Motore in pausa: le uscite delle posizioni aperte restano gestite.',
        'Motore in pausa: posizioni chiuse al prezzo di mercato.',
        'Motore in pausa: posizioni lasciate aperte senza toccarle.'][choice]);
    });
    on('Riavvia', function () { toast('Nella versione vera chiede conferma, poi spegne e riaccende il motore.'); });
    on('Prova', function () { toast('Connessione provata: risponde.'); });
  }

  if (page === 'registro') {
    var tabs = document.querySelectorAll('.tab');
    var map = { 'Tutti': '', 'Sistema': 'Sistema', 'Persone': 'Persona', 'Trading': 'Trading' };
    tabs.forEach(function (t) {
      t.style.cursor = 'pointer';
      t.addEventListener('click', function () {
        tabs.forEach(function (x) { x.classList.remove('on'); });
        t.classList.add('on');
        var want = map[itOf(t).replace(/[\d.]+$/, '').trim()] || '';
        document.querySelectorAll('tbody tr').forEach(function (tr) {
          if (tr.classList.contains('day')) return;
          var ty = tr.querySelector('.type');
          tr.hidden = !!want && ty && itOf(ty) !== want;
        });
      });
    });
    on('Esporta CSV', function () { toast('Nella versione vera scarica gli eventi filtrati in CSV.'); });
    on('Carica altri', function () { toast('Nella demo ci sono solo gli eventi di oggi e di ieri.'); });
  }

  if (page === 'impostazioni') {
    on('Salva', function () { toast('Impostazioni salvate (solo nella demo).'); });
    on('Invia prova', function () { toast('Messaggio di prova inviato su Telegram.'); });
  }

  var itTitle = document.title;
  function apply() {
    document.documentElement.lang = lang;
    translateTree(document.body);
    document.title = lang === 'en'
      ? itTitle.replace(/^Admin · (.*) \(demo\)$/, function (_, p) { return 'Admin · ' + (EN[p] || ({ 'Dettaglio backtest': 'Backtest detail' })[p] || p) + ' (demo)'; })
      : itTitle;
    if (bar) bar.querySelectorAll('.lang button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-lang') === lang)); });
  }
  apply();
})();
