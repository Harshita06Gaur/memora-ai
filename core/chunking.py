def chunk_text(text: str, chunk_size: int = 900, overlap: int = 150):
    """Split text into overlapping character chunks without breaking words when possible."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be non-negative and smaller than chunk_size")

    cleaned = " ".join(text.split())
    if not cleaned:
        return []

    chunks = []
    start = 0
    while start < len(cleaned):
        end = min(start + chunk_size, len(cleaned))
        if end < len(cleaned):
            boundary = cleaned.rfind(" ", start, end)
            if boundary > start + chunk_size // 2:
                end = boundary

        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(cleaned):
            break
        start = end - overlap

    return chunks


def chunk_pages(
    pages,
    filename,
    chunk_size: int = 900,
    overlap: int = 150,
    include_page: bool = True,
    document_id: str | None = None,
):
    """Chunk each page independently so PDF page citations remain accurate."""
    output = []
    for page_number, page_text in enumerate(pages, start=1):
        for chunk_number, chunk in enumerate(
            chunk_text(page_text, chunk_size=chunk_size, overlap=overlap), start=1
        ):
            metadata = {"source": filename, "chunk": chunk_number}
            if document_id:
                metadata["document_id"] = document_id
            if include_page:
                metadata["page"] = page_number
            output.append({"text": chunk, "metadata": metadata})
    return output
