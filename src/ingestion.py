from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

DOCS_DIR = Path(__file__).parent.parent / "data" / "sample_docs"


@dataclass
class DocumentMetadata:
    document_id: str
    title: str
    document_type: str
    status: str
    version: str
    valid_from: date
    priority_level: int
    parent_document_id: str | None
    supersedes_document_id: str | None
    scope: str
    topic: str

    def is_active(self) -> bool:
        """Zwraca True jeśli dokument jest aktywny lub częściowo nadpisany.
        Dokumenty partially_superseded przechodzą dalej - ranking zadecyduje o priorytecie."""
        return self.status not in {"superseded", "archived", "deprecated"}

    @classmethod
    def from_dict(cls, data: dict) -> DocumentMetadata:
        return cls(
            document_id=data["document_id"],
            title=data["title"],
            document_type=data["document_type"],
            status=data["status"],
            version=data["version"],
            valid_from=date.fromisoformat(data["valid_from"]),
            priority_level=data["priority_level"],
            parent_document_id=data.get("parent_document_id"),
            supersedes_document_id=data.get("supersedes_document_id"),
            scope=data["scope"],
            topic=data["topic"],
        )


@dataclass
class Document:
    metadata: DocumentMetadata
    content: str


@dataclass
class Chunk:
    chunk_id: str
    document_id: str
    text: str
    chunk_index: int
    metadata: DocumentMetadata


def load_documents(docs_dir: Path = DOCS_DIR) -> list[Document]:
    """Wczytuje dokumenty z katalogu: metadata.json + pliki .txt."""
    metadata_path = docs_dir / "metadata.json"
    with open(metadata_path, encoding="utf-8") as f:
        raw_metadata = json.load(f)

    meta_by_id = {
        entry["document_id"]: DocumentMetadata.from_dict(entry)
        for entry in raw_metadata
    }

    documents = []
    for doc_id, meta in meta_by_id.items():
        txt_path = docs_dir / f"{doc_id}.txt"
        if not txt_path.exists():
            print(f"[WARN] Brak pliku: {txt_path}")
            continue
        with open(txt_path, encoding="utf-8") as f:
            content = f.read().strip()
        documents.append(Document(metadata=meta, content=content))

    return documents


def chunk_document(document: Document, chunk_size: int = 100, overlap: int = 20) -> list[Chunk]:
    """Dzieli dokument na fragmenty po słowach z overlapem.
    Uproszczenie: chunking po słowach zamiast semantycznego - wystarczające dla demo."""
    words = document.content.split()
    chunks = []
    start = 0
    index = 0

    while start < len(words):
        end = min(start + chunk_size, len(words))
        text = " ".join(words[start:end])
        chunks.append(Chunk(
            chunk_id=f"{document.metadata.document_id}-{index}",
            document_id=document.metadata.document_id,
            text=text,
            chunk_index=index,
            metadata=document.metadata,
        ))
        if end == len(words):
            break
        start += chunk_size - overlap
        index += 1

    return chunks


def build_chunk_index(documents: list[Document]) -> list[Chunk]:
    """Buduje płaską listę wszystkich chunków ze wszystkich dokumentów."""
    all_chunks: list[Chunk] = []
    for document in documents:
        all_chunks.extend(chunk_document(document))
    return all_chunks
