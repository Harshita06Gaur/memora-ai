import importlib.util
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

import fitz
from docx import Document

from core.chunking import chunk_pages, chunk_text
from core.identifiers import make_document_id
from core.ingestion import extract_pages
from core.retrieval import build_retrieval_query, retrieve

try:
    import numpy as np
except ImportError:  # pragma: no cover - requirements install numpy
    np = None


class ChunkingTests(unittest.TestCase):
    def test_empty_text(self):
        self.assertEqual(chunk_text(" \n\t "), [])

    def test_chunks_cover_text_with_overlap(self):
        text = " ".join(f"word{i}" for i in range(300))
        chunks = chunk_text(text, chunk_size=100, overlap=20)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 100 for chunk in chunks))
        self.assertIn("word0", chunks[0])
        self.assertIn("word299", chunks[-1])

    def test_invalid_overlap_rejected(self):
        with self.assertRaises(ValueError):
            chunk_text("hello world", chunk_size=10, overlap=10)

    def test_page_metadata_is_preserved(self):
        records = chunk_pages(["first page text", "second page text"], "paper.pdf")
        self.assertEqual(records[0]["metadata"]["page"], 1)
        self.assertEqual(records[1]["metadata"]["page"], 2)
        self.assertEqual(records[0]["metadata"]["source"], "paper.pdf")

    def test_page_metadata_can_be_omitted_for_docx_and_txt(self):
        records = chunk_pages(["document text"], "notes.docx", include_page=False)
        self.assertNotIn("page", records[0]["metadata"])

    def test_document_id_is_stable_and_content_based(self):
        self.assertEqual(make_document_id(b"same"), make_document_id(b"same"))
        self.assertNotEqual(make_document_id(b"same"), make_document_id(b"different"))


class IngestionTests(unittest.TestCase):
    def test_txt_extraction(self):
        pages = extract_pages("notes.txt", b"hello\nworld")
        self.assertEqual(pages, ["hello\nworld"])

    def test_docx_paragraph_and_table_extraction(self):
        document = Document()
        document.add_paragraph("MEMORA test content")
        table = document.add_table(rows=1, cols=2)
        table.cell(0, 0).text = "Skill"
        table.cell(0, 1).text = "Python"
        buffer = BytesIO()
        document.save(buffer)
        pages = extract_pages("notes.docx", buffer.getvalue())
        self.assertIn("MEMORA test content", pages[0])
        self.assertIn("Skill | Python", pages[0])

    def test_pdf_pages_are_extracted_separately(self):
        document = fitz.open()
        page1 = document.new_page()
        page1.insert_text((72, 72), "First PDF page")
        page2 = document.new_page()
        page2.insert_text((72, 72), "Second PDF page")
        content = document.tobytes()
        document.close()
        pages = extract_pages("sample.pdf", content)
        self.assertEqual(len(pages), 2)
        self.assertIn("First PDF page", pages[0])
        self.assertIn("Second PDF page", pages[1])

    def test_unsupported_file(self):
        with self.assertRaises(ValueError):
            extract_pages("image.png", b"not an image")


class RetrievalTests(unittest.TestCase):
    def test_follow_up_query_uses_previous_user_turn(self):
        history = [{"role": "user", "content": "Explain my plant disease detection project"}]
        query = build_retrieval_query("What about its dataset?", history)
        self.assertIn("plant disease detection project", query)
        self.assertIn("What about its dataset?", query)

    def test_standalone_query_is_unchanged(self):
        question = "Summarize the database normalization notes"
        self.assertEqual(build_retrieval_query(question, []), question)

    def test_retrieval_filters_below_threshold(self):
        class FakeStore:
            def search(self, query_vector, top_k=5):
                return [
                    {"score": 0.8, "text": "relevant", "metadata": {}},
                    {"score": 0.1, "text": "weak", "metadata": {}},
                ]
        results = retrieve(FakeStore(), [[0.1, 0.2]], min_score=0.2)
        self.assertEqual([item["text"] for item in results], ["relevant"])

    def test_invalid_retrieval_threshold_rejected(self):
        with self.assertRaises(ValueError):
            retrieve(object(), [], min_score=1.2)


@unittest.skipUnless(importlib.util.find_spec("faiss") and np is not None, "faiss-cpu is not installed")
class VectorStoreIntegrationTests(unittest.TestCase):
    def test_faiss_save_reload_and_search(self):
        from core.vector_store import VectorStore

        with tempfile.TemporaryDirectory() as directory:
            store = VectorStore(directory)
            store.add(
                ["alpha passage", "beta passage"],
                np.asarray([[1.0, 0.0], [0.0, 1.0]], dtype="float32"),
                [
                    {"source": "a.txt", "chunk": 1, "document_id": "hash-a"},
                    {"source": "b.txt", "chunk": 1, "document_id": "hash-b"},
                ],
            )
            store.save()
            reloaded = VectorStore(directory)
            results = reloaded.search(np.asarray([[1.0, 0.0]], dtype="float32"), top_k=1)
            self.assertEqual(results[0]["text"], "alpha passage")
            self.assertTrue(reloaded.has_document("hash-a"))
            self.assertEqual(reloaded.document_count(), 2)
            self.assertEqual(reloaded.chunk_count(), 2)

    def test_incomplete_persisted_pair_is_reported(self):
        from core.vector_store import VectorStore

        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "index.faiss").write_bytes(b"orphaned index")
            with self.assertRaisesRegex(ValueError, "incomplete"):
                VectorStore(directory)


if __name__ == "__main__":
    unittest.main()
