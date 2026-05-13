# NeonBoard

Gesture-controlled 3D digital whiteboard. Neon-minimal aesthetic. Phase 1 skeleton: live hand tracking and Three.js scene.

## Stack

- Python 3.12 (no 3.13/3.14, MediaPipe limit)
- FastAPI + uvicorn + WebSockets
- MediaPipe Tasks Vision HandLandmarker
- OpenCV camera capture
- pywebview embedded window
- Three.js (CDN ESM, no bundler)

## Architecture

Hexagonal (Ports and Adapters): `domain` -> `application` -> `infrastructure` and `interfaces`.

## Setup (Windows 10/11)

```powershell
uv sync
uv run python main.py
uv run pytest
```

First launch downloads the MediaPipe `hand_landmarker.task` model into `models/`.

## Scripts

- `scripts/install.ps1` -- `uv sync`
- `scripts/run.ps1` -- launch app
- `scripts/test.ps1` -- pytest + coverage
- `scripts/lint.ps1` -- ruff
- `scripts/typecheck.ps1` -- mypy strict

## Gestures

- Right hand index tip -> cursor (One Euro filtered)
- Right hand thumb+index pinch -> click flag
- Left hand open palm (held 150 ms) -> Idle (green)
- Left hand fist (held 150 ms) -> Drawing (red)
- Left hand pinch (held 150 ms) -> Zooming (blue)
