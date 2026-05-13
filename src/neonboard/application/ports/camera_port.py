from __future__ import annotations

from typing import Protocol, runtime_checkable

import numpy as np
from numpy.typing import NDArray


@runtime_checkable
class CameraPort(Protocol):
    def start(self) -> None: ...

    def stop(self) -> None: ...

    def read(self) -> NDArray[np.uint8] | None: ...


__all__ = ["CameraPort"]
