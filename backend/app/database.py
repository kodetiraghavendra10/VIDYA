"""Database entrypoint backed exclusively by Cloud Firestore."""

from app.firestore_db import FirestoreStore, InMemoryStore, Record, get_store, init_firestore_store


def init_db() -> None:
    """Firestore is schemaless; initialization happens lazily on first request."""
    return None


__all__ = ["FirestoreStore", "InMemoryStore", "Record", "get_store", "init_db", "init_firestore_store"]
