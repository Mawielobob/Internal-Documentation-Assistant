from __future__ import annotations
from ranking import RankedChunk


def build_evidence_pack(ranked_chunks: list[RankedChunk], max_chars: int = 3000) -> str:
    """Buduje kontekst tekstowy dla LLM - każdy fragment opatrzony nagłówkiem z metadanymi."""
    parts = []
    total_chars = 0

    for rc in ranked_chunks:
        m = rc.chunk.metadata
        header = (
            f"[{m.document_id}] {m.title} "
            f"(wersja {m.version}, obowiązuje od: {m.valid_from}, status: {m.status})"
        )
        block = f"{header}\n{rc.chunk.text}"

        if total_chars + len(block) > max_chars:
            break
        parts.append(block)
        total_chars += len(block)

    return "\n\n---\n\n".join(parts)


def build_system_prompt() -> str:
    return (
        "Jesteś asystentem wiedzy organizacyjnej. "
        "Odpowiadasz na pytania pracowników wyłącznie na podstawie dostarczonych "
        "fragmentów dokumentacji wewnętrznej. "
        "Zasady:\n"
        "1. Każde twierdzenie poprzyj identyfikatorem źródła w nawiasie, np. [DOC-003].\n"
        "2. Podaj datę obowiązywania cytowanego dokumentu.\n"
        "3. Jeśli dokumenty są sprzeczne - wskaż który ma pierwszeństwo i dlaczego "
        "(nowszy, bardziej szczegółowy lub wyższy w hierarchii).\n"
        "4. Jeśli dokumentacja nie daje jednoznacznej odpowiedzi - powiedz to wprost. "
        "Nie zgaduj ani nie korzystaj z wiedzy spoza dostarczonych źródeł."
    )


def build_answer_prompt(question: str, evidence: str, has_conflict: bool = False) -> str:
    conflict_note = (
        "Uwaga: w źródłach wykryto konflikt - jeden dokument zastępuje inny. "
        "Wskaż który ma pierwszeństwo i wyjaśnij dlaczego.\n\n"
        if has_conflict else ""
    )
    return (
        f"Dokumentacja wewnętrzna:\n\n{evidence}\n\n"
        f"Pytanie pracownika: {question}\n\n"
        f"{conflict_note}"
        "Udziel odpowiedzi na podstawie powyższej dokumentacji. "
        "Dla każdego twierdzenia podaj identyfikator źródła w nawiasie, np. [DOC-003], "
        "oraz datę obowiązywania. "
        "Jeśli fragmenty są sprzeczne, wskaż który ma pierwszeństwo i dlaczego. "
        "Jeżeli źródła nie wystarczają, odpowiedz, że brak podstaw w dokumentacji."
    )
