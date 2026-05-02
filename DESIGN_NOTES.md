# Design Notes - Asystent dokumentacji wewnętrznej (PoC)

## Problem

Organizacja ma dokumentację wewnętrzną z relacjami:
- **nadpisywanie** (nowszy dokument ma pierwszeństwo)
- **szczegółowość** (działowy > ogólny)  
- **wersjonowanie** (data obowiązywania)

Zwykłe RAG zawodzi - samo podobieństwo tekstowe nie uwzględnia tych relacji.

---

## Architektura - pipeline systemu

```
Pytanie użytkownika
        │
        ▼
  Normalizacja zapytania
  (tokenizacja, stopwords)
        │
        ▼
  Retrieval kandydatów
  (lexical overlap + title boost)
        │
        ▼
  Filtr aktywności dokumentów
  (odrzucenie: superseded, archived)
        │
        ▼
  Reranking z metadanymi
  (recency + specificity + priority − penalty)
        │
        ▼
  Resolve precedence
  (A nadpisuje B → B usunięty z wyników, flaga konfliktu)
        │
        ▼
  LLM answer generation
  (prompt z evidence + instrukcja cytowania)
        │
        ▼
  Odpowiedź z identyfikatorami źródeł
  lub: "Brak podstaw w dokumentacji"
```

---

## 4. Model danych dokumentu

| Pole | Znaczenie |
|---|---|
| `document_id` | Unikalny identyfikator, np. DOC-003 |
| `version` | Wersja dokumentu |
| `valid_from` | Data wejścia w życie |
| `status` | `active` / `partially_superseded` / `superseded` / `archived` |
| `scope` | `cała organizacja` lub zakres działowy |
| `priority_level` | Poziom szczegółowości: 1 (ogólny) → 4 (działowy) |
| `supersedes_document_id` | ID dokumentu, który ten dokument zastępuje |
| `parent_document_id` | ID dokumentu nadrzędnego w hierarchii |

### Relacje między dokumentami (przykład)

```
DOC-001  Regulamin ogólny pracy          [priority: 1, scope: cała org]
    │
    └── DOC-002  Polityka pracy zdalnej  [priority: 2, partially_superseded]
            │
            ├── DOC-003  Aktualizacja 2024  [priority: 3, supersedes: DOC-002]
            │
            └── DOC-004  Zasady DOK         [priority: 4, scope: Dział Obsługi Klienta]
```

DOC-003 nadpisuje DOC-002 w zakresie wymiaru dni pracy zdalnej.  
DOC-004 uszczegóławia zasady dla konkretnego działu - nie nadpisuje, lecz zawęża.

---

## 5. Logika rankingu

Kandydaci z retrievalu są rerankingowani według wzoru:

```
final_score = retrieval_score
            + recency_bonus        # nowszy dokument → wyższy bonus (max +0.30)
            + specificity_bonus    # zakres działowy → +0.15
            + priority_bonus       # wyższy priority_level → +0.05…+0.20
            − obsolete_penalty     # partially_superseded → −0.20
```

Ranking jest regułowy i w pełni interpretowalny - każdy wynik niesie pole `reason`, np.:

```
[DOC-003] base=0.18, recency=+0.27, supersedes DOC-002
[DOC-004] base=0.15, recency=+0.29, department-specific
```

---

## 6. Obsługa konfliktów

```
Czy dokument jest aktywny?
   ├─ nie (superseded / archived)
   │      → odrzuć na etapie filtra
   └─ tak
          Czy istnieje nowszy dokument, który go nadpisuje
          i który też trafił do kandydatów?
             ├─ tak
             │      → zachowaj nowszy (A), usuń starszy (B)
             │      → ustaw flagę had_conflict = True
             │      → LLM dostaje notatkę o konflikcie w prompcie
             └─ nie
                    → oceń normalnie w rankingu
```

**Przykład z danych testowych:**
Pytanie: *„Ile dni w tygodniu mogę pracować zdalnie?"*
- DOC-002 (stara polityka): maks. 3 dni - status `partially_superseded`
- DOC-003 (aktualizacja 2024): maks. 4 dni - status `active`, `supersedes: DOC-002`

System wybiera DOC-003, sygnalizuje konflikt, LLM wyjaśnia zmianę.

---

## 7. Guardrails

- Odpowiedź tylko na podstawie dostarczonych fragmentów - brak wiedzy spoza dokumentacji.
- Próg pewności: jeśli `retrieval_score < 0.08`, system odmawia odpowiedzi.
- Każde twierdzenie cytuje źródło z identyfikatorem i datą obowiązywania, np. `[DOC-003, od 2024-03-01]`.
- Przy wykrytym konflikcie LLM jest informowany o nadpisaniu i proszony o wyjaśnienie pierwszeństwa.

---

## 8. Ograniczenia PoC

- **Retrieval jest leksykalny** (Jaccard overlap), nie embeddingowy - słabo radzi sobie z synonimami i parafrazami.
- **Ranking jest heurystyczny** - wagi bonusów dobrane ręcznie, nie na podstawie danych.
- **Dane są sztuczne** - 6 dokumentów napisanych na potrzeby demonstracji logiki.
- **Precedence opiera się na metadanych** (`supersedes_document_id`), nie na automatycznym wykrywaniu sprzeczności w treści.
- **Brak ewaluacji** - system nie mierzy jakości odpowiedzi (np. RAGAS, faithfulness score).

---

## 9. Kierunki rozwoju produkcyjnego

1. **Retrieval**: hybryda lexical+embeddings
2. **Graf dokumentów** zamiast prostych relacji
3. **Auto-ekstrakcja metadanych** z PDF/DOCX
4. **Ewaluacja**: RAGAS, faithfulness, citation accuracy
5. **Monitoring**: precision@K źródeł, konflikt detection rate