# app/components/vector_store.py
import os
import sys
import gc
import pickle
from pathlib import Path
import torch
from typing import List, Optional
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.components.embeddings import get_embedding_model
from app.config.config import DB_FAISS_PATH, CHUNKS_CACHE_PATH
from app.common.logger import get_logger

logger = get_logger(__name__)


def load_documents_from_cache() -> List[Document]:
    """
    Load chunked documents produced by pdf_loader.py from cache/chunks.pkl.
    Returns an empty list if the cache is missing or unreadable.
    """
    if not os.path.exists(CHUNKS_CACHE_PATH):
        logger.error(f"❌ Chunk cache not found: {CHUNKS_CACHE_PATH}")
        logger.info("👉 Run 'python app/components/pdf_loader.py' first to generate chunked documents.")
        return []

    try:
        with open(CHUNKS_CACHE_PATH, "rb") as cache_file:
            documents = pickle.load(cache_file)
    except Exception as e:
        logger.error(f"❌ Failed to load chunk cache: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return []

    if not isinstance(documents, list):
        logger.error(f"❌ Unexpected chunk cache format: expected list, got {type(documents).__name__}")
        return []

    logger.info(f"✅ Loaded {len(documents)} chunked documents from cache: {CHUNKS_CACHE_PATH}")
    return documents

def save_vector_store(documents: List[Document]) -> bool:
    """
    Build and save a FAISS vector store from Document objects created by pdf_loader.py.
    Must be called AFTER pdf_loader.py has generated cache/chunks.pkl.
    """
    try:
        # Ensure output directory exists
        os.makedirs(os.path.dirname(DB_FAISS_PATH), exist_ok=True)

        # Initialize embedding model (MUST match what pdf_loader.py uses)
        device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"⚡ Using device: {device.upper()} for embedding")
        embedding_model = get_embedding_model(device=device)

        # Validate documents
        if not documents:
            logger.error("❌ No documents provided to build vector store")
            return False

        logger.info(f"🧠 Building FAISS vector store from {len(documents)} documents...")
        
        # Create FAISS index directly from Document list
        vectorstore = FAISS.from_documents(documents, embedding_model)

        # Save locally
        vectorstore.save_local(DB_FAISS_PATH)
        logger.info(f"✅ Vector store successfully saved to {DB_FAISS_PATH}")

        # Clean up memory
        del vectorstore, embedding_model
        gc.collect()
        if device == "cuda":
            torch.cuda.empty_cache()

        return True

    except Exception as e:
        logger.error(f"❌ Failed to build/save vector store: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return False


def load_vector_store() -> Optional[FAISS]:
    """
    Load the FAISS vector store from disk.
    Used by chat_orchestrator to initialize retriever.
    Returns FAISS object or None if not found or corrupted.
    """
    try:
        # Check if index directory exists
        if not os.path.exists(DB_FAISS_PATH):
            logger.warning(f"⚠️ Vector store directory not found: {DB_FAISS_PATH}")
            logger.info("👉 Run 'python app/components/vector_store.py' after generating chunks with pdf_loader.py.")
            return None

        # Check for required index files
        required_files = ["index.faiss", "index.pkl"]
        missing = [f for f in required_files if not os.path.exists(os.path.join(DB_FAISS_PATH, f))]
        if missing:
            logger.warning(f"⚠️ Missing FAISS index files: {missing}")
            logger.info("👉 Run 'python app/components/vector_store.py' to regenerate the index.")
            return None

        # Initialize embedding model (MUST match what was used during saving)
        device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"⚡ Loading vector store on device: {device.upper()}")
        embedding_model = get_embedding_model(device=device)

        # Load the vector store
        logger.info(f"🔄 Loading FAISS vector store from {DB_FAISS_PATH}...")
        vectorstore = FAISS.load_local(
            DB_FAISS_PATH,
            embedding_model,
            allow_dangerous_deserialization=True  # Required for security context
        )

        logger.info(f"✅ Vector store loaded successfully with {vectorstore.index.ntotal} vectors")
        return vectorstore

    except Exception as e:
        logger.error(f"❌ Failed to load vector store: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return None


def rebuild_vector_store_from_cache() -> bool:
    """
    Rebuild the FAISS index from cached chunks and verify it can be loaded back.
    """
    documents = load_documents_from_cache()
    if not documents:
        return False

    if not save_vector_store(documents):
        return False

    vectorstore = load_vector_store()
    if vectorstore is None:
        logger.error("❌ Vector store was saved but failed validation on reload")
        return False

    logger.info(f"✅ Vector store rebuild complete. Indexed vectors: {vectorstore.index.ntotal}")
    return True


if __name__ == "__main__":
    logger.info("🚀 Starting FAISS rebuild from chunk cache...")
    success = rebuild_vector_store_from_cache()
    if success:
        logger.info("✨ FAISS rebuild completed successfully")
    else:
        logger.error("❌ FAISS rebuild failed")
