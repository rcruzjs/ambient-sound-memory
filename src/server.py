import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from pydantic import BaseModel

from src.classifier import AmbientSoundClassifier
from src.config import BASE_DIR, WINDOW_SAMPLES
from src.storage import (
    create_session,
    finish_session,
    init_db,
    insert_sound_events,
    list_sessions,
)

classifier: AmbientSoundClassifier | None = None


@asynccontextmanager
async def lifespan(_: FastAPI):
    global classifier
    init_db()
    classifier = AmbientSoundClassifier()
    yield
    if classifier:
        classifier.close()


app = FastAPI(title="Ambient Sound Memory", lifespan=lifespan)


class SessionCreate(BaseModel):
    session_name: str
    location_name: str
    neighborhood: Optional[str] = None
    city: str = "Niterói"
    environment_type: Optional[str] = "residencial"
    mic_position: Optional[str] = "janela_aberta"
    mic_device: Optional[str] = "Browser Mobile Mic"
    weather: Optional[str] = "limpo"
    notes: Optional[str] = None
    planned_duration_min: Optional[int] = None


@app.get("/")
def serve_index():
    return FileResponse(Path(BASE_DIR / "static" / "index.html"))


@app.post("/api/sessions")
def api_create_session(payload: SessionCreate):
    session_id = create_session(payload.model_dump())
    return {"session_id": session_id, "status": "running"}


@app.post("/api/sessions/{session_id}/finish")
def api_finish_session(session_id: int):
    finish_session(session_id, status="completed")
    return {"session_id": session_id, "status": "completed"}


@app.get("/api/sessions")
def api_list_sessions():
    return {"sessions": list_sessions()}


@app.websocket("/ws/capture/{session_id}")
async def ws_capture(websocket: WebSocket, session_id: int):
    await websocket.accept()
    buffer = np.empty(0, dtype=np.float32)

    try:
        while True:
            raw_bytes = await websocket.receive_bytes()
            chunk = np.frombuffer(raw_bytes, dtype=np.float32)
            buffer = np.concatenate((buffer, chunk))

            while len(buffer) >= WINDOW_SAMPLES:
                window = buffer[:WINDOW_SAMPLES]
                buffer = buffer[WINDOW_SAMPLES:]

                assert classifier is not None
                rms_db, detections = await asyncio.to_thread(
                    classifier.classify_window, window
                )

                if detections:
                    await asyncio.to_thread(
                        insert_sound_events, session_id, detections
                    )

                await websocket.send_json(
                    {
                        "rms_db": rms_db,
                        "detections": detections,
                    }
                )
    except WebSocketDisconnect:
        finish_session(session_id, status="completed")
    except Exception:
        finish_session(session_id, status="interrupted")
        raise
