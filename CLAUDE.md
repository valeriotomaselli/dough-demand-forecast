# CLAUDE.md — Progetto 2: dough-demand-forecast

Le regole generali (come lavoriamo, lingua, stack, sicurezza) stanno nel `CLAUDE.md`
del workspace `carriera/`. Qui c'è solo quello che riguarda questo progetto.

## Il problema (raccontato da chi lavora in pizzeria)

L'impasto si prepara **in anticipo**: deve maturare almeno 24 ore. Ogni giorno il
pizzaiolo decide quanti panetti fare per i giorni successivi. Troppi → il giorno dopo
sono meno buoni da stendere e alla fine diventano pane o focaccia per il personale.
Troppo pochi → l'impasto finisce durante il servizio e una parte dei clienti se ne va.
Oggi la decisione si prende "a occhio".

## La soluzione

1. prevedere la **domanda giornaliera** di pizze, separata per **sala** e **asporto**,
   tenendo conto di giorno, stagione, meteo, partite, ponti, eventi e festività;
2. trasformare la previsione in una **decisione**: quanti panetti preparare oggi, data la
   scorta che c'è, con la logica del problema del giornalaio (newsvendor) adattata a una
   scorta che dura più giorni;
3. misurare il risultato in **euro**: panetti recuperati come pane + margine perso per
   esaurimento, contro il metodo attuale "a occhio";
4. mostrarlo in una **dashboard Streamlit** pubblicata online.

Pubblico del README: titolari e pizzaioli, recruiter, potenziali clienti.

## Nomi

- Repo GitHub e nome di distribuzione: **`dough-demand-forecast`**
- Nome di import Python: **`dough_forecast`**
- Cartella locale: `progetti/dough-demand-forecast`
- Il codice è **generico** (ADR 0002): parla di *preparazione* con durata e anticipo;
  il panetto è il primo esempio. Esempi, README e dashboard parlano di pizzeria.

## Stack

Python 3.12 (uv) · pandas · DuckDB · statsmodels (Poisson) · scikit-learn (boosting) ·
Streamlit · Plotly · pytest · ruff · `holidays` (calendario italiano) · Open-Meteo (meteo)

## Regole di dominio (verificale nei test)

**Impasto**
- Fatto il giorno D, si usa da D+1 (24 h, il momento migliore) fino a circa **70 h**
  (D+2, al limite D+3 se lavorato bene). Tra 24 e 48 h è più facile da stendere.
- Si usano prima i panetti più vecchi (FIFO).
- Il locale sceglie **quando** fa l'impasto (ADR 0013): **dopo il servizio** (conta i
  panetti rimasti) o **prima** (il frigo per domani è stimato, contando stasera come una
  serata piena). Il metodo tradizionale impasta nello stesso momento. Oltre la durata massima, i panetti diventano
  **pane o focaccia per il personale**: non sono buttati, ma il loro valore è basso.

**Quando l'impasto finisce**
- Il **60%** dei clienti rimasti senza pizza resta e ordina altro (antipasti, primi,
  secondi, fritti); il **40%** è vendita persa.
- Costo di un panetto che manca ≈ 0,40 × margine medio di una pizza (≈ 7,70 € nel
  progetto 1) ≈ **3 €**. Costo di un panetto in più: basso. A 48 h vale quanto a 24 h
  (il cliente non se ne accorge); a pane per il personale vale **mezzo costo** (≈ 0,07 €).

**Domanda (pizzeria a Roma, stessi volumi del progetto 1 nell'ultimo anno)**
- Asporto in un giorno normale: **5-10%** delle pizze.
- Fattori, in ordine di importanza:
  | Fattore | Sala | Asporto |
  |---|---|---|
  | Pioggia | −30% | +25% |
  | Partita importante **serale** (dalle 20:00; alle 18 quasi nulla) | −30% | +25% |
  | Molto freddo (minima ≤ 2 °C, ~10 giorni l'anno) | −20% feriali, −10% weekend | idem |
  | Ponte | −20/30% | −20/30% |
  | Evento bloccante in città (2-3 l'anno) | −20/30% | −20/30% |
- Festività: **31/12 e 15/8 poco lavoro**, **San Valentino di più**.
- La domanda è **censurata**: nei giorni in cui l'impasto finisce, le vendite registrate
  sono più basse della domanda vera.

**Metodo attuale "a occhio" (da battere)**
- Panetti da fare = **il massimo venduto nello stesso giorno della settimana nelle ultime
  3 settimane + circa 20 panetti per emergenza**, meno i panetti buoni avanzati
  (es. ultimi tre lunedì 28, 35, 31 → 55).
- I panetti si usano a 24 h e a 48 h (prima i più vecchi); a pane solo quelli che
  arriverebbero a 72 h.
- Risultato sui dati di esempio: ~9 giorni l'anno senza impasto (venerdì-domenica),
  ~720 panetti l'anno a pane/focaccia: ~100 € + ~230 € di margine perso.

## Milestone (spunta quando completata)

- [x] **M1 – Setup**: uv, struttura, ruff, pytest, CI con azioni fissate per SHA,
      Dependabot con cooldown, `main` protetto, repo GitHub pubblico
- [x] **M2 – Dati**: 3 anni (dic 2023 – nov 2026) sintetici ma coerenti: domanda per canale,
      vendite censurate, storico "a occhio", calendario (meteo reale, festività, ponti,
      partite ed eventi sintetici)
- [x] **M3 – Baseline**: previsioni semplici da battere (stesso giorno settimana scorsa,
      media mobile) e metriche
- [x] **M4 – Modello**: 2-3 alternative, confronto con la baseline (ADR)
- [x] **M5 – Decisione**: da domanda prevista a panetti da preparare (previsione × quantile
      degli errori veri; copertura 99,5% scelta in cucina simulata, ADR 0010)
- [x] **M6 – Valutazione**: un anno in euro contro "a occhio", mese per mese; due modalità
      secondo l'uso dell'avanzo (pane: mezzo costo; buttato: costo pieno + lavoro e
      smaltimento opzionali), copertura scelta in simulazione per entrambe (ADR 0011);
      curva della copertura per il cursore; previsioni salvate in CSV (ADR 0012)
- [x] **M7 – Dashboard e pubblicazione**: Streamlit (previsione di domani, panetti da fare,
      frigo per età e in scadenza, modalità pane/buttato, cursore "giorni senza impasto
      accettati in un anno"), "domani vero" con meteo Open-Meteo, IT/EN; README con
      screenshot e GIF, demo online (https://dough-demand-forecast.streamlit.app/), post
      LinkedIn e thread X programmati per il 2026-12-15

## Note per Claude

- I dati reali li metto io in `data/raw/`: non leggerli né copiarli in file tracciati da
  git senza chiedere. Per lo sviluppo usa `data/sample/`.
- Dopo ogni milestone: aggiorna la checklist qui sopra, la `ROADMAP.md` del workspace e
  il diario.
- In futuro: generalizzare **entrambi i progetti** alla ristorazione (non solo pizzeria).
