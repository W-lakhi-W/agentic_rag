from langchain_chroma import Chroma
from rag.Ingesting.embedding import embedding_model
import os

vector_db = Chroma(
        collection_name="documents",
        embedding_function=embedding_model,
        persist_directory=os.getenv("CHROMA_PERSIST_DIRECTORY", "./chroma_db"),
    )
