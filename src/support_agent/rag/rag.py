import os
import faiss
import numpy as np
from support_agent.rag.embedder import embed_text
from support_agent.rag.document_loader import load_all_documents
from support_agent.rag.chunker import chunk_text
from support_agent.core.logger import get_logger

logger = get_logger()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

EMBEDDINGS_DIR = os.path.join(BASE_DIR, "rag", "embeddings")
DOCUMENTS_DIR = os.path.join(BASE_DIR, "rag", "documents")
INDEX_PATH = os.path.join(EMBEDDINGS_DIR, "index.faiss")

def build_index():
    logger.info("Iniciando construcción del índice RAG")
    logger.debug("Cargando documentos", documents_dir=DOCUMENTS_DIR)
    
    docs = load_all_documents(DOCUMENTS_DIR)
    logger.info("Documentos cargados", count=len(docs), documents_dir=DOCUMENTS_DIR)

    all_chunks = []
    chunk_sources = []

    logger.debug("Procesando documentos en chunks")
    for doc in docs:
        chunks = chunk_text(doc["text"])
        for chunk in chunks:
            all_chunks.append(chunk)
            chunk_sources.append(doc["source"])
        logger.debug("Documento procesado", 
                    source=doc["source"], 
                    chunks_generated=len(chunks))

    logger.info("Chunks generados", total_chunks=len(all_chunks), total_docs=len(docs))

    # Guardar chunks y fuentes
    logger.debug("Guardando chunks y fuentes", embeddings_dir=EMBEDDINGS_DIR)
    np.save(os.path.join(EMBEDDINGS_DIR, "chunks.npy"), np.array(all_chunks, dtype=object))
    np.save(os.path.join(EMBEDDINGS_DIR, "sources.npy"), np.array(chunk_sources, dtype=object))

    # Embeddings Gemini
    logger.info("Generando embeddings con Gemini", total_chunks=len(all_chunks))
    vectors = [embed_text(chunk) for chunk in all_chunks]
    embeddings = np.array(vectors).astype("float32")
    logger.debug("Embeddings generados", 
                embeddings_shape=embeddings.shape, 
                total_vectors=len(vectors))

    # FAISS index
    dim = embeddings.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(embeddings)
    logger.debug("Índice FAISS creado", dimension=dim, total_vectors=index.ntotal)

    faiss.write_index(index, INDEX_PATH)
    logger.info("Índice FAISS guardado", index_path=INDEX_PATH)
    logger.info("Chunks y fuentes guardados", embeddings_dir=EMBEDDINGS_DIR)

    return True

def retrieve(query: str, k: int = 3) -> str:
    """
    Busca información relevante en el índice RAG y retorna un string formateado.
    
    Args:
        query: Consulta de búsqueda
        k: Número de resultados a retornar (default: 3)
    
    Returns:
        String formateado con la información encontrada, incluyendo fuente y contenido
    """
    logger.log_function_call("retrieve", {'query': query[:50] + "..." if len(query) > 50 else query, 'k': k})
    
    if not os.path.exists(INDEX_PATH):
        logger.error("Índice FAISS no encontrado", index_path=INDEX_PATH)
        raise RuntimeError(
            "El índice FAISS no existe. Ejecuta: python -m support_agent.rag.build_index"
        )

    logger.debug("Cargando índice y datos auxiliares", index_path=INDEX_PATH)
    # Cargar datos auxiliares
    chunks = np.load(os.path.join(EMBEDDINGS_DIR, "chunks.npy"), allow_pickle=True)
    sources = np.load(os.path.join(EMBEDDINGS_DIR, "sources.npy"), allow_pickle=True)

    # Cargar índice
    index = faiss.read_index(INDEX_PATH)
    logger.debug("Índice cargado", total_vectors=index.ntotal)

    # Embedding de la query
    logger.debug("Generando embedding de la consulta")
    q_emb = np.array([embed_text(query)]).astype("float32")

    # Buscar top-K
    logger.debug("Buscando resultados", k=k, query_length=len(query))
    D, I = index.search(q_emb, k)
    
    logger.info("Búsqueda completada", 
               results_found=len(I[0]), 
               requested=k,
               query=query[:50] + "..." if len(query) > 50 else query)

    # Formatear resultados como string
    if len(I[0]) == 0:
        logger.warning("No se encontraron resultados para la consulta", query=query)
        return "No se encontró información relevante para la consulta."

    formatted_results = []
    for i, idx in enumerate(I[0], 1):
        source = sources[idx]
        chunk = chunks[idx]
        
        formatted_results.append(
            f"--- Resultado {i} (Fuente: {source}) ---\n{chunk}\n"
        )

    return "\n".join(formatted_results)