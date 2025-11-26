def chunk_text(text: str, max_length: int = 800, overlap: int = 150):
    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = min(start + max_length, text_length)
        chunk = text[start:end]
        chunks.append(chunk)
        start += max_length - overlap

    return chunks
