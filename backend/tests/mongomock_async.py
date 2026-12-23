"""Async test double wrapping mongomock with a Motor/AsyncMongoClient-like API.

Only the subset of operations used by the repositories (and their exact
semantics) is implemented.  This lets tests exercise the real repository and
service code without a running MongoDB server.
"""

from __future__ import annotations

import asyncio
from typing import Any

import mongomock


class AsyncCursor:
    def __init__(self, cursor: Any) -> None:
        self._cursor = cursor

    def sort(self, key: Any, direction: int = 1) -> "AsyncCursor":
        self._cursor = self._cursor.sort(key, direction)
        return self

    def skip(self, count: int) -> "AsyncCursor":
        self._cursor = self._cursor.skip(count)
        return self

    def limit(self, count: int) -> "AsyncCursor":
        self._cursor = self._cursor.limit(count)
        return self

    async def to_list(self, length: int | None = None) -> list[dict[str, Any]]:
        def _run() -> list[dict[str, Any]]:
            cursor = self._cursor
            if length is not None:
                cursor = cursor.limit(length)
            return list(cursor)

        return await asyncio.to_thread(_run)


class AsyncCollection:
    def __init__(self, collection: Any) -> None:
        self._collection = collection

    async def insert_one(self, document: dict[str, Any]) -> Any:
        return await asyncio.to_thread(self._collection.insert_one, document)

    async def insert_many(self, documents: list[dict[str, Any]]) -> Any:
        return await asyncio.to_thread(self._collection.insert_many, documents)

    async def find_one(self, query: dict[str, Any], *args: Any, **kwargs: Any) -> Any:
        return await asyncio.to_thread(self._collection.find_one, query, *args, **kwargs)

    def find(self, query: dict[str, Any], *args: Any, **kwargs: Any) -> AsyncCursor:
        return AsyncCursor(self._collection.find(query, *args, **kwargs))

    async def count_documents(self, query: dict[str, Any], **kwargs: Any) -> int:
        return await asyncio.to_thread(self._collection.count_documents, query, **kwargs)

    async def update_one(self, query: dict[str, Any], update: dict[str, Any], *args: Any, **kwargs: Any) -> Any:
        return await asyncio.to_thread(self._collection.update_one, query, update, *args, **kwargs)

    async def update_many(self, query: dict[str, Any], update: dict[str, Any], *args: Any, **kwargs: Any) -> Any:
        return await asyncio.to_thread(self._collection.update_many, query, update, *args, **kwargs)

    async def delete_one(self, query: dict[str, Any], *args: Any, **kwargs: Any) -> Any:
        return await asyncio.to_thread(self._collection.delete_one, query, *args, **kwargs)

    async def delete_many(self, query: dict[str, Any], *args: Any, **kwargs: Any) -> Any:
        return await asyncio.to_thread(self._collection.delete_many, query, *args, **kwargs)

    async def find_one_and_update(self, query: dict[str, Any], update: dict[str, Any], *args: Any, **kwargs: Any) -> Any:
        return await asyncio.to_thread(self._collection.find_one_and_update, query, update, *args, **kwargs)

    async def create_index(self, keys: Any, **kwargs: Any) -> Any:
        return await asyncio.to_thread(self._collection.create_index, keys, **kwargs)

    async def drop(self) -> Any:
        return await asyncio.to_thread(self._collection.drop)


class AsyncMockDatabase:
    """Async in-memory database with the same indexing interface as AsyncDatabase."""

    def __init__(self, name: str = "jansaarthi_test") -> None:
        self._client = mongomock.MongoClient()
        self._db = self._client[name]
        self.name = name

    def __getitem__(self, collection_name: str) -> AsyncCollection:
        return AsyncCollection(self._db[collection_name])

    @property
    def raw(self) -> Any:
        return self._db

    def reset(self) -> None:
        self._client.drop_database(self.name)
