import json
import os
from pathlib import Path

from langchain_core.documents import Document

from app.ingestion.loader import DEFAULT_DATA_DIR, load_documents
from app.ingestion.splitter import split_documents

DEFAULT_INDEX_DIR = Path(__file__).resolve().parents[2] / "faiss_index"
DEFAULT_EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
)


def _dense_dir(index_dir: Path) -> Path:
    return index_dir / "dense"


def _sparse_file(index_dir: Path) -> Path:
    return index_dir / "sparse" / "documents.json"


def _get_embeddings(model_name: str):
    from langchain_huggingface import HuggingFaceEmbeddings

    return HuggingFaceEmbeddings(model_name=model_name)


def save_sparse_index(
    documents: list[Document], index_dir: Path | str = DEFAULT_INDEX_DIR
) -> Path:
    """Persist chunked documents as JSON for sparse BM25 retrieval."""
    target = _sparse_file(Path(index_dir))
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = [
        {"page_content": doc.page_content, "metadata": doc.metadata}
        for doc in documents
    ]
    target.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return target


def load_sparse_retriever(index_dir: Path | str = DEFAULT_INDEX_DIR, k: int = 4):
    """Rebuild a LangChain BM25Retriever from the saved sparse index JSON."""
    from langchain_community.retrievers import BM25Retriever

    source = _sparse_file(Path(index_dir))
    if not source.exists():
        raise FileNotFoundError(f"Sparse index not found: {source}")
    raw = json.loads(source.read_text(encoding="utf-8"))
    documents = [
        Document(page_content=item["page_content"], metadata=item.get("metadata", {}))
        for item in raw
    ]
    retriever = BM25Retriever.from_documents(documents)
    retriever.k = k
    return retriever


def save_dense_index(
    documents: list[Document],
    index_dir: Path | str = DEFAULT_INDEX_DIR,
    embedding_model: str = DEFAULT_EMBEDDING_MODEL,
) -> Path:
    """Build and save a FAISS dense vector index for the given documents."""
    from langchain_community.vectorstores import FAISS

    target = _dense_dir(Path(index_dir))
    target.mkdir(parents=True, exist_ok=True)
    embeddings = _get_embeddings(embedding_model)
    vectorstore = FAISS.from_documents(documents, embeddings)
    vectorstore.save_local(str(target))
    return target


def load_dense_index(
    index_dir: Path | str = DEFAULT_INDEX_DIR,
    embedding_model: str = DEFAULT_EMBEDDING_MODEL,
):
    """Load a persisted FAISS dense vector index."""
    from langchain_community.vectorstores import FAISS

    target = _dense_dir(Path(index_dir))
    if not target.exists():
        raise FileNotFoundError(f"FAISS dense index not found: {target}")
    embeddings = _get_embeddings(embedding_model)
    return FAISS.load_local(
        str(target),
        embeddings,
        allow_dangerous_deserialization=True,
    )


def build_hybrid_index(
    data_dir: Path | str = DEFAULT_DATA_DIR,
    index_dir: Path | str = DEFAULT_INDEX_DIR,
    embedding_model: str = DEFAULT_EMBEDDING_MODEL,
) -> tuple[int, int]:
    """Load markdown files, split into chunks, and save dense + sparse indexes."""
    docs = load_documents(data_dir)
    if not docs:
        print(f"No markdown files found in {data_dir}. Nothing indexed.")
        return 0, 0

    chunks = split_documents(docs)
    save_sparse_index(chunks, index_dir)
    save_dense_index(chunks, index_dir, embedding_model=embedding_model)
    return len(docs), len(chunks)


if __name__ == "__main__":
    doc_count, chunk_count = build_hybrid_index()
    if doc_count:
        print(
            f"Indexed {doc_count} document(s) into {chunk_count} chunk(s) "
            f"at {DEFAULT_INDEX_DIR}"
        )
