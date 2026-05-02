# Inteligentny asystent do pracy z dokumentacją wewnętrzną

## Cel projektu

PoC systemu knowledge assistant odpowiadającego na pytania pracowników na podstawie dokumentacji wewnętrznej z naciskiem na aktualność dokumentów, relacje nadpisywania i bezpieczne cytowanie źródeł.

## Struktura projektu
```text
.
├── README.md         - Opis projektu i instrukcje
├── DESIGN_NOTES.md   - Szczegóły architektury i decyzji
├── env.example       - Szablon konfiguracji
├── requirements.txt  - Zależności Python
├── src/              - Kod źródłowy
│ ├── ingestion.py    - Wczytywanie i chunking dokumentów
│ ├── retrieval.py    - Lexical retrieval kandydatów
│ ├── ranking.py      - Reranking + resolve precedence
│ ├── prompts.py      - Kontekst i prompty dla LLM
│ └── demo.py         - Demonstrator pipeline'u
└── data/sample_docs/ - Sztuczne dane testowe
  ├── metadata.json     - Metadane
  └──DOC-001.txt ... DOC-006.txt

```

## Środowisko i uruchomienie

**Python:** 3.11

### Wymagania wstępne

- Klucz OpenAI API.

### QUICK START

```bash
# 1. Zainstaluj zależności
pip install -r requirements.txt

# 2. Skonfiguruj OpenAI API
cp env.example .env
# edytuj .env: OPENAI_API_KEY=sk-...

# 3. Uruchom demo
python src/demo.py
```

## Kluczowe cechy rozwiązania

- **Retrieval** oparty na lexical overlap z bonusem za tytuły
- **Ranking** heurystyczny uwzględniający: aktualność, zakres, priorytet dokumentu, status
- **Precedence resolution** przez relację `supersedes_document_id`
- **Guardrails**: próg pewności + fallback przy słabych źródłach
- **Interpretowalność**: każde źródło z uzasadnieniem wyboru

## Dane testowe

Sztuczny zbiór 6 dokumentów z relacjami nadpisywania i różnymi poziomami szczegółowości, przygotowany do testowania logiki wyboru źródeł.

**Przykładowe pytania testowe:**  
Ile dni w tygodniu mogę pracować zdalnie?  
Czy pracownicy DOK mają inne zasady niż reszta firmy?

Szczegóły architektury i logiki w `DESIGN_NOTES.md`.
