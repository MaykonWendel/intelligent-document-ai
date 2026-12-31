import math
from google import genai
from google.genai import types

from app.core.config import settings

BATCH_SIZE = 50


def _get_client() -> genai.Client:
    if not settings.GEMINI_API_KEY or settings.GEMINI_API_KEY == "sua_chave_gemini_aqui":
        raise RuntimeError(
            "GEMINI_API_KEY não configurada no arquivo .env."
        )
    return genai.Client(api_key=settings.GEMINI_API_KEY)


def _l2_normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vector))
    if norm == 0.0:
        return vector
    return [v / norm for v in vector]


def embed_documents(texts: list[str]) -> list[list[float]]:
    """Gera embeddings para chunks de documentos (armazenamento no pgvector)."""
    if not texts:
        return []

    client = _get_client()
    all_embeddings: list[list[float]] = []

    for start in range(0, len(texts), BATCH_SIZE):
        batch = texts[start : start + BATCH_SIZE]
        response = client.models.embed_content(
            model=settings.GEMINI_EMBEDDING_MODEL,
            contents=batch,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_DOCUMENT",
                output_dimensionality=settings.EMBEDDING_DIMENSION,
            ),
        )
        for item in response.embeddings:
            all_embeddings.append(_l2_normalize(list(item.values)))

    return all_embeddings


def embed_query(query: str) -> list[float]:
    """Gera embedding otimizado para a pergunta do usuário."""
    client = _get_client()
    response = client.models.embed_content(
        model=settings.GEMINI_EMBEDDING_MODEL,
        contents=query,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY",
            output_dimensionality=settings.EMBEDDING_DIMENSION,
        ),
    )
    return _l2_normalize(list(response.embeddings[0].values))