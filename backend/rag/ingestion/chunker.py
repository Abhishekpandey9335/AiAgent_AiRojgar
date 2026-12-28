"""Text splitting (chunking) with LangChain's recursive splitter."""
from langchain_text_splitters import RecursiveCharacterTextSplitter

SPLITTER = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=120)


def split(text):
    return [chunk for chunk in SPLITTER.split_text(text) if chunk.strip()]
