from __future__ import annotations

import asyncio
from uuid import UUID

from neonboard.domain.project import Project


class InMemoryProjectRepository:
    def __init__(self) -> None:
        self._store: dict[UUID, Project] = {}
        self._lock = asyncio.Lock()

    async def save(self, project: Project) -> None:
        async with self._lock:
            self._store[project.id] = project

    async def get(self, project_id: UUID) -> Project | None:
        async with self._lock:
            return self._store.get(project_id)

    async def list_all(self) -> tuple[Project, ...]:
        async with self._lock:
            return tuple(self._store.values())


__all__ = ["InMemoryProjectRepository"]
