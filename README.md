# Coda articoli del blog

Ramo di servizio, non pubblicato. Ogni cartella `coda/AAAA-MM-GG-slug/` contiene un articolo pronto
(pagina in `blog/<slug>/`, immagini in `assets/blog/<slug>/`, miniatura in `assets/blog/thumbs/`, `meta.json`).
Il venerdì l'automazione `.github/workflows/pubblica-coda.yml` del ramo main mette online gli articoli
la cui data (domenica) cade entro i 3 giorni successivi.

Regola della coda: per inserire un articolo nuovo in una domenica, si rinomina la cartella dell'articolo
previsto con una data dopo l'ultimo in coda e si aggiunge la cartella nuova con quella data.
