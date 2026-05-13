from __future__ import annotations

from typing import Protocol, runtime_checkable

import numpy as np
from numpy.typing import NDArray

from neonboard.domain.hand import Hand


@runtime_checkable
class HandTrackerPort(Protocol):
    def process(self, frame: NDArray[np.uint8], timestamp_ms: int) -> tuple[Hand, ...]: ...

    def close(self) -> None: ...


__all__ = ["HandTrackerPort"]
