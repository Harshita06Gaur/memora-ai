def build_retrieval_query(question, history=None):
    """Add the latest user turn to short follow-ups before semantic retrieval.

    This lightweight heuristic helps resolve references such as "what about its
    dataset?" without requiring a second LLM call. It is intentionally bounded.
    """
    question = question.strip()
    if not history:
        return question

    follow_up_markers = (
        "it", "its", "they", "them", "that", "those", "this", "their",
        "what about", "and the", "also", "there", "these",
    )
    normalized = question.lower()
    looks_like_follow_up = (
        len(question.split()) <= 12
        and any(normalized == marker or normalized.startswith(marker + " ")
                for marker in follow_up_markers)
    )
    if not looks_like_follow_up:
        return question

    previous_user_turns = [
        item.get("content", "").strip()
        for item in history[-6:]
        if item.get("role") == "user" and item.get("content", "").strip()
    ]
    if not previous_user_turns:
        return question
    previous = previous_user_turns[-1][:400]
    return f"Previous user question: {previous}. Follow-up question: {question}"


def retrieve(store, query_vector, top_k=5, min_score=0.20):
    if not 0.0 <= min_score <= 1.0:
        raise ValueError("min_score must be between 0 and 1 for normalized embeddings.")
    results = store.search(query_vector, top_k=top_k)
    # Cosine similarity because embeddings are normalized and FAISS uses inner product.
    return [r for r in results if r["score"] >= min_score]
