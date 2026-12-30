from threading import Lock
from app.features.indexing.service import IndexingService

# One local Qdrant client per worker. Callers hold this lock during setup and use.
index_lock = Lock()
_index: IndexingService | None = None


def get_index() -> IndexingService:
    global _index
    if _index is None:
        from app.bootstrap import build_indexing_service
        _index = build_indexing_service()
    return _index


def close_index() -> None:
    global _index
    if _index is not None:
        _index.vector_store.close()
        _index = None
