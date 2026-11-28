# MEMORA AI — Personal RAG Assistant

MEMORA is a local-data-first document question-answering application. Add PDF, DOCX and TXT files, ask natural-language questions, and receive answers grounded in semantically retrieved document passages.

> **Project status:** MVP implementation. Run the tests and complete the manual demo checklist below before describing the app as fully verified.

## Core capabilities

- Ingest multiple PDF, DOCX and TXT files (20 MB per file in the UI).
- Extract PDF text page-by-page; DOCX paragraphs and tables are extracted; TXT is treated as one logical source.
- Split text into overlapping chunks and retain source metadata, including PDF page and a SHA-256 file-content identifier.
- Skip re-indexing an exact file whose content hash is already in the index.
- Add lightweight follow-up query enrichment so short questions such as "what about its dataset?" include the previous user question during retrieval.
- Show counts of indexed documents and chunks.
- Generate normalized embeddings with `sentence-transformers/all-MiniLM-L6-v2`.
- Retrieve relevant passages using FAISS inner-product search (cosine similarity for normalized vectors).
- Generate context-grounded responses through the Groq API.
- Show retrieved source filename, page (for PDF) and chunk number.
- Keep a short conversation window in Streamlit session state and use a bounded history heuristic for follow-up retrieval.
- Persist the FAISS index and chunk metadata locally between app restarts.

## Architecture

```text
PDF / DOCX / TXT
       |
       v
core/ingestion.py  -> page-aware text extraction
       |
       v
core/chunking.py   -> overlapping chunks + source metadata
       |
       v
core/embeddings.py -> Sentence Transformers vectors
       |
       v
core/vector_store.py -> FAISS index + JSON metadata
       |
User question -> query embedding -> core/retrieval.py
                                      |
                                      v
                              retrieved passages
                                      |
                                      v
                                core/llm.py
                                      |
                                      v
                       grounded answer + source references
```

## Technology stack

| Layer | Technology |
|---|---|
| Language | Python |
| UI | Streamlit |
| LLM inference | Groq API |
| Embeddings | Sentence Transformers |
| Vector search | FAISS (`IndexFlatIP`) |
| PDF parsing | PyMuPDF |
| DOCX parsing | python-docx |
| Configuration | python-dotenv |

## Requirements

- Python 3.10+ (Python 3.11 recommended)
- Groq API key
- Internet access for package/model downloads and hosted LLM calls

## Setup — Windows (no code or configuration editing)

1. Install **Python 3.11** from https://www.python.org/downloads/ and select **Add Python to PATH**.
2. Get a Groq API key at https://console.groq.com/keys.
3. Extract the ZIP, open the `memora-ai` folder, and double-click **`setup_and_run.bat`**.
4. Paste your Groq key when prompted. The input is hidden. The script creates `.env`, installs dependencies, and launches MEMORA in your browser automatically.

For future launches, double-click **`run_memora.bat`**. You do not need to edit Python files or `.env` manually.

The first setup downloads packages and the embedding model and may take several minutes. Internet access is required. Keep `.env` private; it contains your API key and is excluded from Git.

## Setup — macOS / Linux

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create `.env` in the project folder with your own key:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=llama-3.3-70b-versatile
```

Then launch:

```bash
streamlit run app.py
```

## Run tests

```bash
python -m unittest discover -s tests -v
```

The tests cover chunking and overlap validation, page metadata, SHA-256 file identifiers, TXT/DOCX/PDF extraction, table extraction, follow-up query enrichment and retrieval threshold filtering. They do not test the live Groq API, downloaded embedding model, citation faithfulness, or end-to-end Streamlit UI flow. Two FAISS integration tests are included but are skipped when `faiss-cpu` is not installed; run them in the fully provisioned project environment.

## Manual demo checklist

1. Start the app and upload a small text-based PDF.
2. Upload a TXT or DOCX file as a second source.
3. Ask a question whose answer is explicitly present in one document.
4. Confirm the answer cites the correct filename and, for PDF, page and chunk.
5. Ask a question absent from all uploaded files; verify the assistant says it cannot find enough evidence.
6. Restart the app and verify the indexed documents remain searchable.
7. Clear the knowledge index and verify the app asks for documents again.

Use synthetic or non-sensitive sample documents for public demos.

## Evaluation ideas for a stronger portfolio project

Create 15–30 question/ground-truth pairs across a small test corpus. Track:
- **Recall@K:** whether a relevant chunk appears in the top K retrieved results.
- **MRR:** how highly the first relevant chunk is ranked.
- **Faithfulness:** whether answer claims are supported by retrieved passages.
- **Citation correctness:** whether cited source/page/chunk actually supports the answer.
- **Abstention quality:** whether unsupported questions are declined instead of guessed.

Report the test corpus size, K, evaluation method and measured results. Do not claim accuracy percentages without running a documented evaluation.

## Current limitations

- Groq is a hosted inference service: retrieved document passages are sent to the configured provider. Avoid uploading confidential or sensitive files unless that processing is acceptable.
- Original uploaded files are not permanently copied by the app; only extracted chunks and metadata are persisted in the local vector index.
- PDF citations identify the source page and chunk. DOCX/TXT citations identify the source and chunk without claiming a page number.
- Exact duplicate files are skipped by SHA-256 content hash. If an older index was created before document hashes were added, clear and rebuild it once to enable duplicate detection for those files.
- The UI still has no document-level delete, authentication, multi-user isolation, or encrypted index. The cached vector store is shared by the running Streamlit process; do not deploy this MVP as a multi-user service.
- Chat history is session-scoped and is not persisted across browser sessions.
- Scanned PDFs need OCR, which is not included.
- Retrieval threshold and chunk settings are baseline choices, not benchmark-optimized. Follow-up enrichment is a simple heuristic, not a full conversational query-rewriting model.
- Retrieved-source panels show which chunks were supplied to the LLM; generated inline citations are not independently validated against each answer claim.
- The app has not been security-audited or load-tested.

## Repository hygiene

- Keep `.env` out of Git; commit `.env.example` only.
- Do not commit personal documents, generated vector indexes, or virtual environments.
- Add screenshots of the running UI and a short demo GIF/video to the repository after testing.
- Include only measured evaluation results in the README and resume.

## Project structure

```text
memora-ai/
├── app.py
├── core/
│   ├── __init__.py
│   ├── ingestion.py
│   ├── identifiers.py
│   ├── chunking.py
│   ├── embeddings.py
│   ├── vector_store.py
│   ├── retrieval.py
│   └── llm.py
├── tests/
│   └── test_core.py
├── data/documents/
├── vector_db/
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Resume description

**MEMORA AI — Personal RAG Assistant**  
Built a document-grounded question-answering application using Python, Streamlit, Sentence Transformers, FAISS and Groq. Implemented PDF/DOCX/TXT ingestion, overlapping text chunking, semantic retrieval and context-grounded LLM responses with source metadata and page-aware PDF citations. Added local vector-index persistence, SHA-256 duplicate-file detection, follow-up retrieval enrichment and unit tests for ingestion, chunking and retrieval utilities.
