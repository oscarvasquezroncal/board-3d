from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from neonboard.domain.project import Project
from neonboard.infrastructure.persistence.in_memory_project_repository import (
    InMemoryProjectRepository,
)
from neonboard.interfaces.api.dependencies import get_repository

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.get("", response_model=list[Project])
async def list_projects(
    repo: InMemoryProjectRepository = Depends(get_repository),
) -> list[Project]:
    return list(await repo.list_all())


@router.post("", response_model=Project, status_code=status.HTTP_201_CREATED)
async def create_project(
    project: Project,
    repo: InMemoryProjectRepository = Depends(get_repository),
) -> Project:
    await repo.save(project)
    return project


@router.get("/{project_id}", response_model=Project)
async def get_project(
    project_id: UUID,
    repo: InMemoryProjectRepository = Depends(get_repository),
) -> Project:
    found = await repo.get(project_id)
    if found is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="project not found")
    return found


__all__ = ["router"]
