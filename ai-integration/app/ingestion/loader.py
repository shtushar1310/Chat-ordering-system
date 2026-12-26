from pathlib import Path

from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_core.documents import Document

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "data-loading"
SUPPORTED_PATTERNS = ("**/*.md", "**/*.markdown")


def load_documents(data_dir: Path | str = DEFAULT_DATA_DIR) -> list[Document]:
    """Load only markdown documents (.md, .markdown) from data_dir using LangChain."""
    directory = Path(data_dir)
    if not directory.exists():
        raise FileNotFoundError(f"Data directory not found: {directory}")
    if not directory.is_dir():
        raise NotADirectoryError(f"Expected a directory, got: {directory}")

    documents: list[Document] = []
    for pattern in SUPPORTED_PATTERNS:
        loader = DirectoryLoader(
            path=str(directory),
            glob=pattern,
            loader_cls=TextLoader,
            loader_kwargs={"encoding": "utf-8"},
            show_progress=False,
        )
        documents.extend(loader.load())

    return documents


if __name__ == "__main__":
    docs = load_documents()
    print(f"Loaded {len(docs)} document(s) from {DEFAULT_DATA_DIR}")
    for doc in docs:
        print(f"- {doc.metadata.get('source')} ({len(doc.page_content)} chars)")
