from fastapi import APIRouter, HTTPException
from app.models import DatabaseCreate, DatabaseInfo, DocumentAdd, DocumentQuery
from app.databases.vector_store import (
    create_database, list_databases, get_database,
    add_document, query_database, delete_database
)

router = APIRouter(prefix="/databases", tags=["Knowledge Databases"])


@router.post("", response_model=DatabaseInfo, status_code=201)
async def create_db(payload: DatabaseCreate):
    """Create a new knowledge database."""
    existing = await get_database(payload.id)
    if existing:
        raise HTTPException(400, f"Database '{payload.id}' already exists.")
    return await create_database(payload)


@router.get("", response_model=list[DatabaseInfo])
async def list_dbs():
    """List all knowledge databases with document counts."""
    return await list_databases()


@router.get("/{db_id}", response_model=DatabaseInfo)
async def get_db(db_id: str):
    db = await get_database(db_id)
    if not db:
        raise HTTPException(404, f"Database '{db_id}' not found.")
    return db


@router.delete("/{db_id}")
async def delete_db(db_id: str):
    deleted = await delete_database(db_id)
    if not deleted:
        raise HTTPException(404, f"Database '{db_id}' not found.")
    return {"deleted": db_id}


@router.post("/documents/add")
async def add_doc(payload: DocumentAdd):
    """Add or upsert a document into a knowledge database."""
    try:
        doc_id = await add_document(payload)
        return {"doc_id": doc_id, "db_id": payload.db_id}
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/documents/query")
async def query_docs(payload: DocumentQuery):
    """Semantic search inside a knowledge database."""
    results = await query_database(payload.db_id, payload.query, payload.n_results)
    return {"results": results, "count": len(results)}
