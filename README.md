# core_ai_libraries

[![GitHub Profile](https://img.shields.io/badge/GitHub-Profilo-black?logo=github)](https://github.com/OlenaNov)         [![Apri in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/drive/1iy_Swal5jgLnyeLdC_jgB9ZppmyLdDUO?usp=sharing)


# Sistema RAG didattico in Python

Progetto modulare che riprende gli esercizi della lezione e integra un provider locale di hashing e il provider Gemini Embedding 2.

## Struttura

```text
rag_system/
├── data/                       # Documenti di esempio in italiano
├── src/rag_app/
│   ├── chunking.py             # Suddivisione in chunk
│   ├── cli.py                  # Interfaccia terminale
│   ├── config.py               # Configurazione tipizzata
│   ├── document_loader.py      # Scansione e lettura UTF-8
│   ├── embeddings.py           # Provider, batch, contatore e cache
│   ├── exceptions.py           # Eccezioni applicative
│   ├── generation.py           # Risposta estrattiva con fonti
│   ├── index_store.py          # Persistenza dell'indice
│   ├── indexing.py             # Fase di indicizzazione
│   ├── logging_config.py       # Logging JSON
│   ├── models.py               # Modelli tipizzati
│   ├── pipeline.py             # Coordinamento dell'applicazione
│   ├── retrieval.py            # Ricerca per similarità coseno
│   └── text_processing.py      # Normalizzazione e metadati
├── tests/
├── .env.example
├── requirements.txt
└── main.py
```

## Installazione

```bash
python -m venv .venv
```

Windows CMD:

```cmd
.venv\Scripts\activate
```

Installare le dipendenze:

```bash
pip install -r requirements.txt
```

Copiare `.env.example` in `.env` e inserire la propria chiave `GEMINI_API_KEY` solo se si sceglie Gemini. Non condividere mai il file `.env` e non inserirlo in Git.

## Fase 1 — Indicizzazione

1. Scansione ricorsiva dei file `.txt` e `.md`.
2. Lettura UTF-8 e normalizzazione Unicode/spazi.
3. Rimozione delle righe ripetute.
4. Estrazione e validazione di titolo, versione e data.
5. Generazione dell'ID deterministico e dell'impronta SHA-256.
6. Chunking con limite massimo di caratteri.
7. Validazione preventiva di tutti i chunk del batch.
8. Creazione degli embedding e verifica della dimensione.
9. Salvataggio dell'indice e della cache persistente.

## Fase 2 — Interrogazione

10. Validazione e normalizzazione della domanda.
11. Creazione dell'embedding della query.
12. Calcolo della similarità coseno.
13. Ranking e selezione dei migliori chunk (`top_k`).
14. Composizione del contesto e della risposta estrattiva.
15. Restituzione delle fonti e dei punteggi.

## Modalità offline (hashing)

Non richiede chiavi API:

```bash
python main.py index --embedding-provider hash
python main.py query "Entro quanti giorni posso restituire un prodotto?" --embedding-provider hash
```

Il provider hashing riprende l'esercizio con `hashlib`, `math` e `re`. È deterministico, ma non è semanticamente equivalente a un modello di embedding.

## Modalità Gemini Embedding 2

Dopo aver configurato `.env`:

```bash
python main.py index --embedding-provider gemini --embedding-dimension 768
python main.py query "Entro quanti giorni posso restituire un prodotto?" --embedding-provider gemini --embedding-dimension 768
```

La stessa configurazione (provider, modello e dimensione) deve essere usata sia per indicizzare sia per interrogare. Gemini Embedding 2 usa il formato documento `title: {title} | text: {chunk}` e il formato query `task: question answering | query: {question}`. Il modello supporta dimensioni 768, 1536 e 3072 e normalizza automaticamente anche le dimensioni ridotte.

La documentazione ufficiale raccomanda il prefisso di task nel testo per Gemini Embedding 2; non si usa `task_type` nella configurazione con questo modello.

## Batch, chiamate e cache

`EmbeddingService.embed_batch()` controlla prima tutti i chunk. Se anche un solo chunk è vuoto o non valido, solleva `ValueError` prima di eseguire richieste al provider. Il contatore registra le chiamate effettive non servite dalla cache. La cache JSON evita di pagare/ripetere embedding già calcolati, anche tra esecuzioni diverse, se provider, modello, dimensione, ruolo, titolo e testo coincidono.

## Test

```bash
python -m unittest discover -s tests -v
```

## Limiti e prossime evoluzioni

La generazione è per ora estrattiva: restituisce passaggi recuperati e fonti, senza fingere che sia stato chiamato un LLM generativo. In una fase successiva si può aggiungere un modello generativo, Qdrant, valutazione retrieval, gestione versioni dell'indice e osservabilità. Il provider hash e Gemini non devono essere mescolati nello stesso indice.

Riferimento API: https://ai.google.dev/gemini-api/docs/embeddings
