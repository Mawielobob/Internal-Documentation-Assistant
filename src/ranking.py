from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from ingestion import Chunk

# Data referencyjna dla obliczenia bonusu za nowość
_RECENCY_REFERENCE = date(2020, 1, 1)
_RECENCY_MAX_DAYS = 5 * 365  # ~5 lat = maksymalny bonus


@dataclass
class RankedChunk:
    chunk: Chunk
    final_score: float
    reason: str


def recency_bonus(valid_from: date) -> float:
    """Premia za nowość dokumentu - liniowo skalowana względem daty referencyjnej."""
    delta_days = (valid_from - _RECENCY_REFERENCE).days
    return round(min(max(delta_days / _RECENCY_MAX_DAYS, 0.0), 0.30), 4)


def specificity_bonus(scope: str) -> float:
    """Premia za węższy zakres - dokument działowy nad ogólnoorganizacyjnym.
    Uwaga: przyznawana niezależnie od pytania; w produkcji powinna uwzględniać kontekst zapytania."""
    if scope == "cała organizacja":
        return 0.0
    return 0.15


def priority_bonus(priority_level: int) -> float:
    """
    Premia za poziom szczegółowości dokumentu.
    Wyższy priority_level = bardziej szczegółowy (procedura działowa > regulamin ogólny).
    """
    bonuses = {1: 0.05, 2: 0.10, 3: 0.15, 4: 0.20}
    return bonuses.get(priority_level, 0.10)


def obsolete_penalty(status: str) -> float:
    """Kara za dokument częściowo lub całkowicie nadpisany."""
    penalties = {
        "partially_superseded": -0.20,
        "superseded": -0.50,
        "archived": -0.50,
    }
    return penalties.get(status, 0.0)


def final_score(chunk: Chunk, base_score: float) -> RankedChunk:
    """Oblicza łączny wynik i buduje czytelne uzasadnienie wyboru."""
    m = chunk.metadata

    r = recency_bonus(m.valid_from)
    s = specificity_bonus(m.scope)
    a = priority_bonus(m.priority_level)
    p = obsolete_penalty(m.status)

    score = base_score + r + s + a + p

    parts = [f"base={base_score:.2f}"]
    if r > 0:
        parts.append(f"recency=+{r:.2f}")
    if s > 0:
        parts.append("department-specific")
    if m.supersedes_document_id:
        parts.append(f"supersedes {m.supersedes_document_id}")
    if p < 0:
        parts.append(f"penalty={p:.2f} ({m.status})")
    reason = ", ".join(parts)

    return RankedChunk(chunk=chunk, final_score=round(score, 4), reason=reason)


def resolve_precedence(
    candidates: list[tuple[Chunk, float]],
    top_n: int = 5,
) -> tuple[list[RankedChunk], bool]:
    """
    Rerankuje kandydatów i rozwiązuje konflikty pierwszeństwa.

    Jeśli dokument A nadpisuje dokument B, a oba trafiły do wyników,
    zostawiamy tylko A. Zwraca (lista wyników, czy_wykryto_konflikt).
    Konflikt wykrywany jest tu - przed zwróceniem listy - gdy oba dokumenty
    współistniały w kandydatach.
    """
    ranked = [final_score(chunk, score) for chunk, score in candidates]
    ranked.sort(key=lambda rc: rc.final_score, reverse=True)

    superseded_by_selected: set[str] = set()
    filtered: list[RankedChunk] = []
    had_conflict = False

    for rc in ranked:
        doc_id = rc.chunk.document_id

        if doc_id in superseded_by_selected:
            had_conflict = True  # dokument nadpisany dotarł do wyników - konflikt wykryty
            continue

        filtered.append(rc)

        if rc.chunk.metadata.supersedes_document_id:
            superseded_by_selected.add(rc.chunk.metadata.supersedes_document_id)

    return filtered[:top_n], had_conflict
