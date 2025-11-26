#!/usr/bin/env python3
"""
Script CLI para construir el índice RAG.
Ejecuta: python -m support_agent.rag.build_index
"""
import sys
import os
import argparse
from pathlib import Path
from support_agent.core.logger import get_logger

logger = get_logger()

# Agregar el directorio src al path para imports
# build_index.py está en: src/support_agent/rag/build_index.py
# Necesitamos llegar a: src/
SRC_DIR = Path(__file__).parent.parent.parent.parent
if SRC_DIR.name != "src":
    # Si no estamos en la estructura esperada, intentar encontrar src/
    current = Path(__file__).parent
    while current.parent != current:
        if current.name == "src":
            SRC_DIR = current
            break
        current = current.parent
sys.path.insert(0, str(SRC_DIR))

from support_agent.rag.rag import build_index

def main():
    parser = argparse.ArgumentParser(
        description="Construye el índice FAISS para el sistema RAG"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Forzar reconstrucción del índice aunque ya exista"
    )
    
    args = parser.parse_args()
    
    # Verificar si el índice ya existe
    from support_agent.rag.rag import INDEX_PATH, EMBEDDINGS_DIR
    
    if os.path.exists(INDEX_PATH) and not args.force:
        logger.warning("El índice ya existe", index_path=INDEX_PATH)
        logger.info("Usa --force para reconstruirlo")
        sys.exit(0)
    
    # Crear directorio de embeddings si no existe
    os.makedirs(EMBEDDINGS_DIR, exist_ok=True)
    logger.debug("Directorio de embeddings verificado", embeddings_dir=EMBEDDINGS_DIR)
    
    try:
        logger.info("Iniciando construcción del índice RAG")
        build_index()
        logger.info("Índice construido exitosamente")
        sys.exit(0)
    except Exception as e:
        logger.critical("Error al construir el índice", error=e)
        sys.exit(1)

if __name__ == "__main__":
    main()

