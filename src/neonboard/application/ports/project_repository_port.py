from __future__ import annotations

from typing import Protocol, runtime_checkable
from uuid import UUID

from neonboard.domain.project import Project


@runtime_checkable
class ProjectRepositoryPort(Protocol):
    async def save(self, project: Project) -> None: ...

    async def get(self, project_id: UUID) -> Project | None: ...

    async def list_all(self) -> tuple[Project, ...]: ...


__all__ = ["ProjectRepositoryPort"]
