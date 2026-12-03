# Architettura del frontend

Stato: **librerie decise** il 29 novembre 2026, un punto alla volta; struttura delle cartelle e grafico delle candele decisi il 2 dicembre 2026.

Questo documento fissa le librerie del frontend React. La base c'è già nella cartella `frontend/`: **React 19**, **TypeScript** e **Vite**.

## Principi

1. **I dati del server stanno in un solo posto.** Tutto quello che arriva dall'API passa da TanStack Query, che gestisce cache, caricamento, errori e aggiornamenti. Le pagine non copiano questi dati altrove.
2. **Tutto tipizzato, come nel backend.** Percorsi delle pagine, dati dell'API e chiavi dei testi sono controllati da TypeScript: un errore si vede quando si compila, non quando si apre la pagina.
3. **Il contratto è l'API del backend.** I tipi si generano dallo schema OpenAPI di FastAPI. Prima che il backend sia pronto, le pagine possono usare dati finti serviti da MSW sullo stesso contratto.
4. **Interfaccia pulita, senza icone decorative**, come le bozze della [demo](https://pittalavito.github.io/trader-slave-v2/demo/panoramica.html).
5. **Fuso orario solo qui.** Il backend lavora in UTC; date e ore si mostrano nel fuso di chi guarda.

## Librerie

| Area | Scelta | Perché | Alternative scartate |
| --- | --- | --- | --- |
| Navigazione tra le pagine | **TanStack Router** ✅ | Percorsi e parametri tipizzati: un link a una pagina che non esiste non compila. Funziona anche su GitHub Pages | React Router |
| Dati dall'API | **TanStack Query** ✅ | Cache, ricarica automatica, stati di caricamento ed errore; dopo un comando (pausa, stop) invalida i dati da ricaricare | SWR; fetch a mano |
| Stato locale | **Nessuna libreria** ✅ | Utente collegato, lingua e tema in un contesto React; filtri e schede nell'indirizzo della pagina tramite il router, così si possono condividere | Zustand; Redux Toolkit |
| Componenti e stile | **Mantine** ✅ | Tabelle, moduli, finestre e date pronti, tema chiaro e scuro incluso: il minimo codice nostro | shadcn/ui + Tailwind; MUI |
| Grafici finanziari | **Lightweight Charts** (TradingView) ✅ | Fatta per le candele: fluida anche su anni di dati, mostra entrate e uscite sul prezzo e la curva del capitale | ECharts |
| Grafici semplici | **Mantine Charts** ✅ | Barre e torte con lo stesso stile delle pagine | |
| Tipi dell'API | **openapi-typescript** + **openapi-fetch** ✅ | Tipi generati dallo schema OpenAPI e un client minimo tipizzato; le chiamate si scrivono dentro TanStack Query. Se il backend cambia un campo, il frontend non compila finché non si sistema | Orval; tipi scritti a mano |
| Italiano e inglese | **react-i18next** ✅ | Testi in un file per lingua, chiavi controllate da TypeScript, formati di date, numeri e plurali | Lingui; dizionario nostro |
| Tema chiaro e scuro | **Mantine** ✅ | Già incluso nei componenti, con la scelta automatica dal sistema | |
| Stile del codice | **Biome** ✅ | Controlli e formattazione in un solo strumento veloce, come ruff nel backend | ESLint + Prettier |
| Test | **Vitest** + **Testing Library**, **MSW** per i dati finti ✅ | Vitest usa la configurazione di Vite che c'è già; MSW serve sia ai test sia allo sviluppo senza backend | |

## Struttura delle cartelle

Decisa il 2 dicembre 2026: **una cartella per area**, come i moduli del backend.

| Cartella | Contiene |
| --- | --- |
| `src/<area>/` (`auth/`, `market/`, poi `portfolios/`…) | Chiamate all'API (query e comandi di TanStack Query) e componenti di quell'area |
| `src/pages/` | Solo pagine sottili legate ai percorsi, che mettono insieme i componenti delle aree |
| `src/shared/` | Cose comuni a più aree: formati di date e numeri, grafico delle candele, pulsante con conferma |
| `src/api/` | Client tipizzato e tipi generati dallo schema OpenAPI |
| `src/translations/` | Testi in italiano e inglese |

## Pagine a schede

Una pagina con più parti usa le schede di Mantine in alto e tiene nell'indirizzo la scheda aperta, i filtri e la posizione del grafico (per esempio `/market-data?tab=chart&market=7&timeframe=1h`), così una vista si riapre o si condivide. I valori dell'indirizzo si leggono in un solo punto per area (`market/search.ts`): quelli sconosciuti vengono ignorati. Il menu a sinistra (`pages/MainNav.tsx`) elenca già tutte le pagine finali; quelle non ancora fatte restano grigie.

## Grafico delle candele

Lightweight Charts in `src/shared/CandleChart.tsx`; i dati arrivano **a pezzi mentre si scorre**: 2.000 candele per richiesta, prima o dopo un orario, con `useInfiniteQuery`. Restano caricati al massimo 10 pezzi, così anche 5 anni a 1 minuto non pesano in memoria. Dove mancano candele il frontend aggiunge barre vuote, altrimenti il grafico accosterebbe le candele e il buco non si vedrebbe. Il funding dei perpetui sta in un riquadro sotto le candele, con lo stesso asse dei tempi.

## Ancora da decidere

Si decidono quando la fase riparte, sempre un punto alla volta:

- pubblicazione su GitHub Pages con dati finti, prima del backend (percorso base `/trader-slave-v2/` e indirizzi che funzionano senza server).
