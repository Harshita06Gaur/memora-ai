import logging
import os

import streamlit as st
from dotenv import load_dotenv

from core.chunking import chunk_pages
from core.embeddings import EmbeddingModel
from core.ingestion import extract_pages
from core.identifiers import make_document_id
from core.llm import generate_answer
from core.retrieval import build_retrieval_query, retrieve
from core.vector_store import VectorStore

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("memora")
st.set_page_config(page_title="MEMORA AI", page_icon="🧠", layout="wide")

INDEX_DIR = "vector_db"
MAX_FILE_SIZE_MB = 20
os.makedirs(INDEX_DIR, exist_ok=True)


@st.cache_resource
def load_embedder():
    return EmbeddingModel()


@st.cache_resource
def load_store():
    return VectorStore(INDEX_DIR)


st.title("🧠 MEMORA AI")
st.caption("Your personal knowledge, searchable through AI.")
st.caption("Local single-user MVP · Retrieved passages are sent to the configured Groq model for answer generation.")

with st.sidebar:
    st.header("Knowledge library")
    uploads = st.file_uploader(
        "Add documents",
        type=["pdf", "txt", "docx"],
        accept_multiple_files=True,
        help=f"PDF, DOCX and TXT files up to {MAX_FILE_SIZE_MB} MB each.",
    )

    if st.button("Process uploaded documents", type="primary", use_container_width=True):
        if not uploads:
            st.warning("Choose at least one document first.")
        else:
            valid_uploads = [
                file for file in uploads
                if file.size <= MAX_FILE_SIZE_MB * 1024 * 1024
            ]
            for file in uploads:
                if file.size > MAX_FILE_SIZE_MB * 1024 * 1024:
                    st.error(f"{file.name} exceeds the {MAX_FILE_SIZE_MB} MB limit.")

            if valid_uploads:
                try:
                    with st.spinner("Loading embedding model..."):
                        embedder = load_embedder()
                    store = load_store()
                    added = 0
                    progress = st.progress(0)
                    for i, uploaded in enumerate(valid_uploads):
                        try:
                            file_bytes = uploaded.getvalue()
                            file_id = make_document_id(file_bytes)
                            if store.has_document(file_id):
                                st.info(f"Skipped {uploaded.name}: this exact file is already indexed.")
                                progress.progress((i + 1) / len(valid_uploads))
                                continue
                            pages = extract_pages(uploaded.name, file_bytes)
                            records = chunk_pages(
                                pages,
                                uploaded.name,
                                include_page=uploaded.name.lower().endswith(".pdf"),
                                document_id=file_id,
                            )
                            if not records:
                                st.warning(f"No readable text found in {uploaded.name}.")
                                continue
                            texts = [record["text"] for record in records]
                            metadata = [record["metadata"] for record in records]
                            vectors = embedder.encode(texts)
                            store.add(texts, vectors, metadata)
                            added += len(texts)
                        except Exception as exc:
                            logger.exception("Document processing failed for %s", uploaded.name)
                            st.error(f"Could not process {uploaded.name} ({type(exc).__name__}). Check the terminal log for details.")
                        progress.progress((i + 1) / len(valid_uploads))
                    store.save()
                    if added:
                        st.success(f"Indexed {added} text chunks from new documents.")
                    else:
                        st.info("No new text chunks were indexed.")
                except Exception as exc:
                    logger.exception("Document batch processing failed")
                    st.error(f"Document processing failed ({type(exc).__name__}). Check the terminal log for details.")

    st.divider()
    st.caption("Supported formats: PDF, DOCX and TXT · 20 MB per file")
    try:
        current_store = load_store()
        st.metric("Indexed documents", current_store.document_count())
        st.metric("Indexed chunks", current_store.chunk_count())
    except Exception as exc:
        logger.exception("Could not load the local vector index")
        st.error(f"The local index could not be loaded ({type(exc).__name__}). Check the terminal log.")
    if st.button("Clear knowledge index", use_container_width=True):
        try:
            load_store().clear()
            st.session_state.messages = []
            st.success("Knowledge index and current chat cleared.")
        except Exception as exc:
            logger.exception("Could not clear the local vector index")
            st.error(f"Could not clear the index ({type(exc).__name__}). Check the terminal log.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("sources"):
            with st.expander("Retrieved sources"):
                for src in message["sources"]:
                    page = f", page {src['page']}" if src.get("page") else ""
                    st.markdown(f"- **{src['source']}**{page} — chunk {src['chunk']}")

question = st.chat_input("Ask something about your documents...")
if question and question.strip():
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        sources = []
        try:
            store = load_store()
            if store.is_empty():
                answer = "Your knowledge library is empty. Upload and process at least one document first."
            elif not os.getenv("GROQ_API_KEY"):
                answer = "GROQ_API_KEY is missing. Add it to your .env file and restart the app."
            else:
                with st.spinner("Searching your knowledge..."):
                    embedder = load_embedder()
                    retrieval_query = build_retrieval_query(
                        question, st.session_state.messages[:-1]
                    )
                    query_vector = embedder.encode([retrieval_query])
                    results = retrieve(store, query_vector, top_k=5)
                    answer = generate_answer(
                        question, results, st.session_state.messages[:-1]
                    )
                    sources = [item["metadata"] for item in results]
        except Exception as exc:
            logger.exception("Answer generation failed")
            answer = (
                "I hit an error while answering. Check your API key, network "
                f"connection and terminal logs. Details: `{type(exc).__name__}`."
            )
        st.markdown(answer)
        if sources:
            with st.expander("Retrieved sources"):
                for src in sources:
                    page = f", page {src['page']}" if src.get("page") else ""
                    st.markdown(f"- **{src['source']}**{page} — chunk {src['chunk']}")
    st.session_state.messages.append({
        "role": "assistant", "content": answer, "sources": sources
    })
