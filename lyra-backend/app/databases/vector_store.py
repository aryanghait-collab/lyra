"""
Vector DB Manager — wraps ChromaDB for persistent, multi-collection knowledge storage.
Each "Database" the user creates maps to one ChromaDB collection.
"""
import os
import uuid
from typing import Optional, Any
import chromadb
from chromadb.config import Settings as ChromaSettings
from sqlalchemy import select
from app.config import settings
from app.database import AsyncSessionLocal, DBRegistry
from app.models import DatabaseCreate, DatabaseInfo, DocumentAdd


# ── ChromaDB client (persistent) ──────────────────────────────────────────────
os.makedirs(settings.vector_db_path, exist_ok=True)

_chroma_client = chromadb.PersistentClient(
    path=settings.vector_db_path,
    settings=ChromaSettings(anonymized_telemetry=False),
)


def _get_or_create_collection(collection_name: str):
    return _chroma_client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )


# ── Public API ─────────────────────────────────────────────────────────────────

async def create_database(db: DatabaseCreate) -> DatabaseInfo:
    """Register a new knowledge DB and create its ChromaDB collection."""
    _get_or_create_collection(db.collection_name)          # create in chroma
    async with AsyncSessionLocal() as session:
        record = DBRegistry(
            id=db.id,
            name=db.name,
            description=db.description,
            collection_name=db.collection_name,
        )
        session.add(record)
        await session.commit()
    return DatabaseInfo(**db.model_dump(), document_count=0)


async def list_databases() -> list[DatabaseInfo]:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(DBRegistry))
        rows = result.scalars().all()

    infos = []
    for row in rows:
        col = _get_or_create_collection(row.collection_name)
        count = col.count()
        infos.append(DatabaseInfo(
            id=row.id,
            name=row.name,
            description=row.description,
            collection_name=row.collection_name,
            document_count=count,
        ))
    return infos


async def get_database(db_id: str) -> Optional[DatabaseInfo]:
    async with AsyncSessionLocal() as session:
        row = await session.get(DBRegistry, db_id)
        if not row:
            return None
    col = _get_or_create_collection(row.collection_name)
    return DatabaseInfo(
        id=row.id, name=row.name, description=row.description,
        collection_name=row.collection_name, document_count=col.count()
    )


async def add_document(doc: DocumentAdd) -> str:
    """Upsert a document into the specified knowledge DB."""
    async with AsyncSessionLocal() as session:
        row = await session.get(DBRegistry, doc.db_id)
        if not row:
            raise ValueError(f"Database '{doc.db_id}' not found.")
        collection_name = row.collection_name

    col = _get_or_create_collection(collection_name)
    doc_id = doc.doc_id or str(uuid.uuid4())
    col.upsert(
        ids=[doc_id],
        documents=[doc.content],
        metadatas=[doc.metadata or {"source": "manual"}],
    )
    return doc_id


async def query_database(db_id: str, query: str, n_results: int = 5) -> list[dict]:
    """Semantic search in a knowledge DB."""
    async with AsyncSessionLocal() as session:
        row = await session.get(DBRegistry, db_id)
        if not row:
            return []
        collection_name = row.collection_name

    col = _get_or_create_collection(collection_name)
    if col.count() == 0:
        return []

    results = col.query(
        query_texts=[query],
        n_results=min(n_results, col.count()),
        include=["documents", "metadatas", "distances"],
    )
    output = []
    for i, doc in enumerate(results["documents"][0]):
        output.append({
            "content": doc,
            "metadata": results["metadatas"][0][i],
            "score": 1 - results["distances"][0][i],  # cosine → similarity
        })
    return output


async def delete_database(db_id: str) -> bool:
    async with AsyncSessionLocal() as session:
        row = await session.get(DBRegistry, db_id)
        if not row:
            return False
        collection_name = row.collection_name
        await session.delete(row)
        await session.commit()
    try:
        _chroma_client.delete_collection(collection_name)
    except Exception:
        pass
    return True


async def get_all_db_descriptions() -> dict[str, str]:
    """Returns {db_id: description} — used by the supervisor."""
    dbs = await list_databases()
    return {db.id: f"{db.name}: {db.description} ({db.document_count} docs)" for db in dbs}
