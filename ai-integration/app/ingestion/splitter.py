from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.ingestion.loader import DEFAULT_DATA_DIR, load_documents

DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 200


def split_documents(
    documents: list[Document],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[Document]:
    """Split LangChain documents into chunks using RecursiveCharacterTextSplitter."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be >= 0 and less than chunk_size")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", " ", ""],
    )
    return splitter.split_documents(documents)


if __name__ == "__main__":
    docs = load_documents(DEFAULT_DATA_DIR)
    chunks = split_documents(docs)
    print(f"Split {len(docs)} document(s) into {len(chunks)} chunk(s)")
    for i, chunk in enumerate(chunks, start=1):
        source = chunk.metadata.get("source")
        print(f"- Chunk {i}: {source} ({len(chunk.page_content)} chars)")
