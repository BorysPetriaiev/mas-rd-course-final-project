from pathlib import Path

from langchain_community.document_loaders import TextLoader
from langchain_community.vectorstores import FAISS
from langchain_core.tools import BaseTool, tool
from langchain_text_splitters import RecursiveCharacterTextSplitter

_rag_tool: BaseTool | None = None  # module-level cache


def _load_embeddings():
    try:
        from langchain_huggingface import HuggingFaceEmbeddings
        return HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
    except ImportError:
        from langchain_community.embeddings import HuggingFaceEmbeddings  # type: ignore
        return HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")


def create_rag_tool() -> BaseTool:
    """Build or return cached RAG tool over brand style guide and content examples."""
    global _rag_tool
    if _rag_tool is not None:
        return _rag_tool

    data_dir = Path("data")
    if not data_dir.exists():
        raise FileNotFoundError(
            "data/ directory not found. Run the project from the repo root."
        )

    documents = []
    for md_file in sorted(data_dir.rglob("*.md")):
        loader = TextLoader(str(md_file), encoding="utf-8")
        docs = loader.load()
        for doc in docs:
            doc.metadata["source_file"] = md_file.name
            doc.metadata["source_type"] = (
                "brand_guide" if "brand" in md_file.parts else "content_example"
            )
        documents.extend(docs)

    if not documents:
        raise ValueError("No markdown documents found in data/. Add brand files first.")

    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=60)
    chunks = splitter.split_documents(documents)

    embeddings = _load_embeddings()
    vectorstore = FAISS.from_documents(chunks, embeddings)
    retriever = vectorstore.as_retriever(search_kwargs={"k": 5})

    @tool
    def brand_style_guide(query: str) -> str:
        """Search Nexora's brand style guide, tone of voice guidelines, brand
        description, and example content. Use this to understand how to write
        content that aligns with Nexora's brand voice, vocabulary, and standards."""
        docs = retriever.invoke(query)
        return "\n\n".join(
            f"[{doc.metadata.get('source_file', 'unknown')}]\n{doc.page_content}"
            for doc in docs
        )

    _rag_tool = brand_style_guide
    return _rag_tool
