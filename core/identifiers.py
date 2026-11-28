import hashlib


def make_document_id(content: bytes) -> str:
    """Return a stable SHA-256 identifier for the exact uploaded file bytes."""
    return hashlib.sha256(content).hexdigest()
