from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class MeshGeneratorPort(Protocol):
    async def generate(self, sketch_data: bytes) -> bytes: ...


__all__ = ["MeshGeneratorPort"]
