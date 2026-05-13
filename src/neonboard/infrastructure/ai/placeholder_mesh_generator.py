from __future__ import annotations


class PlaceholderMeshGenerator:
    async def generate(self, sketch_data: bytes) -> bytes:
        if not sketch_data:
            return b""
        return b""


__all__ = ["PlaceholderMeshGenerator"]
