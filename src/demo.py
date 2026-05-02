from __future__ import annotations

import os
from dotenv import load_dotenv
from openai import OpenAI

from ingestion import load_documents, build_chunk_index
from retrieval import retrieve_candidates, filter_by_status
from ranking import resolve_precedence, RankedChunk
from prompts import build_system_prompt, build_answer_prompt, build_evidence_pack

load_dotenv()
client = OpenAI()

SEPARATOR = "=" * 60
MIN_SCORE = 0.08


def format_ranked_results(ranked_chunks: list[RankedChunk]) -> str:
    lines = ["Wybrane fragmenty (po rerankingu):"]
    for i, rc in enumerate(ranked_chunks, 1):
        m = rc.chunk.metadata
        lines.append(f"  {i}. [{m.document_id}] {m.title} | score: {rc.final_score:.3f} | {rc.reason}")
    return "\n".join(lines)


def maybe_generate_answer(question: str, evidence: str, has_conflict: bool = False) -> str:
    """Wywołuje OpenAI API. Jeśli brak klucza - zwraca informację i evidence."""
    api_key = os.getenv("OPENAI_API_KEY", "")
    if not api_key or api_key.startswith("sk-your"):
        return f"[Brak klucza API - generacja pominieta]\n\nEvidence:\n{evidence}"

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": build_system_prompt()},
            {"role": "user", "content": build_answer_prompt(question, evidence, has_conflict)},
        ],
        temperature=0.0,
        max_tokens=800,
    )
    return response.choices[0].message.content


def run_demo(question: str) -> None:
    print(f"\n{SEPARATOR}")
    print(f"Pytanie: {question}")

    # 1. Wczytaj dokumenty i zbuduj indeks chunków
    documents = load_documents()
    chunks = build_chunk_index(documents)

    # 2. Lexical retrieval - top-10 kandydatów
    candidates = retrieve_candidates(question, chunks, top_k=10)

    # 3. Odfiltruj nieaktywne dokumenty
    candidates = filter_by_status(candidates)

    # 4. Sprawdź próg pewności
    if not candidates or candidates[0][1] < MIN_SCORE:
        print("Brak wystarczajacych podstaw w dokumentacji do udzielenia odpowiedzi.")
        return

    # 5. Rerankuj z uwzględnieniem metadanych i rozwiąż konflikty pierwszeństwa
    ranked, had_conflict = resolve_precedence(candidates, top_n=5)
    print(format_ranked_results(ranked))

    # 6. Poinformuj o konflikcie - flaga pochodzi z resolve_precedence, gdzie była wykryta
    if had_conflict:
        print("Wykryto konflikt pierwszenstwa - nowszy dokument ma pierwszenstwo.")

    # 7. Zbuduj kontekst i wywołaj LLM
    evidence = build_evidence_pack(ranked)
    answer = maybe_generate_answer(question, evidence, had_conflict)

    print(f"\nOdpowiedz:\n{answer}")
    print(SEPARATOR)


def main() -> None:
    questions = [
        "Ile dni w tygodniu mogę pracować zdalnie?",
        "Jakie są zasady korzystania ze sprzętu służbowego podczas pracy zdalnej?",
        "Czy pracownicy obsługi klienta mają inne zasady pracy zdalnej niż reszta firmy?",
        "Jakie są zasady zachowania w zespołach projektowych w wypadku ataku kosmitów na Dział Obsługi Klienta?"
    ]
    for question in questions:
        run_demo(question)


if __name__ == "__main__":
    main()

