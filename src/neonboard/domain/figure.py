from __future__ import annotations

from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from neonboard.domain.primitives import Primitive
from neonboard.domain.stroke import Stroke

FigureElement = Stroke | Primitive


class Figure(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID = Field(default_factory=uuid4)
    elements: tuple[FigureElement, ...] = ()
    rotation_y: float = 0.0
    scale: float = 1.0

    def with_added_element(self, element: FigureElement) -> Figure:
        return self.model_copy(update={"elements": (*self.elements, element)})

    def with_updated_last_stroke(self, stroke: Stroke) -> Figure:
        index = self._last_stroke_index()
        if index is None:
            return self.with_added_element(stroke)
        new_elements = tuple(
            stroke if i == index else element for i, element in enumerate(self.elements)
        )
        return self.model_copy(update={"elements": new_elements})

    def with_replaced_element(
        self, element_id: UUID, replacement: FigureElement
    ) -> Figure:
        new_elements = tuple(
            replacement if element.id == element_id else element
            for element in self.elements
        )
        return self.model_copy(update={"elements": new_elements})

    def with_rotation_delta(self, delta_yaw: float) -> Figure:
        return self.model_copy(update={"rotation_y": self.rotation_y + delta_yaw})

    def with_target_scale(self, scale: float) -> Figure:
        return self.model_copy(update={"scale": scale})

    def cleared(self) -> Figure:
        return self.model_copy(update={"elements": (), "rotation_y": 0.0, "scale": 1.0})

    def find_stroke(self, stroke_id: UUID) -> Stroke | None:
        for element in self.elements:
            if isinstance(element, Stroke) and element.id == stroke_id:
                return element
        return None

    def _last_stroke_index(self) -> int | None:
        for index in range(len(self.elements) - 1, -1, -1):
            if isinstance(self.elements[index], Stroke):
                return index
        return None


__all__ = ["Figure", "FigureElement"]
