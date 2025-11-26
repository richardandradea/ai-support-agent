import os
import google.genai as genai
from google.genai.types import EmbedContentConfig

def embed_text(text: str):
    client = genai.Client()

    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents=[text],
        config=EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT")
    )

    return response.embeddings[0].values
