import os
from typing import List
from pypdf import PdfReader
from bs4 import BeautifulSoup
from support_agent.core.logger import get_logger

logger = get_logger()

def load_document(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()

    if ext in [".txt", ".md", ".json", ".yml", ".yaml", ".csv", ".log"]:
        return read_text(path)

    elif ext == ".pdf":
        return read_pdf(path)

    elif ext in [".html", ".htm"]:
        return read_html(path)

    else:
        logger.warning("Formato no soportado", extension=ext, file_path=path)
        return ""

def read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()

def read_pdf(path: str) -> str:
    text = ""
    try:
        logger.debug("Leyendo PDF", file_path=path)
        reader = PdfReader(path)
        for page in reader.pages:
            text += page.extract_text() + "\n"
        logger.debug("PDF leído exitosamente", file_path=path, text_length=len(text))
    except Exception as e:
        logger.error("Error al leer PDF", error=e, file_path=path)
    return text

def read_html(path: str) -> str:
    try:
        logger.debug("Leyendo HTML", file_path=path)
        with open(path, "r", encoding="utf-8") as f:
            soup = BeautifulSoup(f, "html.parser")
            text = soup.get_text()
            logger.debug("HTML leído exitosamente", file_path=path, text_length=len(text))
            return text
    except Exception as e:
        logger.error("Error al leer HTML", error=e, file_path=path)
        return ""

def load_all_documents(folder_path="documents") -> List[dict]:
    documents = []

    for fname in os.listdir(folder_path):
        full_path = os.path.join(folder_path, fname)

        if os.path.isdir(full_path):
            continue  # ignorar carpetas dentro de documents/

        text = load_document(full_path)

        if text.strip() != "":
            documents.append({
                "source": fname,
                "text": text
            })

    return documents