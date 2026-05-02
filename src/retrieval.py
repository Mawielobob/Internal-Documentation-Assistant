from __future__ import annotations

import re
from ingestion import Chunk

STOPWORDS = {
    "i", "w", "z", "do", "na", "się", "nie", "to", "że", "a", "są", "jest",
    "dla", "lub", "oraz", "o", "jak", "ale", "po", "przy", "przez", "za",
    "ich", "jej", "jego", "co", "być", "ze", "też", "tak", "go", "te", "ten",
    "ta", "tego", "tej", "tym", "tych", "może", "wszystkie", "każdy",
}


def tokenize(text: str) -> list[str]:
    """Normalizacja i tokenizacja - lowercase, usunięcie interpunkcji i stopwords."""
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    tokens = text.split()
    return [t for t in tokens if t not in STOPWORDS and len(t) > 1]

def lexical_overlap_score(query_tokens: list[str], chunk_tokens: list[str]) -> float:
    query_set = set(query_tokens)
    chunk_set = set(chunk_tokens)
    if not query_set or not chunk_set:
        return 0.0
    intersection = query_set & chunk_set
    return len(intersection) / len(query_set)

def retrieve_candidates(
    query: str,
    chunks: list[Chunk],
    top_k: int = 10,
) -> list[tuple[Chunk, float]]:
    """Pobiera top-k chunków na podstawie podobieństwa leksykalnego do zapytania.
    Lekki bonus (+0.1) za dopasowanie tokenów zapytania do tytułu dokumentu."""
    query_tokens = tokenize(query)
    scored = []
    for chunk in chunks:
        text_score = lexical_overlap_score(query_tokens, tokenize(chunk.text))
        title_score = lexical_overlap_score(query_tokens, tokenize(chunk.metadata.title))
        score = text_score + 0.1 * title_score
        if score > 0:
            scored.append((chunk, score))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:top_k]


def filter_by_status(
    candidates: list[tuple[Chunk, float]],
) -> list[tuple[Chunk, float]]:
    """
    Odrzuca fragmenty z dokumentów całkowicie nieaktywnych.
    'partially_superseded' jest zachowany - ranking.py zadecyduje o priorytecie.
    """
    return [(chunk, score) for chunk, score in candidates if chunk.metadata.is_active()]

