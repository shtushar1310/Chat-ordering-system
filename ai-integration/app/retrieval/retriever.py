import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.documents import Document

from app.ingestion.indexer import (
    DEFAULT_EMBEDDING_MODEL,
    DEFAULT_INDEX_DIR,
    load_dense_index,
    load_sparse_retriever,
)

load_dotenv()

VALID_SEARCH_MODES = ("hybrid", "semantic")
DEFAULT_RRF_WEIGHTS = (0.6, 0.4)  # dense (semantic), sparse (BM25)


def get_search_mode(search_mode: str | None = None) -> str:
    """Resolve and validate the search mode ('hybrid' or 'semantic')."""
    mode = (search_mode or os.getenv("SEARCH_MODE", "hybrid")).strip().lower()
    if mode not in VALID_SEARCH_MODES:
        raise ValueError(
            f"Invalid SEARCH_MODE '{mode}'. Expected one of: {', '.join(VALID_SEARCH_MODES)}"
        )
    return mode


def reciprocal_rank_fusion(
    result_lists: list[list[Document]],
    weights: list[float] | tuple[float, ...] | None = None,
    top_k: int = 4,
    rrf_k: int = 60,
) -> list[Document]:
    """Merge ranked document lists using weighted Reciprocal Rank Fusion (RRF)."""
    if weights is None:
        weights = [1.0] * len(result_lists)
    if len(weights) != len(result_lists):
        raise ValueError("weights must have the same length as result_lists")

    scores: dict[tuple[str, str], float] = {}
    docs_by_key: dict[tuple[str, str], Document] = {}

    for results, weight in zip(result_lists, weights, strict=True):
        for rank, doc in enumerate(results, start=1):
            source = str(doc.metadata.get("source", ""))
            key = (source, doc.page_content)
            docs_by_key[key] = doc
            scores[key] = scores.get(key, 0.0) + weight / (rrf_k + rank)

    ranked_keys = sorted(scores, key=lambda key: scores[key], reverse=True)
    return [docs_by_key[key] for key in ranked_keys[:top_k]]


def retrieve_documents(
    query: str,
    k: int = 4,
    search_mode: str | None = None,
    index_dir: Path | str = DEFAULT_INDEX_DIR,
    embedding_model: str = DEFAULT_EMBEDDING_MODEL,
) -> list[Document]:
    """Retrieve documents using 'semantic' (FAISS) or 'hybrid' (60/40 FAISS + BM25 RRF)."""
    mode = get_search_mode(search_mode)
    dense_store = load_dense_index(index_dir=index_dir, embedding_model=embedding_model)
    dense_docs = dense_store.similarity_search(query, k=k)

    if mode == "semantic":
        return dense_docs

    sparse_retriever = load_sparse_retriever(index_dir=index_dir, k=k)
    sparse_docs = sparse_retriever.invoke(query)
    return reciprocal_rank_fusion(
        [dense_docs, sparse_docs],
        weights=DEFAULT_RRF_WEIGHTS,
        top_k=k,
    )


if __name__ == "__main__":
    import sys

    query_text = " ".join(sys.argv[1:]).strip() or "order cancellation policy"
    mode = get_search_mode()
    print(f"Searching ({mode}) for: {query_text}")
    results = retrieve_documents(query_text)
    for i, doc in enumerate(results, start=1):
        source = doc.metadata.get("source")
        preview = doc.page_content.replace("\n", " ")[:120]
        print(f"{i}. [{source}] {preview}")
